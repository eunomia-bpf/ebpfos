#!/usr/bin/env python3
"""Bind word captures under the existing immutable native storage contract."""
import argparse,gzip,json,os,re,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','plugin','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
    def run(label,argv,expected=0,env=None):
        argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,env=env)
        commands.append(dict(label=label,argv=argv,rc=q.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
        assert q.returncode==expected,(label,q.returncode,q.stderr.decode()[-2000:]);return q
    root=Path(__file__).resolve().parents[3];gen=a.out/'vocabulary'
    run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen])
    positives=[('zero','unsigned long','0','unsigned'),('one','unsigned long','1','unsigned'),
        ('high','unsigned long','1UL<<63','unsigned'),('max','unsigned long','~0UL','unsigned'),
        ('signed','long','-1','signed'),('alias','word','17','alias'),
        ('qualified','const unsigned long','19','const'),('pointer','struct node *','0','pointer')]
    negatives=['mutable','unbound','store','escape','atomic','width','sign','second-allocation','wrong-group','contract']
    for case,kind,initial,mode in positives+[(n,'unsigned long','7','unsigned')for n in negatives]:
        d=a.out/case;d.mkdir(exist_ok=True);positive=case not in negatives
        common='typedef unsigned long word; struct node {unsigned long value;};\n'
        section=''if case=='mutable'else' __attribute__((section(".data..ro_after_init")))'
        (d/'native.c').write_text(common+kind+' target'+section+'='+initial+'; int main(void){return 0;}\n')
        run(case+'-native',['clang-18','-O0','-g','-gdwarf-5','-no-pie','-Wl,--unique=.data..ro_after_init',d/'native.c','-o',d/'native'])
        run(case+'-types',[gen,d/'native','contract'if case=='contract'else mode,d/'types.btf'])
        run(case+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'types.btf'),d/'native',d/'image'])
        capture='__ebpfos_captured_runtime_ptr_target';sourceKind='unsigned int'if case=='width'else'long'if case=='sign'else kind
        read='*(volatile const unsigned long *)&'+capture if case=='qualified'else capture
        source=common+sourceKind+' '+capture+'=0;\n'+sourceKind+' observe(void){return '+read+';}\n'
        if case=='store':source+='void update(unsigned long x){'+capture+'=x;}\n'
        if case=='escape':source+='unsigned long *escape(void){return &'+capture+';}\n'
        if case=='second-allocation':source+='unsigned long target=0; unsigned long second(void){return target;}\n'
        (d/'source.c').write_text(source)
        run(case+'-source',['clang-18','-O0','-g','-target','bpf','-S','-emit-llvm',d/'source.c','-o',d/'source.ll'])
        text=(d/'source.ll').read_text();state='unbound'if case=='unbound'else'bound';group='runtime_ptr_other'if case=='wrong-group'else'runtime_ptr_target'
        text='\n'.join(v+', !ebpfos.runtime.capture !90001'if v.startswith('@'+capture+' =')else v for v in text.splitlines())+'\n!90001 = !{!"'+group+'", !"'+state+'"}\n'
        if case=='atomic':text=text.replace('load i64, ptr @'+capture+', align 8','load atomic i64, ptr @'+capture+' seq_cst, align 8')
        (d/'input.ll').write_text(text)
        for arm,tool in [('before',a.before),('after',a.after)]:
            expected=positive and (arm=='after'or case=='pointer')
            q=run(case+'-'+arm,[tool.resolve(),d/'input.ll',d/'image',d/(arm+'.bc')]);bindings=json.loads(q.stdout)
            bound=[x for x in bindings if x['status']=='typed kernel symbol'and x['symbol']=='target']
            captureBound=not any(x.get('symbol')==capture for x in bindings)
            assert captureBound==expected and (not expected or len(bound)==1),(case,arm,bindings)
            q=run(case+'-'+arm+'-strict',[tool.resolve(),d/'input.ll',d/'image',d/(arm+'-strict.bc'),'--require-bound'],0 if expected else 6)
            restored=run(case+'-'+arm+'-text',['llvm-dis-18',d/(arm+'.bc'),'-o','-']).stdout.decode()
            if expected:restored=re.sub(r'@target(?=[^a-zA-Z0-9_.$]|$)','@'+capture,restored)
            (d/(arm+'-projected.ll')).write_text(restored)
            run(case+'-'+arm+'-body',['llvm-diff-18',d/'input.ll',d/(arm+'-projected.ll'),'observe'])
            assert not any(tag in restored for tag in ['arg:nonnull','arg:trusted','arg:nullable'])
            run(case+'-'+arm+'-repeat',[tool.resolve(),d/(arm+'.bc'),d/'image',d/(arm+'-repeat.bc')])
            run(case+'-'+arm+'-idempotent',['llvm-diff-18',d/(arm+'.bc'),d/(arm+'-repeat.bc')])
            reason=next((x['status']for x in bindings if x.get('symbol')==capture),'typed kernel symbol')
            rows.append(dict(case=case,arm=arm,capture_bound=expected,reason=reason,body_equal=True,executed=False))
        env={k:v for k,v in os.environ.items()if not k.startswith(('EBPFOS_','P_X86_'))};env['EBPFOS_TYPE_BTF']=str((d/'image').resolve())
        run(case+'-plugin',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-native-kernel-globals,verify',d/'input.ll','-o',d/'compiler.bc'],0 if positive else -6,env)
        if positive:run(case+'-plugin-identical',['llvm-diff-18',d/'after.bc',d/'compiler.bc'])
    (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
