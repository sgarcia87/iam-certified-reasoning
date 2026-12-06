"""Shared-premise affine certificates. Classical RREF, reused across targets."""
import audit

def validate(problem):
    if type(problem) is not dict or set(problem) not in ({'A','b','p','n','claims'},{'A','b','p','n','claims','backend'}) or problem.get('backend','python') not in ('python','numpy'): raise ValueError('schema')
    A,b,p,n,claims=(problem[k] for k in ('A','b','p','n','claims'))
    def ints(row,size):return type(row) is list and len(row)==size and all(type(v) is int and v.bit_length()<=1024 for v in row)
    if not (type(p) is int and 2<=p<=100000 and audit.prime(p) and type(n) is int and 1<=n<=64 and type(A) is list and len(A)<=128 and ints(b,len(A)) and all(ints(r,n) for r in A) and type(claims) is list and 1<=len(claims)<=128):raise ValueError('domain or size limit')
    if not all(type(q) is dict and set(q)=={'c','value'} and ints(q['c'],n) and type(q['value']) is int and q['value'].bit_length()<=1024 for q in claims):raise ValueError('claim schema')

def prepared(A,b,p,n,reduce=audit.rref):
    """Returns a closure, with no mutable state shared between invocations."""
    R,piv=reduce(A,b,p,n);r=len(piv);m=len(b)
    contradiction=next((row[n+1:] for row in R[r:] if row[n]),None)
    x=[0]*n
    for i,j in enumerate(piv):x[j]=R[i][n]
    def claim(c,v):
        if contradiction is not None:return dict(status='inconsistente',lambda_=contradiction.copy())
        u=[c[j]%p for j in piv]
        res=[(c[j]-sum(a*row[j] for a,row in zip(u,R)))%p for j in range(n)]
        if not any(res):
            lam=[sum(a*row[n+1+j] for a,row in zip(u,R))%p for j in range(m)]
            value=audit.dot(lam,b,p)
            return dict(status='valido' if value==v%p else 'falso',lambda_=lam,value=value,model=x.copy())
        j=next(j for j,w in enumerate(res) if w);z=[0]*n; inv=pow(res[j],-1,p);z[j]=inv
        for i,k in enumerate(piv):z[k]=-R[i][j]*inv%p
        delta=(v-audit.dot(c,x,p))%p; y=[(a+delta*d)%p for a,d in zip(x,z)]
        return dict(status='indeterminado',true_model=y,false_model=[(a+d)%p for a,d in zip(y,z)],null_direction=z)
    return claim

def solve(problem):
    validate(problem)
    A,b,p,n,claims=(problem[k] for k in ('A','b','p','n','claims'))
    reducer=audit.rref
    if problem.get('backend')=='numpy':
        from numpy_linear import rref as reducer
    fn=prepared(A,b,p,n,reducer)
    return {'certificates':[fn(q['c'],q['value']) for q in claims]}

def verify(problem,cert):
    try:
        validate(problem)
        if type(cert) is not dict or set(cert)!={'certificates'} or type(cert['certificates']) is not list or len(cert['certificates'])!=len(problem['claims']):return False
        for q,C in zip(problem['claims'],cert['certificates']):
            if not audit.check_linear(problem['A'],problem['b'],q['c'],q['value'],problem['p'],C):return False
        return True
    except (ValueError,TypeError,KeyError,IndexError,AssertionError,ArithmeticError):return False
