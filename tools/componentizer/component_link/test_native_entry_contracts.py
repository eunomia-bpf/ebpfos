#!/usr/bin/env python3
"""Check native-entry contracts against a retained Linux file reader."""
import argparse,csv,gzip,json,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['driver','baseline-driver','source','btf','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--used-file-source',type=Path,help='retained file callback with used scalar arguments')
 p.add_argument('--used-file-function',default='null_lseek')
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,env=None):
  q=subprocess.run(list(map(str,argv)),capture_output=True,env=env)
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  return q
 q=run('source',['llvm-dis-18',a.source,'-o','-']);q.check_returncode();source=q.stdout.decode()
 record=next(line for line in source.splitlines() if 'DICompositeType(tag: DW_TAG_structure_type, name: "file",' in line)
 member=next(line for line in source.splitlines() if 'DIDerivedType(tag: DW_TAG_member, name: "f_pos",' in line)
 variable=next(line for line in source.splitlines() if 'DILocalVariable(name: "file", arg: 1,' in line)
 signature=next(line for line in source.splitlines() if '@noop_llseek(' in line and line.startswith('define '))
 fresh=max(map(int,re.findall(r'^!(\d+) =',source,re.M)))+1
 tagged=source.replace(variable,variable[:-1]+f', annotations: !{fresh})')+f'\n!{fresh} = !{{!{fresh+1}}}\n!{fresh+1} = !{{!"btf_decl_tag", !"arg:untrusted"}}\n'
 cases=[('matching',source,True),
  ('size',source.replace(record,re.sub(r'size: (\d+)',lambda m:'size: '+str(int(m[1])+8),record,count=1)),False),
  ('offset',source.replace(member,re.sub(r'offset: (\d+)',lambda m:'offset: '+str(int(m[1])+8),member,count=1)),False),
  ('member-name',source.replace(member,member.replace('name: "f_pos"','name: "different_position"')),False),
  ('record-name',source.replace(record,record.replace('name: "file"','name: "different_file"')),False),
  ('incomplete',source.replace(record,re.sub(r', size: \d+, align: \d+, elements: !\d+',', flags: DIFlagFwdDecl',record)),False),
  ('explicit-contract',tagged,False),
  ('missing-source',source.replace(signature,re.sub(r' !dbg !\d+','',signature)),False),
  ('wrong-entry',source.replace('noop_llseek','not_a_native_entry'),False)]
 rows=[]
 for name,text,accepted in cases:
  before=a.work/(name+'.ll');before.write_text(text);after=a.work/(name+'.bc')
  run(name+'-input',['opt-18','-passes=verify',before,'-disable-output']).check_returncode()
  root='not_a_native_entry' if name=='wrong-entry' else 'noop_llseek'
  q=run(name,[a.driver,'--input',before,'--entry',root,'--entry-section','iter/task_file','--native-file-input','--native-entry-contracts','--native-export-names','--zero-unused-inputs','--btf',a.btf,'--out',after])
  assert (q.returncode==0)==accepted,(name,q.stderr.decode())
  if accepted:
   run(name+'-verify',['opt-18','-passes=verify',after,'-disable-output']).check_returncode()
   run(name+'-body',['llvm-diff-18',before,after,root]).check_returncode()
   ir=run(name+'-ir',['llvm-dis-18',after,'-o','-']);ir.check_returncode()
   assert b'!"arg:trusted"' in ir.stdout and b'!"arg:readonly"' not in ir.stdout
  else:assert b'native entry argument contract does not match complete source layout' in q.stderr
  rows.append(dict(control=name,accepted=int(accepted),body_unchanged=int(accepted),passed=1))
 # Existing callers must not silently acquire this stronger precondition.
 # With the new option absent, the old and new tools emit identical objects.
 objects=[]
 for name,driver in [('old-default',a.baseline_driver),('new-default',a.driver)]:
  bitcode=a.work/(name+'.bc');obj=a.work/(name+'.o')
  run(name,[driver,'--input',a.source,'--entry','noop_llseek','--entry-section','iter/task_file','--native-file-input','--native-export-names','--zero-unused-inputs','--btf',a.btf,'--out',bitcode]).check_returncode()
  run(name+'-code',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',bitcode,'-o',obj]).check_returncode();objects.append(obj.read_bytes())
 assert objects[0]==objects[1],'unrequested native argument inference changed the default callback'
 rows.append(dict(control='default-object-identical',accepted=0,body_unchanged=1,passed=1))
 if a.used_file_source:
  after=a.work/'used-file.bc';root=a.used_file_function
  q=run('used-file',[a.driver,'--input',a.used_file_source,'--entry',root,'--entry-section','iter/task_file','--native-file-input','--native-entry-contracts','--native-export-names','--zero-unused-inputs','--btf',a.btf,'--out',after],env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve())))
  q.check_returncode()
  run('used-file-verify',['opt-18','-passes=verify',after,'-disable-output']).check_returncode()
  run('used-file-body',['llvm-diff-18',a.used_file_source,after,root]).check_returncode()
  ir=run('used-file-ir',['llvm-dis-18',after,'-o','-']);ir.check_returncode()
  assert b'@__wk_native_object_call' not in ir.stdout,'explicit live file acquired an unrelated VMA producer'
  rows.append(dict(control='explicit-file-with-typed-inference',accepted=1,body_unchanged=1,passed=1))
 with (a.out/'controls.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),passed=len(rows),kvm_claim=False)))

if __name__=='__main__':main()
