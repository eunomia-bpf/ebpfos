#!/usr/bin/env python3
"""Reproduce lost source-call locations in static bounded callbacks."""
import argparse,gzip,json,re,resource,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True);p.add_argument('--before',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));commands=[]
 def run(label,args,expected=0):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=r.returncode));(o/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));assert r.returncode==expected,(label,r.stderr.decode()[-1400:]);return r
 t=ROOT/'tests/typed-kernel-memory'
 run('observer',['clang-18','-O2','-g','-emit-llvm','-c',t/'callback_debug_observe.c','-o',o/'observer.bc'])
 for debug in [True,False]:
  name='source' if debug else 'bare'
  run(name,['clang-18','-O0',*(['-g'] if debug else []),'-Xclang','-disable-O0-optnone','-emit-llvm','-c',t/'callback_debug_source.c','-o',o/(name+'-raw.bc')])
  run(name+'-promote',['opt-18','-passes=mem2reg,verify',o/(name+'-raw.bc'),'-o',o/(name+'.bc')])
  run(name+'-link',['llvm-link-18',o/(name+'.bc'),o/'observer.bc','-o',o/(name+'-linked.bc')])
  before=run(name+'-before',['opt-18','-load-pass-plugin='+str(a.before.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify',o/(name+'-linked.bc'),'-o',o/(name+'-before.bc')],-6)
  assert b'must have a !dbg location' in before.stderr
  after=run(name+'-after',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-bounded-loop-callbacks,verify',o/(name+'-linked.bc'),'-o',o/(name+'-after.bc')])
  assert b'independent_state=0' in after.stderr
  text=run(name+'-ir',['llvm-dis-18',o/(name+'-after.bc'),'-o','-']).stdout.decode()
  callback=re.search(r'^define internal .*?@callback_debug_counted\.bounded\.callback\(.*?^}',text,re.M|re.S).group()
  calls=[line for line in callback.splitlines() if 'call ' in line and '@callback_debug_observe(' in line]
  assert len(calls)==1 and '!dbg ' in calls[0]
  for parameter in ['index','context']:assert re.search(r'!DILocalVariable\(name: "'+parameter+r'", arg: [12],',text)
  # Diagnostic comparison only: never load bytecode with stripped contracts.
  run(name+'-old-unverified',['opt-18','-disable-verify','-load-pass-plugin='+str(a.before.resolve()),'-passes=ebpfos-bounded-loop-callbacks',o/(name+'-linked.bc'),'-o',o/(name+'-old-unverified.bc')])
  stripped=[]
  for arm,input in [('before',o/(name+'-old-unverified.bc')),('after',o/(name+'-after.bc'))]:
   run(name+'-'+arm+'-strip',['opt-18','-strip-debug','-passes=verify',input,'-o',o/(name+'-'+arm+'-stripped.bc')])
   stripped.append(run(name+'-'+arm+'-text',['llvm-dis-18',o/(name+'-'+arm+'-stripped.bc'),'-o','-']).stdout.decode().split('\n',1)[1])
  assert stripped[0]==stripped[1]
 (o/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 print('source_scopes=2 before_failures=2 after_verified=2 source_calls_retained=2 semantic_instruction_pairs=2 errors=0')
if __name__=='__main__':main()
