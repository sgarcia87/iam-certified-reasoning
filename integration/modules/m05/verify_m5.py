"""Independent certificate checker. Reconstructs hypotheses from the transcript,
not from the solver's transition code. Verifies Bellman obligations or a common
full transcript for impossibility. Always provide approved problem externally.
"""
from itertools import combinations

def verify(cert, problem):
    try:
        if cert['problem']!=problem: return False
        P=problem; y=P['labels']; Q=P['queries']; A=P['alphabets']; S=P['sources']; C=P['costs']; E=P['errors']; F=P['faults']; n=len(Q)
        src=sorted(set(S)); worlds=[(i,set(f)) for i in range(len(y)) for k in range(F+1) for f in combinations(src,k)]
        def allowances(h):
            return tuple(max(-1,E-sum(S[j] not in f and Q[j][i]!=v for j,v in h)) for i,f in worlds)
        def labels(r):return {y[i] for (i,f),e in zip(worlds,r) if e>=0}
        def mask(h):return ((1<<n)-1)^sum(1<<j for j,v in h)
        def possible_pair(m,r):
            # Different implementation: count disagreements outside union of faulty sets.
            for i,(x,f) in enumerate(worlds):
                if r[i]<0:continue
                for k in range(i):
                    z,g=worlds[k]
                    if r[k]>=0 and y[x]!=y[z] and sum(bool(m>>j&1) and S[j] not in f and S[j] not in g and Q[j][x]!=Q[j][z] for j in range(n))<=r[i]+r[k]:return True
            return False
        entries=cert['bellman']; vals={(d['mask'],tuple(d['remaining'])):d['value'] for d in entries}
        if len(entries)!=len(vals):return False
        seen=set()
        def check(h):
            m,r=mask(h),allowances(h); k=(m,r)
            if k in seen:return vals[k]
            v=vals[k]; L=labels(r)
            if len(L)<=1: expected=0
            elif possible_pair(m,r): expected=None
            else:
                choices=[]
                for j in range(n):
                    if not m>>j&1:continue
                    cs=[check(h+[(j,a)]) for a in A[j] if labels(allowances(h+[(j,a)]))]
                    if all(c is not None for c in cs):choices.append(C[j]+max(cs))
                expected=min(choices) if choices else None
            if v!=expected:raise ValueError('wrong optimum')
            seen.add(k); return v
        def tree(t,h):
            m,r=mask(h),allowances(h); L=labels(r)
            if not L:
                if t!={'inconsistent':True}: raise ValueError('not inconsistent')
                return 0
            if len(L)==1:
                if t!={'label':next(iter(L))}:raise ValueError('wrong label')
                return 0
            if 'witness' in t:
                w=t['witness']; x,z=w['states']; fs=w['fault_sets']; fut=w['future']; er=w['remaining_transient']
                if len(fs)!=2 or len(er)!=2 or not 0<=x<len(y) or not 0<=z<len(y) or y[x]==y[z]:raise ValueError('witness labels')
                if sorted(j for j,v in fut)!=[j for j in range(n) if m>>j&1] or any(v not in A[j] for j,v in fut):raise ValueError('future')
                for i,f,e in zip([x,z],fs,er):
                    if len(f)!=len(set(f)) or not set(f)<=set(src) or len(f)>F:raise ValueError('faults')
                    rem=E-sum(S[j] not in f and Q[j][i]!=v for j,v in h)
                    if e!=rem or rem<0 or sum(S[j] not in f and Q[j][i]!=v for j,v in fut)>rem:raise ValueError('false witness')
                return None
            j=t['query']; branches=t['branches']; bs={b['answer']:b['child'] for b in branches}
            if not 0<=j<n or not m>>j&1 or len(bs)!=len(branches):raise ValueError('query')
            expected={a for a in A[j] if labels(allowances(h+[(j,a)]))}
            if set(bs)!=expected:raise ValueError('branches')
            return C[j]+max(tree(bs[a],h+[(j,a)]) for a in expected)
        h=[tuple(z) for z in P.get('history',[])]; root=check(h); L=labels(allowances(h))
        status='inconsistent' if not L else 'determinate' if len(L)==1 else 'impossible' if root is None else 'resolvable'
        return cert['status']==status and cert['minimum_worst']==root and tree(cert['tree'],h)==root and seen==set(vals)
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,ZeroDivisionError):return False
