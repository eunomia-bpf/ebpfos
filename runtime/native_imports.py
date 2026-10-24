"""Expose unchanged source functions through ordinary Linux GPL exports."""
import gzip
import json
import shlex
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path


def prepare_sources(functions, rows, base, source, work, out, tool_source, run, data_imports=None, public_exports=None):
    from runtime.native_entries import source_member
    wanted=set(Path(functions).read_text().split())
    data=json.loads(Path(data_imports).read_text()) if data_imports else []
    exports=json.loads(Path(public_exports).read_text()) if public_exports else []
    export_functions={row['function'] for row in exports if 'function' in row}
    owners={row['owner'] for row in data+exports if 'variable' in row}
    groups=defaultdict(list);direct_groups=defaultdict(list)
    for row in rows:
        if row['function'] in wanted|owners|export_functions:
            if row.get('source_error'):raise ValueError(row['source_error'])
            names=groups[source_member(row)]
            if row['function'] in wanted:names.append(row['function'])
            names.extend(item['variable'] for item in data if item['owner']==row['function'])
            direct=direct_groups[source_member(row)]
            if row['function'] in export_functions:direct.append(row['function'])
            direct.extend(item['variable'] for item in exports if item.get('owner')==row['function'])
    if set(name for names in groups.values() for name in names)!=wanted|{row['variable'] for row in data}:
        raise ValueError('native import source missing')
    expected_exports={row.get('function',row.get('variable')) for row in exports}
    if set(name for names in direct_groups.values() for name in names)!=expected_exports:
        raise ValueError('native export source missing')
    work.mkdir(parents=True,exist_ok=True)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    tool=work/'native-imports'
    run('native-import-tool',['clang++-18',*flags,'-std=c++17','-O1',tool_source,'-o',tool])
    imports=[];exported=[]
    for index,(member,names) in enumerate(sorted(groups.items())):
        target=source/member.with_suffix('.c')
        original=target.with_name(target.stem+'.native-original.c')
        if not original.exists():shutil.copyfile(target,original)
        names_file=work/(str(index)+'.names');names_file.write_text('\n'.join(names)+'\n')
        report=work/(str(index)+'.json')
        direct=work/(str(index)+'.exports');direct.write_text('\n'.join(direct_groups[member])+'\n')
        run('native-import-source-'+str(index),[tool,base/member,names_file,original,target,report,direct])
        document=json.loads(report.read_text());exported.extend(document['exports'])
        for item in document['imports']:
            if 'variable' in item:
                owner,=[row['owner'] for row in data if row['variable']==item['variable']]
                item['owner']=owner
            imports.append(item)
    manifest=work/'imports.json';manifest.write_text(json.dumps(dict(imports=imports,exports=exported),indent=2)+'\n')
    (out/'native-imports.json.gz').write_bytes(gzip.compress(manifest.read_bytes()))
    return manifest


def extra_symbols(manifest, symbols, destination):
    document=json.loads(Path(manifest).read_text())
    aliases={row['alias'] for row in document['imports']}|{row['symbol'] for row in document.get('exports',[])}
    lines=[line for line in Path(symbols).read_text().splitlines()
           if len(line.split())>=2 and line.split()[1] in aliases]
    if len(lines)!=len(aliases):raise ValueError('native import missing from stock modpost exports')
    Path(destination).write_text('\n'.join(lines)+'\n')
