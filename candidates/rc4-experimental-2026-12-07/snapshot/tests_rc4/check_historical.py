"""Compare all four runtime routes with the archived Dot hash for each batch."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
directory=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/"validation"
expected={(x["d"],x["case"]):x["hash"] for x in json.loads((HERE/"historical_expected.json").read_text())}
seen={}
for backend in ("python","numpy"):
    for mode in ("isolated","persistent"):
        for l in (directory/f"history_{backend}_{mode}.jsonl").read_text().splitlines():
            x=json.loads(l)
            if "historical" in x:
                d,j,b,m=x["historical"]
                assert (b,m)==(backend,mode) and x["hash"]==expected[d,j]
                seen.setdefault((d,j),set()).add((b,m))
assert set(seen)==set(expected) and all(len(v)==4 for v in seen.values())
print(json.dumps({"historical_batches":len(seen),"matching_runs":sum(map(len,seen.values()))}))
