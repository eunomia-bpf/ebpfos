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
 steps.append(('git-crc-concurrent-tails','git-crc-concurrent-tails-20261021'))
 steps.append(('git-crc-eight','git-crc-eight-20261021'))
 steps.append(('git-crc-heldout','git-crc-heldout-20261021'))
 steps.append(('rq2-intake','rq2-intake-20261021'))
 steps.append(('git-crc-paired-steps','git-crc-paired-steps-20261021'))
 steps.append(('witnessed-attach-check','witnessed-attach-check-20261021'))
 steps.append(('witnessed-normalized-time','witnessed-normalized-time-20261021'))
 steps.append(('witnessed-chacha','witnessed-chacha-20261022'))
 steps.append(('witnessed-readonly','witnessed-readonly-20261022'))
 steps.append(('witnessed-sched-graph','witnessed-sched-graph-20261021'))
 steps.append(('git-crc-source-heldout','git-crc-source-heldout-20261021'))
 steps.append(('git-crc-word-pairs','git-crc-word-pairs-20261021'))
 steps.append(('git-crc-size','git-crc-size-20261021'))
 steps.append(('witnessed-request-scale','witnessed-request-scale-20261021'))
 steps.append(('witnessed-clock-scale','witnessed-clock-scale-20261021'))
 steps.append(('witnessed-tsc-cohort','witnessed-tsc-cohort-20261021'))
 steps.append(('git-crc-delta-heldout','git-crc-delta-heldout-20261021'))
 steps.append(('git-crc-delta-concurrent','git-crc-delta-concurrent-20261021'))
 steps.append(('witnessed-concurrent','witnessed-concurrent-20261021'))
 steps.append(('git-crc-four-steps','git-crc-four-steps-20261021'))
 steps.append(('git-crc-conditional-reuse','git-crc-conditional-reuse-20261021'))
 steps.append(('witnessed-amortization-frontier','witnessed-amortization-frontier-20261021'))
 steps.append(('witnessed-concurrent-batches','witnessed-concurrent-batches-20261021'))
 steps.append(('git-crc-pointer-loop','git-crc-pointer-loop-20261021'))
 steps.append(('git-crc-parallel-blocks','git-crc-parallel-blocks-20261021'))
 steps.append(('witnessed-inode-flags','witnessed-inode-flags-20261021'))
 steps.append(('witnessed-vm-stat','witnessed-vm-stat-20261021'))
 steps.append(('witnessed-vm-scale','witnessed-vm-scale-20261021'))
 steps.append(('witnessed-inode-scale','witnessed-inode-scale-20261021'))
 steps.append(('witnessed-stateful-concurrent','witnessed-stateful-concurrent-20261021'))
 steps.append(('witnessed-anon-merge','witnessed-anon-merge-20261021'))
 steps.append(('witnessed-anon-scale','witnessed-anon-scale-20261021'))
 steps.append(('witnessed-anon-concurrent','witnessed-anon-concurrent-20261021'))
 steps.append(('git-crc-fresh-reuse','git-crc-fresh-reuse-20261021'))
 steps.append(('witnessed-name-to-int','witnessed-name-to-int-20261021'))
 steps.append(('witnessed-name-scale','witnessed-name-scale-20261021'))
 steps.append(('witnessed-name-concurrent','witnessed-name-concurrent-20261021'))
 steps.append(('git-crc-fresh-delta','git-crc-fresh-delta-20261021'))
 steps.append(('git-crc-matched-delta','git-crc-matched-delta-20261021'))
 steps.append(('witnessed-vm-tsc','witnessed-vm-tsc-20261021'))
 steps.append(('git-crc-mixed-concurrent','git-crc-mixed-concurrent-20261021'))
 steps.append(('git-crc-mixed-scale','git-crc-mixed-scale-20261021'))
 steps.append(('git-crc-cpu-scale','git-crc-cpu-scale-20261022'))
 steps.append(('git-crc-matched-cpu','git-crc-matched-cpu-20261022'))
 steps.append(('git-crc-overhead-frontier','git-crc-overhead-frontier-20261021'))
 steps.append(('git-crc-mixed-reuse','git-crc-mixed-reuse-20261021'))
 steps.append(('git-crc-eight-reuse','git-crc-eight-reuse-20261021'))
 steps.append(('git-crc-large-eight','git-crc-large-eight-20261022'))
 steps.append(('git-crc-long-reuse','git-crc-long-reuse-20261022'))
 steps.append(('git-crc-sixteen-reuse','git-crc-sixteen-reuse-20261022'))
 steps.append(('git-crc-rollout-budget','git-crc-rollout-budget-20261022'))
 steps.append(('git-crc-eight-budget','git-crc-eight-budget-20261022'))
 steps.append(('git-crc-source-deployment','git-crc-source-deployment-20261022'))
 steps.append(('git-crc-uniform-deployment','git-crc-uniform-deployment-20261022'))
 steps.append(('git-crc-observed-payback','git-crc-observed-payback-20261022'))
 steps.append(('witnessed-fault-space','witnessed-fault-space-20261021'))
 steps.append(('witnessed-fault-concurrent','witnessed-fault-concurrent-20261021'))
 steps.append(('witnessed-fault-scale','witnessed-fault-scale-20261021'))
 steps.append(('witnessed-scale-cohort','witnessed-scale-cohort-20261022'))
 steps.append(('witnessed-scale-contrasts','witnessed-scale-contrasts-20261022'))
 steps.append(('git-crc-cost-attribution','git-crc-cost-attribution-20261021'))
 steps.append(('git-crc-cost-forecast','git-crc-cost-forecast-20261022'))
 steps.append(('git-crc-episode-ledger','git-crc-episode-ledger-20261022'))
 steps.append(('agent-trial-accounting','agent-trial-accounting-20261022'))
 steps.append(('caller-density','caller-density-20261022'))
 steps.append(('witnessed-large-call-scale','witnessed-large-call-scale-20261022'))
 steps.append(('witnessed-cpu-scale','witnessed-cpu-scale-20261022'))
 steps.append(('witnessed-single-call','witnessed-single-call-20261022'))
 steps.append(('witnessed-scale-overview','witnessed-scale-overview-20261022'))
 steps.append(('git-crc-large-matched','git-crc-large-matched-20261022'))
 steps.append(('git-crc-input-cost','git-crc-input-cost-20261022'))
 steps.append(('witnessed-short-batch','witnessed-short-batch-20261022'))
 steps.append(('witnessed-zero-sensitivity','witnessed-zero-sensitivity-20261022'))
 steps.append(('git-crc-live-agent','git-crc-live-agent-20261022'))
 steps.append(('git-crc-live-source','git-crc-live-source-20261022'))
 steps.append(('witnessed-rr-refresh','witnessed-rr-refresh-20261022'))
 steps.append(('witnessed-counter-state','witnessed-counter-state-20261022'))
 steps.append(('witnessed-cpu-contrasts','witnessed-cpu-contrasts-20261022'))
 steps.append(('openssl-cpu-scale','openssl-cpu-scale-20261022'))
 steps.append(('openssl-sequential-scale','openssl-sequential-scale-20261022'))
 steps.append(('application-matched-scaling','application-matched-scaling-20261022'))
 steps.append(('matched-cpu-excess','matched-cpu-excess-20261022'))
 steps.append(('sha-prefix-budget','sha-prefix-budget-20261022'))
 steps.append(('openssl-control-scale','openssl-control-scale-20261022'))
 steps.append(('openssl-live-agent','openssl-live-agent-20261022'))
 steps.append(('sha-trial-accounting','sha-trial-accounting-20261022'))
 steps.append(('openssl-small-live','openssl-small-live-20261022'))
 steps.append(('openssl-small-reuse','openssl-small-reuse-20261022'))
 steps.append(('sha-live-series','sha-live-series-20261022'))
 steps.append(('witnessed-pid-dentry','witnessed-pid-dentry-20261022'))
 steps.append(('openssl-mid-reuse','openssl-mid-reuse-20261022'))
 steps.append(('sha-four-case','sha-four-case-20261022'))
 steps.append(('witnessed-child-wait','witnessed-child-wait-20261022'))
 steps.append(('witnessed-nofault','witnessed-nofault-20261022'))
 steps.append(('witnessed-small-populations','witnessed-small-populations-20261022'))
 steps.append(('witnessed-low-populations','witnessed-low-populations-20261022'))
 steps.append(('openssl-native-controls','openssl-native-controls-20261022'))
 steps.append(('openssl-threshold-reuse','openssl-threshold-reuse-20261022'))
 steps.append(('witnessed-joint-populations','witnessed-joint-populations-20261022'))
 steps.append(('witnessed-paired-bursts','witnessed-paired-bursts-20261022'))
 steps.append(('openssl-live-density','openssl-live-density-20261022'))
 steps.append(('evaluation-summary','evaluation-summary-20261022'))
 steps.append(('git-crc-live-heldout','git-crc-live-heldout-20261022'))
 steps.append(('git-crc-heldout-native','git-crc-heldout-native-20261023'))
 steps.append(('git-crc-heldout-scaling','git-crc-heldout-scaling-20261023'))
 steps.append(('openssl-budget-screen','openssl-budget-screen-20261023'))
 steps.append(('openssl-screen-costs','openssl-screen-costs-20261023'))
 steps.append(('witnessed-dense-callers','witnessed-dense-callers-20261023'))
 steps.append(('git-crc-dense-native','git-crc-dense-native-20261023'))
 steps.append(('git-crc-agent32','git-crc-agent32-20261023'))
 steps.append(('git-crc-agent16','git-crc-agent16-20261023'))
 steps.append(('git-crc-agent16-reverse','git-crc-agent16-reverse-20261023'))
 steps.append(('git-crc-full-native','git-crc-full-native-20261023'))
 steps.append(('witnessed-all32','witnessed-all32-20261023'))
 steps.append(('git-crc-payback','git-crc-payback-20261023'))
 steps.append(('git-crc-agent8','git-crc-agent8-20261023'))
 steps.append(('git-crc-agent8-reverse','git-crc-agent8-reverse-20261023'))
 steps.append(('git-crc-counterfree-native','git-crc-counterfree-native-20261023'))
 steps.append(('git-crc-interleaved-wall','git-crc-interleaved-wall-20261023'))
 steps.append(('git-crc-agent8-fresh','git-crc-agent8-fresh-20261023'))
 steps.append(('git-crc-fresh-native','git-crc-fresh-native-20261023'))
 steps.append(('git-crc-fresh-native-reverse','git-crc-fresh-native-reverse-20261023'))
 steps.append(('openssl-dense-callers','openssl-dense-callers-20261023'))
 steps.append(('witnessed-pcpu-block','witnessed-pcpu-block-20261023'))
 steps.append(('evaluation-current','evaluation-current-20261023'))
 steps.append(('rq2-handoff-check','overhead/scale-locks-refresh'))
 steps.append(('rq2-current','rq2-current-20261021'))
 steps.append(('witnessed-request-frontier','witnessed-request-frontier-20261021'))
 steps.append(('witnessed-concurrent-frontier','witnessed-concurrent-frontier-20261021'))
 commands=[]
 if a.refresh_compiler:commands.append(('compiler',[sys.executable,str(HERE/'snapshot-compiler.py'),'--out',str(compiler),'--jobs',str(a.jobs)]))
 for label,folder in steps:
  command=[sys.executable,str(HERE/folder/'run.py'),'--out',str(a.out.resolve()/label)]
  if label in ['witnessed-pcpu-block','openssl-dense-callers','git-crc-fresh-native-reverse','git-crc-fresh-native','git-crc-agent8-fresh','git-crc-interleaved-wall','git-crc-counterfree-native','git-crc-agent8-reverse','git-crc-agent8','witnessed-all32','git-crc-full-native','git-crc-agent16-reverse','git-crc-agent16','git-crc-agent32','git-crc-dense-native','witnessed-dense-callers','openssl-budget-screen','git-crc-heldout-native','openssl-live-agent','openssl-small-live','openssl-small-reuse','openssl-mid-reuse','openssl-threshold-reuse','witnessed-joint-populations','witnessed-paired-bursts','openssl-live-density','git-crc-live-heldout']:command[1]=str(HERE/folder/'supervise.py')
  if label == 'rq2-handoff-check':command=[sys.executable,str(HERE/folder/'recheck.py'),'--out',str(a.out.resolve()/label)]
  if label == 'witnessed-inode-scale':command+=['--source-run',str(a.out.resolve()/'witnessed-inode-flags'),'--relocate-inactive-builds']
  elif label == 'witnessed-anon-scale':command+=['--source-run',str(a.out.resolve()/'witnessed-anon-merge')]
  elif label == 'witnessed-vm-scale':command+=['--source-run',str(a.out.resolve()/'witnessed-vm-stat')]
  elif label == 'witnessed-vm-tsc':command+=['--source-run',str(a.out.resolve()/'witnessed-vm-stat')]
  elif label == 'witnessed-vm-stat':command+=['--compiler',str(compiler.resolve()),'--relocate-idle-build-tools']
  elif label in ['witnessed-scale-cohort','witnessed-large-call-scale','witnessed-cpu-scale']:
   command+=['--catalog-run',str(a.out.resolve()/'witnessed-tsc-cohort')]
   for option,stage in [('inode','witnessed-inode-flags'),('vm','witnessed-vm-stat'),('anon','witnessed-anon-merge'),('name','witnessed-name-to-int'),('fault','witnessed-fault-space')]:command+=['--'+option+'-run',str(a.out.resolve()/stage)]
  elif label == 'witnessed-scale-contrasts':command+=['--source-run',str(a.out.resolve()/'witnessed-scale-cohort')]
  elif label == 'witnessed-fault-scale':command+=['--source-run',str(a.out.resolve()/'witnessed-fault-space')]
  elif label == 'witnessed-fault-concurrent':command+=['--source-run',str(a.out.resolve()/'witnessed-fault-space')]
  elif label == 'witnessed-fault-space':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-inode-flags':command+=['--compiler',str(compiler.resolve())]
  elif label in ['git-crc-pointer-loop','git-crc-parallel-blocks']:command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-concurrent-tails':command+=['--source-run',str(a.out.resolve()/'git-crc-concurrent')]
  elif label == 'witnessed-concurrent-batches':command+=['--source-run',str(a.out.resolve()/'witnessed-concurrent')]
  elif label == 'witnessed-amortization-frontier':command+=['--source-run',str(a.out.resolve()/'witnessed-tsc-cohort')]
  elif label == 'git-crc-conditional-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--future-fixtures',str(a.out.resolve()/'git-crc-heldout/fixtures')]
  elif label == 'git-crc-four-steps':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'witnessed-concurrent':command+=['--catalog-run',str(a.out.resolve()/'witnessed-tsc-cohort')]
  elif label == 'git-crc-delta-concurrent':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-delta-heldout'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-delta-heldout':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'witnessed-tsc-cohort':command+=['--cohort-run',str(a.out.resolve()/'witnessed-compiler-refresh'),'--normal-run',str(a.out.resolve()/'witnessed-normalized-time'),'--sched-run',str(a.out.resolve()/'witnessed-sched-graph')]
  elif label in ('witnessed-request-scale','witnessed-clock-scale'):command+=['--normal-run',str(a.out.resolve()/'witnessed-normalized-time'),'--sched-run',str(a.out.resolve()/'witnessed-sched-graph')]
  elif label == 'git-crc-size':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-word-pairs':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-source-heldout':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label in ('witnessed-normalized-time','witnessed-sched-graph'):command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-attach-check':command+=['--compiler',str(compiler.resolve()),'--after-run',str(a.out.resolve()/'git-crc-paired-steps')]
  elif label == 'git-crc-paired-steps':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'witnessed-stateful-concurrent':command+=['--inode-run',str(a.out.resolve()/'witnessed-inode-flags'),'--vm-run',str(a.out.resolve()/'witnessed-vm-stat')]
  elif label == 'witnessed-concurrent-frontier':command+=['--source-run',str(a.out.resolve()/'rq2-current')]
  elif label == 'witnessed-request-frontier':command+=['--source-run',str(a.out.resolve()/'rq2-current')]
  elif label == 'witnessed-anon-concurrent':command+=['--source-run',str(a.out.resolve()/'witnessed-anon-merge')]
  elif label == 'git-crc-fresh-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-fresh-delta':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-matched-delta':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent')]
  elif label == 'caller-density':command+=['--function-run',str(a.out.resolve()/'witnessed-scale-cohort'),'--application-run',str(a.out.resolve()/'git-crc-mixed-scale')]
  elif label == 'git-crc-observed-payback':command+=['--short-run',str(a.out.resolve()/'git-crc-large-eight'),'--long-run',str(a.out.resolve()/'git-crc-long-reuse')]
  elif label == 'git-crc-uniform-deployment':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--fixtures',str(a.out.resolve()/'git-crc-large-eight/fixtures')]
  elif label == 'git-crc-source-deployment':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--calibration-fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--heldout-fixtures',str(a.out.resolve()/'git-crc-source-heldout/fixtures')]
  elif label == 'git-crc-live-source':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--calibration-fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--heldout-fixtures',str(a.out.resolve()/'git-crc-source-heldout/fixtures')]
  elif label == 'git-crc-eight-budget':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-reuse-run',str(a.out.resolve()/'git-crc-long-reuse'),'--copy-parallelism','1']
  elif label == 'git-crc-rollout-budget':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-reuse-run',str(a.out.resolve()/'git-crc-sixteen-reuse')]
  elif label == 'git-crc-sixteen-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-reuse-run',str(a.out.resolve()/'git-crc-long-reuse')]
  elif label == 'git-crc-long-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-reuse-run',str(a.out.resolve()/'git-crc-large-eight')]
  elif label == 'git-crc-episode-ledger':
   for cohort,stage in [('retained-uniform','git-crc-conditional-reuse'),('fresh-uniform','git-crc-fresh-reuse'),('fresh-delta-transfer','git-crc-fresh-delta'),('fresh-delta-matched','git-crc-matched-delta'),('retained-mixed','git-crc-mixed-reuse'),('eight-mixed','git-crc-eight-reuse'),('eight-large','git-crc-large-eight'),('eight-long','git-crc-long-reuse'),('sixteen-long','git-crc-sixteen-reuse'),('sixteen-priced','git-crc-rollout-budget'),('eight-priced','git-crc-eight-budget')]:command+=['--'+cohort+'-run',str(a.out.resolve()/stage)]
  elif label == 'git-crc-cost-forecast':
   for cohort,stage in [('retained-uniform','git-crc-conditional-reuse'),('fresh-uniform','git-crc-fresh-reuse'),('fresh-delta-transfer','git-crc-fresh-delta'),('fresh-delta-matched','git-crc-matched-delta'),('retained-mixed','git-crc-mixed-reuse'),('eight-mixed','git-crc-eight-reuse'),('eight-large','git-crc-large-eight')]:command+=['--'+cohort+'-run',str(a.out.resolve()/stage)]
  elif label == 'git-crc-cost-attribution':
   for cohort,stage in [('retained-uniform','git-crc-conditional-reuse'),('fresh-uniform','git-crc-fresh-reuse'),('fresh-delta-transfer','git-crc-fresh-delta'),('fresh-delta-matched','git-crc-matched-delta'),('retained-mixed','git-crc-mixed-reuse')]:command+=['--'+cohort+'-run',str(a.out.resolve()/stage)]
  elif label == 'git-crc-large-eight':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent')]
  elif label == 'git-crc-eight-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-mixed-concurrent')]
  elif label == 'git-crc-mixed-reuse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-mixed-concurrent')]
  elif label in ['git-crc-mixed-scale','git-crc-cpu-scale','git-crc-matched-cpu']:command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh'),'--delta-fixtures',str(a.out.resolve()/'git-crc-fresh-delta'/'fixtures')]
  elif label == 'git-crc-mixed-concurrent':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh'),'--delta-fixtures',str(a.out.resolve()/'git-crc-fresh-delta'/'fixtures')]
  elif label == 'git-crc-overhead-frontier':command+=['--concurrent-run',str(a.out.resolve()/'git-crc-concurrent'),'--delta-run',str(a.out.resolve()/'git-crc-delta-concurrent'),'--mixed-run',str(a.out.resolve()/'git-crc-mixed-concurrent')]
  elif label == 'witnessed-name-concurrent':command+=['--source-run',str(a.out.resolve()/'witnessed-name-to-int')]
  elif label == 'witnessed-name-scale':command+=['--source-run',str(a.out.resolve()/'witnessed-name-to-int')]
  elif label == 'git-crc-live-agent':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--fixtures',str(a.out.resolve()/'git-crc-large-eight/fixtures')]
  elif label == 'witnessed-zero-sensitivity':command+=['--source-run',str(a.out.resolve()/'witnessed-short-batch')]
  elif label == 'witnessed-counter-state':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--readonly-run',str(a.out.resolve()/'witnessed-readonly'),'--short-run',str(a.out.resolve()/'witnessed-short-batch'),'--jobs',str(a.jobs)]
  elif label == 'witnessed-rr-refresh':command+=['--compiler',str(compiler.resolve()),'--selected-run',str(a.out.resolve()/'witnessed')]
  elif label == 'witnessed-short-batch':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--readonly-run',str(a.out.resolve()/'witnessed-readonly')]
  elif label == 'git-crc-input-cost':command+=['--mixed-run',str(a.out.resolve()/'git-crc-matched-cpu'),'--large-run',str(a.out.resolve()/'git-crc-large-matched')]
  elif label == 'git-crc-large-matched':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--matched-run',str(a.out.resolve()/'git-crc-matched-cpu'),'--fixtures',str(a.out.resolve()/'git-crc-large-eight/fixtures')]
  elif label == 'witnessed-scale-overview':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--readonly-run',str(a.out.resolve()/'witnessed-readonly'),'--low-run',str(a.out.resolve()/'witnessed-single-call')]
  elif label == 'witnessed-single-call':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--readonly-run',str(a.out.resolve()/'witnessed-readonly'),'--jobs',str(a.jobs)]
  elif label == 'agent-trial-accounting':command+=['--ledger-run',str(a.out.resolve()/'git-crc-episode-ledger')]
  elif label == 'witnessed-readonly':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-chacha':command+=['--compiler',str(compiler.resolve())]
  elif label == 'matched-cpu-excess':command+=['--git-run',str(a.out.resolve()/'git-crc-matched-cpu'),'--openssl-run',str(a.out.resolve()/'openssl-cpu-scale'),'--witnessed-run',str(a.out.resolve()/'witnessed-cpu-contrasts')]
  elif label == 'application-matched-scaling':command+=['--git-run',str(a.out.resolve()/'git-crc-matched-cpu'),'--openssl-run',str(a.out.resolve()/'openssl-cpu-scale')]
  elif label == 'rq2-current':command+=['--runs-root',str(a.out.resolve())]
  elif label in ['rq2-intake','rq2-handoff-check']:pass
  elif label == 'git-crc-heldout':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-eight':command+=['--compiler',str(compiler.resolve()),'--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack')]
  elif label == 'git-crc-concurrent':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-source-resident':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--fixtures',str(a.out.resolve()/'git-crc-source-pack'),'--uniform-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-source-balanced':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh')]
  elif label == 'git-crc-resident-refresh':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent')]
  elif label == 'witnessed-window-refresh':command+=['--source-run',str(a.out.resolve()/'witnessed-compiler-refresh')]
  elif label == 'witnessed-cpu-contrasts':command+=['--source-run',str(a.out.resolve()/'witnessed-cpu-scale')]
  elif label == 'sha-trial-accounting':command+=['--source-run',str(a.out.resolve()/'openssl-live-agent')]
  elif label == 'openssl-threshold-reuse':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale'),'--large-run',str(a.out.resolve()/'openssl-live-agent'),'--small-run',str(a.out.resolve()/'openssl-small-live'),'--long-run',str(a.out.resolve()/'openssl-small-reuse'),'--mid-run',str(a.out.resolve()/'openssl-mid-reuse'),'--four-case-run',str(a.out.resolve()/'sha-four-case'),'--application-run',str(a.out.resolve()/'openssl-native-controls')]
  elif label == 'openssl-native-controls':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--application-run',str(a.out.resolve()/'openssl-sequential-scale'),'--control-run',str(a.out.resolve()/'openssl-control-scale')]
  elif label == 'git-crc-live-heldout':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--fixtures',str(a.out.resolve()/'git-crc-large-eight/fixtures'),'--prior-agent-run',str(a.out.resolve()/'git-crc-live-agent')]
  elif label == 'git-crc-heldout-native':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout')]
  elif label == 'git-crc-heldout-scaling':command+=['--source-run',str(a.out.resolve()/'git-crc-heldout-native')]
  elif label == 'openssl-budget-screen':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--application-run',str(a.out.resolve()/'openssl-native-controls'),'--baseline-run',str(a.out.resolve()/'openssl-live-density')]
  elif label == 'openssl-screen-costs':command+=['--source-run',str(a.out.resolve()/'openssl-budget-screen')]
  elif label == 'witnessed-dense-callers':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry'),'--selection-report',str(a.out.resolve()/'witnessed-joint-populations/report.csv.gz')]
  elif label == 'git-crc-dense-native':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--baseline-run',str(a.out.resolve()/'git-crc-heldout-native')]
  elif label == 'git-crc-agent32':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout')]
  elif label == 'git-crc-agent16':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout')]
  elif label == 'git-crc-agent16-reverse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--previous-pair',str(a.out.resolve()/'git-crc-agent16')]
  elif label == 'git-crc-full-native':command+=['--native-source-run',str(a.out.resolve()/'git-crc-dense-native'),'--agent-pairs-run',str(a.out.resolve()/'git-crc-agent16-reverse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout')]
  elif label == 'witnessed-all32':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry'),'--selection-report',str(a.out.resolve()/'witnessed-joint-populations/report.csv.gz')]
  elif label == 'git-crc-payback':command+=['--first-run',str(a.out.resolve()/'git-crc-agent16'),'--second-run',str(a.out.resolve()/'git-crc-agent16-reverse'),'--native-run',str(a.out.resolve()/'git-crc-full-native')]
  elif label == 'git-crc-agent8':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--previous-policy-run',str(a.out.resolve()/'git-crc-agent16'),'--native-reference-run',str(a.out.resolve()/'git-crc-full-native')]
  elif label == 'git-crc-agent8-reverse':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--previous-policy-run',str(a.out.resolve()/'git-crc-agent16'),'--native-reference-run',str(a.out.resolve()/'git-crc-full-native'),'--previous-pair',str(a.out.resolve()/'git-crc-agent8')]
  elif label == 'git-crc-counterfree-native':command+=['--native-source-run',str(a.out.resolve()/'git-crc-dense-native'),'--agent-pairs-run',str(a.out.resolve()/'git-crc-agent8-reverse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--counterful-run',str(a.out.resolve()/'git-crc-full-native')]
  elif label == 'git-crc-interleaved-wall':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--resident-run',str(a.out.resolve()/'git-crc-resident-refresh'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--baseline-run',str(a.out.resolve()/'git-crc-dense-native')]
  elif label == 'git-crc-agent8-fresh':command+=['--source-run',str(a.out.resolve()/'git-crc-latest-agent'),'--prior-priced-run',str(a.out.resolve()/'git-crc-eight-budget'),'--prior-rollout-run',str(a.out.resolve()/'git-crc-long-reuse'),'--heldout-run',str(a.out.resolve()/'git-crc-live-heldout'),'--previous-pair',str(a.out.resolve()/'git-crc-agent8-reverse'),'--previous-policy-run',str(a.out.resolve()/'git-crc-agent16')]
  elif label == 'git-crc-fresh-native':command+=['--native-source-run',str(a.out.resolve()/'git-crc-dense-native'),'--agent-run',str(a.out.resolve()/'git-crc-agent8-fresh'),'--previous-native-run',str(a.out.resolve()/'git-crc-counterfree-native')]
  elif label == 'git-crc-fresh-native-reverse':command+=['--native-source-run',str(a.out.resolve()/'git-crc-dense-native'),'--agent-run',str(a.out.resolve()/'git-crc-agent8-fresh'),'--previous-native-run',str(a.out.resolve()/'git-crc-fresh-native')]
  elif label == 'openssl-dense-callers':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--reference-run',str(a.out.resolve()/'openssl-sequential-scale')]
  elif label == 'witnessed-pcpu-block':command+=['--compiler',str(compiler.resolve())]
  elif label == 'evaluation-current':command+=['--runs-root',str(a.out.resolve())]
  elif label == 'evaluation-summary':command+=['--runs-root',str(a.out.resolve())]
  elif label == 'openssl-live-density':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale'),'--baseline-run',str(a.out.resolve()/'openssl-threshold-reuse'),'--application-run',str(a.out.resolve()/'openssl-native-controls')]
  elif label == 'witnessed-paired-bursts':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry')]
  elif label == 'witnessed-joint-populations':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry')]
  elif label == 'witnessed-low-populations':command+=['--scale-run',str(a.out.resolve()/'witnessed-cpu-scale'),'--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry')]
  elif label == 'witnessed-small-populations':command+=['--dentry-run',str(a.out.resolve()/'witnessed-readonly'),'--pid-run',str(a.out.resolve()/'witnessed-pid-dentry')]
  elif label == 'witnessed-nofault':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-child-wait':command+=['--compiler',str(compiler.resolve())]
  elif label == 'witnessed-pid-dentry':command+=['--compiler',str(compiler.resolve())]
  elif label == 'sha-four-case':command+=['--large-run',str(a.out.resolve()/'openssl-live-agent'),'--small-run',str(a.out.resolve()/'openssl-small-live'),'--reuse-run',str(a.out.resolve()/'openssl-small-reuse'),'--mid-run',str(a.out.resolve()/'openssl-mid-reuse')]
  elif label == 'sha-live-series':command+=['--large-run',str(a.out.resolve()/'openssl-live-agent'),'--small-run',str(a.out.resolve()/'openssl-small-live'),'--reuse-run',str(a.out.resolve()/'openssl-small-reuse')]
  elif label == 'openssl-mid-reuse':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale'),'--large-run',str(a.out.resolve()/'openssl-live-agent'),'--small-run',str(a.out.resolve()/'openssl-small-live'),'--long-run',str(a.out.resolve()/'openssl-small-reuse')]
  elif label == 'openssl-small-reuse':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale'),'--large-run',str(a.out.resolve()/'openssl-live-agent'),'--small-run',str(a.out.resolve()/'openssl-small-live')]
  elif label == 'openssl-small-live':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale'),'--large-run',str(a.out.resolve()/'openssl-live-agent')]
  elif label == 'openssl-live-agent':command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build'),'--control-run',str(a.out.resolve()/'openssl-control-scale'),'--sequential-run',str(a.out.resolve()/'openssl-sequential-scale')]
  elif label == 'openssl-control-scale':command+=['--scale-run',str(a.out.resolve()/'openssl-cpu-scale')]
  elif label == 'sha-prefix-budget':command+=['--source-run',str(a.out.resolve()/'openssl-cpu-scale')]
  elif label in ('openssl-cpu-scale','openssl-sequential-scale'):command+=['--source-run',str(a.out.resolve()/'openssl-compiler-refresh'/'build')]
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
