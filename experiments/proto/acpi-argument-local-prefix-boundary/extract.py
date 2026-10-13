#!/usr/bin/env python3
"""Report an original-object construction refusal separately from stock admission."""
import argparse,csv,gzip,io,re,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);a=p.parse_args()
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 native=table(a.raw,'native/cases.csv');assert len(native)==4776
 for root in (a.raw,a.prior):
  assert all(read(root,mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
  assert table(root,'native/verdict.csv')==[{'cases':'4776','errors':'0'}]
  for n in table(root,'native/cases.csv'):
   assert n['result']==n['expected'] and n['errors']==n['input_errors']=='0'
   assert int(n['final_deepest'])==max(int(n['nesting']),int(n['initial_deepest']))
   assert (0<int(n['final_lowest'])<0xffffffffffffffff) if n['stack_mode']=='1' else n['final_lowest']=='0'
  for q in (1,16):
   header,log=read(root,f'shape-{q}.log').split('\n',1);assert json.loads(header)['rc']==-6
   assert 'Unexpected spill user' in log and 'source_local_allocas,1' in log and 'lifetime_end_before_loop,1' in log and 'source_loops,1' in log
   assert not (root/f'{q}.bc.gz').exists()
 log=read(a.raw,'compiled/verifier.log');assert 'The sequence of 8193 jumps is too complex.' in log
 stat=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)[-1];work,limit,maximum,total,peak=map(int,stat);assert limit==1000000
 assert table(a.raw,'compiled/admission.csv')==[{'rc':'-7','executed':'0'}]
 assert table(a.prior,'compiled/admission.csv')==[{'rc':'-22','executed':'0'}]
 assert 'R3 is not a scalar' in read(a.prior,'compiled/verifier.log')
 rows=[dict(form='uncut',construction_rc=0,load_rc=-7,processed=work,limit=limit,total_states=total,peak_states=peak,source_loops=1,original_locals=1,local_lifetime_ends_before_loop=1,compiled_executions=0,diagnostic='The sequence of 8193 jumps is too complex.',raw=str(a.raw))]
 for q in (1,16):rows.append(dict(form=f'{q}_step',construction_rc=-6,load_rc='unrun',processed='unrun',limit='unchanged',total_states='unrun',peak_states='unrun',source_loops=1,original_locals=1,local_lifetime_ends_before_loop=1,compiled_executions=0,diagnostic='LLVM ERROR: Unexpected spill user',raw=str(a.raw)))
 coverage=[]
 for label,predicate in [('unknown_class',lambda n:n['class']=='10'),('known_without_args',lambda n:n['class']!='10' and not int(n['flags'])&4096),('has_args',lambda n:n['class']!='10' and int(n['flags'])&4096),('selected_argument',lambda n:n['result']!='0'),('missing_argument',lambda n:n['result']=='0'),('max_unsigned_index',lambda n:n['index']=='4294967295'),('lowest_stack_update',lambda n:n['stack_mode']=='1')]:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),result_errors=0,bookkeeping_errors=0,compiled_comparisons=0,raw=str(a.raw)))
 attempts=[dict(attempt=1,native_cases=4776,native_errors=0,cut1_rc=-6,cut16_rc=-6,uncut_load_rc=-22,compiled_executions=0,diagnostic='scalar-only observer rejects source stack pointer; caller-context wrapper; not a direct-store verdict',raw=str(a.prior)),dict(attempt=2,native_cases=4776,native_errors=0,cut1_rc=-6,cut16_rc=-6,uncut_load_rc=-7,compiled_executions=0,diagnostic='pointer store stays typed in its fixed global fixture slot; public wrapper; real jump-limit refusal',raw=str(a.raw))]
 for name,data in [('measurements.csv',rows),('native.csv',native),('coverage.csv',coverage),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native)} original native cases pass; two cut construction refusals; uncut stock jump-limit rejection; zero compiled executions')
if __name__=='__main__':main()
