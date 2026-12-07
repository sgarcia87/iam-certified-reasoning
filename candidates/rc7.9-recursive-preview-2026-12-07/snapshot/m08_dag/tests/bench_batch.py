import sys,json,time,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'));from dag import read,structural;from import_bundle import subset,write
B=read(ROOT/'examples/large_batch.json');inds=[3,4,5,6,7]
with tempfile.TemporaryDirectory() as d:
    d=Path(d);shared=subset(B,inds);p=d/'shared.json';write(p,shared)
    def run(name,p,jobs):
        x=subprocess.run([sys.executable,'-B',str(ROOT/'iam_m08_dag.py'),str(p),'--jobs',str(jobs),'--timeout','120'],capture_output=True,text=True,timeout=130);r=json.loads(x.stdout);assert x.returncode==0 and r['status']=='valid',(name,x.returncode,r);print(json.dumps({'test':name,'exit':x.returncode,'result':r}),flush=True);return r
    a=run('batch_serial',p,1);b=run('batch_parallel',p,4)
    assert a['claims']==b['claims'];sep=[]
    for i in inds:
        q=d/f'{i}.json';write(q,subset(B,[i]));sep.append(run(f'separate_{i}',q,1))
    assert [r['claims'][0] for r in sep]==a['claims']
    s=sum(r['wall_s'] for r in sep);print(json.dumps({'summary':{'separate_s':s,'batch_serial_s':a['wall_s'],'batch_parallel_s':b['wall_s'],'serial_gain_pct':100*(1-a['wall_s']/s),'parallel_gain_pct':100*(1-b['wall_s']/a['wall_s']),'separate_curve_rows':sum(r['stats']['local_checks']['curve'] for r in sep),'batch_curve_rows':a['stats']['local_checks']['curve'],'separate_node_visits':sum(r['stats']['unique_nodes'] for r in sep),'batch_nodes':a['stats']['unique_nodes']}}),flush=True)
