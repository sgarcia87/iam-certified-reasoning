#!/usr/bin/env python3
import argparse,json,sys
from certify import read,verify

def main():
    a=argparse.ArgumentParser();a.add_argument('action',choices=['solve','verify']);a.add_argument('request');a.add_argument('record',nargs='?');x=a.parse_args()
    try:
        q=read(x.request)
        if x.action=='verify':
            ok=verify(q,read(x.record));print(json.dumps({'verified':ok}));return 0 if ok else 1
        from produce import produce
        r=produce(q);out=json.dumps(r,indent=2,sort_keys=True)+'\n'
        if x.record:
            with open(x.record,'w') as f:f.write(out)
        else:print(out,end='')
        return 0 if r['status']!='abstain' else 2
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(json.dumps({'status':'abstain' if x.action=='solve' else 'rejected','reason':str(e)[:200]}));return 2
if __name__=='__main__':raise SystemExit(main())
