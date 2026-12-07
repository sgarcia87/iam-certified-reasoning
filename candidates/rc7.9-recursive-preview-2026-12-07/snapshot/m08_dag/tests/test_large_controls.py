import json,copy,sys,tempfile,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'));from dag import *;from import_bundle import subset,write
B=read(ROOT/'examples/large_batch.json');original=sha(B)
with tempfile.TemporaryDirectory() as td:
    def run(name,b,expected,timeout=60):
        path=Path(td)/'b.json';write(path,b);x=subprocess.run([sys.executable,'-B',str(ROOT/'iam_m08_dag.py'),str(path),'--jobs','4','--timeout',str(timeout)],capture_output=True,text=True,timeout=timeout+5);r=json.loads(x.stdout);assert x.returncode==expected,(name,x.returncode,r);print(json.dumps({'test':name,'exit':x.returncode,'result':r}),flush=True);return r
    A=subset(B,[7]);h=A['claims'][0]['prime'];v=A['nodes'].pop(h);v['factors'][0]['a']=str(int(v['n'])-1);hh=sha(v);A['nodes'][hh]=v;A['claims'][0]['prime']=hh;r=run('large witness altered and rehashed',A,1);assert 'factor witness' in r['reason']
    A=subset(B,[4],interval_only=True);r=run('upper interval alone',A,0);assert r['claims'][0]['excluded']==2548 and r['stats']['prime_nodes']==0
    A=subset(B,[4],prime_only=True);r=run('4096-bit prime alone',A,0);assert r['stats']['gap_nodes']==0
    A=subset(B,[4]);h=A['claims'][0]['gap'];v=A['nodes'].pop(h);v['witnesses'].pop();hh=sha(v);A['nodes'][hh]=v;A['claims'][0]['gap']=hh;run('upper interval incomplete and rehashed',A,1)
    assert sha(B)==original,'test mutation leaked into base bundle'
    run('large real deadline',B,3,timeout=.15)
    # Full result after real deadline; validates the exact same input in a new process.
    run('full batch after deadline',B,0)
