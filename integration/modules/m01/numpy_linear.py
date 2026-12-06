"""Optional exact vectorized RREF. No floating point arithmetic.
All entries are reduced modulo a prime <=100000. Each multiply or subtraction
has absolute value <= (p-1)^2+(p-1) < 10^10, within signed int64.
"""
def rref(A,b,p,n):
    import numpy as np
    m=len(A)
    if not m:return [],[]
    if not 2<=p<=100000:raise ValueError('int64 arithmetic bound')
    R=np.array([[v%p for v in row]+[y%p]+[int(i==j) for j in range(m)] for i,(row,y) in enumerate(zip(A,b))],dtype=np.int64)
    r=0;piv=[]
    for c in range(n):
        ix=np.flatnonzero(R[r:,c])
        if not len(ix):continue
        k=r+int(ix[0]);R[[r,k]]=R[[k,r]]
        R[r]=(R[r]*pow(int(R[r,c]),-1,p))%p
        mult=R[:,c].copy();mult[r]=0
        R=(R-mult[:,None]*R[r])%p
        piv.append(c);r+=1
        if r==m:break
    return R.tolist(),piv
