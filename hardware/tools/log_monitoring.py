"""Record the monitor_scan_json stream to CSV. No serial connection unless requested."""
import argparse,csv,json,sys
from datetime import datetime,timezone
from contextlib import closing

NAMES=['analog1_v','analog2_v','v_ov_hi_v','v_ov_lo_v','v_det_hi_v','v_det_lo_v','rail_5v_v','rail_3v3_v']
FLAGS=['armed','ov_trip','rf_present','gate_in','gate_out','out_requested','config_valid','ov2_trip']
def decode(line,vref):
    d=json.loads(line);raw=d['raw'];times=d['sample_us'];flags=d['gpio_flags']
    def uint(v,bits):return type(v) is int and 0<=v<(1<<bits)
    if len(raw)!=8 or not all(uint(v,12) for v in raw):raise ValueError('eight 12-bit readings required')
    if len(times)!=8 or not all(uint(v,32) for v in times):raise ValueError('eight uint32 timestamps required')
    if not uint(flags,8) or not uint(d['seq'],32) or not uint(d['start_us'],32):raise ValueError('invalid metadata')
    volts=[v*vref/4096*(2 if i>=6 else 1) for i,v in enumerate(raw)]
    return {'host_utc':datetime.now(timezone.utc).isoformat(),'seq':d['seq'],'start_us':d['start_us'],
            **dict(zip(['ch'+str(i)+'_us' for i in range(8)],times)),
            **dict(zip(['ch'+str(i)+'_raw' for i in range(8)],raw)),
            **dict(zip(NAMES,volts)),**{n:int(bool(flags&(1<<i))) for i,n in enumerate(FLAGS)},
            'saturated_mask':sum(1<<i for i,v in enumerate(raw) if v==4095)}
def record(lines,out,vref):
    fields=['host_utc','seq','start_us']+['ch'+str(i)+'_us' for i in range(8)]+['ch'+str(i)+'_raw' for i in range(8)]+NAMES+FLAGS+['saturated_mask']
    writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();count=0
    for line in lines:
        if not line.strip():continue
        try:row=decode(line,vref)
        except (ValueError,KeyError,TypeError,UnicodeError) as e:
            print('Skipped invalid frame: '+str(e),file=sys.stderr);continue
        writer.writerow(row);out.flush();count+=1
    return count
def serial_lines(port):
    while True:
        line=port.readline()
        if line:yield line
def main():
    p=argparse.ArgumentParser(description=__doc__);src=p.add_mutually_exclusive_group(required=True)
    src.add_argument('--port',help='COM port carrying monitor JSON lines');src.add_argument('--input',help='JSONL file for replay')
    p.add_argument('--output',required=True);p.add_argument('--baud',type=int,default=115200)
    p.add_argument('--vref',type=float,default=3.0,help='measured ADC reference voltage')
    a=p.parse_args()
    if not 0<a.vref<=3.3:p.error('--vref must be between 0 and 3.3 V')
    if a.port:
        try:import serial
        except ImportError:p.error('serial recording requires pyserial: python -m pip install pyserial')
        source=serial.Serial(a.port,a.baud,timeout=1)
    else:source=open(a.input,'rb')
    try:
        # Exclusive create protects existing measurement files.
        with closing(source),open(a.output,'x',newline='',encoding='utf8') as out:
            count=record(serial_lines(source) if a.port else source,out,a.vref)
        print(f'{count} frames recorded in {a.output}')
    except KeyboardInterrupt:print('Recording stopped.',file=sys.stderr)
if __name__=='__main__':main()
