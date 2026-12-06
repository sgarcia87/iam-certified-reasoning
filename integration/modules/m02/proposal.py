"""Bridge for language-model proposals. Never equate span presence with fidelity.
The model proposes a typed local question; the exact engine computes the verdict.
For unfamiliar natural language, the algebraic result is explicitly conditional.
"""
import argparse,hashlib,json
from pathlib import Path
from engine import audit,congruence
from checker import verify,verify_congruence
from text_audit import scan

KEYS=('line','start','end','text')

def key(s):return tuple(s[k] for k in KEYS)

def check_span(lines,s):
    if not isinstance(s,dict) or any(k not in s for k in KEYS):return False
    i,a,b=(s[k] for k in KEYS[:3])
    return (all(type(v) is int for v in (i,a,b)) and 1<=i<=len(lines) and 0<=a<b<=len(lines[i-1])
            and isinstance(s['text'],str) and lines[i-1][a:b]==s['text'])

def normalize(f,s):
    if f=='polynomial':
        required={'p','n','D','g','axes','constant_fixed','derivatives','coefficients','query'}
        if set(s)!=required:raise ValueError('polynomial spec fields')
        return dict(s,axes=sorted(s['axes']),derivatives=sorted(s['derivatives']),coefficients=sorted(s['coefficients']))
    if f=='congruence':
        if set(s)!={'premises','target'}:raise ValueError('congruence spec fields')
        if (type(s['target']) is not int or any(len(x)!=2 or any(type(v) is not int for v in x) for x in s['premises'])):
            raise ValueError('integer congruence spec')
        return dict(s,premises=sorted(s['premises']))
    raise ValueError('unsupported family')

def evaluate(text,P):
    out=dict(text_status='rechazado',scope='local; no certificate of the whole manuscript')
    try:
        lines=text.splitlines()
        if P['source_sha256']!=hashlib.sha256(text.encode()).hexdigest():raise ValueError('source digest')
        claim=P['claim'];prem=P['premises']
        if not prem or not all(check_span(lines,s) for s in [claim,*prem]):raise ValueError('source spans')
        if len(set(map(key,prem)))!=len(prem):raise ValueError('duplicate spans')
        if any((s['line'],s['end'])>(claim['line'],claim['start']) for s in prem):raise ValueError('premise after or overlapping claim')
        # Reject overlapping evidence fragments, rather than double-counting them.
        ss=sorted(prem,key=lambda s:(s['line'],s['start']))
        if any(a['line']==b['line'] and a['end']>b['start'] for a,b in zip(ss,ss[1:])):raise ValueError('overlapping premises')
        f=P['family'];s=normalize(f,P['spec'])
        # Independent grammar confirmation, not mere presence of numerals.
        known=next((x for x in scan(text)['claims'] if key(x['claim'])==key(claim)),None)
        status='pendiente_revision_semantica'
        if known and known['status']!='fuera_de_alcance':
            kf='polynomial' if 'p' in known['spec'] else 'congruence'
            if kf!=f or normalize(kf,known['spec'])!=s:raise ValueError('translation disagrees with recognized roles')
            if set(map(key,prem))!=set(map(key,known['premises'])):raise ValueError('incomplete or extraneous source evidence for recognized grammar')
            status='confirmado_en_gramatica_controlada'
        if f=='polynomial':
            C=audit(s)
            if not verify(s,C):raise ValueError('algebraic certificate rejected')
        else:
            C=congruence(s['premises'],s['target'])
            if not verify_congruence(s['premises'],s['target'],C):raise ValueError('algebraic certificate rejected')
        out.update(text_status=status,algebra_conditional=C,source_sha256=P['source_sha256'],spec=s,
                   certified_text_inference=status=='confirmado_en_gramatica_controlada')
    except (ValueError,TypeError,KeyError,OverflowError,IndexError) as e:out['reason']=str(e)
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('text_file');p.add_argument('proposal_json');a=p.parse_args()
    print(json.dumps(evaluate(Path(a.text_file).read_text(),json.loads(Path(a.proposal_json).read_text())),ensure_ascii=False,indent=2))
