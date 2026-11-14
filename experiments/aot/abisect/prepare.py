"""Prepare selected A regressions with the shared compiler and a committed snapshot."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

REPOSITORY = Path('/workspaces/repository')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision')
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--function', action='append', required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.source_root is None:
        from tools.eval.whole_image.rebuild_snapshot import snapshot
        revision = subprocess.check_output(
            ['git', '-C', str(REPOSITORY), 'rev-parse', args.revision], text=True).strip()
        source, state = snapshot(REPOSITORY, revision,
            Path('/workspaces/store/snapshots')/('abisect-'+revision))
        (out/'source-state.json').write_text(json.dumps(state, indent=2)+'\n')
        return subprocess.call([sys.executable, str(Path(__file__).resolve()),
            '--source-root', str(source), '--native', str(args.native.resolve()),
            '--output', str(out),
            *[arg for name in args.function for arg in ('--function', name)]], cwd=source)

    sys.path.insert(0, str(args.source_root))
    from tools.aot.rung import prepare_tools
    from tools.aot.build_export import build as build_export
    from tools.componentizer.whole_kernel.compile_source import compile_source
    from tools.aot.census import prepare
    from tools.aot.prepare_image_inputs import prepare as bind
    from tools.aot.prepare import pool_labels
    native = args.native.resolve()
    raw = out/'prepare'
    raw.mkdir(exist_ok=True)
    compiler = prepare_tools(out, raw, source_root=args.source_root)
    build_export(args.source_root/'kernel', out/'exporter')
    # One selected extraction uses the production Source cache and lowering.
    compile_source(native/'linked-ir.bc', compiler, native/'native.vmlinux',
        out/'compiled', jobs=1, unit_source_root=args.source_root,
        extract_options=('--select-function='+','.join(args.function),))
    prepare(out/'compiled', native/'native.o', out/'prepared',
        compiler/'census-unit', compiler/'bpf-codegen', jobs=1)
    bindings = raw/'bindings.csv'
    with bindings.open('w') as stream:
        subprocess.run([str(compiler/'koperation-ids'), str(native/'native.vmlinux'),
                        str(native/'native.vmlinux')], stdout=stream, check=True)
    with bindings.open() as stream:
        binding_rows = {int(row['old_id']): {key:int(value) for key,value in row.items()}
                        for row in csv.DictReader(stream)}
    bind(out/'prepared', compiler/'constant-names', binding_rows, jobs=1,
         codegen=compiler/'bpf-codegen')
    files = json.loads((out/'prepared/export/files.json').read_text())
    plan = Path(files['image.tsv']).read_text().splitlines()
    pools = json.loads((out/'prepared/export/pools.json').read_text())
    for function in args.function:
        selected = [line for line in plan if line.split('\t')[2] == function]
        folder = out/function
        folder.mkdir(exist_ok=True)
        (folder/'image.tsv').write_text(''.join(line+'\n' for line in selected))
        inputs = {name:files[name] for line in selected for name in
                  (line.split('\t')[0], line.split('\t')[4]) if name != '-'}
        inputs['image.tsv'] = str(folder/'image.tsv')
        (folder/'files.json').write_text(json.dumps(inputs, indent=2)+'\n')
        (folder/'pools.json').write_text(json.dumps(
            pool_labels(inputs, pools, source_files=files), indent=2)+'\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
