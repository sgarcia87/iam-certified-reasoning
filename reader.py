"""Strict grammar plus an explicit confirmation boundary for free text.
A language-model proposal never becomes source-certified merely by calculation.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
from engine import validate,solve,verify
sys.path.insert(0,str(Path(__file__).resolve().parent/'original'/'IA_m_verifica_traduccion'))
from prueba import source as legacy_source

def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()

def legacy_ir(f,x):
    if type(x) is not list or any(type(a) is not int for a in x):return None
    if f=='C' and len(x)==4:
        a,b,m,t=x;return {'kind':'C','premise':[a,-b,0,m],'claim':[1,-1,0,t]}
    if f=='T' and len(x)==5:
        p,n,k,k2,r=x
        return {'kind':'T','p':p,'n':n,'order':r,'scale':0,'precision':[k,k2] if k2 else [k],'normalization':'theta_pi_n_minus_p_minus_1','domain':'Zp'}
    return None

# Grammar for affine expressions, including a signed constant and repeated terms.
# Full consumption: no division, multiplication of variables, or nested scopes.
def affine(s):
    s=s.strip().replace('−','-')
    if not s or len(s)>400:raise ValueError('expression')
    x=y=c=0;pos=0
    term=re.compile(r'\s*([+-]?)\s*(?:(\d{1,6})\s*\*?\s*([xy])|([xy])|(\d{1,6}))')
    while pos<len(s):
        m=term.match(s,pos)
        if not m or (pos and m[1]==''):raise ValueError('linear term')
        sign=-1 if m[1]=='-' else 1
        if m[3] or m[4]:
            v=sign*int(m[2] or 1)
            if (m[3] or m[4])=='x':x+=v
            else:y+=v
        else:c+=sign*int(m[5])
        pos=m.end()
    return x,y,c

C_RE=re.compile(r'(?P<prefix>Assume|Premise:|Supón que|Premisa:)\s+(?P<pl>[^≡;\n]+)≡(?P<pr>[^();\n]+)\s*\(mod\s+(?P<pm>\d{1,6})\)\s*[.;\n]\s*(?P<conclusion>Conclude|Conclusion:|Por tanto|Conclusión:)\s+(?P<cl>[^≡;\n]+)≡(?P<cr>[^();\n]+)\s*\(mod\s+(?P<cm>\d{1,6})\)\s*\.?',re.I)

def spans(m,keys):return {k:{'text':m[k],'span':list(m.span(k))} for k in keys}

def parse_c(s):
    m=C_RE.fullmatch(s)
    if not m:return None,{}
    try:
        def row(k):
            a,b,c=affine(m[k+'l']);u,v,w=affine(m[k+'r'])
            return [a-u,b-v,w-c,int(m[k+'m'])]
        o={'kind':'C','premise':row('p'),'claim':row('c')}
    except ValueError:return None,{}
    return o,spans(m,('pl','pr','pm','cl','cr','cm'))

# Clause grammar, not a catalog of full sentences. All required clauses must
# appear exactly once; field ordering may vary. Unrecognized qualifiers fail closed.
T_RULES=[
 ('normalization',r'(?:Normalized theta coefficient|Coeficiente theta normalizado)',lambda m:'theta_pi_n_minus_p_minus_1'),
 ('domain',r'b (?:in|en) Z_p',lambda m:'Zp'),
 ('p',r'(?:prime|primo) (\d{1,6})',lambda m:int(m[1])),
 ('n',r'(?:index|índice) (\d{1,6})',lambda m:int(m[1])),
 ('order',r'(?:observation series|observación serie)',lambda m:0),
 ('order',r'(?:derivative order|derivada de orden) (\d{1,6})',lambda m:int(m[1])),
 ('scale',r'(?:multiplier|multiplicador) p\^(\d{1,6})',lambda m:int(m[1])),
 ('precision',r'(?:precision|precisión) pi\^(\d{1,19})(?: (?:or|o) pi\^(\d{1,19}))?',lambda m:[int(x) for x in m.groups() if x is not None]),
 ('claim',r'(?:claim: b modulo p is identifiable|conclusión: b módulo p es identificable)',lambda m:True),
]

def parse_t(s):
    values={};anchors={};pos=0
    for part in s.split(';'):
        z=part.strip();start=pos+len(part)-len(part.lstrip());pos+=len(part)+1
        if z.endswith('.'):z=z[:-1].rstrip()
        for key,pat,fn in T_RULES:
            m=re.fullmatch(pat,z,re.I)
            if m:
                if key in values:return None,{}
                values[key]=fn(m);anchors[key]={'text':z,'span':[start,start+len(z)]};break
        else:return None,{}
    if set(values)!={'normalization','domain','p','n','order','scale','precision','claim'}:return None,{}
    values.pop('claim');return {'kind':'T',**values},anchors

def parse(s):
    if not isinstance(s,str) or len(s)>8000:return None,{},None
    for fn in (parse_c,parse_t):
        o,a=fn(s)
        if o is not None:return o,a,'compositional'
    for f in ('C','T'):
        try:x,a=legacy_source(f,s)
        except (ValueError,OverflowError):continue
        o=legacy_ir(f,x)
        if o is not None:return o,a,'legacy'
    return None,{},None

def render(o):
    if o['kind']=='C':
        a,b,c,m=o['premise'];u,v,w,t=o['claim']
        return f'Premise: {a}*x + ({b})*y ≡ {c} (mod {m}). Conclusion: {u}*x + ({v})*y ≡ {w} (mod {t}). All integer x,y; no other assumptions.'
    return ('Normalized coefficient pi^(n-p-1)*b, b in Z_p; pi^(p^2-1)=-p; '
            f'p={o["p"]}, n={o["n"]}; derivative order={o["order"]}, multiplier=p^{o["scale"]}; '
            f'precision exponent in {o["precision"]}; claim: identify b mod p.')

def audit(text,proposal=None,confirmation=None):
    o,anchors,parser=parse(text);th=digest(text)
    if o is not None:
        if not validate(o):return {'status':'OUT','reason':'unsupported_parameters','source_hash':th}
        c=solve(o);assert verify(o,c)
        return {'status':'CONTROLLED_SOURCE','source_hash':th,'ir':o,'anchors':anchors,'parser':parser,'proposal_disagrees':proposal is not None and (not validate(proposal) or stable(proposal)!=stable(o)),'certificate':c}
    if not validate(proposal):return {'status':'OUT','reason':'no_valid_interpretation','source_hash':th}
    # The token binds both source and interpretation but is NOT authentication.
    token=digest({'source_hash':th,'ir':proposal})
    rec={'source_hash':th,'ir':proposal,'interpretation':render(proposal),'confirmation_token':token}
    if confirmation!=token:return {'status':'PENDING_CONFIRMATION',**rec}
    c=solve(proposal);assert verify(proposal,c)
    return {'status':'CALLER_ATTESTED_PREMISES','semantic_validation':'not automatic; explicit caller attestation required',**rec,'certificate':c}

def verify_record(text,rec,external_confirmation=None):
    """Verify text binding, syntax/provenance and arithmetic independently of solve.
    For free text, an external trusted attestation is still a premise, not proof
    of the meaning. The digest is not a signature and does not establish identity.
    """
    if type(rec) is not dict or rec.get('source_hash')!=digest(text):return False
    try:
        o=rec['ir'];c=rec['certificate']
        if not verify(o,c):return False
        x,a,parser=parse(text)
        if rec['status']=='CONTROLLED_SOURCE':
            return validate(x) and stable(x)==stable(o) and stable(a)==stable(rec['anchors']) and parser==rec['parser'] and all(text[z['span'][0]:z['span'][1]]==z['text'] for z in a.values())
        if rec['status']=='CALLER_ATTESTED_PREMISES':
            token=digest({'source_hash':digest(text),'ir':o})
            return x is None and external_confirmation==token==rec.get('confirmation_token') and rec.get('interpretation')==render(o)
        return False
    except (KeyError,TypeError,ValueError,IndexError):return False

def main():
    p=argparse.ArgumentParser();p.add_argument('text');p.add_argument('--proposal');p.add_argument('--confirm');a=p.parse_args()
    proposal=json.loads(a.proposal) if a.proposal else None
    print(json.dumps(audit(a.text,proposal,a.confirm),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
