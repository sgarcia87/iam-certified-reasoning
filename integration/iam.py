"""Common JSON envelope for M1-M12, isolated backends and explicit abstention.
Not a sandbox for hostile code. Only bundled, preselected backend code executes.
"""
from pathlib import Path
import hashlib,json,os,subprocess,sys,argparse
ROOT=Path(__file__).resolve().parent
VERSION='0.2.5'
OPS={
'm01':['linear','lift','reflection','scalable_plan','observe_exact','linear_batch','robust_plan','robust_decode','adaptive_repeats','adaptive_partial_sources'],'m02':['hasse','congruence'],'m03':['lift'],'m04':['plan'],'m05':['plan'],'m06':['plan'],'m07':['plan','homometry'],'m08':['prime','next','prime_with_hints','next_with_hints','prime_with_recursive_hints','next_with_recursive_hints'],'m09':['bounds','faults','plan'],'m10':['histograms'],'m11':['contrast'],'m12':['structured','text']}
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def invoke(req,timeout=60):
    if req.get('module') not in OPS or req.get('operation') not in OPS[req['module']]:raise ValueError('unknown module/operation')
    wire=canonical(req);require= len(wire.encode())<=2_000_000
    if not require:raise ValueError('input size limit')
    cmd=['node',str(ROOT/'modules/m11/worker.js')] if req['module']=='m11' else [sys.executable,'-I',str(ROOT/'worker.py')]
    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'};env.pop('PYTHONOPTIMIZE',None)
    try:
        p=subprocess.run(cmd,input=wire,text=True,cwd=ROOT,env=env,capture_output=True,timeout=timeout,check=True)
        return json.loads(p.stdout)
    except (subprocess.TimeoutExpired,subprocess.CalledProcessError,OSError,json.JSONDecodeError):return {'verified':False,'reason':'backend unavailable, timeout or invalid output'}
def run(req,timeout=60):
    if type(req) is not dict or set(req)!={'module','operation','problem'}:raise ValueError('request schema')
    r=invoke(req,timeout);return {'version':VERSION,'request_hash':digest(req),'status':'verified' if r.get('verified') is True else 'abstain','result':r}
def verify_record(req,rec,timeout=60):
    try:
        versions=('0.2.0','0.2.1','0.2.2','0.2.3','0.2.4',VERSION)
        introduced={'scalable_plan':1,'observe_exact':1,'linear_batch':2,'prime_with_hints':2,'next_with_hints':2,'robust_plan':3,'robust_decode':3,'adaptive_repeats':4,'prime_with_recursive_hints':4,'next_with_recursive_hints':4,'adaptive_partial_sources':5}
        if rec['version'] not in versions or versions.index(rec['version'])<introduced.get(req.get('operation'),0) or rec['request_hash']!=digest(req) or rec['status']!='verified' or rec['result']['verified'] is not True:return False
        r=invoke({**req,'checking':True,'certificate':rec['result']['certificate']},timeout)
        return r.get('verified') is True and r.get('scope')==rec['result']['scope']
    except (ValueError,TypeError,KeyError):return False
def main():
    p=argparse.ArgumentParser();p.add_argument('request',nargs='?');p.add_argument('--verify');p.add_argument('--list',action='store_true');p.add_argument('--timeout',type=int,default=60);a=p.parse_args()
    if a.list:print(json.dumps(OPS,indent=2));return
    req=json.loads(Path(a.request).read_text() if a.request else sys.stdin.read());
    r=verify_record(req,json.loads(Path(a.verify).read_text()),a.timeout) if a.verify else run(req,a.timeout);print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
    if a.verify and not r:raise SystemExit(1)
if __name__=='__main__':main()
