from tests.compiler.run_case import helper_command
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Native build control: shared opaque C declarations grant no layout facts."""
import argparse,gzip,json,resource,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('tool','mutator','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0));a.out.mkdir(parents=True,exist_ok=False)
 commands=[];checks=[]
 def run(label,args,accepted=True):
  q=subprocess.run(helper_command(list(map(str,args))),capture_output=True,text=True)
  commands.append(dict(label=label,argv=helper_command(list(map(str,args))),rc=q.returncode,stdout=q.stdout,stderr=q.stderr))
  (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
  assert (q.returncode==0)==accepted,(label,q.stdout,q.stderr)
  return q
 header=a.out/'shared.h';other=a.out/'other.h'
 declaration='struct opaque;\nstruct descriptor { struct opaque *p; unsigned value; };\n'
 header.write_text(declaration);other.write_text(declaration)
 def source(name,include,extra,qualifier='',value=1,literal='old'):
  path=a.out/(name+'.c');path.write_text('#include "'+include+'"\n'+extra+'\nstatic struct descriptor *checked_index;\nstatic const unsigned ebpfos_checked_native_functions[]={7};\nunsigned ebpfos_checked_function('+qualifier+'struct descriptor *p) { checked_index=(struct descriptor *)p; return p->value+ebpfos_checked_native_functions[0]+'+str(value)+'+((const unsigned char *)"'+literal+'")[p->value%3]; }\nunsigned unrelated(void) { return 123; }\n');return path
 def compile(name,path):
  out=a.out/(name+'.bc');run('compile-'+name,['clang-18','-g','-O0','-fstandalone-debug','-emit-llvm','-c',path,'-o',out]);return out
 base=compile('native',source('native','shared.h',''))
 roots=a.out/'roots.txt';roots.write_text('ebpfos_checked_function\n')
 cases=[('same-declaration','shared.h',declaration,'',True),
        ('literal-change','shared.h',declaration,'',True),
        ('different-file','other.h',declaration,'',False),
        ('different-line','shared.h','\n'+declaration,'',False),
        ('different-tag','shared.h',declaration.replace('struct opaque','union opaque'),'',False),
        ('different-name','shared.h',declaration.replace('opaque','other_opaque'),'',False),
        ('complete-instead','shared.h',declaration.replace('struct opaque;','struct opaque { long n; };'),'',False),
        ('record-layout','shared.h',declaration.replace('unsigned value;','unsigned long value;'),'',False),
        ('record-field','shared.h',declaration.replace('unsigned value;','unsigned other;'),'',False),
        ('pointer-qualifier','shared.h',declaration.replace('struct opaque *p','const struct opaque *p'),'',False),
        ('argument-qualifier','shared.h',declaration,'const ',False)]
 for name,include,text,qualifier,accepted in cases:
  header.write_text(text);other.write_text(text)
  path=source(name,include,'',qualifier,2,literal='changed longer literal' if name=='literal-change' else 'old')
  if name=='record-field':path.write_text(path.read_text().replace('p->value','p->other'))
  unit=compile(name,path);out=a.out/(name+'-refreshed.bc')
  run(name,[a.tool,base,unit,roots,out],accepted)
  assert out.exists()==accepted
  checks.append(dict(case=name,accepted=accepted))
 header.write_text(declaration);other.write_text(declaration)
 unit=compile('updated',source('updated','shared.h','',value=2))
 run('existing-refusals',['python3',Path(__file__).with_name('test_refresh_internal_unit.py'),
      '--tool',a.tool,'--mutator',a.mutator,'--native',base,'--unit',unit,'--roots',roots,'--out',a.out/'existing'])
 (a.out/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(controls=len(checks)+14,checks=checks,kvm=False)))
