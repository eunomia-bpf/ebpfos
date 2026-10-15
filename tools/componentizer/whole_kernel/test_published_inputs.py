#!/usr/bin/env python3
"""A load-only caller must use the published global's actual argument contract."""
import argparse,gzip,json,os,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
#ifdef IMAGE
struct node pool;
#endif
__attribute__((noinline)) word plain(struct node *p) { return p->value; }
__attribute__((noinline)) word untrusted(struct node *p __attribute__((btf_decl_tag("arg:untrusted")))) { return p->value; }
__attribute__((noinline)) void trusted(struct node *p __attribute__((btf_decl_tag("arg:trusted")))) { p->next=p; }
__attribute__((noinline)) void optional(struct node *p __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable")))) { if(p)p->next=p; }
__attribute__((noinline)) void bytes(struct node *p __attribute__((btf_decl_tag("arg:nonnull")))) { ++p->value; }
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ['tool','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode();return q.stdout.decode()
 source=a.out/'source.c';source.write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',source,'-o',a.out/'source.bc'])
 run('image',['clang-18','-target','bpf','-O1','-g','-DIMAGE','-c',source,'-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()));rows=[]
 for entry,before,after in [('plain',1,0),('untrusted',1,1),('trusted',1,1),('optional',1,1),('bytes',0,0)]:
  for arm,extra,expected in [('prediction',[],before),('published',['--published-contracts'],after)]:
   output=a.out/(entry+'-'+arm+'.bc');log=run(entry+'-'+arm,[a.tool,'--input',a.out/'source.bc','--entry',entry,'--btf',a.out/'image.o','--out',output,*extra],env)
   actual=sum(line.startswith('native_storage_input\t')for line in log.splitlines());assert actual==expected,(entry,arm,actual,log)
   run(entry+'-'+arm+'-verify',['opt-18','-passes=verify',output,'-disable-output'])
   run(entry+'-'+arm+'-source',['llvm-diff-18',a.out/'source.bc',output,entry])
   rows.append(dict(function=entry,mode=arm,native_inputs=actual,expected_native_inputs=expected,source_body_equal=True,executed=False))
 (a.out/'checks.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print('Ten argument-producer controls pass; all original bodies unchanged; no execution claim.')
if __name__=='__main__':main()
