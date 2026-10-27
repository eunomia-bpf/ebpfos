#!/usr/bin/env python3
"""Read Linux protocol calls before inlining; retain all source/IR inputs."""
import argparse
import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.compatibility import compare
BODY='''get_file(file);
 rcu_read_lock();
 spin_lock(&file->f_lock);
 file->f_pos = 0;
 spin_unlock(&file->f_lock);
 rcu_read_unlock();
 fput(file);
 return 0;'''
HEADER='#include <linux/fs.h>\n#include <linux/file.h>\n'
def source(name,body):return HEADER+'loff_t '+name+'(struct file *file, loff_t offset, int whence)\n{\n '+body+'\n}\n'

def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--kernel-work',type=Path,required=True);p.add_argument('--source-command',type=Path,required=True);a=p.parse_args()
 w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);kernel=a.kernel_work.resolve();records=[]
 def run(label,argv,cwd=ROOT):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True,text=True);records.append(dict(label=label,argv=argv,cwd=str(cwd),rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));q.check_returncode()
 reader=w/'source-effects';run('reader-build',['python3',ROOT/'tools/compiler.py','effects','build',reader]);run('clang-identity',['clang-18','--version']);run('opt-identity',['opt-18','--version']);run('gcc-identity',['gcc','--version'])
 command=json.loads(a.source_command.read_text());(w/'kernel-source-command.json').write_text(json.dumps(command))
 cases={
 'baseline':('null_lseek',BODY,True,True),
 'seven':('rt_null_lseek_a',BODY.replace('return 0;','return 7;'),True,True),
 'nine':('rt_null_lseek_b',BODY.replace('return 0;','return 9;'),True,True),
 'write-change':('rt_protocol_write',BODY.replace('file->f_pos = 0','file->f_pos = 1'),True,False),
 'lock-removed':('rt_protocol_lock',BODY.replace(' spin_lock(&file->f_lock);\n','').replace(' spin_unlock(&file->f_lock);\n',''),True,False),
 'lock-address':('rt_protocol_address',BODY.replace('&file->f_lock','(spinlock_t *)&file->f_flags'),True,False),
 'write-outside-lock':('rt_protocol_order',BODY.replace(' file->f_pos = 0;\n','').replace(' spin_lock(&file->f_lock);',' file->f_pos = 0;\n spin_lock(&file->f_lock);'),True,False),
 'rcu-removed':('rt_protocol_rcu',BODY.replace(' rcu_read_lock();\n','').replace(' rcu_read_unlock();\n',''),True,False),
 'rcu-unbalanced':('rt_protocol_unbalanced',BODY.replace(' rcu_read_unlock();\n',''),True,False),
 'reference-removed':('rt_protocol_reference',BODY.replace('get_file(file);\n','').replace(' fput(file);\n',''),True,False),
 'reference-unbalanced':('rt_protocol_leak',BODY.replace(' fput(file);\n',''),True,False),
 'guard-skips-protocol':('rt_protocol_guard',BODY.replace('get_file(file);','if (!offset) return -1; get_file(file);'),True,False),
 'unknown-call':('rt_protocol_unknown',BODY.replace(' file->f_pos = 0;',' extern void opaque(struct file *); opaque(file);\n file->f_pos = 0;'),False,False),
 'assembly':('rt_protocol_assembly',BODY.replace(' file->f_pos = 0;',' asm volatile("" ::: "memory");\n file->f_pos = 0;'),False,False),
 'noop-baseline':('noop_llseek','return file->f_pos;',True,True),
 'noop-good':('rt_noop_lseek_good','return file->f_pos + 7;',True,True),
 'noop-bad':('rt_noop_lseek_bad','return file->f_pos = 1;',True,False),
 }
 manifest={};rows=[]
 for label,(name,body,complete,allowed) in cases.items():
  path=w/(label+'.c');path.write_text(source(name,body));manifest[label]=dict(function=name,complete=complete,allowed=allowed)
  run(label+'-compile',['clang-18',*command,'-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',path,'-o',w/(label+'-raw.bc')],kernel/'build')
  run(label+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/(label+'-raw.bc'),'-o',w/(label+'.bc')])
  run(label+'-read',[reader,'--input',w/(label+'.bc'),'--function',name,'--shared-state','--linux-primitives','--output',w/(label+'.json')])
  report=json.loads((w/(label+'.json')).read_text());reference='noop-baseline' if label.startswith('noop-') else 'baseline';old=json.loads((w/(reference+'.json')).read_text());verdict=compare(old,report)
  assert report['complete']==complete and verdict['allowed']==allowed,(label,report['unresolved'],verdict)
  effects=[event for block in report['definitions']['$entry']['blocks'] for event in block['events'] if event['kind']=='linux_primitive']
  if label in ['baseline','seven','nine']:
   assert [(e['family'],e['operation']) for e in effects]==[('reference','get'),('rcu','read_enter'),('lock','acquire'),('lock','release'),('rcu','read_exit'),('reference','put_may_destroy')]
  rows.append(dict(case=label,complete=int(complete),allowed=int(allowed),primitive_events=len(effects),reason=verdict['reason']))
  for suffix in ['c','bc','json']:(r/(label+'.'+suffix+'.gz')).write_bytes(gzip.compress((w/(label+'.'+suffix)).read_bytes()))
 # Same source without the library assumption remains unresolved. A malformed
 # source annotation must refuse rather than crash or select another resource.
 run('baseline-disassemble',['llvm-dis-18',w/'baseline.bc','-o',w/'baseline.ll'])
 base_ir=(w/'baseline.ll').read_text();point=base_ir.index('entry:\n',base_ir.index('define internal ptr @get_file('))+len('entry:\n')
 body_write=base_ir[:point]+'  store i64 0, ptr %f, align 8\n'+base_ir[point:]
 # A configured kernel may not read rsp inside the primitive closure. Mutate
 # an actual assembly clobber in that case; a no-op replacement tests nothing.
 register_change=base_ir.replace('!"rsp"','!"rbx"',1) if '!"rsp"' in base_ir else base_ir.replace('~{dirflag}','~{r11}',1)
 assert register_change!=base_ir,'no register operand in configured Linux primitives'
 for label,flags,text in [('no-library-contract',[],None),('bad-lock-annotation',['--linux-primitives'],base_ir.replace('context_acquire:lock','context_acquire:other')),('primitive-body-change',['--linux-primitives'],body_write),('primitive-register-change',['--linux-primitives'],register_change)]:
  if text:assert text!=base_ir,(label,'source mutation made no change')
  path=w/(label+'.ll') if text else w/'baseline.bc'
  if text:path.write_text(text)
  run(label,[reader,'--input',path,'--function','null_lseek','--shared-state',*flags,'--output',w/(label+'.json')]);report=json.loads((w/(label+'.json')).read_text())
  verdict=compare(json.loads((w/'baseline.json').read_text()),report);assert not verdict['allowed']
  assert report['complete']==label.startswith('primitive-')
  rows.append(dict(case=label,complete=int(report['complete']),allowed=0,primitive_events=6 if label.startswith('primitive-') else 0,reason=verdict['reason']))
  (r/(label+'.json.gz')).write_bytes(gzip.compress((w/(label+'.json')).read_bytes()))
  if text:(r/(label+'.ll.gz')).write_bytes(gzip.compress(path.read_bytes()))
 # Location changes cannot manufacture a protocol difference. The primitive
 # body comparison removes debug locations but retains non-debug metadata.
 path=w/'source-location-only.c';path.write_text('\n\n'+(w/'baseline.c').read_text())
 run('location-compile',['clang-18',*command,'-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',path,'-o',w/'source-location-raw.bc'],kernel/'build');run('location-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'source-location-raw.bc','-o',w/'source-location.bc']);run('location-read',[reader,'--input',w/'source-location.bc','--function','null_lseek','--shared-state','--linux-primitives','--output',w/'source-location.json'])
 verdict=compare(json.loads((w/'baseline.json').read_text()),json.loads((w/'source-location.json').read_text()));assert verdict['allowed'],verdict;rows.append(dict(case='source-location-only',complete=1,allowed=1,primitive_events=6,reason=verdict['reason']))
 (r/'source-location.json.gz').write_bytes(gzip.compress((w/'source-location.json').read_bytes()))
 # Source prototypes, rather than IR's opaque pointer spelling, identify APIs.
 for label,code in [('wrong-reference-return','struct file {long value;}; int get_file(struct file *); long entry(struct file *p){get_file(p);return 0;}'),('wrong-reference-object','struct other {long value;}; void fput(struct other *); long entry(struct other *p){fput(p);return 0;}'),('wrong-rcu-arity','void rcu_read_lock(int); long entry(int x){rcu_read_lock(x);return 0;}')]:
  path=w/(label+'.c');path.write_text(code);run(label+'-compile',['clang-18','-O1','-g','-emit-llvm','-c',path,'-o',w/(label+'.bc')]);run(label,[reader,'--input',w/(label+'.bc'),'--function','entry','--shared-state','--linux-primitives','--output',w/(label+'.json')]);report=json.loads((w/(label+'.json')).read_text());assert not report['complete'] and any(x.startswith('invalid_linux_primitive_signature:') for x in report['unresolved']);rows.append(dict(case=label,complete=0,allowed=0,primitive_events=0,reason='invalid_linux_primitive_signature'))
  for suffix in ['c','bc','json']:(r/(label+'.'+suffix+'.gz')).write_bytes(gzip.compress((w/(label+'.'+suffix)).read_bytes()))
 (w/'manifest.json').write_text(json.dumps(manifest));(r/'manifest.json.gz').write_bytes(gzip.compress((w/'manifest.json').read_bytes()))
 (r/'reader-source.cpp.gz').write_bytes(gzip.compress((ROOT/'tools/componentizer/effects/source_effects.cpp').read_bytes()));(r/'controls.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 with (r/'controls.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print('Source protocol controls passed:',len(rows),flush=True)
if __name__=='__main__':main()
