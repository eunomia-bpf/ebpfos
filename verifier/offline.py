"""Batch read compiled corpus and original/changed modules, with offline reports."""
import argparse
import collections
import json
from pathlib import Path
import resource
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
CHECKS=("typed_pointer_stores","write_authority","global_contracts",
        "data_koperations","control_state_koperations")

def module_identity(path,binary):
    result=subprocess.run([str(binary),"--describe","--input",str(path)],
                          capture_output=True,text=True,check=True)
    value=json.loads(result.stdout)
    if not value.get("source_filename"):
        return None
    return tuple(value[name] for name in ("source_filename","target","data_layout"))

def subjects(corpus,baseline,pairs,binary):
    if pairs:
        for pair in sorted((corpus/"real-fixes").iterdir()):
            if not pair.is_dir():
                continue
            before=sorted((pair/"current-admission").glob("old-*/source.bc"))
            after=sorted((pair/"current-admission").glob("new-*/source.bc"))
            if not before or not after:
                yield pair.relative_to(corpus),None,None
                continue
            originals=collections.defaultdict(list)
            for old in before:
                identity=module_identity(old,binary)
                if identity is not None:
                    originals[identity].append(old)
            used=set()
            for new in after:
                identity=module_identity(new,binary)
                matches=originals.get(identity,[]) if identity is not None else []
                if not matches:
                    yield pair.relative_to(corpus)/(new.parent.name+"--unmatched"),new,None
                for old in matches:
                    used.add(old)
                    label=pair.relative_to(corpus)/(old.parent.name+"--"+new.parent.name)
                    yield label,new,old
            for old in before:
                if old not in used:
                    yield pair.relative_to(corpus)/(old.parent.name+"--unmatched"),None,old
        return
    units=sorted((corpus/"native-units").rglob("*.preopt.bc"))
    if not units:
        units=sorted(corpus.rglob("*.bc"))
    for unit in units:
        before=baseline/unit.relative_to(corpus) if baseline else None
        yield unit.relative_to(corpus),unit,before if before and before.exists() else None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--binary",type=Path,default=ROOT/".build/verifier/offline")
    p.add_argument("--baseline",type=Path)
    p.add_argument("--pairs",action="store_true",help="discover all retained original/changed compiled pairs")
    args=p.parse_args()
    corpus=args.corpus.resolve()
    out=args.out.resolve()
    if out==corpus or corpus in out.parents:
        p.error("reports must be outside the corpus")
    out.mkdir(parents=True,exist_ok=True)
    counters=collections.Counter()
    failures=[]
    unavailable=[]
    units=0
    started=time.monotonic()
    with (out/"functions.jsonl").open("w") as reports:
        for label,unit,before in subjects(corpus,args.baseline.resolve() if args.baseline else None,args.pairs,args.binary.resolve()):
            units+=1
            if unit is None or (args.pairs and before is None):
                unavailable.append(str(label))
                if unit is None:
                    continue
            destination=out/"units"/label.with_suffix(".jsonl")
            destination.parent.mkdir(parents=True,exist_ok=True)
            command=[str(args.binary.resolve()),"--input",str(unit),"--output",str(destination)]
            if before:command += ["--original",str(before)]
            print(json.dumps(dict(input=str(unit),original=str(before) if before else None)),flush=True)
            begin=time.monotonic()
            observed=unit.stat()
            result=subprocess.run(command,capture_output=True,text=True)
            destination.with_suffix(".log").write_text(result.stderr)
            if result.returncode:
                failure=dict(input=str(unit),returncode=result.returncode,stderr=result.stderr)
                failures.append(failure)
                print(json.dumps(failure),flush=True)
                continue
            for line in destination.read_text().splitlines():
                row=json.loads(line)
                row["unit"]=str(label)
                row["input"]=str(unit)
                row["original"]=str(before) if before else None
                row["input_observed"]=dict(size=observed.st_size,mtime_ns=observed.st_mtime_ns)
                current=unit.stat()
                row["input_changed_during_read"]=(current.st_size,current.st_mtime_ns)!=(observed.st_size,observed.st_mtime_ns)
                reports.write(json.dumps(row,sort_keys=True)+"\n")
                counters["function_rows"]+=1
                for check in CHECKS:
                    counters[check+":"+row[check]["status"]]+=1
                counters["relative_effects:"+row["relative_effects"]["reason"]]+=1
            print(json.dumps(dict(completed=str(label),seconds=time.monotonic()-begin)),flush=True)
    revision=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    summary=dict(revision=revision,corpus=str(corpus),units=units,unavailable=unavailable,failures=failures,
                 counts=dict(counters),seconds=time.monotonic()-started,
                 max_child_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                 scope="source-IR diagnostic rows; not pipeline coverage or kernel admission")
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))
    return bool(failures)

if __name__=="__main__":
    raise SystemExit(main())
