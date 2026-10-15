#!/usr/bin/env python3
"""Host controls: one library retains every load root and real direct call."""
import argparse,os,subprocess,tempfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--driver',type=Path,required=True);p.add_argument('--btf',type=Path,required=True)
    a=p.parse_args();env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    def run(args):return subprocess.check_output(list(map(str,args)),env=env,stderr=subprocess.STDOUT,text=True)
    with tempfile.TemporaryDirectory(prefix='component-driver-') as directory:
        w=Path(directory);source=w/'source.c';bc=w/'source.bc';output=w/'component.bc'
        source.write_text('__attribute__((noinline)) unsigned leaf(unsigned x) { return x+7; }\n__attribute__((noinline)) unsigned caller(unsigned x) { return leaf(x)^31; }\n')
        run(['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',source,'-o',bc])
        entries=w/'entries';entries.write_text('leaf\ncaller\n')
        run([a.driver.resolve(),'--input',bc,'--entry-list',entries,'--btf',a.btf.resolve(),'--out',output])
        run(['opt-18','-passes=verify',output,'-disable-output'])
        run(['llvm-diff-18',bc,output,'leaf','caller'])
        text=run(['llvm-dis-18',output,'-o','-'])
        roots=[line for line in text.splitlines() if line.startswith('define ') and '@__wk_load_component' in line]
        assert len(roots)==1 and all('section "syscall"' in line for line in roots),roots
        assert text.count('@__wk_license =')==1
        assert 'call i32 @leaf(' in text
        obj=w/'component.o';run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj])
        symbols=run(['llvm-nm-18','--defined-only',obj]);assert '__wk_load_component' in symbols and '__wk_load_test_0' not in symbols and '__wk_load_test_1' not in symbols
        # The existing single-entry interface still creates its original root.
        single=w/'single.bc';run([a.driver.resolve(),'--input',bc,'--entry','caller','--btf',a.btf.resolve(),'--out',single]);run(['llvm-diff-18',bc,single,'leaf','caller'])
        assert '@__wk_load_test(' in run(['llvm-dis-18',single,'-o','-'])
        for label,body in [('duplicate','leaf\nleaf\n'),('missing','leaf\nabsent\n'),('empty','')]:
            entries.write_text(body);bad=w/(label+'.bc')
            result=subprocess.run(list(map(str,[a.driver.resolve(),'--input',bc,'--entry-list',entries,'--btf',a.btf.resolve(),'--out',bad])),env=env,capture_output=True)
            assert result.returncode and not bad.exists(),label
    print('component driver: one ELF root retained, one license, unchanged bodies/direct edge, single-entry compatibility, three full-set refusals')
if __name__=='__main__':main()
