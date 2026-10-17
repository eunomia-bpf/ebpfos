#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One NULL-formal/scalar-packet family; complete returns and aliased stores."""
import argparse
import json
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
__attribute__((used,noinline)) word operation(word*p,word x,word y,word*q,word z,word*r,word*s,word*t) {
 word v=*p*13+*q*17+*r*29+*s*31+x*37+y*43+z*47;
 if(t) { v^=*t; *t+=x; }
 *p=v^(x>>7); *q+=y; *r^=z; *s+=x+z;
 return *p^*q^*r^*s;
}
'''
DRIVER = r'''
#include <stdio.h>
typedef unsigned long word;
extern word before_lowered(word*,word,word,word*,word,word*,word*);
extern word after_lowered(word*,word,word,word*,word,word*,word*);
int main(void) {
 unsigned aliases=0;
 for(unsigned i=0;i<8192;++i) {
  word seed=(word)i*0x9e3779b97f4a7c15UL, x=~seed,y=seed*65537,z=seed>>3;
  word a[4]={seed,~seed,seed*17,seed*31},b[4]={seed,~seed,seed*17,seed*31};
  unsigned q=i%4,r=(i/4)%4,s=(i/16)%4;
  word first=before_lowered(a,x,y,a+q,z,a+r,a+s);
  word second=after_lowered(b,x,y,b+q,z,b+r,b+s);
  if(first!=second)return 1;
  for(unsigned n=0;n<4;++n)if(a[n]!=b[n])return 2;
  aliases+=(q==0||r==0||s==0||q==r||q==s||r==s);
 }
 printf("result_store_pairs,8192\naliased_pairs,%u\ndifferences,0\n",aliases);return 0;
}
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    for name in ('tool','exporter','packet-exporter','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(); out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
        (out/(label+'.log')).write_bytes(r.stdout+r.stderr)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (out/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout.decode()
    run('caller-controls',[a.tool,out])
    run('composed-body-identical',['llvm-diff-18',out/'plain-after.bc',out/'compose-after.bc','after_lowered'])
    (out/'family.c').write_text(SOURCE);(out/'driver.c').write_text(DRIVER)
    (out/'family.def').write_text('NATIVE_FUNCTION(operation, operation, KF_DESTRUCTIVE)\n')
    (out/'requests').write_text('operation 128\n');(out/'names').write_text('operation\n')
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'family.c','-o',out/'source.bc'])
    original=run('source-ir',['llvm-dis-18',out/'source.bc','-o','-'])
    def export(label,text=original,definition=None,mask=128,expected=True):
        (out/(label+'.ll')).write_text(text)
        (out/(label+'-input.def')).write_text(definition or (out/'family.def').read_text())
        (out/(label+'.requests')).write_text('operation '+str(mask)+'\n')
        result=json.loads(run(label,[a.exporter,out/(label+'.ll'),out/(label+'-input.def'),out/(label+'.requests'),out/(label+'.bc'),out/(label+'.def')]))
        assert result['exported']==int(expected),(label,result)
        if expected:
            run(label+'-unchanged',['llvm-diff-18',out/'source.bc',out/(label+'.bc'),'operation'])
            assert (out/(label+'.def')).read_text().strip().endswith('KF_DESTRUCTIVE)')
        return result
    export('valid')
    run('native-object',['llc-18','-filetype=obj',out/'source.bc','-o',out/'source.o'])
    run('native-btf',['pahole','-j1','--btf_encode_detached='+str(out/'source.btf'),out/'source.o'])
    result=json.loads(run('retained-btf',[a.exporter,out/'source.bc',out/'family.def',out/'requests',out/'retained.bc',out/'retained.def',out/'source.btf',out/'retained.btf']))
    assert result['exported']==1,result
    assert '.source-null-formals\"' in (out/'retained.def').read_text()
    run('retained-original-unchanged',['llvm-diff-18',out/'source.bc',out/'retained.bc','operation'])
    run('retained-projection-identical',['llvm-diff-18',out/'valid.bc',out/'retained.bc','__ebpfos_native_null_128_operation'])
    named=SOURCE.replace('word*t)', 'word*t__sz)').replace('if(t)', 'if(t__sz)').replace('*t;', '*t__sz;').replace('*t+=', '*t__sz+=')
    (out/'named.c').write_text(named)
    run('named-source',['clang-18','-O1','-g','-emit-llvm','-c',out/'named.c','-o',out/'named.bc'])
    run('named-object',['llc-18','-filetype=obj',out/'named.bc','-o',out/'named.o'])
    run('named-btf',['pahole','-j1','--btf_encode_detached='+str(out/'named.btf'),out/'named.o'])
    result=json.loads(run('dependent-name-refuses',[a.exporter,out/'named.bc',out/'family.def',out/'requests',out/'named-output.bc',out/'named.def',out/'named.btf',out/'named-output.btf']))
    assert result['exported']==0 and 'explicit contract projection' in result['entries'][0]['reason'],result
    export('contract',definition=(out/'family.def').read_text()+'NATIVE_ARG(operation, 7, "arg:nullable")\n',expected=False)
    export('live-contract',definition=(out/'family.def').read_text()+'NATIVE_ARG(operation, 0, "arg:trusted")\n',expected=False)
    export('scalar',mask=2,expected=False);export('outside',mask=256,expected=False);export('empty',mask=0,expected=False)
    export('missing-debug',text='\n'.join(s for s in original.splitlines() if '@llvm.dbg.value(' not in s or s.startswith('declare ')),expected=False)
    export('nonnull',text=original.replace('ptr noundef %7','ptr noundef nonnull %7'),expected=False)
    result=json.loads(run('packet',[a.packet_exporter,out/'valid.bc',out/'valid.def',out/'names',out/'native.bc',out/'packet.def']))
    assert result['exported']==1 and result['entries'][0]['argument_order']==[0,3,5,6,1,2,4],result
    native=run('native-ir',['llvm-dis-18',out/'native.bc','-o','-'])
    import re
    for name in ['__ebpfos_native_null_128_operation','__ebpfos_native_packet___ebpfos_native_null_128_operation']:
        body=re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',native,re.M|re.S)
        assert body and not re.search(r'call [^\n]*@(?:operation|__ebpfos_native_null_128_operation)\(',body[1]),name
    run('packet-unchanged',['llvm-diff-18',out/'source.bc',out/'native.bc','operation'])
    run('build',['clang-18','-O2','-static',out/'native.bc',out/'plain-before.bc',out/'plain-after.bc',out/'driver.c','-o',out/'family'])
    text=run('host-differential',[out/'family'])
    assert 'result_store_pairs,8192\n' in text and text.endswith('differences,0\n'),text
    summary=dict(caller_controls=29,export_controls=8,btf_controls=2,host_pairs=8192,original_body_unchanged=True,forwarders=0,kvm_claim=False)
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
