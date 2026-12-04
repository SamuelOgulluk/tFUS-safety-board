* Auto-generated from output/audit_20261103/net6.xml by tools/build_full_card_spice_20261103.py. Do not edit.
* C1: 10uF | passive
C1 V12 0 10u
* C2: 100nF | passive
C2 V12 0 100n
* C5: 330nF | passive
C5 V6V5 0 330n
* C6: 4.7uF | passive
C6 N3V3_RAW 0 4.7u
* C12: 2.2uF >=25V | passive
C12 V6V5 0 2.2u
* C13: 4.7uF >=16V | passive
C13 N5V_RAW 0 4.7u
* C16: 10uF | passive
C16 V5 0 10u
* C17: 100nF | passive
C17 V5 0 100n
* C161: 10uF >=25V | passive
C161 V12 0 10u
* C162: 10uF >=16V | passive
C162 N6V5_RAW 0 10u
* C167: 33nF | passive
C167 Net__U83_dV_dT 0 33n
* C168: 47uF 16V | passive
C168 V6V5 0 47u
* C169: 33nF | passive
C169 Net__U84_dV_dT 0 33n
* C170: 47uF 16V | passive
C170 V5 0 47u
* C171: 33nF | passive
C171 Net__U85_dV_dT 0 33n
* C172: 47uF 16V | passive
C172 V3V3 0 47u
* D9: SMBJ15A | generic diode / zener / TVS
D9 0 N12V_F DZ15
* D10: BZT52C15 | generic diode / zener / TVS
D10 Q6_G V12 DZ15
* F1: 1A PTC | PTC cold resistance assumption
RF1 N12V_IN N12V_F .15
* J4: Screw_Terminal_01x02 | terminal/mechanical
* J5: STM32_interface | terminal/mechanical
* J9: Conn_02x10_Odd_Even | terminal/mechanical
* Q6: DMP3099L | generic reverse polarity PMOS
MQ6 N12V_F Q6_G V12 V12 GENERIC_PMOS
* R3: 10k | passive
R3 WD 0 10k
* R4: 10k | passive
R4 Out 0 10k
* R5: 10k | passive
R5 RESERVED_RESET 0 10k
* R138: 30.9k | passive
R138 N5V_RAW Net__U7_FB 30.9k
* R139: 10.2k | passive
R139 Net__U7_FB 0 10.2k
* R165: 49.9k | passive
R165 N6V5_RAW Net__U83_OVLO_OVCSEL 49.9k
* R166: 10k | passive
R166 Net__U83_OVLO_OVCSEL 0 10k
* R167: 2.05k | passive
R167 Net__U83_ILM 0 2.05k
* R168: 34k | passive
R168 N5V_RAW Net__U84_OVLO_OVCSEL 34k
* R169: 10k | passive
R169 Net__U84_OVLO_OVCSEL 0 10k
* R170: 1.82k | passive
R170 Net__U84_ILM 0 1.82k
* R171: 20.5k | passive
R171 N3V3_RAW Net__U85_OVLO_OVCSEL 20.5k
* R172: 10k | passive
R172 Net__U85_OVLO_OVCSEL 0 10k
* R173: 3.83k | passive
R173 Net__U85_ILM 0 3.83k
* R186: 100k | passive
R186 Q6_G 0 100k
* R217: 6.19k | DNP
* U1: MIC5239-3.3YS | functional 3.3 V regulator
XU1 V6V5 0 N3V3_RAW SIM_LDO33 VSET=3.3 DROP=.35
* U7: TPS7A2601DRVT | functional LDO
XU7 N5V_RAW Net__U7_FB unconnected__U7_PG_Pad3 V6V5 0 V6V5 0 SIM_LDO5 VSET=4.99647 DROP=.35
* U80: TSR 1-2465 | functional 6.5 V converter
XU80 V12 0 N6V5_RAW SIM_TSR VSET=6.5 DROP=1
* U83: TPS259630DDAR | functional eFuse
XU83 0 Net__U83_dV_dT N6V5_RAW N6V5_RAW V6V5 STOP_N Net__U83_ILM Net__U83_OVLO_OVCSEL 0 SIM_EFUSE ILIMIT=0.451687805
* U84: TPS259630DDAR | functional eFuse
XU84 0 Net__U84_dV_dT N5V_RAW N5V_RAW V5 STOP_N Net__U84_ILM Net__U84_OVLO_OVCSEL 0 SIM_EFUSE ILIMIT=0.507353846
* U85: TPS259630DDAR | functional eFuse
XU85 0 Net__U85_dV_dT N3V3_RAW N3V3_RAW V3V3 STOP_N Net__U85_ILM Net__U85_OVLO_OVCSEL 0 SIM_EFUSE ILIMIT=0.246970235
* C3: 100pF | passive
C3 Analog1 0 100p
* C4: 100pF | passive
C4 Analog2 0 100p
* C18: 100nF | passive
C18 RF_J1 Net__U8_RFIN 100n
* C19: 1nF | passive
C19 0 Net__U8_FLT1 1n
* C20: 100nF | passive
C20 RF_J2 Net__U9_RFIN 100n
* C21: 1nF | passive
C21 0 Net__U9_FLT1 1n
* C22: 22nF | passive
C22 Net__U8_FLT4 V5 22n
* C23: 22nF | passive
C23 Net__U9_FLT4 V5 22n
* C24: 8.2nF | passive
C24 V5 Net__U8_FLT3 8.2n
* C25: 4.7nF | passive
C25 Net__U9_FLT2 V5 4.7n
* C26: 4.7nF | passive
C26 Net__U8_FLT2 V5 4.7n
* C27: 8.2nF | passive
C27 V5 Net__U9_FLT3 8.2n
* C28: 100nF | passive
C28 0 V5 100n
* C29: 100nF | passive
C29 0 V5 100n
* C30: 1uF | passive
C30 0 V5 1u
* C31: 1uF | passive
C31 0 V5 1u
* C130: 100nF | passive
C130 V5 0 100n
* J1: Conn_Coaxial | terminal/mechanical
* J2: Conn_Coaxial | terminal/mechanical
* J10: AnalogTP | terminal/mechanical
* J11: AnalogTP | terminal/mechanical
* R1: 4.99k | passive
R1 VRMS_J1_RAW Analog1 4.99k
* R2: 4.99k | passive
R2 Net__J11_Pin_1 Analog2 4.99k
* R6: 75 | passive
R6 RF_J1 0 75
* R7: 75 | passive
R7 RF_J2 0 75
* R8: 20k | passive
R8 Analog1 0 20k
* R9: 20k | passive
R9 Analog2 0 20k
* TP11: Analog1 | terminal/mechanical
* TP12: Analog2 | terminal/mechanical
* U8: ADL5511ACPZ-R7 | behavioural RMS detector
XU8 Net__U8_FLT3 Net__U8_RFIN Net__U8_FLT1 RF_RMS_EN5V 0 unconnected__U8_NC_Pad6 unconnected__U8_NC_Pad7 unconnected__U8_NC_Pad8 unconnected__U8_EREF_Pad9 unconnected__U8_VENV_Pad10 VRMS_J1_RAW unconnected__U8_NC_Pad12 unconnected__U8_NC_Pad13 Net__U8_FLT4 V5 Net__U8_FLT2 0 SIM_ADL
* U9: ADL5511ACPZ-R7 | behavioural RMS detector
XU9 Net__U9_FLT3 Net__U9_RFIN Net__U9_FLT1 RF_RMS_EN5V 0 unconnected__U9_NC_Pad6 unconnected__U9_NC_Pad7 unconnected__U9_NC_Pad8 unconnected__U9_EREF_Pad9 unconnected__U9_VENV_Pad10 Net__J11_Pin_1 unconnected__U9_NC_Pad12 unconnected__U9_NC_Pad13 Net__U9_FLT4 V5 Net__U9_FLT2 0 SIM_ADL
* U66: SN74AHCT1G14DBVR | functional AHCT1G14
XU66 PWR5_OK_N 0 0 RF_RMS_EN5V V5 0 SIM_INV TD=5n HYS=.1 VTH=1.6 TDS={TDS}
* C32: 100nF | passive
C32 V5 0 100n
* C33: 100nF | passive
C33 V5 0 100n
* C34: 100nF | passive
C34 V5 0 100n
* C35: 1uF | passive
C35 V5 0 1u
* C36: 1uF | passive
C36 V5 0 1u
* C37: 1uF | passive
C37 V5 0 1u
* C38: 100nF | passive
C38 V3V3 0 100n
* C39: 100nF | passive
C39 V3V3 0 100n
* C40: 100nF | passive
C40 RF_J1 Net__C40_Pad2 100n
* C41: 100nF | passive
C41 VBIAS_RF 0 100n
* C42: 1uF | passive
C42 VBIAS_RF 0 1u
* C43: 100nF | passive
C43 0 V3V3 100n
* C44: 100nF | passive
C44 V5 0 100n
* C45: 1uF | passive
C45 V5 0 1u
* C46: 1uF | passive
C46 VREF_2V5 0 1u
* C47: 1nF | passive
C47 V_OV_HI 0 1n
* C48: 1nF | passive
C48 V_OV_LO 0 1n
* C49: 1nF | passive
C49 V_DET_HI 0 1n
* C50: 1nF | passive
C50 V_DET_LO 0 1n
* C81: 100nF | passive
C81 RF_J2 Net__C81_Pad2 100n
* C82: 100nF | passive
C82 V5 0 100n
* C83: 1uF | passive
C83 V5 0 1u
* C84: 100nF | passive
C84 V5 0 100n
* C85: 1uF | passive
C85 V5 0 1u
* C86: 100nF | passive
C86 V3V3 0 100n
* C87: 100nF | passive
C87 V3V3 0 100n
* C91: 1nF | passive
C91 V_OV2_HI 0 1n
* C92: 1nF | passive
C92 V_OV2_LO 0 1n
* C96: 100nF | passive
C96 V5 0 100n
* C97: 1uF | passive
C97 HW_REF2V5 0 1u
* C158: 100nF | passive
C158 0 V5 100n
* C159: 100nF | passive
C159 0 V3V3 100n
* C160: 100nF | passive
C160 0 V3V3 100n
* C166: 100nF | passive
C166 V3V3 0 100n
* C191: 100nF | passive
C191 V3V3 0 100n
* C193: 100nF | passive
C193 V3V3 0 100n
* C202: 10pF | DNP
* C203: 10pF | DNP
* J16: RANGE_READBACK_J2 | terminal/mechanical
* R10: 560 | passive
R10 RF_BUF RF_CMP 560
* R11: 2.49k | passive
R11 Net__C40_Pad2 RF_SENSE_BIASED 2.49k
* R12: 10k | passive
R12 RF_SENSE_BIASED VBIAS_RF 10k
* R13: 10k | passive
R13 HW_REF2V5 VBIAS_RF 10k
* R14: 10k | passive
R14 VBIAS_RF 0 10k
* R15: 2k | passive
R15 DAC_J1_HI V_OV_HI 2k
* R16: 2k | passive
R16 DAC_J1_LO V_OV_LO 2k
* R17: 2k | passive
R17 DAC_J2_HI V_OV2_HI 2k
* R18: 2k | passive
R18 DAC_J2_LO V_OV2_LO 2k
* R28: 10k | passive
R28 DAC_CS_N V3V3 10k
* R29: 10k | passive
R29 DAC_LDAC_N V3V3 10k
* R30: 10k | passive
R30 SPI2_SCK 0 10k
* R31: 10k | passive
R31 SPI2_MOSI 0 10k
* R60: 2.49k | passive
R60 Net__C81_Pad2 RF2_SENSE_BIASED 2.49k
* R61: 10k | passive
R61 RF2_SENSE_BIASED VBIAS_RF 10k
* R62: 560 | passive
R62 RF2_BUF RF2_CMP 560
* R76: 4.99k | passive
R76 HW_REF2V5 V_DET_HI 4.99k
* R77: 237 | passive
R77 V_DET_HI Net__R77_Pad2 237
* R78: 1k | passive
R78 Net__R77_Pad2 V_DET_LO 1k
* R79: 4.99k | passive
R79 V_DET_LO 0 4.99k
* R109: 1.78k | passive
R109 HW_REF2V5 V_OV_HI 1.78k
* R110: 30.1k | passive
R110 V_OV_HI 0 30.1k
* R111: 30.1k | passive
R111 HW_REF2V5 V_OV_LO 30.1k
* R112: 1.78k | passive
R112 V_OV_LO 0 1.78k
* R113: 10k | passive
R113 RF_EVENTS RF_EVENTS_MON 10k
* R114: 1.78k | passive
R114 HW_REF2V5 V_OV2_HI 1.78k
* R115: 30.1k | passive
R115 V_OV2_HI 0 30.1k
* R116: 30.1k | passive
R116 HW_REF2V5 V_OV2_LO 30.1k
* R117: 1.78k | passive
R117 V_OV2_LO 0 1.78k
* R118: 47k | passive
R118 OV2_TRIP OV2_TRIP_MON 47k
* R119: 47k | passive
R119 OV_TRIP OV_TRIP_MON 47k
* R154: 2k | passive
R154 Net__U12 RF_BUF 2k
* R155: 1k | passive
R155 Net__U12 Net__U77A_D1 1k
* R156: 9.09k | passive
R156 Net__U32 RF2_BUF 9.09k
* R157: 1k | passive
R157 Net__U32 Net__U77B_D2 1k
* R158: 100k | passive
R158 GAIN_J1_ACT 0 100k
* R159: 100k | passive
R159 GAIN_J2_ACT 0 100k
* R160: 10k | passive
R160 GAIN_J1_REQ 0 10k
* R161: 10k | passive
R161 GAIN_J2_REQ 0 10k
* RV1: 1k | trimmer at mid-travel (500 ohm), wiper tied to pin 2
RV1 Net__R77_Pad2 V_DET_LO 500
* TP1: V_OV_HI | terminal/mechanical
* TP2: V_OV_LO | terminal/mechanical
* TP3: V_DET_HI | terminal/mechanical
* TP4: V_DET_LO | terminal/mechanical
* TP5: VREF_2V5 | terminal/mechanical
* TP6: VBIAS_RF | terminal/mechanical
* TP13: RF_SENSE_BIASED | terminal/mechanical
* TP14: VBIAS_RF | terminal/mechanical
* TP15: OV_TRIP | terminal/mechanical
* TP27: V_OV2_HI | terminal/mechanical
* TP28: V_OV2_LO | terminal/mechanical
* TP29: RF2_CMP | terminal/mechanical
* TP30: OV2_TRIP | terminal/mechanical
* U12: OPA810IDR | system-level functional OPA810
XU12 RF_SENSE_BIASED Net__U12 V5 0 RF_BUF SIM_AMP
* U13: TLV3502AIDR | TI TLV3501 vendor model used as TLV3502 stand-in
XU13A RF_CMP V_OV_HI V5 0 Net__U13_OUT_A SIM_TLV
XU13B V_OV_LO RF_CMP V5 0 Net__U13_OUT_B SIM_TLV
* U14: TLV3502AIDR | TI TLV3501 vendor model used as TLV3502 stand-in
XU14A RF_CMP V_DET_HI V5 0 Net__U14_OUT_A SIM_TLV
XU14B V_DET_LO RF_CMP V5 0 Net__U14_OUT_B SIM_TLV
* U17: DAC80504RTET | functional DAC80504 with real SPI receiver
XU17 VREF_2V5 DAC_J1_HI DAC_J1_LO DAC_J2_HI DAC_J2_LO 0 V5 V3V3 0 V3V3 DAC_LDAC_N DAC_CS_N SPI2_SCK SPI2_MOSI SPI2_MISO V3V3 0 SIM_DAC80504
* U32: OPA810IDR | system-level functional OPA810
XU32 RF2_SENSE_BIASED Net__U32 V5 0 RF2_BUF SIM_AMP
* U33: TLV3502AIDR | TI TLV3501 vendor model used as TLV3502 stand-in
XU33A RF2_CMP V_OV2_HI V5 0 Net__U33_OUT_A SIM_TLV
XU33B V_OV2_LO RF2_CMP V5 0 Net__U33_OUT_B SIM_TLV
* U38: REF3025AIDBZR | functional reference
XU38 V5 HW_REF2V5 0 SIM_REF VOLT=2.5
* U76: SN74LVC32ADR | functional OR gates
XU76_3 Net__U13_OUT_A Net__U13_OUT_B 0 OV1_TRIP V3V3 0 SIM_OR3 TD=4n TDS={TDS}
XU76_6 Net__U14_OUT_A Net__U14_OUT_B 0 RF_EVENTS V3V3 0 SIM_OR3 TD=4n TDS={TDS}
XU76_8 Net__U33_OUT_A Net__U33_OUT_B 0 OV2_TRIP V3V3 0 SIM_OR3 TD=4n TDS={TDS}
XU76_11 OV1_TRIP OV2_TRIP 0 OV_TRIP V3V3 0 SIM_OR3 TD=4n TDS={TDS}
* U77: TMUX1136DGSR | functional TMUX1136 (Ron 2 ohm + caps)
XU77A GAIN_J1_ACT VBIAS_RF RF_BUF Net__U77A_D1 V5 0 SIM_TMUX
XU77B GAIN_J2_ACT VBIAS_RF RF2_BUF Net__U77B_D2 V5 0 SIM_TMUX
* U78: SN74HC74DR | functional 74HC74 x2
XU78A CONFIG_VALID GAIN_J1_REQ V3V3 PWR5_OK GAIN_J1_ACT unconnected__U78A___Q__Pad6 V3V3 0 SIM_FF74 TDS={TDS}
XU78B CONFIG_VALID GAIN_J2_REQ V3V3 PWR5_OK GAIN_J2_ACT unconnected__U78B___Q__Pad8 V3V3 0 SIM_FF74 TDS={TDS}
* U79: SN74LVC2G86DCUR | functional LVC2G86
XU79A GAIN_J1_REQ GAIN_J1_ACT_N GAIN_J1_OK V3V3 0 SIM_XOR2 TDS={TDS}
XU79B GAIN_J2_REQ GAIN_J2_ACT_N GAIN_J2_OK V3V3 0 SIM_XOR2 TDS={TDS}
* U82: SN74LVC2G04DBVT | functional LVC2G04 inverters (ACT readback)
XU82A GAIN_J1_ACT 0 0 GAIN_J1_ACT_N V3V3 0 SIM_INV TD=4n HYS=.15 TDS={TDS}
XU82B GAIN_J2_ACT 0 0 GAIN_J2_ACT_N V3V3 0 SIM_INV TD=4n HYS=.15 TDS={TDS}
* C51: 1nF | passive
C51 0 Net__U18_SENSE 1n
* C52: 33nF | passive
C52 Net__U18_CT 0 33n
* C53: 100nF | passive
C53 0 V3V3 100n
* C102: 100nF | passive
C102 V3V3 0 100n
* C103: 1nF | passive
C103 0 Net__U44_SENSE 1n
* C104: 100nF | passive
C104 V3V3 0 100n
* C105: 10nF | passive
C105 Net__U44_CT 0 10n
* C106: 1nF | passive
C106 0 Net__U45_SENSE 1n
* C107: 100nF | passive
C107 V3V3 0 100n
* C108: 10nF | passive
C108 Net__U45_CT 0 10n
* C109: 100nF | passive
C109 V3V3 0 100n
* C110: 100nF | passive
C110 V3V3 0 100n
* C118: 100nF | passive
C118 V3V3 0 100n
* C123: 100nF | passive
C123 V3V3 0 100n
* C126: 1uF | passive
C126 HW_ACK_RC 0 1u
* C134: 100nF | passive
C134 V3V3 0 100n
* C135: 100nF | passive
C135 V3V3 0 100n
* C136: 100nF | passive
C136 V3V3 0 100n
* C156: 100nF | passive
C156 V3V3 0 100n
* C157: 100nF | passive
C157 V3V3 0 100n
* C163: 100nF | passive
C163 Net__J18_Pin_1 0 100n
* C164: 100nF | passive
C164 V3V3 0 100n
* C165: 22pF | passive
C165 OV_TRIP_STR 0 22p
* C192: 100nF | passive
C192 V3V3 0 100n
* D3: BAT54WS-G3-18 | generic BAT54-like Schottky
D3 OV_TRIP OV_TRIP_STR BAT54
* J18: EMERGENCY STOP CH1 | terminal/mechanical
* J20: SAFETY_STATUS | terminal/mechanical
* R19: 100k | passive
R19 V5 Net__U18_SENSE 100k
* R20: 10k | passive
R20 Net__U18_SENSE 0 10k
* R21: 10k | passive
R21 V3V3 PWR5_OK 10k
* R25: 10k | passive
R25 STOP_N V3V3 10k
* R27: 10k | passive
R27 CONFIG_VALID 0 10k
* R32: 10k | passive
R32 ARMED 0 10k
* R80: 10k | passive
R80 Net__U43_CWD V3V3 10k
* R81: 10k | passive
R81 Net__U43_CRST V3V3 10k
* R82: 10k | passive
R82 V3V3 WD_OK 10k
* R83: 63.4k | passive
R83 V3V3 Net__U44_SENSE 63.4k
* R84: 10k | passive
R84 Net__U44_SENSE 0 10k
* R85: 48.7k | passive
R85 HW_REF2V5 Net__U45_SENSE 48.7k
* R86: 10k | passive
R86 Net__U45_SENSE 0 10k
* R87: 10k | passive
R87 V3V3 HW_SUPPLY_OK 10k
* R88: 499k | passive
R88 Net__U46_SET 0 499k
* R105: 10k | passive
R105 ARM_SW 0 10k
* R122: 47k | passive
R122 WD_OK WD_OK_MON 47k
* R123: 47k | passive
R123 RF_PRESENT_MON RF_PRESENT 47k
* R124: 22k | passive
R124 ARM_SW HW_ACK_RC 22k
* R125: 47k | passive
R125 ARMED ARMED_MON 47k
* R127: 47k | passive
R127 Blanking_MON Blanking 47k
* R146: 487 | passive
R146 V5 Net__U63_SENSE 487
* R147: 1k | passive
R147 Net__U63_SENSE 0 1k
* R148: 536 | passive
R148 V5 Net__U64_SENSE 536
* R149: 1k | passive
R149 Net__U64_SENSE 0 1k
* R150: 237k | passive
R150 V12 Net__U65_INA 237k
* R151: 10k | passive
R151 Net__U65_INA 0 10k
* R152: 348k | passive
R152 V12 Net__U65_INB 348k
* R153: 10k | passive
R153 Net__U65_INB 0 10k
* R162: 1k | passive
R162 V3V3 ESTOP1_B 1k
* R163: 10k | passive
R163 Net__J18_Pin_1 0 10k
* R164: 47k | passive
R164 OV_TRIP_STR 0 47k
* SW1: STOP / DISARM | ideal push button
SSW1 STOP_N 0 SW1_CMD 0 SIMBTN
* SW2: MANUAL ARM | ideal push button
SSW2 V3V3 ARM_SW SW2_CMD 0 SIMBTN
* TP7: ARMED | terminal/mechanical
* TP8: RF_PRESENT | terminal/mechanical
* TP9: CLEAR_N | terminal/mechanical
* TP10: GND | terminal/mechanical
* U18: TPS3808G01QDRVRQ1 | functional TPS3808G01 supervisor
XU18 V3V3 Net__U18_SENSE Net__U18_CT STOP_N 0 PWR5_OK SIM_3808 TSC={TSC}
* U43: TPS3430WDRCR | functional TPS3430 window watchdog
XU43 V3V3 Net__U43_CWD V3V3 Net__U43_CRST 0 V3V3 WD WD_OK unconnected__U43_NC_Pad9 V3V3 0 SIM_WD TWDL={TWDL} TWDU={TWDU} TRST=10m
* U44: TPS3808G01QDRVRQ1 | functional TPS3808G01 supervisor
XU44 V3V3 Net__U44_SENSE Net__U44_CT V3V3 0 HW_SUPPLY_OK SIM_3808 TSC={TSC}
* U45: TPS3808G01QDRVRQ1 | functional TPS3808G01 supervisor
XU45 V3V3 Net__U45_SENSE Net__U45_CT V3V3 0 HW_SUPPLY_OK SIM_3808 TSC={TSC}
* U46: LTC6993MPS6-2#TRMPBF | system-level retriggerable presence detector
XU46 RF_PRESENT 0 RF_EVENTS 0 V3V3 Net__U46_SET SYS_MONO
* U47: SN74HC32DR | functional OR gates
XU47_3 RF_PRESENT HW_GATE_ACTUAL 0 HW_RF_ACTIVITY V3V3 0 SIM_OR3 TD=12n TDS={TDS}
XU47_6 Out HW_RF_ACTIVITY 0 HW_BUSY V3V3 0 SIM_OR3 TD=12n TDS={TDS}
* U53: SN74HC14DR | functional HC14 Schmitt inverters
XU53_2 OV_TRIP_STR 0 0 OV_OK V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
XU53_4 HW_BUSY 0 0 HW_MASTER_D V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
XU53_6 HW_ACK_RC 0 0 HW_ACK_N V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
XU53_8 HW_ACK_N 0 0 HW_ACK V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
XU53_10 PWR5_OK 0 0 PWR5_OK_N V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
XU53_12 FAULT_ANY 0 0 CLEAR_N V3V3 0 SIM_INV TD=14n HYS=.15 TDS={TDS}
* U58: SN74LVC1G175DCKR | functional 74LVC1G175
XU58 HW_ACK 0 HW_MASTER_D ARMED V3V3 CLEAR_N SIM_FF INIT=0 TDS={TDS}
* U63: TPS3702AX33DDCR | functional TPS3702AX33
XU63 STOP_N 0 Net__U63_SENSE V3V3 V3V3 unconnected__U63_OV_Pad6 SIM_3702
* U64: TPS3702AX33DDCR | functional TPS3702AX33
XU64 unconnected__U64_UV_Pad1 0 Net__U64_SENSE V3V3 V3V3 STOP_N SIM_3702
* U65: TPS3700DDCR | functional TPS3700
XU65 STOP_N 0 Net__U65_INA Net__U65_INB V3V3 STOP_N SIM_3700
* U74: CD74HC30M96 | functional 8-input NAND
XU74 PWR5_OK HW_SUPPLY_OK WD_OK GAIN_J1_OK GAIN_J2_OK TRX_CUT_OK OV_OK CONFIG_OK FAULT_ANY V3V3 0 SIM_NAND8 TDS={TDS}
* U75: SN74HC21DR | functional dual 4-AND HC21
XU75A CONFIG_VALID DAC_CS_N V3V3 DAC_LDAC_N CONFIG_OK V3V3 0 SIM_AND4 TDS={TDS}
XU75B ARMED Out WD_OK CLEAR_N Blanking V3V3 0 SIM_AND4 TDS={TDS}
* U81: 74LVC1G07DBVR | functional 74LVC1G07
XU81 Net__J18_Pin_1 STOP_N V3V3 0 SIM_OD1 TDS={TDS}
* C14: 10uF | passive
C14 0 V5 10u
* C15: 100nF | passive
C15 V5 0 100n
* C65: 100nF | passive
C65 V5 0 100n
* D1: 1N4148WS | generic switching diode
D1 SSR_RETURN V5 SIMD
* J6: Conn_Coaxial | terminal/mechanical
* J7: Conn_Coaxial | terminal/mechanical
* J13: TOMCO_DB25_18_19_21 | terminal/mechanical
* J19: EMERGENCY STOP CH2 | terminal/mechanical
* Q1: DMN3404L-7 | generic NMOS
MQ1 SSR_RETURN Net__Q1_G 0 0 SIMMOS
* R33: 100 | passive
R33 ARMED Net__Q1_G 100
* R34: 10k | passive
R34 Net__Q1_G 0 10k
* R35: 33 | passive
R35 TOMCO_GATE_DRV TXgateOut 33
* R36: 10k | passive
R36 0 TXgateIn 10k
* R37: 10k | passive
R37 TXgateOut 0 10k
* R38: 10k | passive
R38 Blanking 0 10k
* R39: 1k | passive
R39 TOMCO_SHUTDOWN_N TOMCO_GND 1k
* R216: 301 | passive
R216 SSR_RETURN Net__R216_Pad2 301
* U4: AQZ192 | functional Finder 34.81 SSR
XU4 V5 Net__R216_Pad2 TOMCO_AUX5_AU TOMCO_SHUTDOWN_N SIM_PHOTOMOS RON=.1 TON=1000u TOFF=110u
* U27: SN74AHCT1G08DBVR | functional AHCT1G08 (GATE driver)
XU27 TXgateIn Blanking V5 TOMCO_GATE_DRV V5 0 SIM_AND3 TD=5n VTH=1.6 TDS={TDS}
* C66: 1nF | passive
C66 ADC_CH0 0 1n
* C67: 1nF | passive
C67 ADC_CH1 0 1n
* C68: 100nF | passive
C68 ADC_CH2 0 100n
* C69: 100nF | passive
C69 ADC_CH3 0 100n
* C70: 100nF | passive
C70 ADC_CH4 0 100n
* C71: 100nF | passive
C71 ADC_CH5 0 100n
* C72: 100nF | passive
C72 ADC_CH6 0 100n
* C73: 100nF | passive
C73 ADC_CH7 0 100n
* C74: 100nF | passive
C74 V3V3 0 100n
* C75: 1uF | passive
C75 V3V3 0 1u
* C76: 1uF | passive
C76 ADC_REF_3V 0 1u
* C77: 100nF | passive
C77 0 V5 100n
* C78: 100nF | passive
C78 V3V3 0 100n
* C79: 1uF | passive
C79 V3V3 0 1u
* C80: 100nF | passive
C80 V3V3 0 100n
* R40: 100 | passive
R40 RMS_J1_BUFFER ADC_CH0 100
* R41: 100 | passive
R41 RMS_J2_BUFFER ADC_CH1 100
* R42: 1k | passive
R42 V_OV_HI ADC_CH2 1k
* R43: 1k | passive
R43 V_OV_LO ADC_CH3 1k
* R44: 1k | passive
R44 V_OV2_HI ADC_CH4 1k
* R45: 1k | passive
R45 V_OV2_LO ADC_CH5 1k
* R46: 1k | passive
R46 Net__U29C_47c999 ADC_CH6 1k
* R47: 1k | passive
R47 Net__U29D_ba61d1 ADC_CH7 1k
* R48: 10k | passive
R48 V5 Net__U29C 10k
* R49: 10k | passive
R49 Net__U29C 0 10k
* R50: 10k | passive
R50 V3V3 Net__U29D 10k
* R51: 10k | passive
R51 Net__U29D 0 10k
* R52: 10k | passive
R52 ADC_CS_N V3V3 10k
* R53: 100 | passive
R53 Net__U28_Dout SPI2_MISO 100
* R54: 1k | passive
R54 TXgateIn Net__R54_Pad2 1k
* R55: 1k | passive
R55 TXgateOut Net__R55_Pad2 1k
* R56: 10k | passive
R56 Net__R56_Pad1 GATE_IN_MON 10k
* R57: 10k | passive
R57 HW_GATE_ACTUAL GATE_OUT_MON 10k
* R58: 100k | passive
R58 GATE_IN_MON 0 100k
* R59: 100k | passive
R59 GATE_OUT_MON 0 100k
* R136: 1k | passive
R136 RMS_J1_BUFFER Analog1_MCU 1k
* R137: 1k | passive
R137 RMS_J2_BUFFER Analog2_MCU 1k
* TP16: ADC_REF_3V | terminal/mechanical
* TP17: ADC_CH0 | terminal/mechanical
* TP18: ADC_CH1 | terminal/mechanical
* TP19: ADC_CH2 | terminal/mechanical
* TP20: ADC_CH3 | terminal/mechanical
* TP21: ADC_CH4 | terminal/mechanical
* TP22: ADC_CH5 | terminal/mechanical
* TP23: ADC_CH6 | terminal/mechanical
* TP24: ADC_CH7 | terminal/mechanical
* TP25: GATE_IN_MON | terminal/mechanical
* TP26: GATE_OUT_MON | terminal/mechanical
* U28: MCP3208-CI/SL | input capacitance only (no ADC behaviour)
CU281 ADC_CH0 0 7p
CU282 ADC_CH1 0 7p
CU283 ADC_CH2 0 7p
CU284 ADC_CH3 0 7p
CU285 ADC_CH4 0 7p
CU286 ADC_CH5 0 7p
CU287 ADC_CH6 0 7p
CU288 ADC_CH7 0 7p
RU28D Net__U28_Dout 0 1T
* U29: MCP6004-I/SL | functional MCP6004
XU291 Analog1 RMS_J1_BUFFER V3V3 0 RMS_J1_BUFFER SIM_AMP
XU297 Analog2 RMS_J2_BUFFER V3V3 0 RMS_J2_BUFFER SIM_AMP
XU298 Net__U29C Net__U29C_47c999 V3V3 0 Net__U29C_47c999 SIM_AMP
XU2914 Net__U29D Net__U29D_ba61d1 V3V3 0 Net__U29D_ba61d1 SIM_AMP
* U30: REF3030AIDBZR | functional reference
XU30 V5 ADC_REF_3V 0 SIM_REF VOLT=3
* U31: SN74LVC2G17DBVR | functional LVC2G17 Schmitt buffers
XU31A Net__R54_Pad2 0 0 Net__R56_Pad1 V3V3 0 SIM_BUF TD=4n HYS=.15 TDS={TDS}
XU31B Net__R55_Pad2 0 0 HW_GATE_ACTUAL V3V3 0 SIM_BUF TD=4n HYS=.15 TDS={TDS}
* C200: 100nF | passive
C200 V3V3 0 100n
* C201: 100nF | passive
C201 V3V3 0 100n
* C204: 100nF | passive
C204 RAIL_12V_MON 0 100n
* C205: 100nF | passive
C205 RAIL_6V5_MON 0 100n
* C206: 100nF | passive
C206 RAIL_5V_MON 0 100n
* C207: 100nF | passive
C207 RAIL_3V3_MON 0 100n
* C208: 100nF | passive
C208 V_DET_HI_MON 0 100n
* C209: 100nF | passive
C209 V5 0 100n
* D13: 1N4148WS | generic diode / zener / TVS
D13 MRI_GND TR_LED_A SIMD
* D14: GREEN | generic LED
D14 LED_OK_A LED_OK_N DLEDX
* D15: RED | generic LED
D15 LED_FAULT_A LED_FAULT_N DLEDX
* D16: YELLOW | generic LED
D16 LED_ARMED_A LED_ARMED_N DLEDX
* D17: BLUE | generic LED
D17 LED_RF_A LED_RF_N DLEDX
* H1: M2_NYLON_STANDOFF | terminal/mechanical
* H2: M2_NYLON_STANDOFF | terminal/mechanical
* H3: M2_NYLON_STANDOFF | terminal/mechanical
* J14: NUCLEO_F401RE_CN7_FEMALE | terminal/mechanical
* J15: NUCLEO_F401RE_CN10_FEMALE | terminal/mechanical
* J24: BNC B6252HB-NPP3G-50 | terminal/mechanical
* J25: SMA 132289 | terminal/mechanical
* J27: M8_ESTOP_EXT1 | terminal/mechanical
* J28: M8_ESTOP_EXT2 | terminal/mechanical
* J29: JACK_12V | terminal/mechanical
* J30: STOP_BTN | terminal/mechanical
* J31: ARM_BTN | terminal/mechanical
* J32: PWR_BTN | terminal/mechanical
* R190: 470 | passive
R190 MRI_SIG TR_LED_A 470
* R191: 2.2k | passive
R191 V3V3 TR_RAW 2.2k
* R192: 100k | passive
R192 PA_PWR_REQ 0 100k
* R194: 270 | passive
R194 Net__R194_Pad1 Net__R194_Pad2 270
* R198: 47k | passive
R198 V12 RAIL_12V_MON 47k
* R199: 10k | passive
R199 RAIL_12V_MON 0 10k
* R200: 22k | passive
R200 V6V5 RAIL_6V5_MON 22k
* R201: 10k | passive
R201 RAIL_6V5_MON 0 10k
* R202: 10k | passive
R202 V5 RAIL_5V_MON 10k
* R203: 10k | passive
R203 RAIL_5V_MON 0 10k
* R204: 10k | passive
R204 V3V3 RAIL_3V3_MON 10k
* R205: 10k | passive
R205 RAIL_3V3_MON 0 10k
* R206: 10k | passive
R206 V_DET_HI V_DET_HI_MON 10k
* R207: 47k | passive
R207 PWR5_OK PWR5_OK_MON 47k
* R208: 47k | passive
R208 HW_SUPPLY_OK HW_SUPPLY_OK_MON 47k
* R209: 47k | passive
R209 TRX_CUT_OK TRX_CUT_OK_MON 47k
* R210: 47k | passive
R210 CLEAR_N CLEAR_N_MON 47k
* R211: 47k | passive
R211 CONFIG_OK CONFIG_OK_MON 47k
* R212: 470 | passive
R212 V5 LED_OK_A 470
* R213: 470 | passive
R213 V5 LED_FAULT_A 470
* R214: 470 | passive
R214 V5 LED_ARMED_A 470
* R215: 470 | passive
R215 V5 LED_RF_A 470
* TP34: TR_IN | terminal/mechanical
* TP35: PA_PWR_CMD | terminal/mechanical
* U102: TLP291 | behavioural TLP291
XU102 TR_LED_A MRI_GND 0 TR_RAW SIM_OPTO
* U103: 74LVC1G14 | functional LVC logic
XU103 TR_RAW 0 0 TR_IN V3V3 0 SIM_INV TD=4n HYS=.1 TDS={TDS}
* U104: 74LVC1G11 | functional 74LVC1G11 (3-input AND)
XU104 PA_PWR_REQ PWR5_OK WD_OK Net__R194_Pad1 V3V3 0 SIM_AND3 TD=4n TDS={TDS}
* U106: AQY212GS | functional AQY212GS PhotoMOS
XU106 Net__R194_Pad2 0 Net__J25_Ext Net__J25_In SIM_PHOTOMOS RON=.5
* U107: SN74AHCT14DR | functional AHCT14 Schmitt inverters (LED drivers)
XU107_2 CLEAR_N 0 0 LED_OK_N V5 0 SIM_INV TD=8n HYS=.4 VTH=1.6 TDS={TDS}
XU107_4 LED_OK_N 0 0 LED_FAULT_N V5 0 SIM_INV TD=8n HYS=.4 VTH=1.6 TDS={TDS}
XU107_6 Blanking 0 0 LED_ARMED_N V5 0 SIM_INV TD=8n HYS=.4 VTH=1.6 TDS={TDS}
XU107_8 RF_PRESENT 0 0 LED_RF_N V5 0 SIM_INV TD=8n HYS=.4 VTH=1.6 TDS={TDS}
* C173: 100nF | passive
C173 V3V3 0 100n
* C174: 2.2uF | passive
C174 SER_VH SER_SRC 2.2u
* C175: 100nF | passive
C175 SER_VH SER_SRC 100n
* C176: 4.7uF | passive
C176 V5 0 4.7u
* C177: 100nF | passive
C177 V3V3 0 100n
* C178: 2.2uF | passive
C178 SHT_VH SHT_SRC 2.2u
* C179: 100nF | passive
C179 SHT_VH SHT_SRC 100n
* C180: 4.7uF | passive
C180 V5 0 4.7u
* C181: 100nF | passive
C181 V3V3 0 100n
* C182: 1.2nF | passive
C182 Net__D5_A 0 1.2n
* C183: 100nF | passive
C183 V3V3 0 100n
* C184: 3.3nF | passive
C184 Net__D6_A 0 3.3n
* C185: 100nF | passive
C185 V3V3 0 100n
* C186: 100nF | passive
C186 V3V3 0 100n
* C187: 100nF | passive
C187 V3V3 0 100n
* C188: 100nF | passive
C188 V3V3 0 100n
* C189: 4.7nF | passive
C189 Net__C189_Pad1 0 4.7n
* C190: 100nF | passive
C190 V3V3 0 100n
* C194: 2.2uF | passive
C194 DUM_VH DUM_SRC 2.2u
* C195: 100nF | passive
C195 DUM_VH DUM_SRC 100n
* C196: 4.7uF | passive
C196 V5 0 4.7u
* C197: 100nF | passive
C197 V3V3 0 100n
* C198: 3.3nF | passive
C198 DUM_N 0 3.3n
* C199: 100nF | passive
C199 V3V3 0 100n
* D4: 1.5KE200CA | generic diode / zener / TVS
D4A Net__D4_A1 D4MID DTVS
D4B 0 D4MID DTVS
* D5: BAT46 | DNP
* D6: BAT54 | generic diode / zener / TVS
D6 Net__D6_A TRX_BLK_N BAT54
* D7: BZT52C18 | generic diode / zener / TVS
D7 SER_SRC SER_G DZ18
* D8: BZT52C18 | generic diode / zener / TVS
D8 SHT_SRC SHT_G DZ18
* D11: BZT52C18 | generic diode / zener / TVS
D11 DUM_SRC DUM_G DZ18
* D12: BAT54 | generic diode / zener / TVS
D12 DUM_N Blanking BAT54
* J21: Conn_Coaxial | terminal/mechanical
* J22: Conn_Coaxial | terminal/mechanical
* J23: Conn_Coaxial | terminal/mechanical
* Q2: IPA60R360P7 | generic VDMOS
MQ2 RF_AMP_IN SER_G SER_SRC GENERIC_HV
* Q3: IPA60R360P7 | generic VDMOS
MQ3 Net__D4_A1 SER_G SER_SRC GENERIC_HV
* Q4: IPA60R360P7 | generic VDMOS
MQ4 Net__Q4_D SHT_G SHT_SRC GENERIC_HV
* Q5: IPA60R360P7 | generic VDMOS
MQ5 0 SHT_G SHT_SRC GENERIC_HV
* Q7: IPA60R360P7 | generic VDMOS
MQ7 RF_AMP_IN DUM_G DUM_SRC GENERIC_HV
* Q8: IPA60R360P7 | generic VDMOS
MQ8 DUM_LOAD DUM_G DUM_SRC GENERIC_HV
* R174: 4.7R 2W 5% | passive
R174 Net__D4_A1 Net__Q4_D 4.7R
* R175: 4.7 | passive
R175 Net__U86_GOUT SER_G 4.7
* R176: 10k | passive
R176 SER_G SER_SRC 10k
* R177: 2.2k | passive
R177 SER_G Net__R177_Pad2 2.2k
* R178: 10k | passive
R178 V3V3 SER_ON_FB_N 10k
* R179: 4.7 | passive
R179 Net__U89_GOUT SHT_G 4.7
* R180: 10k | passive
R180 SHT_G SHT_SRC 10k
* R181: 2.2k | passive
R181 SHT_G Net__R181_Pad2 2.2k
* R182: 10k | passive
R182 V3V3 SHT_ON_FB_N 10k
* R183: 1k | passive
R183 Blanking Net__D5_A 1k
* R184: 1k | passive
R184 TRX_BLK_N Net__D6_A 1k
* R185: 47k | passive
R185 Net__R185_Pad1 Net__C189_Pad1 47k
* R187: 4.7 | passive
R187 Net__U99_GOUT DUM_G 4.7
* R188: 10k | passive
R188 DUM_G DUM_SRC 10k
* R189: 1k | passive
R189 Blanking DUM_N 1k
* R195: 1.3k | passive
R195 SER_VH SER_SRC 1.3k
* R196: 1.3k | passive
R196 SHT_VH SHT_SRC 1.3k
* R197: 1.3k | passive
R197 DUM_VH DUM_SRC 1.3k
* TP31: SER_CMD | terminal/mechanical
* TP32: SHT_CMD | terminal/mechanical
* TP33: TRX_CUT_OK | terminal/mechanical
* U86: STGAP2SCM | behavioural isolated gate driver
XU86 V3V3 Net__U86_IN 0 0 SER_VH Net__U86_GOUT SER_G SER_SRC SIM_ISODRV
* U87: MEJ1S0512SC | behavioural isolated DC/DC
XU87 V5 0 SER_SRC SER_VH SIM_ISODCDC
* U88: TLP291 | behavioural TLP291
XU88 Net__R177_Pad2 SER_SRC 0 SER_ON_FB_N SIM_OPTO
* U89: STGAP2SCM | behavioural isolated gate driver
XU89 V3V3 Net__U89_IN 0 0 SHT_VH Net__U89_GOUT SHT_G SHT_SRC SIM_ISODRV
* U90: MEJ1S0512SC | behavioural isolated DC/DC
XU90 V5 0 SHT_SRC SHT_VH SIM_ISODCDC
* U91: TLP291 | behavioural TLP291
XU91 Net__R181_Pad2 SHT_SRC 0 SHT_ON_FB_N SIM_OPTO
* U92: 74LVC1G14 | functional LVC logic
XU92 Blanking 0 0 TRX_BLK_N V3V3 0 SIM_INV TD=4n HYS=.1 TDS={TDS}
* U93: 74LVC1G17 | functional LVC logic
XU93 Net__D5_A 0 0 Net__U86_IN V3V3 0 SIM_BUF TD=4n HYS=.1 TDS={TDS}
* U94: 74LVC1G17 | functional LVC logic
XU94 Net__D6_A 0 0 Net__U89_IN V3V3 0 SIM_BUF TD=4n HYS=.1 TDS={TDS}
* U95: 74LVC1G86 | functional LVC XOR
XU95 SER_ON_FB_N Blanking Net__U95_Pad4 V3V3 0 SIM_XOR2 TD=4n TDS={TDS}
* U96: 74LVC1G86 | functional LVC XOR
XU96 SHT_ON_FB_N TRX_BLK_N Net__U96_Pad4 V3V3 0 SIM_XOR2 TD=4n TDS={TDS}
* U97: 74LVC1G08 | functional LVC logic
XU97 Net__U95_Pad4 Net__U96_Pad4 V3V3 Net__R185_Pad1 V3V3 0 SIM_AND3 TD=4n HYS=.1 TDS={TDS}
* U98: 74LVC1G17 | functional LVC logic
XU98 Net__C189_Pad1 0 0 TRX_CUT_OK V3V3 0 SIM_BUF TD=4n HYS=.1 TDS={TDS}
* U99: STGAP2SCM | behavioural isolated gate driver
XU99 V3V3 DUM_CMD 0 0 DUM_VH Net__U99_GOUT DUM_G DUM_SRC SIM_ISODRV
* U100: MEJ1S0512SC | behavioural isolated DC/DC
XU100 V5 0 DUM_SRC DUM_VH SIM_ISODCDC
* U101: 74LVC1G14 | functional LVC logic
XU101 DUM_N 0 0 DUM_CMD V3V3 0 SIM_INV TD=4n HYS=.1 TDS={TDS}
* load models for rails (lumped assumptions)
RLOAD3V3 V3V3 0 {R3V3LOAD}
RLOAD5V V5 0 {R5VLOAD}
