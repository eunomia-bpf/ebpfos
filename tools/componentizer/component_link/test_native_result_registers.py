#!/usr/bin/env python3
"""Check result restoration and refused drafts on an actual compiled C unit."""
import argparse,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','abi','input','image','old-image','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--function',required=True);p.add_argument('--source-field',default='value');p.add_argument('--plugin',type=Path);a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
 def run(label,args):
  q=subprocess.run(list(map(str,args)),capture_output=True);(a.out/(label+'.log')).write_bytes(q.stdout+q.stderr);q.check_returncode();return q.stdout.decode()
 source=run('input',['llvm-dis-18',a.input,'-o','-']);members=a.work/'members';members.write_text(a.function+'\n')
 checks=[]
 cases=[('positive',source,a.image,True),
  ('missing-operation',source,a.old_image,False),
  ('missing-marker',source.replace('"ebpfos.integer.result"="{i64;i64;}"',''),a.image,False),
  ('different-storage',source.replace('"{i64;i64;}"','"{i32;i64;}"'),a.image,False),
  ('captured-output',source.replace('ptr nocapture writeonly %integer.result','ptr writeonly %integer.result'),a.image,False),
  ('readonly-output',source.replace('ptr nocapture writeonly %integer.result','ptr nocapture readonly %integer.result'),a.image,False),
  ('existing-caller',source+'\ndefine void @existing_caller(i64 %x,ptr %out) { call void @'+a.function+'(i64 %x,ptr %out)\nret void\n}\n',a.image,False),
  ('different-source-field',source.replace('name: "'+a.source_field+'"','name: "other_field"'),a.image,False)]
 for label,text,image,expected in cases:
  before=a.work/(label+'.ll');before.write_text(text);after=a.work/(label+'.bc');report=a.out/(label+'.json')
  run(label,[a.tool,before,image,members,after,report]);rows=json.loads(report.read_text());restored=rows[0]['status']=='registers_restored'
  assert restored==expected,(label,rows)
  if expected:
   run(label+'-abi',[a.abi,after,image,members,a.out/(label+'-abi.json')])
   output=run(label+'-IR',['llvm-dis-18',after,'-o','-'])
   assert '"ebpfos.native-result2"'in output and 'native.result = alloca'not in output
  else:
   normalized=run(label+'-before',['opt-18','-S',before,'-o','-']).splitlines()[1:]
   output=run(label+'-after',['llvm-dis-18',after,'-o','-']).splitlines()[1:]
   assert normalized==output,(label,'refused draft changed')
  if a.plugin:
   plugin_output=a.work/(label+'-pass.bc')
   env=dict(os.environ,EBPFOS_TYPE_BTF=str(image.resolve()))
   q=subprocess.run(['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-register-arguments,verify',str(before),'-o',str(plugin_output)],capture_output=True,env=env)
   (a.out/(label+'-pass.log')).write_bytes(q.stdout+q.stderr);q.check_returncode()
   for arm,unit in [('cli',after),('pass',plugin_output)]:
    run(label+'-'+arm+'-object',['llc-18','-mcpu=v3','-filetype=obj',unit,'-o',a.work/(label+'-'+arm+'.o')])
   assert (a.work/(label+'-cli.o')).read_bytes()==(a.work/(label+'-pass.o')).read_bytes(),(label,'CLI/pass object mismatch')
  checks.append(dict(case=label,restored=restored,pass_=True))
 (a.out/'summary.json').write_text(json.dumps(checks));print(json.dumps(checks))
if __name__=='__main__':main()
