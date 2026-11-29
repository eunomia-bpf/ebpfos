"""Batch this fixed CSV through the existing single-component producer only."""
import argparse
import csv
from functools import partial
from collections import defaultdict
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from runtime.link.source_proposal import prepare
from runtime.link.image import prepare as package
from tools.aot.outputs import write_if_changed
from tools.common import thread_map

HERE=Path(__file__).resolve().parent
TREE=Path('/workspaces/store/trees/edit-loop-native')
OUT=TREE/'raw/memory-safety-fixes-20261127/components'


def groups(pairs=None, input_pairs=None):
    result=defaultdict(list)
    for row in csv.DictReader((input_pairs or (HERE / 'selected-pairs.csv')).open()):
        if pairs and row['pair'] not in pairs:continue
        result[row['commit'],row['source']].append(row)
    return list(result.values())


def produce_group(rows, *, native_formals=None):
    commit,source=rows[0]['commit'],rows[0]['source']
    functions=[r['function'] for r in rows]
    folder=OUT/commit/source.replace('/','_')
    folder.mkdir(parents=True,exist_ok=True)
    record=dict(commit=commit,source=source,functions=functions,
        pairs=[r['pair'] for r in rows],halves=[],original=False,codegen_options=[],
        image_build=False,guest=False,publication=False)
    projected = False
    if rows[0]['projection'] == 'historical-source':
        from runtime.link.source_projection import project_files
        raw = Path(rows[0]['raw'])
        originals = {}
        for path in (raw / 'old').rglob('*'):
            member = str(path.relative_to(raw / 'old')).removesuffix('.gz')
            original = ROOT / 'kernel' / member
            if path.is_file() and original.is_file():
                originals[member] = original
        original = ROOT / 'kernel' / source
        if original.is_file():
            originals.setdefault(source, original)
        projection = project_files(originals, raw / 'change.patch', folder / 'projection')
        write_if_changed(folder / 'projection.json', json.dumps(projection, indent=2)+'\n')
        projected = projection['status'] == 'projected'
    for version in ['old','new']:
        work=folder/version;work.mkdir(exist_ok=True)
        half=dict(version=version,output=str(work),entries=[],status='pending')
        record['halves'].append(half)
        try:
            roots=[]
            if 'historical' in rows[0]['projection'] and not projected:
                text = (ROOT / 'kernel' / source).read_text()
                scan = import_module('experiments.usecases.component-composition.alternate').scan
                spans = {name: (begin, end) for name, begin, end in scan(text)}
                historical = Path(rows[0]['raw']) / version / source
                if historical.is_file() or Path(str(historical) + '.gz').is_file():
                    import gzip
                    saved = historical.read_text() if historical.is_file() else gzip.decompress(Path(str(historical) + '.gz').read_bytes()).decode()
                    historical_spans = {name: (begin, end) for name, begin, end in scan(saved)}
                else:
                    saved = None
                for function in sorted(functions, key=lambda name: spans[name][0], reverse=True):
                    begin, end = spans[function]
                    if saved is None:
                        replacement = (Path(rows[0]['raw']) / version / (function + '.c')).read_text()
                    else:
                        old_begin, old_end = historical_spans[function]
                        replacement = saved[old_begin:old_end]
                    text = text[:begin] + replacement + text[end:]
                proposed = text
                changed=work/Path(source).name;write_if_changed(changed,proposed)
                roots=[dict(type='file',name=str(ROOT/'kernel'/source),
                    **{'external-contents':str(changed),'use-external-name':False})]
            else:
                raw=folder if projected else Path(rows[0]['raw'])
                projection_record = raw / 'projection.json'
                if rows[0]['projection'] == 'historical-source':
                    raw = folder / 'projection'
                    projection_record = folder / 'projection.json'
                projection = json.loads(projection_record.read_text())
                for name in projection['files']:
                    changed=raw/version/name
                    if changed.is_file():roots.append(dict(type='file',name=str(ROOT/'kernel'/name),
                        **{'external-contents':str(changed),'use-external-name':False}))
            overlay=work/'source-overlay.json'
            write_if_changed(overlay,json.dumps(dict(version=0,roots=roots),indent=2)+'\n')
            path=Path(source);recipe=path.parent/('.'+path.with_suffix('.o').name+'.cmd')
            recipe = recipe if recipe.is_file() else TREE / 'build/kernel/.fork.o.cmd'
            half['recipe'] = str(recipe)
            entries=prepare(TREE,recipe,functions,work/'component',source=ROOT/'kernel'/source,
                overlay=overlay,targets=functions,original=False,codegen_options=(), native_formals=native_formals)
            entries=[dict(e,tier='auto') for e in entries]
            package(entries,work/'package')
            half.update(status='produced' if entries else 'no emitted entry',entries=entries,
                package=str(work/'package'),files=str(work/'package/files.json'))
        except Exception as error:
            half.update(status='producer failure',error=str(error),error_type=type(error).__name__)
        write_if_changed(folder/'preparation.json',json.dumps(record,indent=2)+'\n')
        print(json.dumps(dict(commit=commit,source=source,version=version,
            status=half['status'],entry_count=len(half['entries']))),flush=True)
    return record


def frontend_control(rows, native_formals=False, dry_run=False, source_raw=False):
    """Compare declaration retention using the component's recorded frontend."""
    import re
    from tools.componentizer.native_set.compile_original_unit import without_source_declaration_plugin

    commit, source = rows[0]["commit"], rows[0]["source"]
    folder = OUT / commit / source.replace("/", "_")
    functions = sorted({row["function"] for row in rows})

    def version_control(version):
        component = folder / version / "component"
        proposal = json.loads((component / "proposal.json").read_text())
        command = list(proposal["frontend"]) if source_raw else without_source_declaration_plugin(proposal["frontend"])
        flags = []
        skip = False
        for argument in command:
            if skip:
                skip = False
                continue
            if argument == "-o":
                skip = True
            elif argument in {"-c", "-S", "-emit-llvm"}:
                continue
            elif source_raw and argument.startswith("-fpass-plugin="):
                continue
            elif source_raw or argument != "-femit-all-decls":
                flags.append(argument)
        artifact = component / "frontend-control.ll"
        records = []
        for mode in (("SOURCE_RAW",) if source_raw else ("NATIVE", "RETAINED_NATIVE")):
            invocation = flags + (["-femit-all-decls"] if mode == "RETAINED_NATIVE" else [])
            if source_raw:
                invocation += ["-Xclang", "-disable-llvm-passes"]
            invocation += ["-S", "-emit-llvm", "-o", str(artifact)]
            if dry_run:
                print(version, mode, len(invocation), flush=True)
                continue
            result = subprocess.run(invocation, cwd=TREE / "build", capture_output=True, text=True)
            log = component / ("frontend-control-" + mode.lower() + ".log")
            log.write_text(result.stdout + result.stderr)
            ir = artifact.read_text() if result.returncode == 0 else ""
            for function in functions:
                match = re.search(r'^define [^\n]*?@' + re.escape(function) + r'\([^\n]*\).*?^}', ir, re.M | re.S)
                body = match[0] if match else ""
                count = len(re.findall(r'call [^\n]*@__compiletime_assert_', body))
                code = "COMPILE_FAILED" if result.returncode else "ROOT_NOT_EMITTED" if not match else "ASSERT_PRESENT" if count else "NO_ASSERT"
                records.append(dict(commit=commit, source=source, version=version,
                                    function=function, mode=mode, returncode=result.returncode,
                                    code=code, assertion_calls=count, log=str(log), artifact=str(artifact)))
                print(version, function, mode, result.returncode, code, count, flush=True)
        return records

    with thread_map(version_control, ("old", "new"), jobs=2) as batches:
        records = [row for batch in batches for row in batch]
    if records:
        output = folder / ("frontend-control-source-raw-results.csv" if source_raw else "frontend-control-results.csv")
        with output.open("w") as stream:
            writer = csv.DictWriter(stream, records[0].keys())
            writer.writeheader()
            writer.writerows(records)
        print(output, flush=True)
    return records


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs',nargs='+',help='selected CSV pair IDs; omit for all')
    parser.add_argument("--input-pairs", type=Path)
    parser.add_argument("--native-formals", type=Path)
    parser.add_argument("--frontend-control", choices=("dry", "run", "raw-dry", "raw"))
    args=parser.parse_args()
    with thread_map(partial((partial(frontend_control, dry_run=args.frontend_control in ("dry", "raw-dry"), source_raw=args.frontend_control in ("raw", "raw-dry")) if args.frontend_control else produce_group), native_formals=args.native_formals),groups(args.pairs, args.input_pairs),jobs=2) as values:
        list(values)
    records=[json.loads(p.read_text()) for p in sorted(OUT.glob('*/*/preparation.json'))]
    write_if_changed(OUT/'preparation.json',json.dumps(dict(records=records,
        image_build=False,guest=False,publication=False),indent=2)+'\n')


if __name__=='__main__':main()
