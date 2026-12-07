"""Recenter and rescale bounded rows exactly, then transport M09 certificates."""
import copy,json,time,sys
from fractions import Fraction as Q
from ia_exact import decode,normalize,wire,replay,load_rc,read_json
def dot(x,y):return sum((a*b for a,b in zip(x,y)),Q(0))
def matvec(A,b):return [dot(r,b) for r in A]
def mapping(p):
    z,E,ops=normalize(p)
    n=len(p['target']); h=len(E); k=len(p['intervals'])
    A=[[Q(1)]*n]+[e['row'] for e in z['equalities']]
    b=[Q(1)]+[e['value'] for e in z['equalities']]
    T=[row+[Q(0)]*(2*k) for row in E]
    S=[Q(1)]*n; specs=[]; intervals=[]
    for j,it in enumerate(p['intervals']):
        r=it['row'].copy(); coeff=[Q(0)]*h
        for i,col in enumerate(A):
            q=next((k for k,x in enumerate(col) if x),None)
            if q is None:continue
            factor=r[q]/col[q]
            coeff[i]=factor;r=[x-factor*y for x,y in zip(r,col)]
        offset=dot(coeff,b)
        lo,hi=it['lo']-offset,it['hi']-offset
        magnitude=max(map(abs,r)) or max(abs(lo),abs(hi)) or Q(1)
        s=1/magnitude
        intervals.append({'row':[s*v for v in r],'lo':s*lo,'hi':s*hi})
        alpha=[dot(coeff,col) for col in zip(*E)]
        for sign,i in [(-1,2*j),(1,2*j+1)]:
            T.append([sign*s*v for v in alpha]+[s*Q(t==i) for t in range(2*k)])
            S.append(s)
        specs.append({'subtract_equalities':wire(coeff),'offset':str(offset),'scale':str(s)})
    return {**z,'intervals':intervals},T,S,ops,z,specs
def map_ok(old,new,T,S,canonical):
    from independent_m09 import rank
    A,b,c,_=canonical(old);R,d,g,_=canonical(new)
    # Exact forward identity A' S = T A, b'=T b, c' S=c.
    return (len(T)==len(A)==len(R) and all(len(r)==len(T) for r in T) and rank(T,len(T))==len(T) and
      len(S)==len(c)==len(g) and all(s>0 for s in S) and matvec(T,b)==d and
      all(dot(row,col)==R[i][j]*S[j] for i,row in enumerate(T) for j,col in enumerate(zip(*A))) and
      all(a*s==v for a,s,v in zip(g,S,c)))
def transport(orig,c,T,S,canonical,digest):
    A,b,g,n=canonical(orig);out=copy.deepcopy(c)
    keys=[('certificate',g)] if c['status']=='infeasible' else [('minimum',g),('maximum',[-v for v in g])]
    for k,obj in keys:
        v=out[k];y=list(map(Q,v['dual']))
        v['dual']=[str(dot(y,col)) for col in zip(*T)]
        if 'primal' in v:v['primal']=[str(Q(x)/s) for x,s in zip(v['primal'],S)]
        v['digest']=digest(A,b,obj)
    return out
def run(raw,engine):
    t0=time.perf_counter_ns();bounds,canonical,digest,verify=engine
    try:p=decode(raw)
    except (ValueError,TypeError,KeyError,ZeroDivisionError) as e:return {'status':'abstain','reason':str(e)}
    z,T,S,ops,eq_only,specs=mapping(p);old=wire(decode(raw,True)); new=wire(z)
    assert replay(raw,wire(eq_only),ops)
    assert map_ok(old,new,T,S,canonical)
    t1=time.perf_counter_ns();c=bounds(new);t2=time.perf_counter_ns()
    aux={'normalized':new,'map_rows':wire(T),'scale_columns':wire(S),'equalities_trace':ops,'intervals_trace':specs}
    if c['status']=='uncertified':return dict(status='abstain',reason=c.get('reason'),**aux)
    v=transport(old,c,T,S,canonical,digest)
    if not verify(old,v):return dict(status='abstain',reason='original certificate rejected',**aux)
    return dict(status=v['status'],bounds=[v['lo'],v['hi']] if 'lo' in v else None,cert=v,
                phases_ns=[t1-t0,t2-t1,time.perf_counter_ns()-t2],**aux)

if __name__=='__main__':
    from pathlib import Path
    root,file=sys.argv[1:3]
    path=Path(file)
    if path.stat().st_size>100000: raise ValueError('input size')
    print(json.dumps(run(read_json(path.read_text()),load_rc(root)),indent=2,ensure_ascii=False))
