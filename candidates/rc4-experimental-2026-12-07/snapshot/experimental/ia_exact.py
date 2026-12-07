"""Private adapter for the unchanged M09 probability/moment LP engine."""
import copy,json,re,sys,time
from decimal import Decimal
from fractions import Fraction as Q
from pathlib import Path
NUM=re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?|[0-9]+/[0-9]+)\Z',re.ASCII)
def ensure(b,msg):
    if not b: raise ValueError(msg)
def val(x,ind=False):
    ensure(type(x) in (str,int) and len(str(x))<=128 and NUM.fullmatch(str(x)),'number lost or unsupported')
    s=str(x)
    if not ind:return Q(s)
    if '/' in s:
        n,d=s.split('/');return Q(int(n),int(d))
    return Q(Decimal(s))
def decode(x,ind=False):
    q=lambda z:val(z,ind)
    ensure(set(x)=={'semantics','target','equalities','intervals'},'schema')
    ensure(x['semantics'] in ('exact','bounded'),'unknown uncertainty')
    n=len(x['target']);ensure(1<=n<=8 and len(x['equalities'])<=12 and len(x['intervals'])<=12,'dimension cap')
    ensure(x['semantics']!='exact' or not x['intervals'],'declare bounds explicitly')
    ensure(x['semantics']!='bounded' or bool(x['intervals']),'missing uncertainty bounds')
    def row(z):
        ensure(type(z)==list and len(z)==n,'row');return list(map(q,z))
    P={'target':list(map(q,x['target'])),'equalities':[],'intervals':[]}
    for r in x['equalities']:
        ensure(set(r)=={'row','value'},'equality schema');P['equalities'].append({'row':row(r['row']),'value':q(r['value'])})
    for r in x['intervals']:
        ensure(set(r)=={'row','lo','hi'},'interval schema');l,h=q(r['lo']),q(r['hi']);ensure(l<=h,'reversed interval')
        P['intervals'].append({'row':row(r['row']),'lo':l,'hi':h})
    return P
def wire(x):
    if isinstance(x,Q):return str(x)
    if isinstance(x,list):return [wire(y) for y in x]
    if isinstance(x,dict):return {k:wire(v) for k,v in x.items()}
    return x
def normalize(p):
    n=len(p['target'])
    B=[[Q(1)]*(n+1)]+[z['row']+[z['value']] for z in p['equalities']]
    E=[[Q(i==j) for j in range(len(B))] for i in range(len(B))]
    ops=[]
    def add(i,j,v):
        if not v:return
        for a in (B,E):a[i]=[x+v*y for x,y in zip(a[i],a[j])]
        ops.append(['add',i,j,str(v)])
    for i in range(1,len(B)):add(i,0,-B[i][0])
    k=1
    for j in range(n+1):
        m=next((i for i in range(k,len(B)) if B[i][j]),None)
        if m is None:continue
        if m!=k:
            for a in B,E:a[m],a[k]=a[k],a[m]
            ops.append(['swap',m,k])
        v=1/B[k][j]
        if v!=1:
            for a in B,E:a[k]=[x*v for x in a[k]]
            ops.append(['scale',k,str(v)])
        for i in range(1,len(B)):
            if i!=k:add(i,k,-B[i][j])
        k+=1
    return {**p,'equalities':[{'row':r[:-1],'value':r[-1]} for r in B[1:]]},E,ops
def replay(raw,normalized,ops):
    p=decode(raw,True);n=len(p['target']);B=[[Q(1)]*(n+1)]+[z['row']+[z['value']] for z in p['equalities']]
    ensure(len(ops)<=250,'operation cap')
    # Only invertible operations. Row 0 and all inequality/interval rows are untouched.
    for name,i,*a in ops:
        ensure(type(i)==int and 1<=i<len(B),'protected row')
        if name=='add':
            j,v=a;ensure(type(j)==int and 0<=j<len(B) and j!=i,'row operation')
            B[i]=[x+Q(v)*y for x,y in zip(B[i],B[j])]
        elif name=='swap':
            j,=a;ensure(type(j)==int and 1<=j<len(B),'swap');B[i],B[j]=B[j],B[i]
        elif name=='scale':
            v,=a;ensure(Q(v)!=0,'zero scaling');B[i]=[x*Q(v) for x in B[i]]
        else:raise ValueError('unknown row operation')
    return wire({**p,'equalities':[{'row':r[:-1],'value':r[-1]} for r in B[1:]]})==normalized
def load_rc(root):
    sys.path.insert(0,str(Path(root).resolve()/'core/modules/m09'))
    from moments import bounds
    from certificates import canonical,digest,verify_bounds
    return bounds,canonical,digest,verify_bounds
def lift(p,c,E,canonical,digest):
    A,b,g,n=canonical(p); c=copy.deepcopy(c)
    keys=[('certificate',g)] if c['status']=='infeasible' else [('minimum',g),('maximum',[-z for z in g])]
    for k,obj in keys:
        v=c[k]; y=list(map(Q,v['dual']));m=len(E)
        v['dual']=[str(sum(y[i]*E[i][j] for i in range(m))) for j in range(m)]+list(map(str,y[m:]))
        v['digest']=digest(A,b,obj)
    return c
def run(raw,engine,improved):
    bounds,canonical,digest,verify=engine;t0=time.perf_counter_ns()
    try:
        p=decode(raw)
        if improved:B,E,ops=normalize(p)
        else:B=p;E=ops=None
        n=wire(B)
    except (ValueError,TypeError,KeyError,ZeroDivisionError) as e:
        return {'status':'abstain','reason':str(e)}
    t1=time.perf_counter_ns(); c=bounds(n);t2=time.perf_counter_ns()
    if c['status']=='uncertified':return {'status':'abstain','reason':c.get('reason'),'times':[t1-t0,t2-t1,0],'normalized':n,'trace':ops}
    if improved:
        assert replay(raw,n,ops)
        c0=lift(wire(decode(raw,True)),c,E,canonical,digest)
    else:c0=c
    assert verify(wire(decode(raw,True)),c0)
    return {'status':c0['status'],'bounds':[c0['lo'],c0['hi']] if 'lo' in c0 else None,
            'cert':c0,'normalized':n,'trace':ops,'times':[t1-t0,t2-t1,time.perf_counter_ns()-t2]}

def read_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            ensure(k not in d,'duplicate JSON field');d[k]=v
        return d
    def forbidden(s):raise ValueError('NaN/Infinity forbidden')
    return json.loads(raw,parse_float=str,parse_constant=forbidden,object_pairs_hook=pairs)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('rc3');p.add_argument('request');p.add_argument('--baseline',action='store_true')
    a=p.parse_args()
    try:
        path=Path(a.request);ensure(path.stat().st_size<=100000,'request too large')
        request=read_json(path.read_text(encoding='utf-8'))
        result=run(request,load_rc(a.rc3),not a.baseline)
    except (ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError) as e:
        result={'status':'abstain','reason':str(e)}
    print(json.dumps(result,ensure_ascii=False,indent=2))
