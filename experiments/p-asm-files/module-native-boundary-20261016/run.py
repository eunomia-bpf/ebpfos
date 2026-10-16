#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Selected native-boundary source replay; no codegen/admission batch or guest."""
import argparse,csv,gzip,json,os,subprocess,sys,collections
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for name in ['work','raw','source','previous','current','catalog','baseline','image','inline','plugin']:
 p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();root=Path(__file__).resolve().parents[3];w=a.work.resolve();w.mkdir(parents=True,exist_ok=True);raw=a.raw.resolve();raw.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root/'experiments/wk-busybox-open'));import scoped
commands=[]
def run(label,args,env=None):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=r.returncode));(raw/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(raw/'replay-commands.json.gz').write_bytes(gzip.compress(json.dumps(commands,indent=2).encode()));r.check_returncode();return r.stdout
old=list(csv.DictReader(a.previous.open()));current=list(csv.DictReader(a.current.open()));cause='outside module function lacks a checked native binding'
selected={r['function'] for r in old if cause in r['cause']}|{r['function'] for r in current if cause in r['cause']};roots={r['function'] for r in current};data=json.load(gzip.open(a.catalog,'rt'));base=json.load(gzip.open(a.baseline,'rt'));allowed={r['arguments'][1] for r in base['entries']}
(w/'names').write_text('\n'.join(sorted(selected))+'\n')
run('extract',['llvm-extract-18',*['--func='+n for n in sorted(selected)],a.source,'-o',w/'input.bc'])
flags=run('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--libs','all','--system-libs']).decode().split()
run('inventory-build',['clang++-18','-O1','-I'+str(root),Path(__file__).with_name('calls.cpp'),*flags,'-o',w/'calls'])
results={}
for arm,module_mode in [('before',False),('after',True)]:
 scoped.preparation_boundary(data,w/(arm+'.def'),roots,set(),allowed,module_mode=module_mode)
 env={**os.environ,'EBPFOS_TYPE_BTF':str(a.image.resolve()),'EBPFOS_TYPE_MODE':'object','EBPFOS_NATIVE_SET':str(w/(arm+'.def')),'EBPFOS_NATIVE_INLINE_IR':str(a.inline.resolve())}
 receipt=run(arm,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes='+('ebpfos-native-preparation' if module_mode else 'ebpfos-native-set')+',verify',w/'input.bc','-o',w/(arm+'.bc')],env)
 if b'"native_entries"' not in receipt:raise RuntimeError('selected native import did not produce its binding receipt')
 results[arm]={r['function']:r for r in map(json.loads,run(arm+'-calls',[w/'calls',w/(arm+'.bc'),w/'names']).decode().splitlines())}
rows=[]
for name in sorted(selected):
 before=collections.Counter(results['before'][name]['checked']);after=collections.Counter(results['after'][name]['checked']);added=after-before;lost=before-after
 rows.append(dict(function=name,before_calls=sum(before.values()),after_calls=sum(after.values()),added=sum(added.values()),lost=sum(lost.values()),added_targets=';'.join(sorted(added)),remaining_targets=';'.join(sorted(set(results['after'][name]['remaining'])))))
with (w/'functions.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
print(json.dumps(dict(roots=len(rows),advanced_boundaries=sum(r['added']>0 for r in rows),added_checked_calls=sum(r['added'] for r in rows),lost_checked_calls=sum(r['lost'] for r in rows),admission='not measured')))
