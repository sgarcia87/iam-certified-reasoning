"""Test-only child; never used by the default supervisor."""
import sys,json,time,resource,os
backend,role,mode,limit=sys.argv[1:]
def emit(x):
    print(json.dumps(x,separators=(',',':')),flush=True)
resource.setrlimit(resource.RLIMIT_AS,(int(limit),int(limit)))
emit({"ready":True,"backend":backend,"role":role})
r=json.loads(sys.stdin.readline())
if mode=="malformed": print("{malformed",flush=True)
elif mode=="wrong_id": emit({"id":r["id"]+1,"result":{}})
elif mode=="oversize":
    sys.stdout.write("x"*4_000_002);sys.stdout.flush()
elif mode=="eof": sys.exit(71)
elif mode=="memory":
    try: x=bytearray(int(limit)*2)
    except MemoryError: sys.exit(75)
    sys.exit(1)
elif mode=="cpu":
    resource.setrlimit(resource.RLIMIT_CPU,(1,1))
    while True: pass
elif mode=="hang": time.sleep(60)
