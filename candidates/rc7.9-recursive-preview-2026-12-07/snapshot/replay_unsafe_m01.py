#!/usr/bin/env python3
"""Explicit, non-certifying reproduction of the vulnerable historical M01 path."""
import argparse,json,math,sys,subprocess
from pathlib import Path
from decimal import Decimal,InvalidOperation
from legacy_boundary import read_request,blocked,loads,command,HISTORICAL_ONLY_EXIT
ROOT=Path(__file__).resolve().parent
RC3=ROOT/'IA_m_v0.3.0-rc6-continuous-preview'/'IA_m_v0.3.0-rc5-observation-preview'/'IA_m_v0.3.0-rc5-m09-preview'/'IA_m_v0.3.0-rc4-experimental'/'IA_m_v0.3.0-rc3'
VERSION='0.3.0-rc7.4-isolation-preview'
WARNING='Historical reproduction only: known unsound verifier. No output from this command certifies a mathematical claim. Use protected iam.py for verification.'

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('request',nargs='?');a.add_argument('--verify',metavar='HISTORICAL_RECORD');a.add_argument('--timeout',default='60')
    a.add_argument('--acknowledge-unsafe-history',action='store_true',help='Required; result is not a certificate and exits 4 even if the historical verifier accepts.')
    x=a.parse_args()
    if not x.acknowledge_unsafe_history:a.error('explicit --acknowledge-unsafe-history required')
    try:
        t=Decimal(x.timeout)
        if not t.is_finite() or not 0<t<=1800 or t!=t.to_integral_value():raise ValueError('timeout')
    except (InvalidOperation,ValueError):a.error('--timeout must be a positive integer in [1,1800] seconds')
    try:
        q,raw=read_request(x.request)
        if not blocked(q):raise ValueError('only historical m01/linear and m01/linear_batch may use this command')
    except (ValueError,TypeError,KeyError,OSError,RecursionError) as e:a.error(str(e))
    print(WARNING,file=sys.stderr,flush=True)
    envelope={'version':VERSION,'status':'historical_replay_only','certified':False,'warning':WARNING,'operation':q['operation'],'action':'verify' if x.verify is not None else 'generate'}
    try:
        p=subprocess.run(command(RC3,int(t),x.verify),input=raw,capture_output=True,timeout=int(t)+10)
        value=loads(p.stdout)
        if (x.verify is not None and (type(value) is not bool or p.returncode!=int(not value))) or (x.verify is None and (type(value) is not dict or p.returncode!=0)):
            raise ValueError('unexpected historical response')
        envelope.update(historical_exit_code=p.returncode,historical_output=value)
        print(json.dumps(envelope,ensure_ascii=False,allow_nan=False));return HISTORICAL_ONLY_EXIT
    except (ValueError,OSError,subprocess.TimeoutExpired,RecursionError,TypeError) as e:
        envelope.update(status='historical_replay_inconclusive',reason=str(e)[:240]);print(json.dumps(envelope,ensure_ascii=False));return 3
if __name__=='__main__':raise SystemExit(main())
