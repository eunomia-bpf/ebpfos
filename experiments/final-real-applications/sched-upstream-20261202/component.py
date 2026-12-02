"""Send the complete adapted fair translation unit through the existing producer."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--package-only',action='store_true')
    a=p.parse_args()
    cfg=json.loads((HERE/'config.json').read_text())
    tree=Path(cfg['tree']);out=Path(cfg['component_raw']);out.mkdir(parents=True,exist_ok=True)
    names=cfg['functions']
    cmd=[sys.executable,str(ROOT/'tools/eval/composition/source.py'),
         '--tree',str(tree),'--out',str(out),'--source','kernel/sched/fair.c',
         '--recipe','kernel/sched/.fair.o.cmd','--source-patch',str(HERE/'upstream-fair.patch'),
         '--function',names[0]]
    for name in names[1:]:cmd+=['--also-function',name]
    for name in cfg['entries']:cmd+=['--entry-function',name]
    if a.dry_run:cmd+=['--dry-run']
    (out/'invocation.json').write_text(json.dumps(cmd,indent=2)+'\n')
    log=out/('dry-run.json' if a.dry_run else 'producer.log')
    if a.package_only:
        q=subprocess.CompletedProcess(cmd,0)
    else:
        with log.open('w') as f:
            q=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
    print(json.dumps(dict(stage='package metadata' if a.package_only else 'producer',dry_run=a.dry_run,returncode=q.returncode,
                         requested_definitions=len(names),requested_entries=len(cfg['entries']),log=str(log))),flush=True)
    q.check_returncode()
    if a.dry_run:return
    from runtime.link.live_entries import require_live_entries
    package=out/'package';entries=json.loads((out/'bound/entries.json').read_text())
    (package/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    targets=sorted({e['target'] for e in entries if e.get('text_target',True)})
    require_live_entries(targets,tree/'inputs/native.vmlinux',tree/'inputs/linked-ir.opt.yaml')
    rows=(package/'operations.tsv').read_text().splitlines()
    result=dict(package=str(package),entries=len(entries),text_targets=len(targets),
                operations=len(rows),missing_requested_entries=sorted(set(cfg['entries'])-{e['target'] for e in entries}),requested_tiers=dict(Counter(e.get('tier','unrecorded') for e in entries)),
                live_entries_refused=0,functions=sorted({e['function'] for e in entries}))
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
