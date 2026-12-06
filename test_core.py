"""Migration smoke tests and finite independent arithmetic checks."""
import math
import random
from copy import deepcopy
from engine import solve, verify, holds
from reader import audit, verify_record


def main():
    rng = random.Random(20261206)
    for _ in range(1200):
        rows = [[rng.randrange(-5, 6) for _ in range(3)] + [rng.randrange(1, 13)] for j in range(2)]
        o = dict(kind='C', premise=rows[0], claim=rows[1])
        m = math.lcm(rows[0][3], rows[1][3])
        pts = [(x,y) for x in range(m) for y in range(m) if holds(rows[0], (x,y))]
        expected = 'I' if not pts else 'A' if all(holds(rows[1], z) for z in pts) else 'B'
        c = solve(o)
        assert verify(o,c) and c['verdict']==expected
    for _ in range(800):
        p = rng.choice([3,5,7,11,13,17,19,23])
        n = rng.randrange(p+1, 100)
        r = rng.randrange(n+2)
        s = rng.randrange(3)
        D = p*p-1
        q,a = divmod(n-p-1,D)
        z = (-p)**q * p**s * (math.prod(range(n-r+1,n+1)) if r<=n else 0)
        # For a coefficient pi^a*z, reduce at precision K by reducing z
        # modulo p^max(0,ceil((K-a)/D)).
        v = 0
        z0 = abs(z)
        while z0 and z0%p==0: z0//=p; v+=1
        K = [max(0,a+D*v),a+D*v+1] if z else [0,D*3]
        o = dict(kind='T',p=p,n=n,order=r,scale=s,precision=K,normalization='theta_pi_n_minus_p_minus_1',domain='Zp')
        c = solve(o)
        expected = [len({z*b % (p**max(0,(k-a+D-1)//D)) for b in range(p)})==p for k in K]
        assert verify(o,c) and c['visible']==expected
    text = 'Premisa: 7*x ≡ 3*y (mod 49). Conclusión: x ≡ y (mod 7).'
    rec = audit(text)
    assert rec['status']=='CONTROLLED_SOURCE' and rec['certificate']['verdict']=='B' and verify_record(text,rec)
    assert not verify_record(text.replace('49','48'),rec)
    bad = deepcopy(rec); bad['certificate']['witness']=[0,0]
    assert not verify_record(text,bad)
    text = 'Take prime 23 and index 529. Read the series only modulo pi^523. Claim: the unknown coefficient b is determined modulo p.'
    rec = audit(text)
    assert rec['status']=='CONTROLLED_SOURCE' and rec['ir']['order']==0 and verify_record(text,rec)
    proposal = dict(rec['ir'],order=1)
    assert audit(text,proposal)['proposal_disagrees']
    text = 'Free prose, not in the grammar.'
    rec = audit(text,proposal)
    assert rec['status']=='PENDING_CONFIRMATION' and 'certificate' not in rec
    token = rec['confirmation_token']; rec = audit(text,proposal,token)
    assert rec['status']=='CALLER_ATTESTED_PREMISES' and not verify_record(text,rec) and verify_record(text,rec,token)
    print('2000 independent finite arithmetic checks; source binding, mismatch, and confirmation smoke tests passed.')


if __name__ == '__main__':
    main()
