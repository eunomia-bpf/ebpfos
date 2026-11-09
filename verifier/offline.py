"""Batch read compiled corpus; outputs stay outside its input tree."""
import argparse
import collections
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--binary",type=Path,default=ROOT/".build/verifier/offline")
    p.add_argument("--baseline",type=Path)
    args=p.parse_args()
    corpus=args.corpus.resolve()
    out=args.out.resolve()
    if out==corpus or corpus in out.parents:
        p.error("reports must be outside the corpus")
    out.mkdir(parents=True,exist_ok=True)
    # Native source units are the compiled source-level safety subjects. The
    # existing analyzer resolves source types; it does not certify BPF/JIT bytes.
    units=sorted((corpus/"native-units").rglob("*.preopt.bc"))
    if not units:
        units=sorted(corpus.rglob("*.bc"))
    counters=collections.Counter()
    failures=[]
    with (out/"functions.jsonl").open("w") as reports:
        for unit in units:
            destination=out/"units"/unit.relative_to(corpus).with_suffix(".jsonl")
            destination.parent.mkdir(parents=True,exist_ok=True)
            command=[str(args.binary.resolve()),"--input",str(unit),"--output",str(destination)]
            if args.baseline:
                before=args.baseline.resolve()/unit.relative_to(corpus)
                if before.exists():command += ["--original",str(before)]
            print(json.dumps(dict(input=str(unit))),flush=True)
            result=subprocess.run(command,capture_output=True,text=True)
            destination.with_suffix(".log").write_text(result.stderr)
            if result.returncode:
                failures.append(dict(input=str(unit),returncode=result.returncode,stderr=result.stderr))
                print(json.dumps(failures[-1]),flush=True)
                continue
            for line in destination.read_text().splitlines():
                row=json.loads(line)
                row["unit"]=str(unit.relative_to(corpus))
                reports.write(json.dumps(row,sort_keys=True)+"\n")
                counters["function_rows"]+=1
                for check in ("typed_pointer_stores","write_authority","global_contracts",
                              "data_koperations","control_state_koperations"):
                    counters[check+":"+row[check]["status"]]+=1
                counters["relative_effects:"+row["relative_effects"]["reason"]]+=1
    summary=dict(corpus=str(corpus),units=len(units),failures=failures,counts=dict(counters),
                 scope="source-IR diagnostic rows; not pipeline coverage or kernel admission")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))
    return bool(failures)

if __name__=="__main__":
    raise SystemExit(main())
