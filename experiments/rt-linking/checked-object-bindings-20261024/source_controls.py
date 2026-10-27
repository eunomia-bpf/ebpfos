#!/usr/bin/env python3
"""Compile actual kernel field accesses and conservative shared-mode controls."""
import argparse
import csv
import gzip
import json
import shlex
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--kernel-work',type=Path,required=True);a=p.parse_args()
 w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);records=[]
 def run(label,argv,cwd=ROOT):
  q=subprocess.run(list(map(str,argv)),cwd=cwd,capture_output=True,text=True)
  records.append(dict(label=label,argv=list(map(str,argv)),cwd=str(cwd),rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));q.check_returncode();return q.stdout
 reader=w/'source-effects';run('reader-build',['python3', ROOT/'tools/compiler.py', 'link-compat', 'build',reader]);run('clang-identity',['clang-18','--version']);run('native-compiler-identity',['gcc','--version'])
 kernel=a.kernel_work.resolve();raw=(kernel/'build/kernel/ebpfos/.object_test.o.cmd').read_text().splitlines()[0].split(':=',1)[1]
 command=shlex.split(raw);command=command[:command.index(';')]
 drop={'-mpreferred-stack-boundary=3','-mskip-rax-setup','-fno-allow-store-data-races','-fconserve-stack','-pg','-mrecord-mcount','-mfentry','-DCC_USING_FENTRY'}
 command=[x for x in command[1:] if x not in drop and not x.startswith(('-Wp,','-W','-DKBUILD','-D__KBUILD'))];i=command.index('-o');del command[i:i+2];command=[x for x in command if x!='-c' and not x.endswith('/object_test.c')]
 source=(kernel/'source/drivers/char/mem.c').read_text();begin=source.index('static loff_t null_lseek(');end=source.index('\n}',begin)+2;original=source[begin:end].replace('static loff_t','loff_t',1)
 baseline='#include <linux/fs.h>\n'+original+'\n';(r/'original-null-lseek.c.gz').write_bytes(gzip.compress(baseline.encode()))
 cases={'baseline':baseline,'return-seven':baseline.replace('return file->f_pos = 0;','file->f_pos = 0; return 7;').replace('loff_t null_lseek(','loff_t rt_null_lseek_a('),'return-nine':baseline.replace('return file->f_pos = 0;','file->f_pos = 0; return 9;').replace('loff_t null_lseek(','loff_t rt_null_lseek_b('),'different-value':baseline.replace('file->f_pos = 0','file->f_pos = 1').replace('loff_t null_lseek(','loff_t rt_null_lseek_bad('),'different-field':baseline.replace('file->f_pos = 0','file->f_flags = 0'),'linux-refcount-added':baseline.replace('return file->f_pos = 0;','get_file(file); return file->f_pos = 0;'),'linux-lock-added':baseline.replace('return file->f_pos = 0;','spin_lock(&file->f_lock); file->f_pos = 0; spin_unlock(&file->f_lock); return 0;'),'linux-rcu-added':baseline.replace('return file->f_pos = 0;','rcu_read_lock(); file->f_pos = 0; rcu_read_unlock(); return 0;')}
 readwrite=(kernel/'source/fs/read_write.c').read_text();start=readwrite.index('loff_t noop_llseek(');stop=readwrite.index('\n}',start)+2
 noop='#include <linux/fs.h>\n'+readwrite[start:stop]+'\n'
 cases.update({'noop-baseline':noop,'noop-good':noop.replace('return file->f_pos;', 'return file->f_pos + 7;').replace('loff_t noop_llseek(', 'loff_t rt_noop_lseek_good('),'noop-bad':noop.replace('return file->f_pos;', 'return file->f_pos = 1;').replace('loff_t noop_llseek(', 'loff_t rt_noop_lseek_bad(')})
 names={'baseline':'null_lseek','return-seven':'rt_null_lseek_a','return-nine':'rt_null_lseek_b','different-value':'rt_null_lseek_bad','different-field':'rt_null_lseek_field','linux-refcount-added':'rt_null_lseek_ref','linux-lock-added':'rt_null_lseek_lock','linux-rcu-added':'rt_null_lseek_rcu','noop-baseline':'noop_llseek','noop-good':'rt_noop_lseek_good','noop-bad':'rt_noop_lseek_bad'}
 rows=[]
 for name,code in cases.items():
  if names[name]!='null_lseek':code=code.replace('loff_t null_lseek(', 'loff_t '+names[name]+'(')
  cases[name]=code
  path=w/(name+'.c');path.write_text(code);(r/(name+'.c.gz')).write_bytes(gzip.compress(code.encode()))
  run(name+'-compile',['clang-18',*command,'-O1','-g','-fno-discard-value-names','-emit-llvm','-c',path,'-o',w/(name+'.bc')],kernel/'build')
  run(name+'-effects',[reader,'--input',w/(name+'.bc'),'--function',names[name],'--shared-state','--output',w/(name+'.json')])
  report=json.loads((w/(name+'.json')).read_text());(r/(name+'.json.gz')).write_bytes(gzip.compress((w/(name+'.json')).read_bytes()))
  from runtime.link.compatibility import compare
  reference='noop-baseline' if name.startswith('noop-') else 'baseline'
  old=json.loads((w/(reference+'.json')).read_text());result=compare(old,report);expected=name in ['baseline','return-seven','return-nine','noop-baseline','noop-good'];assert result['allowed']==expected,(name,result)
  rows.append([name,int(report['complete']),int(result['allowed']),result['reason'],';'.join(report['unresolved'])])
 # Native code is compiled from exactly the same version sources as these IR inputs.
 for name in cases:
  if name not in ['baseline','noop-baseline']:(HERE/(name+'.c')).write_text(cases[name])
 (w/'kernel-source-command.json').write_text(json.dumps(command))
 with (r/'controls.csv').open('w') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','source_effects_complete','allowed','reason','unresolved']);writer.writerows(rows)
 print('Kernel source controls passed:',len(rows))
if __name__=='__main__':
 import sys
 sys.path.insert(0,str(ROOT));main()
