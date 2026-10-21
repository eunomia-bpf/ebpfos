#!/usr/bin/env python3
"""Rerun WK's clean-native scalar, witnessed-call and application evaluations."""
import argparse,gzip,json,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path);p.add_argument('--refresh-compiler',action='store_true',help='build and freeze current passes before the evaluation stages')
 p.add_argument('--jobs',type=int,default=8);p.add_argument('--dry-run',action='store_true')
 p.add_argument('--keep-going',action='store_true',help='attempt every stage after a refusal; retain failures and return nonzero after the last stage')
 a=p.parse_args();compiler=a.compiler
 if a.refresh_compiler and compiler is not None:p.error('choose --compiler or --refresh-compiler')
 if a.refresh_compiler:compiler=a.out.resolve()/'compiler'
 if compiler is None:
  snapshots=[]
  for entry in(ROOT/'results').glob('wk-????????T??????Z/identity.json.gz'):
   record=json.loads(gzip.decompress(entry.read_bytes()))
   if not record.get('kernel_build')and not record.get('native_set'):snapshots.append(entry.parent.name.removeprefix('wk-'))
  compiler=ROOT/'.build/wk-whole-kernel'/max(snapshots)
 steps=[('scalars','hook-free-scalars-20261020'),('witnessed','witnessed-pure-20261020'),('witnessed-memory','witnessed-memory-20261020'),('witnessed-signal','witnessed-signal-20261020'),('witnessed-writes','witnessed-writes-20261020'),('witnessed-void','witnessed-void-20261020'),('witnessed-replacement','witnessed-replacement-20261020'),('application','openssl-batch-20261020'),('streaming','openssl-stream-20261020'),('size-curve','openssl-size-curve-20261020'),('search','sha-no-unroll-20261020'),('policy-search','sha-policy-search-20261020'),('owned-specialization','sha-owned-specialization-20261020'),('owned-inline','sha-owned-inline-20261020'),('backend-search','sha-backend-search-20261020'),('openssl-inline','openssl-inline-20261020')]
 steps.insert(7,('witnessed-scale','witnessed-scale-20261020'))
 steps.append(('agent-sha-cost','agent-sha-cost-20261020'))
 steps.append(('native-baselines','native-baselines-20261020'))
 steps.append(('agent-native-future','agent-native-future-20261020'))
 steps.append(('witnessed-constants','witnessed-constants-20261020'))
 steps.append(('witnessed-sparse','witnessed-sparse-20261020'))
 steps.append(('git-crc-agent','git-crc-agent-20261020'))
 steps.append(('git-crc-scale','git-crc-scale-20261020'))
 steps.append(('git-crc-large-agent','git-crc-large-agent-20261020'))
 steps.append(('git-crc-calls','git-crc-calls-20261020'))
 steps.append(('witnessed-tnum','witnessed-tnum-20261020'))
 steps.append(('witnessed-tnum-paired','witnessed-tnum-paired-20261020'))
 steps.append(('git-crc-latest-agent','git-crc-latest-agent-20261020'))
 steps.append(('witnessed-tnum-clock','witnessed-tnum-clock-20261020'))
 steps.append(('witnessed-tnum-outer','witnessed-tnum-outer-20261020'))
 steps.append(('witnessed-tables','witnessed-tables-20261020'))
 steps.append(('witnessed-baud','witnessed-baud-20261020'))
 steps.append(('git-crc-source-pack','git-crc-source-pack-20261020'))
 steps.append(('witnessed-map','witnessed-map-20261020'))
 steps.append(('sha-compiler-refresh','sha-compiler-refresh-20261020'))
 steps.append(('openssl-paired','openssl-paired-20261020'))
 steps.append(('witnessed-paired-scale','witnessed-paired-scale-20261020'))
 steps.append(('witnessed-paired-memory','witnessed-paired-memory-20261020'))
 steps.append(('git-crc-reuse','git-crc-reuse-20261021'))
 steps.append(('git-crc-resident','git-crc-resident-20261021'))
 steps.append(('witnessed-leaf-refresh','witnessed-leaf-refresh-20261021'))
 steps.append(('witnessed-untimed-scale','witnessed-untimed-scale-20261021'))
 steps.append(('witnessed-untimed-pure','witnessed-untimed-pure-20261021'))
 steps.append(('witnessed-request-windows','witnessed-request-windows-20261021'))
 steps.append(('git-crc-amortization','git-crc-amortization-20261021'))
 steps.append(('git-crc-balanced','git-crc-balanced-20261021'))
 steps.append(('witnessed-sparse-writes','witnessed-sparse-writes-20261021'))
 steps.append(('witnessed-linked-bodies','witnessed-linked-bodies-20261021'))
 steps.append(('witnessed-linked-cohort','witnessed-linked-cohort-20261021'))
 steps.append(('witnessed-linked-frontier','witnessed-linked-frontier-20261021'))
 steps.append(('witnessed-compiler-refresh','witnessed-compiler-refresh-20261021'))
 steps.append(('openssl-compiler-refresh','openssl-compiler-refresh-20261021'))
 steps.append(('witnessed-window-refresh','witnessed-window-refresh-20261021'))
 steps.append(('git-crc-resident-refresh','git-crc-resident-refresh-20261021'))
 steps.append(('git-crc-source-balanced','git-crc-source-balanced-20261021'))
 steps.append(('witnessed-required-object','witnessed-required-object-refresh-20261021'))
 steps.append(('git-crc-source-resident','git-crc-source-resident-20261021'))
 steps.append(('git-crc-concurrent','git-crc-concurrent-20261021'))
 steps.append(('git-crc-eight','git-crc-eight-20261021'))
 steps.append(('git-crc-heldout','git-crc-heldout-20261021'))
 steps.append(('rq2-intake','rq2-intake-20261021'))
 commands=[]
 if a.refresh_compiler:commands.append(('compiler',[sys.executable,str(HERE/'snapshot-compiler.py'),'--out',str(compiler),'--jobs',str(a.jobs)]))
 for label,folder in steps:
  command=[sys.executable,str(HERE/folder/'run.py'),'--out',str(a.out.resolve()/label)]
  if label == 'rq2-intake':pass
  elif label == 'git-crc-heldout':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-eight':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-concurrent':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-source-resident':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--uniform-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-source-balanced':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-resident-refresh':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent')]
  elif label == 'witnessed-window-refresh':command+=['--source-run',str(a.out.resolve()/'witnessed-compiler-refresh')]
  elif label == 'openssl-compiler-refresh':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-compiler-refresh':command+=['--compiler',str(compiler.resolve()),'--jobs',str(a.jobs)]
  elif label == 'witnessed-linked-frontier':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-linked-cohort':command+=['--compiler',str(compiler.resolve()),'--jobs',str(a.jobs),'--pure-run',str(a.out.resolve()/'witnessed-untimed-pure'),'--scale-run',str(a.out.resolve()/'witnessed-untimed-scale'),'--leaf-run',str(a.out.resolve()/'witnessed-leaf-refresh')]
  elif label == 'witnessed-linked-bodies':command+=['--compiler',str(compiler.resolve()),'--prior-run',str(a.out.resolve()/'witnessed-sparse-writes'),'--compose-ir']
  elif label == 'witnessed-request-windows':command+=['--pure-run',str(a.out.resolve()/'witnessed-untimed-pure'),'--scale-run',str(a.out.resolve()/'witnessed-untimed-scale'),'--leaf-run',str(a.out.resolve()/'witnessed-leaf-refresh')]
  elif label == 'witnessed-sparse-writes':command+=['--compiler',str(compiler.resolve())]
  elif label == 'git-crc-balanced':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident')]
  elif label == 'git-crc-amortization':command+=['--source-run',str(a.out.resolve()/'git-crc-resident')]
  elif label == 'witnessed-untimed-pure':command+=['--compiler',str(compiler.resolve()),'--leaf-run',str(a.out.resolve()/'witnessed-leaf-refresh'),'--scale-run',str(a.out.resolve()/'witnessed-untimed-scale')]
  elif label in ('witnessed-leaf-refresh','witnessed-untimed-scale'):command+=['--compiler',str(compiler.resolve())]
  elif label in ('git-crc-reuse','git-crc-resident'):command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'witnessed-paired-memory':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'witnessed-scale/memory')]
  elif label == 'witnessed-paired-scale':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'witnessed-tables/scale')]
  elif label == 'openssl-paired':command+=['--source-run',str(a.out.resolve()/'sha-compiler-refresh/build')]
  elif label == 'sha-compiler-refresh':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-map':command+=['--compiler',str(compiler.resolve()),'--selected-run',str(a.out.resolve()/'witnessed'),'--frontiers']
  elif label == 'git-crc-source-pack':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent')]
  elif label == 'witnessed-tnum-clock':command+=['--source-run',str(a.out.resolve()/'witnessed-tnum'),'--hpet-run',str(a.out.resolve()/'witnessed-tnum-paired')]
  elif label == 'witnessed-tnum-outer':command+=['--source-run',str(a.out.resolve()/'witnessed-tnum'),'--clock-run',str(a.out.resolve()/'witnessed-tnum-clock')]
  elif label == 'witnessed-tnum-paired':command+=['--source-run',str(a.out.resolve()/'witnessed-tnum')]
  elif label == 'git-crc-latest-agent':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-agent'),'--reference-run',str(a.out.resolve()/'git-crc-large-agent')]
  elif label == 'git-crc-calls':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-agent')]
  elif label == 'git-crc-large-agent':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-agent'),'--profile-run',str(a.out.resolve()/'git-crc-scale')]
  elif label == 'git-crc-scale':command+=['--source-run',str(a.out.resolve()/'git-crc-agent')]
  elif label in ('witnessed-constants','witnessed-sparse','witnessed-tnum','witnessed-tables','witnessed-baud'):command+=['--compiler',str(compiler.resolve()),'--selected-run',str(a.out.resolve()/'witnessed'),'--jobs',str(a.jobs)]
  elif label == 'agent-native-future':command+=['--source-run',str(a.out.resolve()/'application'),'--candidate-run',str(a.out.resolve()/'owned-inline'),'--search-run',str(a.out.resolve()/'agent-sha-cost')]
  elif label == 'native-baselines':command+=['--source-run',str(a.out.resolve()/'agent-sha-cost')]
  elif label == 'agent-sha-cost':command+=['--compiler',str(compiler.resolve()),'--jobs',str(min(a.jobs,4)),'--source-run',str(a.out.resolve()/'application'),'--fallback-run',str(a.out.resolve()/'owned-inline')]
  elif label == 'witnessed-scale':
   command+=['--compiler',str(compiler.resolve()),'--jobs',str(a.jobs)]
   for cohort,source in [('pure','witnessed'),('memory','witnessed-memory'),('signal','witnessed-signal'),('writes','witnessed-writes'),('void','witnessed-void')]:command+=['--'+cohort+'-run',str(a.out.resolve()/source)]
  elif label == 'backend-search':command+=['--source-run',str(a.out.resolve()/'owned-inline'),'--jobs',str(min(a.jobs,6))]
  elif label == 'openssl-inline':command+=['--source-run',str(a.out.resolve()/'application'),'--candidate-run',str(a.out.resolve()/'owned-inline')]
  elif label == 'witnessed-replacement':
   for cohort,source in [('pure','witnessed'),('memory','witnessed-memory'),('signal','witnessed-signal')]:command+=['--'+cohort+'-run',str(a.out.resolve()/source)]
  elif label in ('streaming','size-curve'):command+=['--source-run',str(a.out.resolve()/'application')]
  else:command+=['--compiler',str(compiler.resolve())]
  if label in ('witnessed-memory','witnessed-signal','witnessed-writes','witnessed-void'):command+=['--selected-run',str(a.out.resolve()/'witnessed')]
  if label in ('search','policy-search','owned-specialization','owned-inline'):command+=['--source-run',str(a.out.resolve()/'application')]
  if label in ('scalars','witnessed','witnessed-memory','witnessed-signal','witnessed-writes','witnessed-void'):command+=['--jobs',str(a.jobs)]
  commands.append((label,command))
 if a.dry_run:
  print(json.dumps(dict(compiler=str(compiler),commands=commands),indent=2));return
 out=a.out.resolve();out.mkdir(parents=True);receipts=[]
 # Keep studies sequential so their timed guest windows do not compete.
 for label,command in commands:
  print(label+' starting',flush=True);started=time.monotonic();log=out/(label+'.log')
  with log.open('wb')as stream:result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT,cwd=ROOT)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(log.read_bytes()));log.unlink()
  receipts.append(dict(study=label,command=command,returncode=result.returncode,seconds=time.monotonic()-started))
  (out/'orchestration.json.gz').write_bytes(gzip.compress(json.dumps(receipts,indent=2).encode()))
  if result.returncode:
   print(label+' failed; see '+str(out/(label+'.log.gz')),flush=True)
   if not a.keep_going:raise SystemExit(1)
  else:print(label+' complete',flush=True)
 if any(r['returncode']for r in receipts):raise SystemExit(1)
if __name__=='__main__':main()
