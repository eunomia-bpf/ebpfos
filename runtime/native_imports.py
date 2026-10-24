"""Expose unchanged source functions through ordinary Linux GPL exports."""
import gzip
import json
import shlex
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path


def prepare_sources(functions, rows, base, source, work, out, tool_source, run, data_imports=None):
    from runtime.native_entries import source_member
    wanted=set(Path(functions).read_text().split())
    data=json.loads(Path(data_imports).read_text()) if data_imports else []
    owners={row['owner'] for row in data}
    groups=defaultdict(list)
    for row in rows:
        if row['function'] in wanted|owners:
            if row.get('source_error'):raise ValueError(row['source_error'])
            names=groups[source_member(row)]
            if row['function'] in wanted:names.append(row['function'])
            names.extend(item['variable'] for item in data if item['owner']==row['function'])
    if set(name for names in groups.values() for name in names)!=wanted|{row['variable'] for row in data}:
        raise ValueError('native import source missing')
    work.mkdir(parents=True,exist_ok=True)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    tool=work/'native-imports'
    run('native-import-tool',['clang++-18',*flags,'-std=c++17','-O1',tool_source,'-o',tool])
    imports=[]
    for index,(member,names) in enumerate(sorted(groups.items())):
        target=source/member.with_suffix('.c')
        original=target.with_name(target.stem+'.native-original.c')
        if not original.exists():shutil.copyfile(target,original)
        names_file=work/(str(index)+'.names');names_file.write_text('\n'.join(names)+'\n')
        report=work/(str(index)+'.json')
        run('native-import-source-'+str(index),[tool,base/member,names_file,original,target,report])
        for item in json.loads(report.read_text())['imports']:
            if 'variable' in item:
                owner,=[row['owner'] for row in data if row['variable']==item['variable']]
                item['owner']=owner
            imports.append(item)
    manifest=work/'imports.json';manifest.write_text(json.dumps(dict(imports=imports),indent=2)+'\n')
    (out/'native-imports.json.gz').write_bytes(gzip.compress(manifest.read_bytes()))
    return manifest


def extra_symbols(manifest, symbols, destination):
    aliases={row['alias'] for row in json.loads(Path(manifest).read_text())['imports']}
    lines=[line for line in Path(symbols).read_text().splitlines()
           if len(line.split())>=2 and line.split()[1] in aliases]
    if len(lines)!=len(aliases):raise ValueError('native import missing from stock modpost exports')
    Path(destination).write_text('\n'.join(lines)+'\n')
