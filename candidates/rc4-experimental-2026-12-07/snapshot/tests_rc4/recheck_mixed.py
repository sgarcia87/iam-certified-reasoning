"""Independent revalidation and three attacks per completed fresh request."""
import copy,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from test_rc4 import Gateway,cert,answer,emit
with Gateway(mode="persistent") as g:
    rows=[json.loads(l) for l in (Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/"validation/mixed.jsonl").read_text().splitlines()]
    for x in rows:
        if "request" not in x:continue
        q,r=x["request"],x["record"]
        assert answer(r)==x["expected"] and g.verify_record(q,r,15)
        for i in range(3):
            b=copy.deepcopy(r)
            if i==0:b["request_hash"]="f"*64
            elif q["module"]=="m01":
                c=cert(b)["certificates"][0]
                if i==1:
                    k="lambda_" if "lambda_" in c else "true_model"
                    c[k]=[1.0]+c[k][1:] if c[k] else [1.0]
                else:c["status"]="invalid"
            elif i==1:
                c=cert(b);d=c["certificate"] if c["status"]=="infeasible" else c["maximum"]
                d["dual"][0]=True
            else:
                c=cert(b);d=c["certificate"] if c["status"]=="infeasible" else c["minimum"]
                d["digest"]="f"*64
            assert not g.verify_record(q,b,15)
        emit({"label":x["label"],"verified":True,"mutations_rejected":3})
    assert all(v["starts"]==0 for k,v in g.stats().items() if k.endswith("/produce"))
    emit({"complete":"mixed replay","stats":g.stats()})
