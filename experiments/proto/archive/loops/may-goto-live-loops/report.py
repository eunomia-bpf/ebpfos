#!/usr/bin/env python3
"""Check actual workload comparisons and separate stock-budget escape controls."""
from pathlib import Path
import argparse,csv,gzip,io,json,re
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args()
def read(name):return gzip.decompress((a.raw/(name+'.gz')).read_bytes()).decode()
def rows(name):return list(csv.DictReader(io.StringIO(read(name))))
def write(name,data):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
 assert (HERE/name).stat().st_size<=1000000
for name in ('run.py','shape.cpp','control.cpp','probe.bpf.c','workload.sh','stress.c'):assert (HERE/name).read_bytes()==gzip.decompress((a.raw/(name+'.gz')).read_bytes()),name
for mode in ('native','shadow'):
 assert read(mode+'/control.rc').strip()=='0'
 assert len(re.findall(r'^ATTACH,[^,]+,0$',read(mode+'/control.txt'),re.M))==8
 assert read(mode+'/workload.err')==''
 for row in rows(mode+'/counts.csv'):assert int(row['errors'])==int(row['exhausted'])==0
assert read('native/workload.txt')==read('shadow/workload.txt')
assert read('shadow/workload.txt').endswith('24\nfd2841e8fd4fd108d758946c1113d307ff73a1668c9ee2e6349e78ad089e3454  -\nWORKLOAD_COMPLETE\n')
native={r['function']:r for r in rows('native/counts.csv')};shadow=rows('shadow/counts.csv');covered=0
for row in shadow:
 assert row['calls']==native[row['function']]['calls']
 covered+=int(int(row['calls'])>0)
assert covered==3 and sum(int(r['calls']) for r in shadow)==10568
write('workload.csv',shadow)
write('native.csv',rows('native/counts.csv'))
stress=rows('shadow/stress.csv')
for row in stress:
 if row['function']=='strncmp':continue
 assert int(row['exhausted'])==int(row['errors'])==1 and int(row['max_edges'])==65536
 assert int(row['last_actual'])==(1<<64)-110
 assert int(row['last_expected'])==(0 if row['function']=='strcmp' else 8388608)
write('stress.csv',stress)
log=read('shadow/kernel.log')
for name,wanted in [('strnlen',8388608),('strcmp',0),('strlen',8388608)]:assert f'MAY_STRESS,{name},8388608,{wanted}' in log
verifier=read('shadow/verifier.log');m=re.search(r'processed (\d+) insns \(limit (\d+)\)',verifier);assert m and int(m[2])==1000000
shape=read('shape.log');edges=[]
for line in shape.splitlines()[1:]:
 r=line.split(',')
 if len(r)==3:edges.append(dict(function=r[0],latch={'strnlen':'11','strcmp':'12','strncmp':'14','strlen':'2'}[r[0]],header={'strnlen':'6','strcmp':'3','strncmp':'.preheader','strlen':'2'}[r[0]],lowering='split taken back edge; stock MAY_GOTO to widened -ETIMEDOUT return; PHIs follow normal edge'))
assert len(edges)==4
write('boundaries.csv',edges)
write('measurement.csv',[dict(exercised_functions=3,unexercised_candidate='strncmp',actual_calls=10568,source_reads=sum(int(r['reads']) for r in shadow),backedges=sum(int(r['edges']) for r in shadow),maximum_backedges=max(int(r['max_edges']) for r in shadow),workload_exhaustions=0,comparison_errors=0,long_input_exhaustions=3,escape_return=-110,retained_last_program_processed=m[1],limit=m[2],raw=str(a.raw))])
write('attempts.csv',[dict(attempt=i,raw=f'results/proto-may-goto-live-20261015-{i:02d}',outcome=text) for i,text in enumerate(['Host compile failed: Twine needed conversion to StringRef','Shared byte reader refused nullable independent argument','Byte reader admits; all fexit attachments EBUSY','Paired kprobes attach; missing /bin/sh prevented workload','Workload executes but only two initial candidates called','Three actual loops execute; 10568 matches and zero exhaustion','Stress controller return-type build error; no guest','Three live loops and separate long-input escape controls pass'],1)])
print(json.dumps(dict(calls=10568,covered=covered,reads=sum(int(r['reads']) for r in shadow),backedges=sum(int(r['edges']) for r in shadow),long_input_exhaustions=3,last_program_processed=int(m[1]))))
