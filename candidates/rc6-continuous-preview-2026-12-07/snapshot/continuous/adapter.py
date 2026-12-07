"""Strict adapter of the frozen affine and polytope prototypes; no numerical imports."""
from pathlib import Path
import sys,re
from fractions import Fraction as F
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE/'affine'),str(HERE/'poly')]
import verificar as affine
import certify as poly

def need(ok,why='invalid continuous schema'):
    if not ok: raise ValueError(why)
def obj(v,keys):need(type(v) is dict and set(v)==set(keys.split()))
def seq(v,n):need(type(v) is list and len(v)<=n);return v
def q(v,limit=256):
    if type(v) is int:need(v.bit_length()<=limit*3);return F(v)
    need(type(v) is str and len(v)<=limit and re.fullmatch(r'-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?',v) is not None,'rational integer or fraction string required');return F(v)
def probe(v,n):need(type(v) is int and 0<=v<n);return v

def parse(req):
    obj(req,'module operation problem');need(req['module']=='m09');op=req['operation'];p=req['problem']
    if op=='polytope_probe_fixed':poly.parse(p);return op,p
    need(op=='affine_probe_adaptive2');obj(p,'states radii costs tolerance');n=len(seq(p['radii'],8));need(n>0 and len(seq(p['costs'],8))==n)
    for v in p['radii']:need(q(v,96)>=0)
    for v in p['costs']:need(q(v,96)>0)
    need(q(p['tolerance'],96)>=0);need(0<len(seq(p['states'],16)))
    for s in p['states']:
        need(len(seq(s,9))==n+1)
        for pair in s:
            need(len(seq(pair,2))==2);[q(v,96) for v in pair]
    return op,p

def affine_shape(p,c):
    obj(c,'model bound first policy root lower');n=len(p['costs']);s=len(p['states'])
    def world(w):
        need(len(seq(w,2))==2);probe(w[0],s);need(0<=q(w[1])<=1)
    def action(j):
        if j is not None:probe(j,n)
    if c['bound'] is not None:q(c['bound'])
    action(c['first']);cells=seq(c['policy'],20000)
    for row in cells:
        need(len(seq(row,3))==3);q(row[0]);q(row[1]);action(row[2])
    if c['root'] is not None:
        need(len(seq(c['root'],2))==2);[world(w) for w in c['root']]
    for v in seq(c['lower'],n):
        obj(v,'first y failures');probe(v['first'],n);q(v['y'])
        for row in seq(v['failures'],n):
            need(len(seq(row,4))==4);j,a,b,z=row;action(j);world(a);world(b)
            if z is not None:q(z)

def check(req,c):
    try:
        op,p=parse(req)
        if op=='polytope_probe_fixed':return poly.verify(p,c)
        affine_shape(p,c);return affine.verify(p,c)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,RecursionError):return False

def produce(req):
    op,p=parse(req)
    if op=='affine_probe_adaptive2':
        from generar import generate
        c=generate(p)
    else:
        from produce import produce as solve_poly
        c=solve_poly(p)
        if c.get('status')=='abstain':raise ValueError(c.get('reason','polytope abstention'))
    if not check(req,c):raise ValueError('continuous certificate failed strict adapter')
    return c
