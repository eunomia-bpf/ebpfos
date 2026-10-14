#!/usr/bin/env python3
"""Typed diagnostic inputs on supplied, already compiled Linux bodies."""
import argparse,gzip,json,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ['driver','baseline','task','vma','image','btf','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);env={**os.environ,'EBPFOS_TYPE_BTF':str(a.image.resolve())};commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True);(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr,mtime=0));commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout.decode()
 def check(label,source,entry,expected):
  out=a.out/(label+'.bc');run(label,[a.driver,'--input',source,'--entry',entry,'--btf',a.btf,'--out',out]);run(label+'-verify',['opt-18','-passes=verify',out,'-disable-output'])
  names=[x.split('\t')[0] for x in run(label+'-names',[a.baseline,'--input',source,'--out','/dev/null','--source-names']).splitlines()]
  run(label+'-bodies',['llvm-diff-18',source,out,*names]);ir=run(label+'-ir',['llvm-dis-18',out,'-o','-']);assert ('i64 158 to ptr' in ir)==expected,label;return ir
 text=run('task-source',['llvm-dis-18',a.task,'-o','-']);check('task',a.task,'ptrace_may_access',True)
 vma=check('vma',a.vma,'anon_vma_fork',True);assert 'i64 180 to ptr' in vma
 record=next(l for l in text.splitlines() if 'DICompositeType(tag: DW_TAG_structure_type, name: "task_struct", file:' in l)
 variants={
  'missing-contract':text.replace('!"arg:trusted"','!"arg:unused-test-tag"'),
  'wrong-layout-size':text.replace(record,re.sub(r'size: (\d+)',lambda m:'size: '+str(int(m[1])+8),record,count=1)),
  'wrong-record-name':text.replace('name: "task_struct"','name: "different_task_record"'),
  'incomplete-record':text.replace(record,re.sub(r', size: \d+, align: \d+, elements: !\d+',', flags: DIFlagFwdDecl',record)),
  'conflicting-contract':text.replace('!"arg:trusted"','!"arg:sz:1"'),
 }
 for name,ir in variants.items():
  source=a.out/(name+'.ll');source.write_text(ir);check(name,source,'ptrace_may_access',False)
 print(json.dumps(dict(controls=7,original_bodies_unchanged=True,kvm_claim=False)))
if __name__=='__main__':main()
