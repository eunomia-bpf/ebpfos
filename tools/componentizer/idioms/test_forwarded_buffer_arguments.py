#!/usr/bin/env python3
"""Scoped host controls for unchanged, checked buffer/count forwarding."""
import argparse,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('plugin','btf','legacy_btf','out'):p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 source='''typedef unsigned long word;
#define SZ(n) __attribute__((btf_decl_tag("arg:sz:" #n)))
#define RO __attribute__((btf_decl_tag("arg:readonly")))
#define ADDRESS __attribute__((btf_decl_tag("arg:address")))
#define USER __attribute__((btf_type_tag("user")))
#define NOINLINE __attribute__((noinline))
NOINLINE word sink(void *dst SZ(2),const void USER *src ADDRESS,word n) {asm volatile("" : : "r"(dst),"r"(src),"r"(n) : "memory");return n;}
NOINLINE word reader(const void *p SZ(1) RO,word n) {asm volatile("" : : "r"(p),"r"(n) : "memory");return n;}
NOINLINE word forward(void *dst,const void USER *src,word n) {return sink(dst,src,n);}
NOINLINE word outer(void *dst,const void USER *src,word n) {return forward(dst,src,n);}
NOINLINE word nonnull_buffer(void *dst __attribute__((btf_decl_tag("arg:nonnull"))),const void USER *src,word n) {return sink(dst,src,n);}
NOINLINE word nonnull_address(void *dst,const void USER *src __attribute__((btf_decl_tag("arg:nonnull"))),word n) {return sink(dst,src,n);}
NOINLINE word read_forward(const void *p,word n) {return reader(p,n);}
NOINLINE word direct_access(void *dst,const void USER *src,word n) {*(char *)dst=1;return sink(dst,src,n);}
NOINLINE word changed_count(void *dst,const void USER *src,word n) {return sink(dst,src,n+1);}
NOINLINE word changed_pointer(void *dst,const void USER *src,word n) {return sink((char *)dst+1,src,n);}
NOINLINE word narrow(void *dst,const void USER *src,unsigned n) {return sink(dst,src,n);}
NOINLINE word signed_count(void *dst,const void USER *src,long n) {return sink(dst,src,n);}
NOINLINE word conflicting(void *dst,const void USER *src,word n,word m) {return sink(dst,src,n)+sink(dst,src,m);}
NOINLINE word address_access(void *dst,const void USER *src,word n) {return sink(dst,src,n)+*(const char *)src;}
NOINLINE word unknown_tag(void *dst __attribute__((btf_decl_tag("arg:trusted"))),const void USER *src,word n) {return sink(dst,src,n);}
NOINLINE word lifetime(void __attribute__((btf_type_tag("rcu"))) *dst,const void USER *src,word n) {return sink(dst,src,n);}
extern word unavailable(void *dst SZ(2),const void USER *src ADDRESS,word n);
NOINLINE word unknown_declaration(void *dst,const void USER *src,word n) {return unavailable(dst,src,n);}
NOINLINE word const_to_writer(const void *dst,const void USER *src,word n) {return sink((void *)dst,src,n);}
'''
 (a.out/'source.c').write_text(source);commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=argv,rc=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 run('source',['clang-18','-target','bpf','-O1','-g','-fvisibility=hidden','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
 run('describe',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'source.bc','-o',a.out/'described.bc'],env)
 log=(a.out/'describe.log').read_text()
 positive=['forward','outer','read_forward','nonnull_buffer']
 negative=['direct_access','changed_count','changed_pointer','narrow','signed_count','conflicting','address_access','unknown_tag','lifetime','unknown_declaration','const_to_writer','nonnull_address']
 for name in positive:assert 'FORWARDED_BUFFER_ARGUMENTS '+name+' ' in log,log
 for name in negative:assert 'FORWARDED_BUFFER_ARGUMENTS '+name+' ' not in log,log
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'described.bc'])
 run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'described.bc','-o',a.out/'twice.bc'],env)
 before=run('described-ir',['llvm-dis-18',a.out/'described.bc','-o','-']);after=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
 assert before.splitlines()[1:]==after.splitlines()[1:]
 assert 'arg:readonly' in before and '__ebpfos_forwarded_address' in before
 run('legacy',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'source.bc','-o',a.out/'legacy.bc'],dict(os.environ,EBPFOS_TYPE_BTF=str(a.legacy_btf.resolve())))
 assert 'FORWARDED_BUFFER_ARGUMENTS ' not in (a.out/'legacy.log').read_text()
 result=dict(positives=len(positive),refusals=len(negative),unchanged_instructions=True,idempotent=True,legacy_gate=True)
 (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
