"""Translate historical linear claims into the protected exact contract.
No old verifier is called. Only exact integer multipliers/directions may
be reduced modulo p; no float/bool coercion. Migration may fill only
missing proof fields, never change the request or the declared conclusion.
"""
from contract import digest, check_certificate, SCOPE, VERSION as PROOF_VERSION, integer

VERSIONS=tuple(f'0.2.{i}' for i in range(6))
OPS=('linear','linear_batch')
FIELDS={'valido':{'status','lambda_','value','model'},'falso':{'status','lambda_','value','model'},'inconsistente':{'status','lambda_'},'indeterminado':{'status','true_model','false_model','null_direction'}}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def historical(req,rec):
    return (type(req) is dict and req.get('module')=='m01' and req.get('operation') in OPS
            and type(rec) is dict and rec.get('version') in VERSIONS)

def unpack(req,rec,q):
    need(type(rec) is dict and set(rec)=={'version','request_hash','status','result'},'legacy envelope schema')
    op=req['operation'];version=rec['version']
    need(version in VERSIONS and (op=='linear' or VERSIONS.index(version)>=2),'legacy version/operation mismatch')
    need(rec['status']=='verified' and rec['request_hash']==digest(req),'legacy status or request hash mismatch')
    r=rec['result'];need(type(r) is dict and set(r)=={'certificate','verified','scope'} and r['verified'] is True,'legacy result schema')
    need(r['scope']==('certificate' if op=='linear' else SCOPE),'legacy scope mismatch')
    if op=='linear': cs=[r['certificate']]
    else:
        c=r['certificate'];need(type(c) is dict and set(c)=={'certificates'},'legacy batch schema');cs=c['certificates']
    P=q['problem'];p=P['p'];n=P['n'];m=len(P['A']);need(type(cs) is list and len(cs)==len(P['claims']),'legacy claim count')
    missing=0;normalized=[]
    for c in cs:
        need(type(c) is dict and type(c.get('status')) is str and c['status'] in FIELDS,'legacy conclusion missing or unknown')
        expected=FIELDS[c['status']];need(set(c)<=expected,'unexpected witness field')
        missing+=len(expected-set(c))
        out=dict(c)
        for k,v in c.items():
            if k=='status':continue
            if k=='value':need(integer(v) and 0<=v<p,'legacy non-exact or noncanonical value')
            else:
                need(type(v) is list and len(v)==(m if k=='lambda_' else n) and all(integer(x) for x in v),'legacy non-exact witness')
                if k in ('lambda_','null_direction'):
                    # All uses of these vectors in the historical linear
                    # contract are modular. Canonicalization is exact.
                    out[k]=[x%p for x in v]
                else:need(all(0<=x<p for x in v),'legacy noncanonical model')
        normalized.append(out)
    return normalized,missing

def protected_record(req,q,cs,outer_version):
    c={'certificates':cs}
    need(check_certificate(q,c),'protected exact witness rejected')
    proof={'version':PROOF_VERSION,'request_hash':digest(q),'status':'verified','result':{'certificate':c,'verified':True,'scope':SCOPE}}
    return {'version':outer_version,'request_hash':digest(req),'status':'certificate_checked','result':{'family':'m01','proof':proof}}

def complete(cs,fresh):
    out=[]
    for old,new in zip(cs,fresh):
        need(old['status']==new['status'],'regeneration contradicts original conclusion')
        # Preserve every supplied field; regenerated proof fills omissions only.
        out.append({**new,**old})
    return out
