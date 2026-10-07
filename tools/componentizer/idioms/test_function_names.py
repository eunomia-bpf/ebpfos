#!/usr/bin/env python3
"""Match loaded BTF names to distinct source symbols without suffix guessing."""
import argparse
import csv
import io
import subprocess
import tempfile
from pathlib import Path

IR = '''source_filename="fixture.c"
declare void @outside()
define void @source.3570() !dbg !4 {
ret void,!dbg !6
}
define void @caller() !dbg !7 {
call void @source.3570(),!dbg !8
ret void,!dbg !8
}
!llvm.dbg.cu=!{!0}
!llvm.module.flags=!{!2}
!0=distinct !DICompileUnit(language:DW_LANG_C11,file:!1,producer:"control",isOptimized:true,runtimeVersion:0,emissionKind:FullDebug)
!1=!DIFile(filename:"fixture.c",directory:"/")
!2=!{i32 2,!"Debug Info Version",i32 3}
!4=distinct !DISubprogram(name:"source",scope:!1,file:!1,line:1,type:!5,spFlags:DISPFlagDefinition,unit:!0)
!5=!DISubroutineType(types:!9)
!6=!DILocation(line:1,scope:!4)
!7=distinct !DISubprogram(name:"caller",scope:!1,file:!1,line:2,type:!5,spFlags:DISPFlagDefinition,unit:!0)
!8=!DILocation(line:2,scope:!7)
!9=!{null}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    cases = {
        'lto_symbol': (IR, None),
        'linkage_name': (IR.replace('name:"source",', 'name:"source",linkageName:"source.3570",'), None),
        'ambiguous': (IR.replace('name:"caller",', 'name:"source",'), 'ambiguous function debug name'),
        'missing': (IR.replace('() !dbg !7', '()'), 'missing function debug name'),
        'empty': (IR.replace('name:"source",', 'name:"",'), 'missing function debug name'),
    }
    with tempfile.TemporaryDirectory(prefix='function-names-') as directory:
        path = Path(directory)/'fixture.ll'
        for name, (source, error) in cases.items():
            path.write_text(source)
            result = subprocess.run([args.tool.resolve(), '--names', path], text=True, capture_output=True)
            assert path.read_text() == source
            if error:
                assert result.returncode and error in result.stderr, (name, result)
                assert not result.stdout, (name, result.stdout)
            else:
                assert not result.returncode, (name, result.stderr)
                rows = list(csv.DictReader(io.StringIO(result.stdout), delimiter='\t'))
                assert rows == [{'symbol': 'caller', 'btf_name': 'caller'},
                                {'symbol': 'source.3570', 'btf_name': 'source'}], (name, rows)
            print(name, 'PASS', flush=True)


if __name__ == '__main__':
    main()
