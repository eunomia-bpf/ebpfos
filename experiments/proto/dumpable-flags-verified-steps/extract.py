#!/usr/bin/env python3
"""Keep compiler refusal, verifier rejection and native-only checks distinct."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 assert read(raw,'native/control.rc').strip()==read(raw,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');assert len(native)==60
 for n in native:
  assert n['expected']==n['actual'] and n['input_errors']==n['errors']=='0' and n['flags_offset']=='1136'
  expected=(int(n['initial'])&~3)|int(n['value']) if 0<=int(n['value'])<=2 else int(n['initial'])
  assert expected==int(n['actual'])
 rows=[]
 for name,shape in [('lower','{i8,i64}'),('combined','{i64,i1}')]:
  log=read(raw,name+'-cut.log');context=json.loads(log.splitlines()[0]);assert context['rc']==-6 and 'LLVM ERROR: Unsupported carried value' in log
  assert all(x in log.splitlines() for x in ['flags_offset,1136','source_reads,1','source_atomic_sites,2','source_loops,1','aggregate_phis,1'])
  ir=read(raw,name+'.ll');body=ir[ir.index('define hidden void @set_dumpable'):ir.index('\nattributes #')]
  assert body.count('cmpxchg volatile')==2 and len(re.findall(r' = phi \{',body))==1
  rows.append(dict(stage=name,compiler_rc=-6,source_loops=1,aggregate_phis=1,carried_type=shape,emitted_cut=0,load_rc='unrun',processed='unmeasured',limit=1000000,compiled_source_executions=0,diagnostic='Unsupported carried value',raw=str(raw)))
 admission=table(raw,'compiled/admission.csv');assert admission==[{'rc':'-22','errno':'22','executed':'0'}]
 log=read(raw,'compiled/verifier.log');assert 'infinite loop detected at insn 23' in log
 m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000'
 rows.append(dict(stage='uncut_control',compiler_rc=0,source_loops=1,aggregate_phis=1,carried_type='{i8,i64}',emitted_cut=0,load_rc=-22,processed=int(m[1]),limit=int(m[2]),compiled_source_executions=0,diagnostic='infinite loop detected at insn 23',raw=str(raw)))
 summary=[dict(native_cases=len(native),valid_value_cases=sum(0<=int(n['value'])<=2 for n in native),invalid_value_cases=sum(not 0<=int(n['value'])<=2 for n in native),errors=0,flags_offset=1136,compiled_comparisons=0,compiled_source_executions=0,concurrent_or_failed_cas_checks=0,scope='original native stable-input checks only; both cuts refuse; uncut BPF load rejects',raw=str(raw))]
 stem='results/proto-dumpable-flags-20261012-'
 attempts=[dict(attempt='preflight',scope='landed assembly and ordinary instcombine retain aggregate PHIs',native='unrun',compiled='unrun',raw=stem+'preflight'),dict(attempt='01',scope='observer also captured wrapper load; Unexpected source load before intended cut',native='unrun',compiled='unrun',raw=stem+'01'),dict(attempt='02',scope='both intended cut refusals; control build fails misleading indentation under Werror',native='unrun',compiled='unrun',raw=stem+'02'),dict(attempt='03',scope='both intended cut refusals; native60 pass; uncut stock admission rejects',native=0,compiled=0,raw=str(raw))]
 for name,data in [('measurements.csv',rows),('native.csv',native),('summary.csv',summary),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('Two unchanged-cut compiler refusals; uncut KVM rejection at '+m[1]+' instructions; 60 original-native stable controls pass; zero compiled source executions')
if __name__=='__main__':main()
