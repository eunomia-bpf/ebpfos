#!/usr/bin/env python3
"""Keep an admitted optimization candidate separate from a measured agent win."""
import argparse,csv,gzip,hashlib,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(raw,name):
 with gzip.open(raw/(name+'.gz'),'rt')as f:return list(csv.DictReader(f))
def report(raw,prior=(),failed=(),report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;destination.mkdir(parents=True,exist_ok=True)
 rows=[];prices=[];checked=0
 for run in [*prior,raw]:
  run=run.resolve()
  for receipt in sorted(run.glob('probe*/control.rc.gz')):
   directory=receipt.parent
   if gzip.decompress((directory/'control.rc.gz').read_bytes()).strip()!=b'0':raise ValueError('admission/execution probe failed')
   if records(directory,'clock.csv')!=[dict(start='hpet',end='hpet')]:raise ValueError('clock changed')
   jobs=records(directory,'jobs.csv');expected={};paths=list(directory.glob('*.digest.gz'))
   if len(paths)!=107:raise ValueError('incomplete correctness checks')
   for path in paths:
    size=int(path.name.rsplit('-',1)[-1].split('.')[0])
    if size not in expected:
     pattern=bytes((i*29+7)&255 for i in range(256));expected[size]=hashlib.sha256((pattern*((size+255)//256))[:size]).hexdigest()
    if gzip.decompress(path.read_bytes()).decode().rsplit('=',1)[-1].strip()!=expected[size]:raise ValueError('digest differs')
    checked+=1
   receipts=list(directory.glob('*.provider.csv.gz'))
   if len(receipts)!=107:raise ValueError('missing provider receipts')
   for path in receipts:
    item=records(directory,path.name.removesuffix('.gz'))[0];size=int(path.name.rsplit('-',1)[-1].split('.')[0]);chunk=128 if path.name.startswith('proposal-')else 16
    if item['failures']!='0' or item['compiled']!='1' or int(item['source_blocks'])!=size//64+(1 if size%64<56 else 2):raise ValueError('source receipt differs')
    if size==1048576 and int(item['commands'])!=int(item['initializations'])+16384//chunk+1:raise ValueError('batch differs')
   for item in jobs:rows.append(dict(kind='job',raw=str(directory.relative_to(ROOT)),**item))
   medians={phase:statistics.median(int(item['job_ns'])for item in jobs if item['phase']==phase and int(item['block'])<32)for phase in ['base','unchanged','proposal']}
   price=dict(kind='exploratory_price',raw=str(directory.relative_to(ROOT)),baseline_ns=medians['base'],unchanged_ns=medians['unchanged'],proposal_ns=medians['proposal'],gain_base_percent=100*(1-medians['proposal']/medians['base']),gain_unchanged_percent=100*(1-medians['proposal']/medians['unchanged']),scope='single compiled-only KVM boot, 32 balanced complete 1MiB jobs per arm; no new native or future-benefit comparison')
   rows.append(price);prices.append(price)
   decision=records(directory,'decision.csv')[0]
   if decision['future_jobs']!='0':raise ValueError('probe unexpectedly ran a future selection')
   rows.append(dict(kind='count',raw=str(directory.relative_to(ROOT)),metric='checked_digests',value=107))
 if prior:
  for run in prior:
   if gzip.decompress((run/'proposal.o.gz').read_bytes())!=gzip.decompress((raw/'proposal.o.gz').read_bytes()):raise ValueError('candidate objects differ across exploratory probes')
  rows.append(dict(kind='object_comparison',metric='identical_candidate_objects',value=len(prior)+1))
 context=json.load(gzip.open(raw/'context.json.gz','rt'));specialized=context.get('agent_optimization')=='owned specialization';inlined=context.get('agent_optimization')=='inline private helpers'
 if specialized:rows.append(dict(kind='policy_context',metric='private_source_helpers',value=1,scope='only rt_sha_apply and owned storage are public; source helpers have no external users; identical export/layout contract, private calls verified in caller context'))
 log=gzip.decompress((raw/'source-instructions.log.gz').read_bytes()).decode();source_slots=sum(int(line.split()[1],16)//8 for line in log.splitlines()if line.endswith((' sha256_init',' sha256_blocks_generic')))
 rows.append(dict(kind='count',metric='standalone_source_BPF_instruction_slots'if inlined else 'source_BPF_instruction_slots',value=source_slots));rows.append(dict(kind='count',metric='priced_native_boots',value=0));rows.append(dict(kind='count',metric='future_jobs',value=0))
 if inlined:
  component_slots=sum(int(line.split()[1],16)//8 for line in log.splitlines()if len(line.split())==4 and line.split()[2]in ('T','t'))
  rows.append(dict(kind='count',metric='component_BPF_instruction_slots',value=component_slots,scope='all emitted function symbols; Linux source helpers are inlined into rt_sha_apply'))
 rows.append(dict(kind='compile_cost',metric='seconds',value=json.load(gzip.open(raw/'compile-clock.json.gz','rt'))['seconds'],scope='source policy, full frozen lowering and contract readback; restoration and fixture construction excluded'))
 for run in failed:
  message=gzip.decompress((run/'source-control.log.gz').read_bytes()).decode()
  rows.append(dict(kind='batch_setup_failure',raw=str(run.relative_to(ROOT)),metric='compiler_tool_retired',value=1,scope=message.split('\n',1)[1].strip()+'; no KVM call'))
 fields=list(dict.fromkeys(key for row in rows for key in row))
 with(destination/'results.csv').open('w',newline='')as stream:w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 (raw/'report.csv.gz').write_bytes(gzip.compress((destination/'results.csv').read_bytes()))
 gains=[p['gain_base_percent']for p in prices];controls=[p['gain_unchanged_percent']for p in prices]
 repair=' An intervening replay loses its retired compiler path; restoring compressed tools repairs that batch stop.'if failed else ''
 optimization=context.get('agent_optimization','O3')
 text=f'{optimization} with loop unrolling disabled compiles the SHA proposal without the earlier 512-byte stack failure; its original source bodies occupy {source_slots} BPF instruction slots. {len(prices)} exploratory KVM boots admit the replacement and validate {checked} OpenSSL digests and provider receipts, including padding boundaries. Descriptive complete-job gains span {min(gains):+.2f}–{max(gains):+.2f}% against the original and {min(controls):+.2f}–{max(controls):+.2f}% against an unchanged replacement. These compiled-only probes establish fixture admission and finite correctness, with no new native comparison, charged retention decision or future application benefit.{repair} The generic-extension image retains its 2,048-subprogram cap versus upstream 256; verifier limits are unchanged. Raw '+', '.join('`'+str(run.relative_to(ROOT))+'/`'for run in [*prior,*failed,raw])+'; [CSV](results.csv).\n'
 if specialized:
  text=(f'Component-local LLVM Attributor/IPSCCP makes the Linux SHA helpers private while preserving the public `rt_sha_apply` command export and owned-state layout. This policy assumes no external users of those helpers; calls are verified in caller context, and export/layout readback matches the original. The private source helpers occupy {source_slots} BPF instruction slots. {len(prices)} KVM boots admit the replacement and validate {checked} OpenSSL digests and provider receipts, including padding boundaries. Descriptive 1MiB complete-job gains span {min(gains):+.2f}–{max(gains):+.2f}% against the original and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement. These probes provide no new native comparison, charged retention decision or future-benefit claim. The generic-extension image retains its 2,048-subprogram source cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n')
 if inlined:
  text=(f'Inlining component-private Linux SHA helpers preserves the public command export and owned-state layout; the complete emitted replacement occupies {component_slots} BPF instruction slots. {len(prices)} KVM boots admit it and validate {checked} OpenSSL digests and provider receipts, including padding boundaries. Descriptive complete 1MiB job gains span {min(gains):+.2f}–{max(gains):+.2f}% against the original and {min(controls):+.2f}–{max(controls):+.2f}% against unchanged replacement. These exploratory probes supply no fresh native comparison, charged retention decision or future-benefit claim. The generic-extension image retains its 2,048-subprogram cap versus upstream 256 and unchanged verifier limits. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n')
 (destination/'analysis.md').write_text(text);(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--prior-run',type=Path,action='append',default=[]);p.add_argument('--failed-run',type=Path,action='append',default=[]);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),[r.resolve()for r in a.prior_run],[r.resolve()for r in a.failed_run],a.report_dir)
