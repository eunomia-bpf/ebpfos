#!/usr/bin/env python3
"""Attribute the existing whole-set cold refusal without publishing an entry."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/scheduler-bulk-bindings-current.json'
P=ROOT/'.build/p-native-binding-bulk-20261014/string-contracts/entry-intake/slot-coalesce/binding-frontier'
def prepare():
 s=json.loads(STATE.read_text());w=Path(s['build'])/'cold-entries';raw=Path(s['raw']);w.mkdir()
 items={'controller':P/'runtime/controller','component.o':P/'component/component.o','fields.tsv':P/'component/fields.tsv','manager.o':P/'runtime/function_entries.bpf.o','observer.o':P/'runtime/function_entries_observe.bpf.o'}
 identities=[]
 for n,p in items.items():
  target=w/n;shutil.copyfile(p,target);identities.append(dict(role=n,source=str(p.relative_to(ROOT)),bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
 rows=json.loads((P/'component/entry-sites.json').read_text())['entries'];assert len(rows)==18
 for i,r in enumerate(rows):(w/('plan-'+str(i)+'.json')).write_text(json.dumps(dict(entries=[r])))
 (w/'plans.json').write_text(json.dumps(rows))
 with(HERE/'cold-inputs.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=list(identities[0]),lineterminator='\n');q.writeheader();q.writerows(identities)
 with(HERE/'analysis.md').open('a')as f:f.write('\nA separate same-image cold-attribution guest is prepared for the18 existing P entry sites. Each submits a one-member unpublished journal through the unchanged common controller in `prepare` mode,and closes successful journals. This distinguishes one blocking member from an unsupported complete set;no entry switches or source workload executions occur in this diagnostic. The two real component copies load afresh for each actual attachment target. [Retained small derived inputs](cold-inputs.csv);output will be under this raw run\'s `cold-entries/`. Results are pending;no linked-name or execution credit.\n')
def run():
 s=json.loads(STATE.read_text());w=Path(s['build'])/'cold-entries';raw=Path(s['raw']);rows=json.loads((w/'plans.json').read_text());sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'archive/experiments/rt-live'));from component_run import guest
 files={n:w/n for n in ['controller','component.o','fields.tsv','manager.o','observer.o']};files.update({'plan-'+str(i)+'.json':w/('plan-'+str(i)+'.json')for i in range(len(rows))})
 launch=''
 for i in range(len(rows)):
  launch+=f'/controller /component.o /fields.tsv /plan-{i}.json /manager.o /observer.o prepare > /output/controller-{i}.log 2>&1\necho $? > /output/controller-{i}.rc\n/bin/busybox mkdir /output/entry-{i}\n'
  for n in ['journal.csv','first.json','second.json','manager.json','first.verifier','second.verifier','manager.verifier','exports.csv','first.xlated','second.xlated','first.jited','second.jited','field-authority.csv']:
   launch+=f'if [ -f /output/{n} ]; then /bin/busybox mv /output/{n} /output/entry-{i}/{n}; fi\n'
 guest(w/'guest',raw,P/'c-abi/image/arch/x86/boot/bzImage',files,launch,'cold-entries',memory_mib=4096,timeout_seconds=900,retire_staging=True)
 print('cold guest exported; no entries published')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');a=p.parse_args();prepare()if a.prepare else run()
