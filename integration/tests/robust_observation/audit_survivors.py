"""Classify Claude's 23 accepted mutations on frozen v0.2.1 records.
Verify actual changed witnesses, not the mere percentage of rejections.
"""
from pathlib import Path
from itertools import product
from fractions import Fraction as Q
from math import comb,gcd,isqrt,prod
from copy import deepcopy
from collections import Counter
import sys,json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import iam
HERE=Path(__file__).resolve().parent

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def small_prime(n):return n>=2 and all(n%d for d in range(2,isqrt(n)+1))
def check_prime(c):
    n=int(c['n']);assert small_prime(n) and c['kind']=='prime'
    if n==2:return
    fs=c['factors'];F=prod(int(v['proof']['n'])**v['e'] for v in fs)
    assert (n-1)%F==0 and F*F>n
    for v in fs:
        q=int(v['proof']['n']);a=int(v['a']);check_prime(v['proof'])
        assert 1<a<n and pow(a,n-1,n)==1 and gcd(pow(a,(n-1)//q,n)-1,n)==1

def audit(m,o,p,c,path,old,new):
    if m=='m01':
        z=c['null_direction'];assert (new-old)%p['p']==0
        assert all(dot(a,z)%p['p']==0 for a in p['A']) and dot(p['c'],z)%p['p']==1
        return 'same_field_element'
    if m=='m02':
        assert p['n']==2 and c['kernel_basis']==[[3,3]] and c['repair']['count']==1
        a=c['kernel_basis'][0];i,k=c['repair']['operators'][0]
        assert k==3 and i in (0,1) and comb(a[i],k)%p['p']!=0
        assert all(comb(a[j],d)%p['p']==0 for j,d in p['derivatives'])
        return 'alternative_hasse_operator'
    if m=='m06':
        assert path==['calls'];assert new!=old
        # Diagnostic count is not part of the mathematical guarantee.
        return 'unbound_diagnostic_count'
    if m=='m07':
        # The frozen instance has binary labels and three identical probes.
        assert p['rows']==[[0,1]]*3 and p['labels']==[0,1]
        assert p['masks']==[0,1,2,4]
        for state in (0,1):
            for mask in p['masks']:
                for y in product(*(range(3) if mask>>i&1 else [state] for i in range(3))):
                    tree=c['tree'];seen=set()
                    while 'label' not in tree:
                        j=tree['query'];assert j not in seen;seen.add(j)
                        tree=dict(tree['branches'])[y[j]]
                    assert tree['label']==state and len(seen)<=c['worst']
        # Two readings cannot guarantee distinguishing the two labels with one substitution.
        assert c['worst']==3
        return 'alternative_valid_tree'
    if m=='m08':
        if o=='prime':check_prime(c);assert c['n']==p['n']
        else:
            check_prime(c['prime']);n=int(c['prime']['n']);start=int(p['start']);assert c['start']==p['start'] and n-start<=p['max_steps']
            assert len(c['skipped'])==n-start-1
            for j,v in enumerate(c['skipped'],start+1):
                assert int(v['n'])==j and v['kind']=='divisor' and 1<int(v['d'])<j and j%int(v['d'])==0 and not small_prime(j)
        return 'alternative_arithmetic_witness'
    if m=='m10':
        assert p['m']==1 and p['budget']==0 and not p['causes'];atoms=list(product((-2,0,2),(-1,1)))
        A=[[1]*6,[1]*6];b=[Q(1),Q(1)]
        for i,H in sorted(p['reports'].items()):
            for v,(lo,hi) in zip((-3,-1,1,3),H):
                assert lo==hi;A.append([int(a+(-1)**int(i)*w==v) for a,w in atoms]);b.append(Q(lo))
        g=[1 if a else -1 for a,w in atoms];B=c['branches'][0]['bounds'];which=path[3];z=B[which]
        if which=='maximum':g=[-x for x in g]
        x=list(map(Q,z['primal']));y=list(map(Q,z['dual']));v=Q(z['value'])
        assert min(x)>=0 and [dot(row,x) for row in A]==b and all(dot(y,col)<=z for col,z in zip(zip(*A),g)) and dot(g,x)==dot(b,y)==v
        assert c['ranges']==[['1','1']]
        return 'alternative_exact_dual'
    if m=='m12':
        o=c['ir'];z=c['certificate'];a,b,k,n=o['premise'];u,v,w,t=o['claim'];B=z['basis'];x=z['origin'];d=z['witness']
        assert all((a*r+b*s)%n==0 for r,s in B) and abs(B[0][0]*B[1][1]-B[0][1]*B[1][0])==n//gcd(gcd(a,b),n)
        assert (dot((a,b),x)-k)%n==0 and (dot((a,b),d)-k)%n==0 and (dot((u,v),d)-w)%t!=0
        return 'alternative_lattice_basis'
    raise AssertionError(m)

def main():
    ex=json.loads((ROOT/'examples.json').read_text());xs=json.loads((HERE/'claude_survivors.json').read_text())['mutations'];counts=Counter()
    for m,o,path,old,new in xs:
        e=next(e for e in ex if (e['request']['module'],e['request']['operation'])==(m,o));z=deepcopy(e['record']);c=z['result']['certificate'];q=c
        for i in path[:-1]:q=q[i]
        assert q[path[-1]]==old;q[path[-1]]=new
        assert iam.verify_record(e['request'],z),(m,o,path)
        counts[audit(m,o,e['request']['problem'],c,path,old,new)]+=1
    assert sum(counts.values())==23
    print(json.dumps({'accepted_mutations_reexamined':23,'classifications':dict(counts),'invalid_mathematical_witnesses':0,'unbound_fields':1},indent=2))
if __name__=='__main__':main()
