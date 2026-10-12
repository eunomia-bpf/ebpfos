#!/usr/bin/env python3
"""Host checks for the generic source byte-buffer/count description."""
import argparse,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--btf',type=Path,required=True);p.add_argument('--legacy-btf',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 source='''typedef unsigned long word;
#define USER __attribute__((btf_type_tag("user")))
struct record { word value; };
word ordinary(void *a,const void *b,word n){if(n>64)return 0;while(n){*(char *)a=*(const char *)b;a=(char *)a+1;b=(const char *)b+1;--n;}return n;}
word address(void *a,const void USER *b,word n){__builtin_memcpy(a,b,n);return n;}
word signed_count(void *a,const void *b,long n){if(n)*(char *)a=*(const char *)b;return n;}
word ambiguous(void *a,const void *b,word n,word m){if(n>m)*(char *)a=*(const char *)b;return n;}
word record_input(struct record *a,const struct record *b,word n){if(n)a->value=b->value;return n;}
word no_memory(void *a,const void *b,word n){return a==b?n:0;}
word unused_count(void *a,const void *b,word n){*(char *)a=*(const char *)b;return 0;}
word fixed_extent(void *a,const void *b,word n){if(n)*(word *)a=*(const word *)b;return n;}
int compare_bytes(const void *a,const void *b,word n){while(n){unsigned char x=*(const unsigned char *)a,y=*(const unsigned char *)b;if(x!=y)return (int)x-y;a=(const char *)a+1;b=(const char *)b+1;--n;}return 0;}
word independent_ranges(void *a,const void *b,int input_size,int output_size,word prefix){const char *input_end=(const char *)b+input_size;char *output_end=(char *)a+output_size;if(prefix>64)return 0;while((const char *)b<input_end && (char *)a<output_end){*(char *)a=*(const char *)b;a=(char *)a+1;b=(const char *)b+1;}return prefix;}
word interior_offset(void *a,const void *b,word n,int offset){__builtin_memcpy((char *)a+offset,b,n);return n;}
word integer_offset(void *a,const void *b,word n,int offset){__builtin_memcpy((void *)((word)a+offset),b,n);return n;}
word scalar_payload(void *a,const void *b,word n,int payload){__builtin_memcpy(a,b,n);return (word)payload;}
word numeric_digits(void *a,const void *b,word number){while(number){*(char *)a=(char)(number%10)+*(const char *)b;a=(char *)a+1;number/=10;}return number;}
word element_count(void *a,const void *b,word n){while(n){*(word *)a=*(const word *)b;a=(char *)a+8;b=(const char *)b+8;--n;}return n;}
word byte_count(void *a,const void *b,word n){while(n>=8){*(word *)a=*(const word *)b;a=(char *)a+8;b=(const char *)b+8;n-=8;}return n;}
'''
 (a.out/'source.c').write_text(source);commands=[]
 def run(label,argv,env=None):
  r=subprocess.run(list(map(str,argv)),capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append({'label':label,'argv':list(map(str,argv)),'rc':r.returncode});(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 run('source',['clang-18','-target','bpf','-O1','-g','-fvisibility=hidden','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str(a.btf.resolve())}
 run('describe',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'source.bc','-o',a.out/'described.bc'],env)
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'described.bc'])
 log=(a.out/'describe.log').read_text()
 for name in ['ordinary','address','scalar_payload','byte_count']:assert 'BUFFER_SIZE_ARGUMENTS '+name+' arguments=2' in log,log
 for name in ['signed_count','ambiguous','record_input','no_memory','unused_count','fixed_extent','compare_bytes','independent_ranges','interior_offset','integer_offset','numeric_digits','element_count']:assert 'BUFFER_SIZE_ARGUMENTS '+name+' ' not in log,log
 run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'described.bc','-o',a.out/'twice.bc'],env)
 text=run('described-ir',['llvm-dis-18',a.out/'described.bc','-o','-']);twice=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
 assert text.splitlines()[1:]==twice.splitlines()[1:]
 assert all(x in text for x in ['arg:sz:2','arg:readonly','arg:address'])
 run('legacy-image',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-call-types,verify',a.out/'source.bc','-o',a.out/'legacy.bc'],{**os.environ,'EBPFOS_TYPE_BTF':str(a.legacy_btf.resolve())})
 assert 'BUFFER_SIZE_ARGUMENTS ' not in (a.out/'legacy-image.log').read_text()
 legacy=run('legacy-ir',['llvm-dis-18',a.out/'legacy.bc','-o','-'])
 assert 'arg:sz:' not in legacy and 'arg:address' not in legacy
 result={'positive_functions':4,'excluded_functions':12,'instructions_identical':True,'idempotent':True,'user_address_nondereferenceable_contract':True}
 (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
