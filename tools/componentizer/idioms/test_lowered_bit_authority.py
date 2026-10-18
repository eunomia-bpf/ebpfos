#!/usr/bin/env python3
"""Replay a lowered bit writer; destination rows supply no pointer-value facts."""
import argparse,csv,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','baseline','input','btf','out']:
  p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 text=subprocess.check_output(['llvm-dis-18',a.input,'-o','-'],text=True)
 call=next(line for line in text.splitlines() if '!ebpfos.koperation.memory' in line)
 payload=re.search(r'!ebpfos.koperation.payload !(\d+)',call)[1]
 memory=re.search(r'!ebpfos.koperation.memory !(\d+)',call)[1]
 number=int(re.search(r'^!'+payload+r' = !\{i64 (\d+)\}',text,re.M)[1])
 assert number&255==3 and '(ptr %6, i64 0)' in call
 def recipe(value):
  n=(number&~255)|value
  return text.replace('i64 '+str(number)+'}', 'i64 '+str(n)+'}').replace(
      '"ebpfos.koperation.payload"="'+str(number)+'"',
      '"ebpfos.koperation.payload"="'+str(n)+'"')
 def footprint(value):
  return re.sub(r'^!'+memory+r' = .*$', '!'+memory+' = !{'+value+'}',text,flags=re.M)
 def address(offset):
  replacement='  %test.slot = getelementptr i8, ptr %0, i64 '+str(offset)+'\n'+call.replace('(ptr %6,','(ptr %test.slot,')
  return text.replace(call,replacement)
 variants={
  'original':(text,True),
  'other-locked-recipe':(recipe(2),True),
  'missing-footprint':(text.replace(', !ebpfos.koperation.memory !'+memory,''),False),
  'readonly-footprint':(footprint('i32 0, i32 8, i1 false'),False),
  'wrong-width':(footprint('i32 0, i32 4, i1 true'),False),
  'wrong-operand':(footprint('i32 1, i32 8, i1 true'),False),
  'unknown-recipe':(recipe(0),False),
  'unlocked-recipe':(recipe(4),False),
  'descriptor-disagreement':(text.replace('i64 '+str(number)+'}', 'i64 '+str(number+1)+'}'),False),
  'pointer-field':(address(32),False),
  'misaligned-word':(address(377),False),
  'negative-word':(address(-8),False),
  'outside-object':(address(1<<20),False),
 }
 records=[]
 for name,(source,expected) in variants.items():
  path=a.out/(name+'.ll');path.write_text(source)
  for arm,tool in [('preceding',a.baseline),('fixed',a.tool)]:
   prefix=a.out/(name+'-'+arm)
   argv=list(map(str,[tool.resolve(),'--input',path,'--btf',a.btf.resolve(),
       '--table',str(prefix)+'.scalar','--report',str(prefix)+'.sites',
       '--load-table',str(prefix)+'.fields']))
   q=subprocess.run(argv,capture_output=True);q.check_returncode()
   (a.out/(name+'-'+arm+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
   with Path(str(prefix)+'.fields').open()as f:rows=list(csv.DictReader(f,delimiter='\t'))
   recovered=[r for r in rows if r['function']=='tty_unthrottle' and r['offset']=='376' and r['size']=='8']
   assert bool(recovered)==(expected and arm=='fixed'),(name,arm,rows)
   # A full pointer slot may have a destination-only loading declaration.
   # It must never become an ordinary scalar writer fact: L1 separately
   # checks the actual stored value/type/lifetime, including atomic updates.
   pointer_destination=name=='pointer-field' and arm=='fixed'
   assert all(r['offset']=='436' and r['size']=='4' or r in recovered or
       pointer_destination and r['offset']=='32' and r['size']=='8' for r in rows),(name,rows)
   with Path(str(prefix)+'.scalar').open()as f:scalar=list(csv.DictReader(f,delimiter='\t'))
   assert not any(r['offset']=='32' for r in scalar),(name,scalar)
   records.append(dict(case=name,arm=arm,recovered_word=len(recovered),expected=int(expected and arm=='fixed'),pointer_scalar_facts=0,rc=q.returncode,argv=argv))
 (a.out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
 print('LOWERED_BIT_AUTHORITY',len(records),'checks pass;no pointer scalar facts or unsupported footprints')

if __name__=='__main__':main()
