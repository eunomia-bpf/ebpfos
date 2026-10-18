#!/usr/bin/env python3
"""Keep opaque-assembly storage obligations without private kernel copies."""
import argparse,gzip,json,os,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
    root=Path(__file__).resolve().parents[3]
    def run(label,command,expected=0,env=None):
        command=list(map(str,command));q=subprocess.run(command,capture_output=True,env=env)
        commands.append(dict(label=label,argv=command,rc=q.returncode))
        (a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
        (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        assert q.returncode==expected,(label,q.returncode,q.stderr.decode()[-1800:])
        return q.stdout.decode()
    generator=a.out/'vocabulary'
    run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),
        '-I'+str(root/'kernel/tools/include'),Path(__file__).with_name('test_runtime_capture_storage.cpp'),
        '-l:libbpf.so.1','-lelf','-lz','-o',generator])
    cases=[('opaque', 'unsigned long','target','opaque',True),
           ('named-assembly','unsigned long','target','mov target, %rax',True),
           ('module-data','unsigned long','target','module-data',True),
           ('missing','unsigned long','missing','opaque',False),
           ('width','unsigned int','target','opaque',False),
           ('contract','unsigned long','target','opaque',False),
           ('mutable-capture','unsigned long','__ebpfos_captured_runtime_ptr_target','opaque',False),
           ('ordinary-use','unsigned long','target',None,True),
           ('dead','unsigned long','target','',False)]
    for name,kind,symbol,assembly,bound in cases:
        d=a.out/name;d.mkdir(exist_ok=True)
        (d/'native.c').write_text('unsigned long target=7;int main(void){return 0;}\n')
        run(name+'-native',['clang-18','-O0','-g','-no-pie',d/'native.c','-o',d/'native'])
        run(name+'-types',[generator,d/'native','contract'if name=='contract'else'unsigned',d/'types.btf'])
        run(name+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'types.btf'),d/'native',d/'image'])
        body='return target+x;'if assembly is None else ('__asm__ volatile('+json.dumps(assembly)+');'if assembly and assembly!='module-data'else'')+'return x*3+1;'
        module='__asm__(".pushsection .discard.storage_test,\\\"\\\",@progbits\\n.byte 0\\n.popsection");\n'if assembly=='module-data'else''
        (d/'source.c').write_text(module+kind+' '+symbol+'=999; unsigned long observe(unsigned long x){'+body+'}\n')
        run(name+'-source',['clang-18','-O0','-g','-target','bpf','-S','-emit-llvm',d/'source.c','-o',d/'source.ll'])
        source=(d/'source.ll').read_text()
        if name=='mutable-capture':
            source='\n'.join(l+', !ebpfos.runtime.capture !90001'if l.startswith('@'+symbol+' =')else l for l in source.splitlines())+'\n!90001 = !{!"runtime_ptr_target", !"bound"}\n'
            (d/'source.ll').write_text(source)
        for arm,plugin in [('before',a.before),('after',a.after)]:
            admitted=name in ['dead','ordinary-use']or(arm=='after'and bound)
            env=dict(os.environ,EBPFOS_TYPE_BTF=str((d/'image').resolve()))
            text=run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-native-kernel-globals,verify',d/'source.ll','-o',d/(arm+'.bc')],0 if admitted else -6,env)
            if admitted:
                after=run(name+'-'+arm+'-dis',['llvm-dis-18',d/(arm+'.bc'),'-o','-'])
                if bound:
                    line=next(l for l in after.splitlines()if l.startswith('@target ='))
                    assert 'external'in line and 'section ".ksyms"'in line,(name,line)
                assert all(t not in after for t in ['arg:trusted','arg:nonnull','arg:nullable'])
                run(name+'-'+arm+'-body',['llvm-diff-18',d/'source.ll',d/(arm+'.bc'),'observe'])
            checks.append(dict(case=name,arm=arm,storage_complete=admitted,typed_binding=admitted and bound,executed=False))
    (a.out/'checks.json.gz').write_bytes(gzip.compress(json.dumps(checks).encode()))
    print('OPAQUE_STORAGE_CONTROLS',len(cases),'arms',len(checks),'read facts 0')

if __name__=='__main__':main()
