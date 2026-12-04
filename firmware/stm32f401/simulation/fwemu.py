"""Emulation du firmware STM32F401 reel (ELF de production) sous Unicorn, avec modeles de peripheriques.
Temps virtuel = cycles / 80 MHz. Les ISR sont injectees aux frontieres de blocs de base.
"""
import sys, struct, heapq, bisect, zlib, math, collections
S = __import__('os').environ.get('FWEMU_DIR', __import__('tempfile').gettempdir())
sys.path.insert(0, S + r'\libs')
from unicorn import *
from unicorn.arm_const import *
import unicorn.arm_const as uc_arm
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from elftools.elf.elffile import ELFFile

FW = __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
MAGIC = 0x0807FF00
MHZ = 80
# FAULT bits
FAULTS = ['HW_TRIP', 'ARM_LOST', 'ADC_OVERRUN', 'ADC_STALE', 'HOST_LOST', 'PROTOCOL', 'RAIL', 'DAC', 'RANGE', 'MEAN_SHORT',
          'MEAN_LONG', 'RMS_PEAK', 'GATE', 'CAPTURE', 'UART', 'INTERNAL', 'TIMING', 'STOP', 'DETECTOR', 'STACK', 'INTEGRITY', 'FLOW', 'RESET']
STATES = ['BOOT', 'SAFE', 'PREPARING', 'WAIT_ACK', 'READY', 'FIRING', 'FAULT']
IRQ = {'TIM4': (30, 0), 'TIM5': (50, 0), 'EXTI2': (8, 0), 'EXTI3': (9, 0), 'ADC': (18, 1), 'DMA': (56, 2), 'USART2': (38, 3)}
HANDLER = {'TIM4': 'TIM4_IRQHandler', 'TIM5': 'TIM5_IRQHandler', 'EXTI2': 'EXTI2_IRQHandler', 'EXTI3': 'EXTI3_IRQHandler',
           'ADC': 'ADC_IRQHandler', 'DMA': 'DMA2_Stream0_IRQHandler', 'USART2': 'USART2_IRQHandler'}
U32 = 0xFFFFFFFF


def host_frame(typ, payload=b'', seq=1, sid=1):
    n = len(payload)
    body = bytes([1, typ]) + struct.pack('<H', n) + struct.pack('<II', seq, sid) + payload
    return b'\xa5\x5a' + body + struct.pack('<I', zlib.crc32(body) & U32)


class Sim:
    def __init__(self, elf=FW + r'\build\production\circuit_safety.elf', cpi=1.0):
        self.cpi = cpi
        f = ELFFile(open(elf, 'rb'))
        self.f = f
        self.sym = {}
        self.funcs = []
        for s in f.get_section_by_name('.symtab').iter_symbols():
            if s.name:
                self.sym[s.name] = s['st_value'] & ~1
                if s['st_info']['type'] == 'STT_FUNC':
                    self.funcs.append((s['st_value'] & ~1, s['st_size'], s.name))
        self.funcs.sort()
        self.fstarts = [a for a, _, _ in self.funcs]
        uc = self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M4)
        uc.mem_map(0x08000000, 512 * 1024)
        uc.mem_map(0x20000000, 96 * 1024)
        uc.mem_map(0x1FFF0000, 0x10000)
        uc.mem_map(0xE0000000, 0x100000)
        for ph in f.iter_segments():
            if ph['p_type'] == 'PT_LOAD' and ph['p_filesz']:
                uc.mem_write(ph['p_paddr'], ph.data())
                if ph['p_vaddr'] != ph['p_paddr'] or (ph['p_vaddr'] >> 28) == 2:
                    uc.mem_write(ph['p_vaddr'], ph.data())
        uc.mem_write(0xE000ED88, struct.pack('<I', 0xF << 20))
        uc.mem_write(0x1FFF7A2A, struct.pack('<H', 1502))
        # board_init : remplace par movs r0,#1 ; bx lr
        uc.mem_write(self.sym['board_init'], bytes.fromhex('0120' '7047'))
        self.cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        self.cost_cache = {}
        self.fn_cache = {}
        self.prof = collections.Counter()
        self.isr_cycles = collections.Counter()
        self.regs = {}
        self.cycles = 0
        self.next_event = 1 << 62
        self.ctx = []          # pile de contextes preemptes
        self.cur_prio = 255
        self.pc = None
        self.min_sp = 0x20018000
        self.blocks = 0
        self.last_block = None
        self.stop_flag = False
        self.crash = None
        self.events = []       # (cycle, seq, fn)
        self.evseq = 0
        # --- etat des peripheriques
        self.gpio_in = {'A': 0, 'B': 0, 'C': 0, 'D': 0}
        self.odr = {'A': 0, 'B': 0, 'C': 0, 'D': 0}
        self.set_inputs(idle=True)
        self.pend = set()
        self.dma_next = 1 << 62
        self.dma_start_offset_us = 250   # il reste ~250 us d'initialisation (IWDG, UART) apres le demarrage de TIM2/DMA dans board_init
        self.dma_half = 0
        self.dma_lisr = 0
        self.tr_period = None
        self.tr_next = None
        self.tr_log = 0
        self.usart_cr1 = 0x202C   # UE|TE|RE|RXNEIE : etat laisse par uart_init() (board_init est remplace par un stub)
        self.usart_cr3 = 1        # EIE
        self.usart_tx_done = 0
        self.usart_rx = collections.deque()   # (cycle_arrivee, byte)
        self.usart_dr = 0
        self.usart_rxne = False
        self.usart_err = 0
        self.tx_bytes = []     # (us, byte)
        self.spi_div = 8
        self.spi_cs = {'dac': True, 'mcp': True}
        self.spi_idx = 0
        self.spi_frame = []
        self.spi_rx = 0
        self.spi_rx_at = 0
        self.spi_busy_until = 0
        self.spi_tx_count = 0
        self.dac_regs = {}
        self.dac_out = [0, 0, 0, 0]
        self.dac_read = None
        self.dac_ldac_low = False
        self.adc_inj_done = 0
        self.adc_inj_clear = True
        self.adc_jdr = [0, 0, 0, 0]
        self.adc_jl = 0
        self.tim5_ccr1 = 0
        self.tim5_dier = 0
        self.tim5_sr = 0
        self.tim4_cc1 = 0
        self.wdi_edges = []
        self.iwdg_kicks = []
        self.pulse = None      # (t_start_us, t_end_us, p0, p1) impulsions RF en cours
        self.pulses = []       # liste d'impulsions generees [(t0,t1,p0,p1)]
        self.rail = {'v12': 12.0, 'v65': 6.5, 'v5': 5.0, 'v33': 3.3, 'vdet': 1.5}
        self.prof_json = None
        import json
        self.cal = json.load(open(FW + r'\profiles\bench_example.json'))
        self._offsets = None
        uc.hook_add(UC_HOOK_BLOCK, self.on_block)
        self.masked = False
        self._primask_sites()
        hk = 'board_sampling_start' if 'board_sampling_start' in self.sym else 'board_init'
        self.dma_start_offset_us = 0 if hk == 'board_sampling_start' else self.dma_start_offset_us
        uc.hook_add(UC_HOOK_CODE, self.on_board_init, begin=self.sym[hk], end=self.sym[hk])
        uc.mmio_map(0x40000000, 0x100000, self.mmio_read, None, self.mmio_write, None)
        uc.reg_write(UC_ARM_REG_SP, 0x20018000)
        uc.reg_write(UC_ARM_REG_MSP, 0x20018000)
        self.pc = self.sym['Reset_Handler']
        self.odr['B'] = 1 << 12
        self.odr['C'] = (1 << 8) | (1 << 9)
        self.regs.__setitem__(0x4000440C, 0x202C)
        self.regs.__setitem__(0x40004414, 1)
        self.regs.__setitem__(0x40020414, self.odr['B'])
        self.regs.__setitem__(0x40020814, self.odr['C'])
        self.hooked_fn = collections.defaultdict(list)
        self.iter_times = []   # instants de passage en tete de boucle principale
        self.iter_log = []     # (duree_cycles, frozenset(appels))
        self.cur_calls = set()
        self.iter_start = None
        self.adc_lat = []      # latence (us) entre l'horodatage DMA et la fin de traitement du bloc
        self.INTERESTING = ['mcp3208_read', 'board_rails_read', 'app_status', 'app_conditions', 'app_rails', 'app_detect', 'fw_tick_ms',
                            'fw_configure', 'dac80504_program', 'app_command', 'app_tr', 'fw_monitor', 'fw_rails', 'wire_encode', 'fw_start']
        for n in self.INTERESTING:
            if n in self.sym:
                uc.hook_add(UC_HOOK_CODE, self._call_hook, user_data=n, begin=self.sym[n], end=self.sym[n])
        uc.hook_add(UC_HOOK_CODE, self._adc_done_hook, begin=self.sym['board_adc_done'], end=self.sym['board_adc_done'])
        self.max_tx_fill = 0
        self.sr_log = []
        self.fault_log = []
        self.last_faults = 0

    def refresh_next(self):
        self.next_event = max(self.cycles + 1, self.next_event_cycles(self.end_cycles))

    end_cycles = 1 << 62

    def _call_hook(self, uc, addr, size, ud):
        self.cur_calls.add(ud)

    def _adc_done_hook(self, uc, addr, size, ud):
        h = uc.reg_read(UC_ARM_REG_R0) & 1
        st = self.rd32(self.sym['adc_stamp'] + 4 * h)
        self.adc_lat.append(((self.now_us - st) & U32, self.now_us))

    def on_board_init(self, uc, addr, size, ud):
        if self.dma_next > (1 << 60):
            self.dma_next = self.cycles + (500 - self.dma_start_offset_us) * MHZ
            self.refresh_next()

    def _primask_sites(self):
        uc = self.uc
        for ph in self.f.iter_segments():
            if ph['p_type'] != 'PT_LOAD' or not ph['p_filesz'] or ph['p_paddr'] >> 28 != 0:
                continue
        text = self.f.get_section_by_name('.text')
        base = text['sh_addr']
        data = text.data()
        sites = []
        for ins in self.cs.disasm(data, base):
            if ins.mnemonic in ('cpsid', 'cpsie') or (ins.mnemonic == 'msr' and 'primask' in ins.op_str):
                sites.append((ins.address, ins.mnemonic, ins.op_str))
        self.primask_sites = sites
        for a, m, o in sites:
            uc.hook_add(UC_HOOK_CODE, self._primask_hook, user_data=(m, o), begin=a, end=a)

    def _primask_hook(self, uc, addr, size, ud):
        m, o = ud
        if m == 'cpsid':
            self.masked = True
        elif m == 'cpsie':
            self.masked = False
        else:
            reg = o.split(',')[1].strip()
            reg = {'ip': 'r12', 'sp': 'sp', 'lr': 'lr'}.get(reg, reg)
            r = getattr(uc_arm, 'UC_ARM_REG_' + reg.upper())
            self.masked = (uc.reg_read(r) & 1) != 0
        if not self.masked and self.pend:
            self.stop_flag = True

    # ---------- utilitaires
    @property
    def now_us(self):
        return self.cycles // MHZ

    def rd32(self, a):
        return struct.unpack('<I', self.uc.mem_read(a, 4))[0]

    def wr32(self, a, v):
        self.uc.mem_write(a, struct.pack('<I', v & U32))

    def set_inputs(self, idle=False):
        # PA11 PWR5_OK PA12 SUPPLY_OK ; PB7 WD_OK ; PC11 CONFIG_OK PC12 TRX_CUT_OK ; PD2 CLEAR_N
        self.gpio_in['A'] |= (1 << 11) | (1 << 12)
        self.gpio_in['B'] |= (1 << 7)
        self.gpio_in['C'] |= (1 << 12)
        self.gpio_in['D'] |= (1 << 2)

    def pin(self, port, n, v):
        if v:
            self.gpio_in[port] |= 1 << n
        else:
            self.gpio_in[port] &= ~(1 << n)

    def schedule(self, t_us, fn):
        self.evseq += 1
        heapq.heappush(self.events, (int(t_us * MHZ), self.evseq, fn))

    # ---------- cout en cycles
    def block_cost(self, addr, size):
        key = (addr, size)
        c = self.cost_cache.get(key)
        if c is not None:
            return c
        code = bytes(self.uc.mem_read(addr, max(size, 2)))
        c = 0
        last = None
        for ins in self.cs.disasm(code, addr):
            m = ins.mnemonic
            last = m
            base = m.split('.')[0]
            if base in ('vdiv', 'vsqrt'):
                c += 14
            elif base in ('sdiv', 'udiv'):
                c += 8
            elif base in ('push', 'pop', 'ldm', 'stm', 'ldmia', 'stmia', 'stmdb', 'ldmdb', 'vpush', 'vpop', 'vldmia', 'vstmia'):
                n = ins.op_str.count(',') + 1
                c += 1 + n
            elif base.startswith('ldr') or base.startswith('vldr'):
                c += 2 if 'd' not in base[3:4] else 3
            elif base.startswith('str') or base.startswith('vstr'):
                c += 2
            elif base in ('umull', 'smull', 'umlal', 'smlal'):
                c += 2
            else:
                c += 1
        if last and (last.startswith('b') and last not in ('bic', 'bics', 'bfi', 'bfc', 'bkpt')) or last in ('cbz', 'cbnz', 'bx', 'blx'):
            c += 2
        c = max(1, int(c * self.cpi))
        self.cost_cache[key] = c
        return c

    def fn_of(self, addr):
        r = self.fn_cache.get(addr)
        if r is None:
            i = bisect.bisect_right(self.fstarts, addr) - 1
            r = self.funcs[i][2] if i >= 0 else '?'
            self.fn_cache[addr] = r
        return r

    def on_block(self, uc, addr, size, ud):
        c = self.block_cost(addr, size)
        self.cycles += c
        self.blocks += 1
        name = self.fn_of(addr)
        self.prof[name] += c
        self.last_block = (addr, c)
        if (self.blocks & 31) == 0:
            sp = uc.reg_read(UC_ARM_REG_SP)
            if sp < self.min_sp:
                self.min_sp = sp
        if name == 'board_deadline_stopped' and addr == self.sym['board_deadline_stopped']:
            self.iter_times.append(self.cycles)
            if self.iter_start is not None:
                self.iter_log.append((self.cycles - self.iter_start, frozenset(self.cur_calls)))
            self.iter_start = self.cycles
            self.cur_calls = set()
        if self.cycles >= self.next_event or self.stop_flag:
            self.stop_flag = False
            uc.emu_stop()

    # ---------- MMIO
    def mmio_read(self, uc, off, size, ud):
        a = 0x40000000 + off
        base = a & ~3
        self.on_mmio_read(uc, 0, base, 4, 0, None)
        w = self.regs.get(base, 0)
        sh = (a & 3) * 8
        return (w >> sh) & ((1 << (8 * size)) - 1)

    def mmio_write(self, uc, off, size, value, ud):
        a = 0x40000000 + off
        base = a & ~3
        sh = (a & 3) * 8
        mask = ((1 << (8 * size)) - 1) << sh
        w = (self.regs.get(base, 0) & ~mask) | ((value << sh) & mask)
        w &= U32
        if base in (0x40020018, 0x40020418, 0x40020818, 0x40020C18):
            w = value & U32            # BSRR : pas de memoire
        else:
            self.regs[base] = w
        self.on_mmio_write(uc, 1, base, 4, w, None)

    def on_mmio_read(self, uc, access, address, size, value, ud):
        self.cycles += 3
        a = address
        now = self.now_us
        if a == 0x40000C24:            # TIM5 CNT
            self.regs[a] = now & U32
        elif a == 0x40000824:          # TIM4 CNT (16 bits)
            self.regs[a] = now & 0xFFFF
        elif a in (0x40020010, 0x40020410, 0x40020810, 0x40020C10):      # IDR
            port = 'ABCD'[(a - 0x40020000) >> 10]
            v = self.gpio_in[port]
            # retours matériels derives des sorties
            if port == 'C':
                v &= ~((1 << 0) | (1 << 1) | (1 << 11))
                if self.odr['B'] & 1:
                    v |= 1 << 0
                if self.odr['A'] & (1 << 4):
                    v |= 1 << 1
                if self.odr['C'] & (1 << 7):
                    v |= 1 << 11
            self.regs[a] = v
        elif a == 0x4001200C + 0 - 0xC + 0x0:   # placeholder (jamais)
            pass
        elif a == 0x40012000:          # ADC SR
            v = 0
            if (not self.adc_inj_clear) and self.cycles >= self.adc_inj_done:
                v |= 4
            self.regs[a] = v
        elif a in (0x4001203C, 0x40012040, 0x40012044, 0x40012048):
            self.regs[a] = self.adc_jdr[(a - 0x4001203C) // 4]
        elif a == 0x40026400:          # DMA2 LISR
            self.regs[a] = self.dma_lisr
        elif a == 0x40003808:          # SPI2 SR
            v = 0
            if self.cycles >= self.spi_rx_at and self.spi_rx_valid:
                v |= 1
            v |= 2
            if self.cycles < self.spi_busy_until:
                v |= 0x80
            self.regs[a] = v
        elif a == 0x4000380C:          # SPI2 DR
            self.regs[a] = self.spi_rx
            self.spi_rx_valid = False
        elif a == 0x40004400:          # USART2 SR
            v = 0xC0 if self.cycles >= self.usart_tx_done else 0x00
            if self.cycles >= self.usart_tx_done:
                v |= 0x80
            else:
                v &= ~0x80
            self.usart_poll_rx()
            if self.usart_rxne:
                v |= 0x20
            v |= self.usart_err
            if v & 0x0F:
                self.sr_log.append((self.cycles / MHZ, v, self.usart_err))
            self.regs[a] = v
        elif a == 0x40004404:          # USART2 DR
            self.regs[a] = self.usart_dr
            self.usart_rxne = False
            self.usart_err = 0
        elif a == 0x40003800 + 0x08 - 0x08:
            pass

    spi_rx_valid = False

    def on_mmio_write(self, uc, access, address, size, value, ud):
        self.cycles += 3
        a = address
        if a in (0x40020018, 0x40020418, 0x40020818, 0x40020C18):          # BSRR
            port = 'ABCD'[(a - 0x40020000) >> 10]
            old = self.odr[port]
            new = old | (value & 0xFFFF)
            new &= ~((value >> 16) & 0xFFFF)
            self.odr[port] = new
            self.regs[a - 4] = new
            self.on_gpio_change(port, old, new)
        elif a == 0x40012008:                       # ADC CR2
            if value & (1 << 22):                   # JSWSTART
                jsqr = self.regs.get(0x40012038, 0)
                jl = (jsqr >> 20) & 3
                n = jl + 1
                chans = [(jsqr >> (5 * k)) & 31 for k in range(4)]
                seq = chans[3 - jl:4]
                t_conv = 0
                self.adc_jdr = [0, 0, 0, 0]
                for i, ch in enumerate(seq):
                    cyc = (480 if ch in (14, 17) else 144) + 12
                    t_conv += cyc / 20.0                  # ADC a 20 MHz
                    self.adc_jdr[i] = self.adc_code(ch)
                self.adc_inj_done = self.cycles + int(t_conv * MHZ)
                self.adc_inj_clear = False
        elif a == 0x40012000:                       # ADC SR : ecriture
            if (value & 4) == 0:
                self.adc_inj_clear = True
        elif a == 0x40026408:                       # DMA2 LIFCR
            self.dma_lisr &= ~value
        elif a == 0x4000380C:                       # SPI DR
            self.spi_write(value & 0xFF)
        elif a == 0x40003800:
            br = (value >> 3) & 7
            self.spi_div = 2 ** (br + 1)
        elif a == 0x40004404:                       # USART DR : emission
            self.tx_bytes.append((self.now_us, value & 0xFF))
            self.usart_tx_done = self.cycles + int(86.8 * MHZ)
            self.refresh_next()
        elif a == 0x4000440C:
            self.usart_cr1 = value
            self.refresh_next()
        elif a == 0x40004414:
            self.usart_cr3 = value
        elif a == 0x40003000:                       # IWDG KR
            if value == 0xAAAA:
                self.iwdg_kicks.append(self.now_us)
        elif a == 0x40000C34:
            self.tim5_ccr1 = value & U32
            self.refresh_next()
        elif a == 0x40000C0C:
            self.tim5_dier = value
            self.refresh_next()
        elif a == 0x40000C10:
            self.tim5_sr &= value & U32

    def adc_code(self, ch):
        v = self.rail
        vdda = 3.3
        volt = {15: v['v12'] * 10 / 57, 6: v['v65'] * 10 / 32, 7: v['v5'] * 0.5, 9: v['v33'] * 0.5, 14: v['vdet'], 17: 1.21}.get(ch, 0)
        return max(0, min(4095, int(volt / vdda * 4096)))

    def on_gpio_change(self, port, old, new):
        ch = old ^ new
        if port == 'B' and ch & (1 << 10) and not (new & (1 << 10)):
            self.wdi_edges.append(self.now_us)       # front descendant du WDI
        if port == 'B' and ch & (1 << 12):
            self.spi_cs['dac'] = bool(new & (1 << 12))
            if not new & (1 << 12):
                self.spi_idx = 0
                self.spi_frame = []
        if port == 'C' and ch & (1 << 8):
            self.spi_cs['mcp'] = bool(new & (1 << 8))
            if not new & (1 << 8):
                self.spi_idx = 0
                self.spi_frame = []
        if port == 'C' and ch & (1 << 9):
            if not (new & (1 << 9)):
                self.dac_ldac_low = True
            elif self.dac_ldac_low:
                self.dac_ldac_low = False
                self.dac_out = [self.dac_regs.get(8 + j, 0) for j in range(4)]
        if port == 'B' and ch & (1 << 5):
            # Out : la porte materielle GATE_OUT suit GATE_IN seulement si Out est actif
            pass

    # ---------- SPI : DAC80504 (CS PB12) et MCP3208 (CS PC8)
    def spi_write(self, b):
        t_byte = 8 * self.spi_div / 40.0
        self.spi_rx_at = self.cycles + int(t_byte * MHZ)
        self.spi_busy_until = self.spi_rx_at
        self.spi_tx_count += 1
        i = self.spi_idx
        self.spi_idx += 1
        self.spi_frame.append(b)
        rx = 0
        if not self.spi_cs['mcp']:
            if i == 1:
                ch = ((self.spi_frame[0] & 1) << 2) | (b >> 6)
                self.mcp_code = self.mcp_value(ch)
                rx = (self.mcp_code >> 8) & 0xF
            elif i == 2:
                rx = self.mcp_code & 0xFF
        elif not self.spi_cs['dac']:
            if self.dac_read is not None and i >= 1:
                v = self.dac_regs.get(self.dac_read, 0)
                rx = (v >> 8) & 0xFF if i == 1 else v & 0xFF
            if i == 2:
                f = self.spi_frame
                if self.dac_read is not None:
                    self.dac_read = None
                elif f[0] & 0x80:
                    self.dac_read = f[0] & 0x7F
                else:
                    self.dac_regs[f[0]] = (f[1] << 8) | f[2]
            if i == 2 and self.dac_read is None and (self.spi_frame[0] & 0x80):
                self.dac_read = self.spi_frame[0] & 0x7F
        self.spi_rx = rx
        self.spi_rx_valid = True

    def mcp_value(self, ch):
        c = self.cal
        k = c['adc_ref_mv'] / 4096.0
        if ch in (2, 3, 4, 5):
            j = ch - 2
            off = c['hi_offset_v'] if j % 2 == 0 else c['lo_offset_v']
            vth = off + c['threshold_slope'] * c['dac_fs_v'] * self.dac_out[j] / 65536.0
            return max(0, min(4095, int(round(vth * 1000.0 / k))))
        if ch == 6:
            return int(self.rail['v5'] * 1000 / 2 / k)
        if ch == 7:
            return int(self.rail['v33'] * 1000 / 2 / k)
        return 0

    # ---------- USART
    def usart_poll_rx(self):
        while self.usart_rx and self.usart_rx[0][0] <= self.cycles:
            _, b = self.usart_rx.popleft()
            if self.usart_rxne:
                self.usart_err |= 0x08       # ORE
            self.usart_dr = b
            self.usart_rxne = True

    def host_send(self, data, at_us=None):
        t = max(self.cycles, int((at_us if at_us is not None else 0) * MHZ))
        if self.usart_rx:
            t = max(t, self.usart_rx[-1][0] + int(86.8 * MHZ))
        for b in data:
            self.usart_rx.append((t, b))
            t += int(86.8 * MHZ)
        return t / MHZ

    # ---------- entrees materielles
    def start_rf_pulse(self, p0_w, p1_w, width_us):
        t = self.now_us
        self.pulse = (t, t + width_us, p0_w, p1_w)

    def rf_codes(self, t_us):
        """codes ADC (A0, A1) a l'instant t_us"""
        c = self.cal
        pu = self.pulse
        p = [0.0, 0.0]
        if pu and pu[0] <= t_us < pu[1]:
            p = [pu[2], pu[3]]
        out = []
        for j in range(2):
            if p[j] > 0:
                v = math.sqrt(p[j] / c['rms_power_guard'])
                mv = c['rms_b_mv'][j] - c['rms_error_mv'][j] + v * c['rms_a_mv_sqrtw'][j]
            else:
                mv = c['rms_b_mv'][j]
            out.append(max(0, min(4089, int(mv * 4095 / c['mcu_vdda_upper_mv']))))
        return out

    # ---------- evenements
    def next_event_cycles(self, end):
        cand = [end, self.dma_next]
        if self.tr_next is not None:
            cand.append(self.tr_next)
        if self.events:
            cand.append(self.events[0][0])
        if self.usart_rx:
            cand.append(self.usart_rx[0][0])
        if (self.usart_cr1 & 0x80) and self.usart_tx_done > self.cycles:
            cand.append(self.usart_tx_done)
        if (self.tim5_dier & 2):
            # echeance de tir : on re-evalue a chaque borne ; poser un reveil exact
            d = (self.tim5_ccr1 - (self.cycles // MHZ)) & U32
            if d < (1 << 31):
                cand.append(self.cycles + d * MHZ)
        return min(cand)

    def service_events(self):
        cyc = self.cycles
        while self.events and self.events[0][0] <= cyc:
            _, _, fn = heapq.heappop(self.events)
            fn()
        # DMA : demi-bloc ADC
        while cyc >= self.dma_next:
            t_end = self.dma_next // MHZ
            half = self.dma_half
            base = self.sym['adc_dma'] + half * 100 * 2 * 2
            buf = bytearray()
            for i in range(100):
                ts = t_end - (100 - i) * 5
                a0, a1 = self.rf_codes(ts)
                buf += struct.pack('<HH', a0, a1)
            self.uc.mem_write(base, bytes(buf))
            self.dma_lisr |= (1 << 4) if half == 0 else (1 << 5)
            self.dma_half ^= 1
            self.dma_next += 500 * MHZ
            self.pend.add('DMA')
        # TR (declencheur IRM)
        while self.tr_next is not None and cyc >= self.tr_next:
            self.regs.__setitem__(0x40000810, 2)
            self.regs.__setitem__(0x40000834, (self.tr_next // MHZ) & 0xFFFF)
            self.pend.add('TIM4')
            self.tr_log += 1
            self.tr_next = self.tr_next + int(self.tr_period * MHZ) if self.tr_period else None
        # echeance de tir
        if (self.tim5_dier & 2):
            d = (self.tim5_ccr1 - (cyc // MHZ)) & U32
            if d >= (1 << 31) or d == 0:
                self.tim5_sr |= 2
                self.regs.__setitem__(0x40000C10, self.tim5_sr)
                self.pend.add('TIM5')
        self.usart_poll_rx()
        if ((self.usart_cr1 & 0x80) and cyc >= self.usart_tx_done) or ((self.usart_cr1 & 0x20) and self.usart_rxne) or (self.usart_cr3 & 1 and self.usart_err):
            self.pend.add('USART2')
        else:
            self.pend.discard('USART2')

    def primask(self):
        return self.masked

    def pick_irq(self):
        if not self.pend or self.primask():
            return None
        best = None
        for n in self.pend:
            num, pr = IRQ[n]
            if pr < self.cur_prio and (best is None or (pr, num) < (IRQ[best][1], IRQ[best][0])):
                best = n
        return best

    SAVE = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6,
            UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP,
            UC_ARM_REG_LR, UC_ARM_REG_XPSR]

    def enter_isr(self, name):
        uc = self.uc
        regs = [uc.reg_read(r) for r in self.SAVE]
        fregs = [uc.reg_read(UC_ARM_REG_S0 + i) for i in range(32)]
        self.ctx.append((regs, fregs, self.pc, self.cur_prio, name, self.cycles))
        self.pend.discard(name)
        if name == 'TIM4':
            pass
        sp = uc.reg_read(UC_ARM_REG_SP) - 32
        self.masked_saved = getattr(self, 'masked_saved', []) + [self.masked]
        uc.reg_write(UC_ARM_REG_SP, sp)
        uc.reg_write(UC_ARM_REG_LR, MAGIC | 1)
        self.cur_prio = IRQ[name][1]
        self.pc = self.sym[HANDLER[name]]
        self.cycles += 12
        if sp < self.min_sp:
            self.min_sp = sp

    def exit_isr(self):
        uc = self.uc
        regs, fregs, pc, prio, name, c0 = self.ctx.pop()
        self.masked = self.masked_saved.pop()
        for r, v in zip(self.SAVE, regs):
            uc.reg_write(r, v)
        self.pc = pc
        self.cur_prio = prio
        self.cycles += 10
        self.isr_cycles[name] += self.cycles - c0
        if name == 'TIM4':
            self.regs.__setitem__(0x40000810, 0)

    def hw_state(self):
        o = self.offsets()
        base = self.sym['core']
        return dict(state=self.rd32(base + o['state']), faults=self.rd32(base + o['faults']))

    def offsets(self):
        if self._offsets is None:
            self._offsets = self.struct_offsets('fw_core')
        return self._offsets

    def struct_offsets(self, tname):
        dw = self.f.get_dwarf_info()
        res = {}
        for cu in dw.iter_CUs():
            for die in cu.iter_DIEs():
                if die.tag == 'DW_TAG_typedef' and die.attributes.get('DW_AT_name') and die.attributes['DW_AT_name'].value.decode() == tname:
                    t = die.get_DIE_from_attribute('DW_AT_type')
                    for ch in t.iter_children():
                        if ch.tag == 'DW_TAG_member':
                            res[ch.attributes['DW_AT_name'].value.decode()] = ch.attributes['DW_AT_data_member_location'].value
                    return res
        raise KeyError(tname)

    def run_until(self, t_us):
        end = int(t_us * MHZ)
        self.end_cycles = end
        uc = self.uc
        while self.cycles < end and self.crash is None:
            self.service_events()
            irq = self.pick_irq()
            if irq:
                self.enter_isr(irq)
            self.next_event = self.next_event_cycles(end)
            if self.next_event <= self.cycles:
                self.next_event = self.cycles + 1
            try:
                self.emu_run(self.pc | 1)
            except UcError as e:
                self.crash = ('UcError %s' % e, uc.reg_read(UC_ARM_REG_PC), self.fn_of(uc.reg_read(UC_ARM_REG_PC)), self.now_us)
                return
            pc = uc.reg_read(UC_ARM_REG_PC)
            if pc == MAGIC:
                if self.ctx:
                    self.exit_isr()
                else:
                    self.crash = ('retour MAGIC hors ISR', pc, '', self.now_us)
                    return
                continue
            lb = self.last_block
            if lb and pc == lb[0] and self.cycles >= self.next_event and False:
                self.cycles -= lb[1]
            self.pc = pc
        return

    def emu_run(self, pc):
        self.uc.emu_start(pc, MAGIC)

    def ring_fill(self):
        h = self.rd32(self.sym['tx_head'])
        t = self.rd32(self.sym['tx_tail'])
        return (h - t) & 511
