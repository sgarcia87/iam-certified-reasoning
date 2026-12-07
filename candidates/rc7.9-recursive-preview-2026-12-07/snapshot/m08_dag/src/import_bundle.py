"""Import untrusted evidence into the new graph schema; import does not certify anything."""
import argparse,json,sys,zipfile,hashlib,copy
from pathlib import Path
from dag import *
VERSIONS={'0.3.0-rc3-m08-3072-experimental':3072,'0.3.0-rc7.7-m08-3072-preview':3072,'0.3.0-rc3-m08-4096-experimental':4096,'0.3.0-rc7.8-m08-4096-preview':4096}
OLD_SCOPE='next prime strictly above requested start; complete gap; Hasse-free elliptic/Pocklington proof; one accepted certificate, not a prime-search oracle'
class Builder:
    def __init__(self):self.nodes={};self.claims=[]
    def add(self,node):
        h=sha(node);self.nodes.setdefault(h,node);return h
    def terminal(self,c,bits,depth=0):
        require(depth<256 and type(c) is dict and c.get('kind')=='prime','old terminal contract');n=nat(c['n'],bits=bits)
        if n==2:
            fields(c,'kind n');return self.add({'kind':'prime2','n':'2'})
        fields(c,'kind n factors');require(type(c['factors']) is list and 0<len(c['factors'])<=2048,'old factors')
        factors=[]
        for w in c['factors']:
            fields(w,'e a proof');nat(w['a'],bits=bits);require(type(w['e']) is int and 0<w['e']<=bits,'old exponent')
            h=self.terminal(w['proof'],bits,depth+1);factors.append({'prime':h,'e':w['e'],'a':w['a']})
        factors.sort(key=lambda w:int(self.nodes[w['prime']]['n']))
        return self.add({'kind':'pocklington','n':c['n'],'factors':factors})
    def gap(self,lo,hi,ws,bits=MAX_BITS):
        require(type(ws) is list and len(ws)==hi-lo,'old gap coverage');new=[]
        for w in ws:
            require(type(w) is list and len(w)==2 and type(w[0]) is str and type(w[1]) is int and w[1]>=0 and w[1].bit_length()<=bits,'old gap witness contract');new.append([w[0],str(w[1])])
        return self.add({'kind':'gap','lo':str(lo),'hi':str(hi),'witnesses':new})
    def import_next(self,q,r):
        fields(q,'module operation problem');require(q['module']=='m08' and q['operation']=='next_hybrid','old request');p=q['problem'];require(type(p) is dict and {'start','max_steps'}<=set(p)<={'start','max_steps','verification'} and p.get('verification','python')=='python','old problem')
        fields(r,'version request_hash status result');require(type(r['version']) is str and r['version'] in VERSIONS and r['request_hash']==sha(q) and r['status']=='certificate_checked','old binding');bits=VERSIONS[r['version']]
        v=r['result'];fields(v,'candidate certificate scope verification_backend');require(v['scope']==OLD_SCOPE and v['verification_backend']=='python_exact','old scope')
        c=v['certificate'];fields(c,'start cap candidate steps terminal skipped');s=nat(p['start'],bits=bits);g=nat(c['candidate'],bits=bits)
        require(nat(c['start'],bits=bits)==s and nat(v['candidate'],bits=bits)==g and type(c['cap']) is int and type(p['max_steps']) is int and c['cap']==p['max_steps'] and 1<=c['cap']<=1000 and 0<g-s<=c['cap'],'old interval')
        h=self.terminal(c['terminal'],bits);steps=c['steps'];require(type(steps) is list and len(steps)<=512,'old step count')
        for step in reversed(steps):
            require(type(step) is list and len(step)==5,'old step');[nat(x,bits=bits) for x in step];n,z,a,x,y=step
            h=self.add({'kind':'elliptic','n':n,'q':h,'s':z,'a':a,'x':x,'y':y})
        require(self.nodes[h]['n']==str(g),'old root mismatch');gap=self.gap(s+1,g,c['skipped'],bits)
        self.claims.append({'kind':'next_prime','prime':h,'start':str(s),'gap':gap});return h
    def import_tail(self,h,tail):
        fields(tail,'bits start_offset bound_offset skipped');require(type(tail['bits']) is int and tail['bits']==4096 and type(tail['start_offset']) is int and type(tail['bound_offset']) is int and tail['bound_offset']==0,'old tail schema');b=1<<4096;p=int(self.nodes[h]['n']);require(tail['start_offset']==p-b,'old tail binding');g=self.gap(p+1,b,tail['skipped'],4096);self.claims.append({'kind':'largest_below','prime':h,'bound':str(b),'gap':g})
    def add_pock(self,h,n,a):
        require(h in self.nodes,'missing dependency');node={'kind':'pocklington','n':n,'factors':[{'prime':h,'e':1,'a':a}]};k=self.add(node);self.claims.append({'kind':'prime','prime':k});return k
    def bundle(self):return {'format':VERSION,'nodes':self.nodes,'claims':self.claims}

def subset(b,indices,prime_only=False,interval_only=False):
    cs=[dict(b['claims'][i]) for i in indices];nodes=b['nodes'];need=[]
    for c in cs:
        if prime_only:
            require('prime' in c,'no prime associated with claim');c0=c['prime'];c.clear();c.update(kind='prime',prime=c0)
        if interval_only:
            require('gap' in c,'no interval associated with claim');h=c['gap'];c.clear();c.update(kind='no_primes',gap=h)
        need.extend(c[k] for k in ('prime','gap') if k in c)
    used={}
    while need:
        h=need.pop()
        if h in used:continue
        v=nodes[h];used[h]=copy.deepcopy(v)
        if v['kind']=='elliptic':need.append(v['q'])
        if v['kind']=='pocklington':need.extend(x['prime'] for x in v['factors'])
    return {'format':VERSION,'nodes':used,'claims':cs}
def merge(bundles):
    out=Builder();seen=set()
    for b in bundles:
        structural(b)
        for h,v in b['nodes'].items():
            require(h not in out.nodes or out.nodes[h]==v,'node collision');out.nodes[h]=copy.deepcopy(v)
        for c in b['claims']:
            h=sha(c)
            if h not in seen:out.claims.append(copy.deepcopy(c));seen.add(h)
    B=out.bundle();structural(B);return B

def extend(b,dep,proposal):
    structural(b);require(dep in b['nodes'] and b['nodes'][dep]['kind'] in ('prime2','pocklington','elliptic'),'unknown prime dependency');fields(proposal,'n q a');require(b['nodes'][dep]['n']==proposal['q'],'proposal does not match dependency');out=Builder();out.nodes=copy.deepcopy(b['nodes']);out.claims=copy.deepcopy(b['claims']);out.add_pock(dep,proposal['n'],proposal['a']);B=out.bundle();structural(B);return B

def write(p,b):Path(p).write_bytes(canonical(b)+b'\n')
def from_pilot(pilot,sibling,grandchild,out):
    b=Builder();roots={}
    with zipfile.ZipFile(pilot) as z:
        prefix='IAMath_certificados_grandes/'
        def r(p):return read_bytes(z.read(prefix+p))
        for label in ('925','1001','1101','1234'):
            roots[label]=b.import_next(r(f'examples/{label}/solicitud.json'),r(f'examples/{label}/registro.json'))
        b.import_tail(roots['1234'],r('examples/1234/cola4096.json'))
        composed=r('examples/8192/proof.json');q,r0=r('examples/1234/solicitud.json'),r('examples/1234/registro.json');require(composed['dependency_request_hash']==sha(q) and composed['dependency_record_hash']==sha(r0),'pilot binding');w=composed['nodes'][0];require(w['q']==b.nodes[roots['1234']]['n'] and w['n']==composed['candidate'],'pilot root');p=b.add_pock(roots['1234'],w['n'],w['a'])
    if sibling:
        r=read(sibling);require(r['q']==b.nodes[roots['1234']]['n'],'sibling binding');b.add_pock(roots['1234'],r['n'],r['a'])
    if grandchild:
        r=read(grandchild);require(r['q']==b.nodes[p]['n'],'grandchild binding');b.add_pock(p,r['n'],r['a'])
    B=b.bundle();structural(B);write(out,B)

def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='cmd',required=True);p=sub.add_parser('import-next');p.add_argument('request');p.add_argument('record');p.add_argument('out');p.add_argument('--tail');p=sub.add_parser('subset');p.add_argument('bundle');p.add_argument('out');p.add_argument('indices',nargs='+',type=int);m=p.add_mutually_exclusive_group();m.add_argument('--prime-only',action='store_true');m.add_argument('--interval-only',action='store_true');p=sub.add_parser('merge');p.add_argument('out');p.add_argument('bundles',nargs='+');p=sub.add_parser('extend-pock');p.add_argument('bundle');p.add_argument('dependency');p.add_argument('proposal');p.add_argument('out');p=sub.add_parser('from-pilot');p.add_argument('pilot');p.add_argument('out');p.add_argument('--sibling');p.add_argument('--grandchild');x=a.parse_args()
    if x.cmd=='import-next':
        b=Builder();h=b.import_next(read(x.request),read(x.record));
        if x.tail:b.import_tail(h,read(x.tail))
        B=b.bundle();structural(B);write(x.out,B)
    elif x.cmd=='subset':
        B=subset(read(x.bundle),x.indices,x.prime_only,x.interval_only);structural(B);write(x.out,B)
    elif x.cmd=='merge':write(x.out,merge([read(p) for p in x.bundles]))
    elif x.cmd=='extend-pock':write(x.out,extend(read(x.bundle),x.dependency,read(x.proposal)))
    else:from_pilot(x.pilot,x.sibling,x.grandchild,x.out)
    print('imported/selected, NOT mathematically verified')
if __name__=='__main__':main()
