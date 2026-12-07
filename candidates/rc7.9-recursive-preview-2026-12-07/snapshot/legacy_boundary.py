"""One read, strict RC3-compatible JSON dispatch, no legacy checker imports."""
import json,sys,subprocess
from pathlib import Path
BLOCKED=frozenset({('m01','linear'),('m01','linear_batch')})
MAX_LEGACY_REQUEST=5_000_000
HISTORICAL_ONLY_EXIT=4

def loads(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    def bad(s):raise ValueError('nonfinite JSON token')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)

def read_request(path=None):
    if path is None:raw=sys.stdin.buffer.read(MAX_LEGACY_REQUEST+1)
    else:
        with open(path,'rb') as f:raw=f.read(MAX_LEGACY_REQUEST+1)
    if len(raw)>MAX_LEGACY_REQUEST:raise ValueError('legacy input size limit')
    q=loads(raw)
    if not (type(q) is dict and set(q)=={'module','operation','problem'} and type(q['module']) is str and type(q['operation']) is str and type(q['problem']) is dict):
        raise ValueError('legacy request schema')
    return q,raw

def blocked(q):return (q['module'],q['operation']) in BLOCKED

def command(root,timeout,verify=None,listing=False):
    args=[sys.executable,'-B',str(Path(root)/'iam.py'),'--timeout',str(timeout)]
    if listing:args.append('--list')
    if verify is not None:args.extend(['--verify',verify])
    return args

def ordinary(root,path,verify,timeout,listing=False):
    if listing:
        z=subprocess.run(command(root,timeout,listing=True),capture_output=True,check=True)
        inv=loads(z.stdout)
        inv['stable']['m01']=[o for o in inv['stable']['m01'] if ('m01',o) not in BLOCKED]
        inv['blocked_legacy_operations']=[list(o) for o in sorted(BLOCKED)]
        inv['blocked_reason']='Use protected routes or explicit migration; historical replay is non-certifying.'
        print(json.dumps(inv,ensure_ascii=False,allow_nan=False));return 0
    q,raw=read_request(path)
    if blocked(q):raise ValueError('legacy M01 linear/linear_batch blocked; use protected iam.py without --legacy, or --migrate-m01; for non-certifying reproduction only, see replay_unsafe_m01.py')
    # Pass the exact bytes that were checked. Never reopen the request path in
    # the child, including when input originally came from a file or stdin.
    return subprocess.run(command(root,timeout,verify),input=raw).returncode
