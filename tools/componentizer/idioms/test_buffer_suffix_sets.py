#!/usr/bin/env python3
"""Source suffix structure and absence-of-descriptor controls; KVM is separate."""
import argparse, json, subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 p.add_argument('--plugin',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 source='''typedef unsigned long word;
word suffix(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word left=n/3;__builtin_memset((char*)a+(n-left),89,left);return left;}
word complete(void *a,const void *b,word n){__builtin_memcpy(a,b,n);__builtin_memset(a,89,n);return n;}
word wrong_offset(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word left=n/3;__builtin_memset((char*)a+left,89,left);return left;}
word wrong_length(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word left=n/3;__builtin_memset((char*)a+(n-left),89,n);return left;}
word volatile_set(void *a,const void *b,word n){__builtin_memcpy(a,b,n);word left=n/3;volatile char *v=(char*)a+(n-left);while(left--)*v++=89;return n;}
word signed_count(void *a,const void *b,long n){__builtin_memcpy(a,b,n);long left=n/3;__builtin_memset((char*)a+(n-left),89,left);return left;}
word signed_left(void *a,const void *b,word n,long left){__builtin_memcpy(a,b,n);__builtin_memset((char*)a+((long)n-left),89,(word)left);return left;}
word guarded_left(void *a,const void *b,word n,long left){__builtin_memcpy(a,b,n);if((word)left<=n)__builtin_memset((char*)a+((long)n-left),89,(word)left);return left;}
'''
 (a.out/'source.c').write_text(source)
 def run(label,argv):
  r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout,r.stderr
 run('compile',['clang-18','-O1','-g','-emit-llvm','-S',a.out/'source.c','-o',a.out/'source.ll'])
 text=(a.out/'source.ll').read_text()
 (a.out/'bound.ll').write_text(text+'\n!ebpfos.koperation.bindings=!{!99999}\n!99999=!{!"buffer_stosb",i32 101}\n')
 argv=['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-memory-loops,verify','-S']
 _,log=run('bound',[*argv,a.out/'bound.ll','-o',a.out/'bound-output.ll'])
 assert all('BUFFER_SUFFIX_SET '+name+'\n' in log for name in ('suffix','complete','guarded_left')),log
 for name in ('wrong_offset','wrong_length','volatile_set','signed_count','signed_left'):
  assert 'BUFFER_SUFFIX_SET '+name+'\n' not in log,(name,log)
 _,legacy=run('legacy',[*argv,a.out/'source.ll','-o',a.out/'legacy-output.ll'])
 assert 'BUFFER_SUFFIX_SET' not in legacy and 'BUFFER_SIZE_ARGUMENTS' not in legacy
 _,repeat=run('repeat',[*argv,a.out/'bound-output.ll','-o',a.out/'repeat-output.ll'])
 assert 'BUFFER_SUFFIX_SET' not in repeat
 (a.out/'summary.json').write_text(json.dumps(dict(positive=3,excluded=5,legacy_unchanged=True,idempotent=True))+'\n')
 print('BUFFER_SUFFIX_HOST positive=3 excluded=5 legacy=1 idempotent=1')
if __name__=='__main__':main()
