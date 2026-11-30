#!/usr/bin/env python3
"""Use the retained native trace to select twenty functions, not a whole batch."""
import csv,gzip,importlib.util,json,sys
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'tools/jobs/__init__.py').is_file())
HERE=Path(__file__).resolve().parent
def main():
 # Forward the same --compiler, --inventory, --boundaries, --out options to
 # the already-published bounded compiler/load diagnostic.
 argv=sys.argv[1:]
 out=Path(argv[argv.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
 profile=ROOT.parent/'canonical/20261006-2d3e88d9f/canonical-executed.tsv'
 with profile.open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
 chosen=sorted(rows,key=lambda r:int(r['events']),reverse=True)[:20]
 with gzip.open(out/'native-profile-selection.json.gz','wt') as f:
  json.dump(dict(source=str(profile),scope='twenty most frequent entries in retained canonical native trace; no new profiling run',functions=chosen),f,indent=2)
 spec=importlib.util.spec_from_file_location('core_probe',HERE / '../../native-abi/core-verifier-size/run.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.NAMES=[r['function'] for r in chosen]
 module.main()
 with gzip.open(out/'rows.json.gz','rt') as f:measured=json.load(f)
 if {r['function'] for r in measured}!={r['function'] for r in chosen}:
  raise RuntimeError('selected trace names absent from the matching compiler inventory')
 print(json.dumps(dict(selected=len(chosen),compiled=sum(r['compiled'] for r in measured),
                       complete_loads=sum(r.get('rc')==0 for r in measured),
                       independently_admitted=sum(r.get('own_body_verdict')=='admitted' for r in measured),
                       executed_functions=0),indent=2))
if __name__=='__main__':main()
