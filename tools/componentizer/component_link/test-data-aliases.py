#!/usr/bin/env python3
"""Linker data identities do not become native objects or size-only casts."""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path,required=True)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='component-data-alias-') as directory:
        build=Path(directory)
        (build/'members.txt').write_text('root\n')
        cases={
            'same':('i64','i64','global','storage\t1000\nview\t1000\n',None),
            'different_address':('i64','i64','global','storage\t1000\nview\t2000\n',None),
            'different_width':('i32','i64','global','storage\t1000\nview\t1000\n','incompatible linker data alias'),
            'same_size_shape':('[1 x i64]','i64','global','storage\t1000\nview\t1000\n','incompatible linker data alias'),
            'readonly':('i64','i64','constant','storage\t1000\nview\t1000\n','incompatible linker data alias'),
            'ambiguous':('i64','i64','global','storage\t1000\nview\t1000\nother\t1000\n','ambiguous linker data alias'),
            'duplicate':('i64','i64','global','storage\t1000\nview\t1000\nview\t1000\n','invalid or duplicate linker data symbol'),
        }
        for name,(storage,view,kind,symbols,failure) in cases.items():
            init='[i64 7]' if storage.startswith('[') else '7'
            text=f'@storage = {kind} {storage} {init}\n@view = external global {view}\n'
            if name=='ambiguous':text+='@other = global i64 9\n'
            text+='define i64 @root() { %value = load i64,ptr @view\nret i64 %value\n}\n'
            (build/'source.ll').write_text(text)
            (build/'symbols.tsv').write_text(symbols)
            result=subprocess.run([args.tool.resolve(),'--input',build/'source.ll','--members',build/'members.txt',
                '--out',build/'out.bc','--graph',build/'calls.tsv','--entry','root',
                '--data-symbols',build/'symbols.tsv'],capture_output=True,text=True)
            if failure:
                assert result.returncode and failure in result.stderr,(name,result.stderr)
            else:
                assert result.returncode==0,(name,result.stderr)
                ir=subprocess.check_output(['llvm-dis-18',build/'out.bc','-o','-'],text=True)
                if name=='same':
                    assert '@view' not in ir and 'load i64, ptr @storage' in ir
                    (build/'driver.c').write_text('extern unsigned long root(void); int main(void){return root()!=7;}\n')
                    subprocess.run(['clang-18',build/'driver.c',build/'out.bc','-o',build/'oracle'],check=True)
                    subprocess.run([build/'oracle'],check=True)
                else:assert '@view = external global i64' in ir and 'load i64, ptr @view' in ir
            print(name,'PASS',flush=True)
    print('COMPONENT_DATA_ALIAS_HOST_PASS controls=7')


if __name__=='__main__': main()
