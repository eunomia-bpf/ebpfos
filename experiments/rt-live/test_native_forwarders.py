#!/usr/bin/env python3
"""Check ABI-identical native forwarding and its required exclusions."""
import argparse,json,subprocess
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    source='''
declare !ebpfos.native.entry !0 i64 @native(i64) section ".ksyms"
declare i64 @unknown(i64)
@cell = global i64 0
define linkonce_odr i64 @forward(i64 %x) noinline {
 %y = call i64 @native(i64 %x), !ebpfos.native.entry !0
 ret i64 %y
}
define dso_local i64 @root(i64 %x) {
 %y = call i64 @forward(i64 %x)
 ret i64 %y
}
'''
    controls={
        'effects':'store i64 %x, ptr @cell',
        'arguments':'%z = add i64 %x, 1',
        'result':'%z = add i64 %y, 1',
        'unregistered':'',
        'interposable':''}
    for name,extra in controls.items():
        signature='weak' if name=='interposable' else 'linkonce_odr'
        target='unknown' if name=='unregistered' else 'native'
        argument='%z' if name=='arguments' else '%x'
        result='%z' if name=='result' else '%y'
        pre=extra if name!='result' else ''
        post=extra if name=='result' else ''
        source+=f'''define {signature} i64 @{name}(i64 %x) noinline {{
 {pre}
 %y = call i64 @{target}(i64 {argument}), !ebpfos.native.entry !0
 {post}
 ret i64 {result}
}}
define dso_local i64 @use_{name}(i64 %x) {{
 %y = call i64 @{name}(i64 %x)
 ret i64 %y
}}
'''
    source+='!0 = !{i64 1}\n'
    (a.out/'source.ll').write_text(source);(a.out/'members').write_text('root\n')
    commands=[['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'],
              [a.tool.resolve(),a.out/'source.bc',a.out/'after.bc','--inline-entry',a.out/'members'],
              ['llvm-dis-18',a.out/'after.bc','-o',a.out/'after.ll']]
    for command in commands:subprocess.run(list(map(str,command)),check=True)
    after=(a.out/'after.ll').read_text()
    assert 'call i64 @forward(' not in after
    root=after.split('define dso_local i64 @root(',1)[1].split('\n}',1)[0]
    assert 'call i64 @native(i64 %x)' in root and '!ebpfos.native.entry' in root
    for name in controls:assert f'call i64 @{name}(' in after,name
    (a.out/'summary.json').write_text(json.dumps(dict(inlined=1,negative_controls=len(controls),native_contract_retained=True))+'\n')
    print('one identical forwarder inlined; five exclusions preserved; native contract retained')
if __name__=='__main__':main()
