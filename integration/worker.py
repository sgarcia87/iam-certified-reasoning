"""One backend per process; no untrusted import names. Structured input only."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def require(ok):
    if not ok: raise ValueError('invalid input or failed certificate')

def jsonable(obj): return json.loads(json.dumps(obj,ensure_ascii=False,allow_nan=False))

def work(module,op,p,cert=None,checking=False):
    sys.path.insert(0,str(ROOT/'modules'/module))
    def propose(fn): return cert if checking else jsonable(fn())
    def result(c,ok,scope='certificate'):
        return {'certificate':c,'verified':bool(ok),'scope':scope}
    if module=='m01':
        if op=='adaptive_partial_sources':
            import adaptive_partial as a
            C=propose(lambda:a.plan(p));return result(C,a.verify(p,C),'independent affine coordinates; partial source coverage; equal cost per coordinate across distinct sources; initial minimax optimum or full-report collision; on-policy prefix replay')
        if op=='adaptive_repeats':
            import adaptive_repeats as a
            C=propose(lambda:a.plan(p));return result(C,a.verify(p,C),'optimal initial worst-case cost for independent affine coordinates with individual substitutions or a complete replica-source grid; prefix replay of the stated policy')
        if op in ('robust_plan','robust_decode'):
            import robust_observation as r
            if op=='robust_plan':
                C=propose(lambda:r.plan(p));ok=r.verify_plan(p,C)
                return result(C,ok,'fixed exact prime-field plan; declared adversarial masks; lexicographic optimum or verified bounds only')
            C=propose(lambda:r.decode(p));ok=r.verify_decode(p,C)
            return result(C,ok,'partial exact prime-field reports with declared adversarial masks; identified value, ambiguity or incompatibility')
        if op=='linear_batch':
            import linear_batch as a
            C=propose(lambda:a.solve(p));return result(C,a.verify(p,C),'shared-premise exact affine certificates; each target independently checked')
        if op in ('scalable_plan','observe_exact'):
            import scalable as sc
            if op=='scalable_plan':
                C=propose(lambda:sc.plan(**p));ok=sc.verify(p,C)
            else:
                require(set(p)=={'problem','previous','observations'})
                C=propose(lambda:sc.advance(**p));ok=sc.verify_advance(p['problem'],p['previous'],p['observations'],C)
            return result(C,ok,'exact prime-field affine premises; lexicographic cardinality/cost optimum only if status optimal; bounded plans make no cost-optimality claim')
        import audit as a
        if op=='linear':
            A,b,c,v,prime=(p[k] for k in ('A','b','c','value','p'));require(a.prime(prime) and prime<=100000 and 1<=len(c)<=64 and len(A)==len(b)<=128 and all(len(r)==len(c) for r in A))
            C=propose(lambda:a.linear_certificate(A,b,c,v,prime));return result(C,a.check_linear(A,b,c,v,prime,C))
        if op=='lift':
            f,x,prime,t=(p[k] for k in ('f','a','p','candidate'));require(a.prime(prime) and prime<=100000 and 0<=x<prime and 1<=len(f)<=200)
            C=propose(lambda:a.lift_certificate(f,x,prime,t));return result(C,a.check_lift(f,x,prime,t,C))
        if op=='reflection':
            prime,e,n=(p[k] for k in ('p','exponent','n'));require(a.prime(prime) and 7<=prime<=251 and 1<=n<prime-1 and 2<=e<=3)
            A=a.derivatives(prime-2);C=propose(lambda:a.reflection_certificate(A,prime,e,n));require((C['p'],C['exponent'],C['n'])==(prime,e,n));return result(C,a.check_reflection(A,C))
    elif module=='m02':
        import engine,checker
        if op=='hasse':
            engine.validate(p);C=propose(lambda:engine.audit(p));return result(C,checker.verify(p,C))
        if op=='congruence':
            rows,target=p['premises'],p['target'];require(rows and all(len(r)==2 and r[1]>0 for r in rows) and target>0)
            C=propose(lambda:engine.congruence(rows,target));return result(C,checker.verify_congruence(rows,target,C))
    elif module=='m03' and op=='lift':
        import levantamientos_r as a
        C=propose(lambda:a.solve(p));return result(C,a.verify(p,C))
    elif module=='m04' and op=='plan':
        from m4 import Planner
        from verify_certificate import verify
        x=p['problem'];require(set(x)=={'target','rows','costs','weights'})
        P=Planner(**x);budget=p.get('budget');C=propose(lambda:P.plan(budget));ok=verify(C,x) and (budget is None and C['budget']==(C['minimum_worst'] if C['status']=='solved' else None) or budget is not None and C['budget']==budget);return result(C,ok)
    elif module=='m05' and op=='plan':
        from m5 import Planner
        from verify_m5 import verify
        P=Planner(p);C=propose(P.plan);return result(C,verify(C,p))
    elif module=='m06' and op=='plan':
        from m6 import Planner
        from reference import verify
        x=p['problem'];P=Planner(x);mode=p.get('mode','worst');budget=p.get('budget');C=propose(lambda:P.plan(mode,budget));return result(C,C['mode']==mode and (budget is None or C['budget']==budget) and verify(x,C))
    elif module=='m07':
        if op=='plan':
            from m7 import Planner
            from reference import verify_tree,explicit
            y,R,ms=p['labels'],p['rows'],p.get('masks',[0]);require(len(y)<=64 and len(R)<=10 and len(ms)<=16 and all(type(z) in (str,int) for z in y) and all(type(v) in (str,int) for row in R for v in row));P=Planner(y,R,ms)
            C=propose(P.plan);ok=verify_tree(y,R,ms,C)
            if ok and len(y)<=8 and len(R)<=6:
                optimum,_,_=explicit(y,R,ms);ok=C['worst']==optimum;scope='optimal plan or collision (exhaustive independent check)'
            else:scope='tree validity or collision only; independent optimality not established'
            return result(C,ok,scope)
        if op=='homometry':
            from features import profile,reg,stat,triple,closed
            from collections import Counter
            a,b=p['words'];require(0<len(a)==len(b)<=128 and set(a+b)<={'0','1'} and closed(a) and closed(b))
            def direct(w):
                n=len(w);s=reg(w);rows=tuple(tuple(sum((s[(j+k)%n]-s[j])%3==v for j in range(n)) for v in range(3)) for k in range(1,n));return min(rows,tuple((x,z,y) for x,y,z in rows))
            def form():return {'equal':profile(a)==profile(b),'profiles':jsonable([profile(a),profile(b)])}
            C=propose(form);return result(C,C=={'equal':direct(a)==direct(b),'profiles':jsonable([direct(a),direct(b)])},'cyclic mod-3 profile up to global reversal of register sign')
    elif module=='m08':
        import prime_verify as v
        if op in ('prime_with_recursive_hints','next_with_recursive_hints'):
            import recursive_hints as a
            nxt=op=='next_with_recursive_hints';C=propose(lambda:a.solve(p,nxt));return result(C,a.verify(p,C,nxt),'untrusted recursive factor proposals; unchanged exact Pocklington/compositeness verifier and complete interval witnesses')
        if op in ('prime_with_hints','next_with_hints'):
            import candidate_proofs as a
            if op=='prime_with_hints':C=propose(lambda:a.prime_candidate(p));ok=a.verify_prime_candidate(p,C)
            else:C=propose(lambda:a.next_candidate(p));ok=a.verify_next_candidate(p,C)
            return result(C,ok,'untrusted factor or candidate proposals; exact primality/compositeness and complete interval witnesses')
        if op=='prime':
            from prime_search import certify
            n=p['n'];v.dec(n);C=propose(lambda:certify(n));return result(C,v.verify(C,n))
        if op=='next':
            from prime_search import next_certified
            start=p['start'];C=propose(lambda:next_certified(start,p.get('max_steps',1000)));return result(C,v.verify_next(C,start) and int(C['prime']['n'])-int(start)<=p.get('max_steps',1000))
    elif module=='m09':
        import moments,certificates,faults
        if op=='bounds':
            C=propose(lambda:moments.bounds(p));return result(C,certificates.verify_bounds(p,C))
        if op=='faults':
            C=propose(lambda:faults.solve_faults(p));return result(C,certificates.verify_faults(p,C))
        if op=='plan':
            C=propose(lambda:moments.choose(p['problem'],p['catalogue']));return result(C,certificates.verify_plan(p['problem'],p['catalogue'],C))
    elif module=='m10' and op=='histograms':
        from iam_m10 import assess
        from histogram_model import compile_model,verify_faults,lift,verify_lift,q
        m=p.get('m',3);reports={int(k):v for k,v in p['reports'].items()};all_causes=p['causes'];budget=p['budget'];require(type(budget) is int and 0<=budget<=len(all_causes) and all(c and len(set(c))==len(c) and all(type(i) is int and 0<=i<2*m for i in c) for c in all_causes))
        projected=sorted(set(tuple(sorted(set(c)&set(reports))) for c in all_causes)-{()});model=compile_model(reports,list(map(list,projected)),min(budget,len(projected)),m)
        C=propose(lambda:assess(p)['certificate']);ok=verify_faults(model,C)
        if ok:
            for b in C['branches']:
                z=b['bounds']
                if z['status']!='infeasible':
                    for key,v in [('minimum',z['lo']),('maximum',z['hi'])]:verify_lift(lift(z[key]['primal'],m),reports,b['dropped'],v)
        return result(C,ok,'exact compatible target set; does not certify adaptive optimality')
    elif module=='m12':
        import engine,reader
        if op=='structured':
            C=propose(lambda:engine.solve(p));return result(C,engine.verify(p,C),'formal premises supplied by caller')
        if op=='text':
            C=propose(lambda:reader.audit(p['text'],p.get('proposal'),p.get('confirmation')))
            return result(C,reader.verify_record(p['text'],C,p.get('confirmation')),'controlled grammar or explicitly attested premises; not automatic free-text equivalence')
    raise ValueError('unsupported operation')

if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    try:
        req=json.load(sys.stdin);out=work(req['module'],req['operation'],req['problem'],req.get('certificate'),req.get('checking',False));print(json.dumps(out,ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,RuntimeError,ImportError,ArithmeticError,RecursionError) as e:
        print(json.dumps({'verified':False,'reason':type(e).__name__+': '+str(e)[:250]}))
