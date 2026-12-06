"""Frozen smoke tests plus cross-backend comparisons. No network or LLM."""
from iam import run,verify_record
from copy import deepcopy
from pathlib import Path
import json,random,sys
ROOT=Path(__file__).resolve().parent

def request(m,o,p):return {'module':f'm{m:02}','operation':o,'problem':p}
def main():
    p4={'target':[0,1],'rows':[[0,1]],'costs':[1],'weights':[1,1]}
    p5={'labels':[0,1],'queries':[[0,1]]*3,'sources':['a','b','c'],'costs':[1]*3,'alphabets':[[0,1]]*3,'errors':0,'faults':1}
    p6={'labels':[0,1],'rows':[[0,0,0],[1,1,1]],'costs':[1]*3,'scenarios':[{'name':'one','groups':[{'name':str(i),'slots':[i]} for i in range(3)],'F':1,'E':0}]}
    eq={'row':[0,1],'value':'1/3'};mom={'target':[1,-1],'equalities':[eq],'intervals':[]}
    allplus=[['0','0']]*3+[['1','1']];minus=[['0','0'],['0','0'],['1','1'],['0','0']]
    cases=[
      (request(1,'linear',{'A':[[1,1]],'b':[2],'c':[1,0],'value':1,'p':7}),lambda c:c['status']=='indeterminado'),
      (request(1,'lift',{'f':[-2,0,1],'a':3,'p':7,'candidate':10}),lambda c:c['status']=='valido'),
      (request(2,'hasse',{'p':3,'n':2,'D':6,'g':1,'axes':[0,1],'constant_fixed':True,'derivatives':[[0,1],[1,1]],'coefficients':[],'query':[3,3]}),lambda c:c['status']=='refutado'),
      (request(2,'congruence',{'premises':[[7,49]],'target':7}),lambda c:c['status']=='paso_local_valido'),
      (request(3,'lift',{'p':5,'r':3,'residuos':[1],'ecuaciones':[{'id':'one','exponentes':[1],'rhs':6}]}),lambda c:c['estado']=='unico'),
      (request(4,'plan',{'problem':p4}),lambda c:c['minimum_worst']==1),
      (request(5,'plan',p5),lambda c:c['minimum_worst']==3),
      (request(6,'plan',{'problem':p6}),lambda c:c['minimum_worst']==3),
      (request(7,'plan',{'labels':[0,1],'rows':[[0,1]]*3,'masks':[0,1,2,4]}),lambda c:c['worst']==3),
      (request(7,'homometry',{'words':['00001010100110110111','00001011001010111011']}),lambda c:c['equal']),
      (request(8,'prime',{'n':'1009'}),lambda c:c['kind']=='prime'),
      (request(8,'next',{'start':'1000','max_steps':12}),lambda c:c['prime']['n']=='1009'),
      (request(9,'bounds',mom),lambda c:c['lo']==c['hi']=='1/3'),
      (request(9,'plan',{'problem':{'target':[1,-1],'equalities':[],'intervals':[]},'catalogue':[[0,1]]}),lambda c:c['indices']==[0]),
      (request(9,'faults',{'base':{'target':[1,-1],'equalities':[],'intervals':[]},'sources':{'a':{'equalities':[eq],'intervals':[]}},'causes':[['a']],'budget':1}),lambda c:c['ranges']==[['-1','1']]),
      (request(10,'histograms',{'m':1,'reports':{'0':allplus,'1':minus},'causes':[],'budget':0}),lambda c:c['status']=='identified' and c['ranges']==[['1','1']]),
      (request(11,'contrast',{'reports':[7,7,-4],'seed':1}),lambda c:c['value']==7),
      (request(12,'text',{'text':'Premisa: 7*x ≡ 3*y (mod 49). Conclusión: x ≡ y (mod 7).'}),lambda c:c['certificate']['verdict']=='B'),
      (request(12,'structured',{'kind':'T','p':23,'n':529,'order':1,'scale':0,'precision':[1561,1562],'normalization':'theta_pi_n_minus_p_minus_1','domain':'Zp'}),lambda c:c['threshold']==1562 and c['visible']==[False,True])]
    if len(sys.argv)>1 and sys.argv[1]=='part':
        start,stop=map(int,sys.argv[2:4]);saved=[]
    else:
        start,stop=0,len(cases);saved=[]
    if len(sys.argv)>1 and sys.argv[1] in ('cross','finish'):
        start=stop=0;saved=json.loads((ROOT/'examples.json').read_text())
    for req,expected in cases[start:stop]:
        print(req["module"],req["operation"],flush=True)
        out=run(req);assert out['status']=='verified',(req,out);assert expected(out['result']['certificate']),(req,out);assert verify_record(req,out),(req,out)
        mutated=deepcopy(out);mutated['request_hash']='0'*64;assert not verify_record(req,mutated)
        changed=deepcopy(out);changed['result']['certificate']={};assert not verify_record(req,changed),(req,changed)
        saved.append({'request':req,'record':out})
    if len(sys.argv)>1 and sys.argv[1]=='part':
        (ROOT/f'examples_{start}_{stop}.json').write_text(json.dumps(saved,indent=2,ensure_ascii=False)+'\n');print('PASS',start,stop);return
    if len(sys.argv)>1 and sys.argv[1]=='finish':
        saved=json.loads((ROOT/'examples.json').read_text());cross=[]
        for part in ('0_4','4_8'):cross+=json.loads((ROOT/f'cross_{part}.json').read_text())
    # Cross-check 8 small clean binary tables against four different engines.
    rng=random.Random(8265);cross=[] if not(len(sys.argv)>1 and sys.argv[1]=='finish') else cross
    cross_start,cross_stop=(map(int,sys.argv[2:4]) if len(sys.argv)>3 and sys.argv[1]=='cross' else (0,8))
    for j in range(8):
        y=[rng.randrange(2) for _ in range(4)];R=[[rng.randrange(2) for _ in y] for _ in range(3)];c=[1]*3
        if not cross_start<=j<cross_stop or len(sys.argv)>1 and sys.argv[1]=='finish':continue
        print('cross',j,flush=True)
        requests=[request(4,'plan',{'problem':{'target':y,'rows':R,'costs':c,'weights':[1]*4}}),request(5,'plan',{'labels':y,'queries':R,'sources':['a','b','c'],'costs':c,'alphabets':[[0,1]]*3,'errors':0,'faults':0}),request(6,'plan',{'problem':{'labels':y,'rows':list(map(list,zip(*R))),'costs':c,'scenarios':[{'name':'clean','groups':[],'E':0,'F':0}]}}),request(7,'plan',{'labels':y,'rows':R,'masks':[0]})]
        res=[run(q) for q in requests];assert all(x['status']=='verified' for x in res),(requests,res);vals=[x['result']['certificate'].get('minimum_worst',x['result']['certificate'].get('worst')) for x in res];assert len(set(vals))==1,vals;cross.append(vals[0])
    if cross_start!=0 or cross_stop!=8:
        (ROOT/f'cross_{cross_start}_{cross_stop}.json').write_text(json.dumps(cross));print('PASS cross',cross_start,cross_stop);return
    # Conditional language proposal cannot self-certify.
    q=request(12,'text',{'text':'Unrecognized statement.'});r=run(q);assert r['status']=='abstain'
    # Exact M9 -> M10 comparison on compact model computed by M10's original compiler.
    sys.path.insert(0,str(ROOT/'modules/m10'));from histogram_model import compile_model
    model=compile_model({0:allplus,1:minus},[],0,1);out=run(request(9,'faults',model));assert out['status']=='verified' and out['result']['certificate']==saved[15]['record']['result']['certificate']
    summary={'modules':12,'verified_examples':len(cases),'record_mutations_rejected':2*len(cases),'cross_engine_tables':len(cross),'cross_engine_decisions':4*len(cross),'M9_M10_equal_certificates':1,'unknown_text_abstains':True,'cross_optima':cross}
    (ROOT/'examples.json').write_text(json.dumps(saved,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
