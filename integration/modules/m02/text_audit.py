"""Conservative controlled-English parser for local inference certificates.
Source spans are exact. No proof-wide verdict and no general semantic guarantee.
An unrecognized earlier clause, even if seemingly irrelevant, causes abstention.
"""
import re,json,argparse,hashlib
from pathlib import Path
from engine import audit,congruence
from checker import verify,verify_congruence


def spans(text):
    for i,line in enumerate(text.splitlines(),1):
        start=0
        for m in re.finditer(r'[^.]+(?:\.|$)',line):
            v=m.group();t=v.strip()
            if not t:continue
            j=m.start()+len(v)-len(v.lstrip())
            yield dict(line=i,start=j,end=j+len(t),text=t)


def parse_claim(t):
    if t in ('Consequently, the two partial derivatives determine the polynomial uniquely in this class.',
             'Therefore the polynomial is uniquely determined by the observations.'):
        return ('poly',None,None)
    if m:=re.fullmatch(r'Therefore the first derivatives and the zero axes determine the coefficient polynomial uniquely through degree (\d+)\.',t):
        return ('poly',None,int(m[1]))
    if m:=re.fullmatch(r'Consequently, the coefficient of z\^(\d+) w\^(\d+) is uniquely determined\.',t):
        return ('poly',[int(m[1]),int(m[2])],None)
    if m:=re.fullmatch(r'It follows that X and Y are congruent modulo (\d+)\.',t):
        return ('congruence',int(m[1]),None)
    return None


def extract(t):
    # Each recognized clause fixes a typed role; numbers in other roles never suffice.
    if m:=re.fullmatch(r'Work in characteristic (\d+)\.',t):return {'p':int(m[1])}
    if m:=re.fullmatch(r'Compare polynomials with total degree at most (\d+); they have zero constant term\.',t):return {'D':int(m[1]),'constant_fixed':True}
    if m:=re.fullmatch(r'The field has characteristic (\d+), and we only compare polynomials through degree (\d+), with the constants fixed to zero\.',t):return {'p':int(m[1]),'D':int(m[2]),'constant_fixed':True}
    if t=='They vanish on both axes.':return {'axes':[0,1]}
    if t=='No values on the axes are assumed.':return {'axes':[]}
    if m:=re.fullmatch(r'Only monomials of total degree divisible by (\d+) occur\.',t):return {'g':int(m[1])}
    if t=='There is no restriction on the total degrees of the individual monomials.':return {'g':1}
    if t in ('The two first partial derivatives agree.','The two first partial derivatives of the polynomials under comparison agree.'):
        return {'observations':[(0,1),(1,1)]}
    if m:=re.fullmatch(r'The Hasse derivative of order (\d+) in ([zw]) agrees\.',t):return {'observations':[(0 if m[2]=='z' else 1,int(m[1]))]}
    if m:=re.fullmatch(r'The coefficients of z\^(\d+) w\^(\d+) agree\.',t):return {'coefficients':[(int(m[1]),int(m[2]))]}
    if t=='We keep all these hypotheses.':return {}
    # Known template from the synthetic source variants, not a general inference about arbitrary maximal ideals.
    if m:=re.fullmatch(r'For p=(\d+), the scaled log kernel is reduced modulo the maximal ideal \(pi\)\.',t):return {'p':int(m[1]),'source_template':True}
    if m:=re.fullmatch(r'Its axes vanish, and only total degrees divisible by (\d+) occur\.',t):return {'axes':[0,1],'g':int(m[1])}
    if m:=re.fullmatch(r'The two first partial derivatives agree for competing reconstructions through degree (\d+)\.',t):return {'D':int(m[1]),'observations':[(0,1),(1,1)]}
    if t=='Let X and Y be integers.':return {'integers':True}
    if t=='For the moment, X and Y are arbitrary.':return {}
    if m:=re.fullmatch(r'Assume (-?\d+)\*X and (-?\d+)\*Y are congruent modulo (\d+)\.',t):
        if m[1]!=m[2]:return None
        return {'premises':[(int(m[1]),int(m[3]))]}
    if m:=re.fullmatch(r'Working modulo (\d+), we are given that multiplying X and Y by (-?\d+) yields equal residues\.',t):
        return {'integers':True,'premises':[(int(m[2]),int(m[1]))]}
    return None


def scan(text):
    S={};provenance=[];unknown=[];errors=[];out=[]
    for item in spans(text):
        t=item['text'];claim=parse_claim(t)
        if claim is not None:
            record=dict(claim=item,source_sha256=hashlib.sha256(text.encode()).hexdigest(),premises=provenance.copy(),
                        status='fuera_de_alcance',scope='local inference conditional on the explicit premises; no global proof verdict')
            try:
                if unknown or errors:raise ValueError('unrecognized or conflicting preceding clause')
                typ,q,bound=claim
                if typ=='poly':
                    if 'premises' in S or 'integers' in S:raise ValueError('mixed context')
                    if not all(k in S for k in ('p','D','axes','g','observations')):raise ValueError('missing hypothesis')
                    if not (S.get('constant_fixed') or S['axes']):raise ValueError('constant term not fixed')
                    if bound is not None and (bound!=S['D'] or S['axes']!=[0,1]):raise ValueError('claim scope differs')
                    if 'partial derivatives determine' in t or 'first derivatives and' in t:
                        if not {(0,1),(1,1)}.issubset(set(S['observations'])):raise ValueError('missing derivatives')
                    spec=dict(p=S['p'],n=2,D=S['D'],g=S['g'],axes=S['axes'],constant_fixed=bool(S.get('constant_fixed') or S['axes']),
                              derivatives=[list(v) for v in sorted(set(S['observations']))],coefficients=[list(v) for v in S.get('coefficients',[])],query=q)
                    C=audit(spec)
                    if not verify(spec,C):raise ValueError('certificate rejected')
                else:
                    if not S.get('integers') or not S.get('premises') or 'p' in S:raise ValueError('missing or mixed hypotheses')
                    spec=dict(premises=[list(v) for v in S['premises']],target=q)
                    C=congruence(spec['premises'],q)
                    if not verify_congruence(spec['premises'],q,C):raise ValueError('certificate rejected')
                record.update(status=C['status'],spec=spec,certificate=C)
            except (ValueError,TypeError,KeyError,OverflowError) as e:
                record.update(reason=str(e),unrecognized=unknown.copy(),conflicts=errors.copy())
            out.append(record)
            # Never assume a claimed result as a new premise; later claims only
            # see original recognized hypotheses. Unknown clauses cause abstention.
            continue
        data=extract(t)
        if data is None:unknown.append(item);continue
        provenance.append(dict(item,roles=data))
        for k,v in data.items():
            if k in ('observations','coefficients','premises'):S.setdefault(k,[]).extend(v)
            elif k in S and S[k]!=v:errors.append(dict(item,role=k,old=S[k],new=v))
            else:S[k]=v
    return dict(status='inferences_scanned' if out else 'fuera_de_alcance',claims=out,unrecognized_clauses=unknown,
                scope='does not certify any unrecognized clause or the entire proof')


def verify_spans(text,record):
    lines=text.splitlines()
    if record['source_sha256']!=hashlib.sha256(text.encode()).hexdigest():return False
    for s in [record['claim'],*record['premises']]:
        if not 1<=s['line']<=len(lines) or lines[s['line']-1][s['start']:s['end']]!=s['text']:return False
    return True

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('text_file');a=p.parse_args()
    print(json.dumps(scan(Path(a.text_file).read_text()),ensure_ascii=False,indent=2))
