"""Bind target-image KOperations by re-emitting retained LLVM through the backend."""
import argparse
import csv
import json
import io
import subprocess
from pathlib import Path

from runtime.link.image import prepare as prepare_image
from tools.aot.frames import frames
from tools.aot.outputs import point
from tools.aot.prepare import prepare as prepare_export



def target_bindings(ir, function, image, output, *, census=None, ids=None):
    """Resolve retained IR's symbolic operations against the image it will run on."""
    from tools.toolchain import path as tool_path
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    symbols = output/'koperation-symbols.tsv'
    subprocess.run([census or tool_path('census-unit'), '--bindings', ir,
                    function, symbols], check=True)
    table = subprocess.check_output([ids or tool_path('koperation-ids'), image],
                                    input=symbols.read_bytes())
    (output/'koperation-bindings.csv').write_bytes(table)
    return {int(row['old_id']): {key: int(value) for key, value in row.items()}
            for row in csv.DictReader(io.StringIO(table.decode()))}

def relocate(source, output, bindings, *, codegen=None, ir=None, pool_namespace=None,
             source_invariants=False, codegen_options=()):
    """Re-emit retained LLVM calls with target bindings through the BPF backend.

    source_invariants: the IR was compiled from the unmodified image.
    codegen_options: further backend options, such as --source-invariants-from.
    """
    source, output = Path(source), Path(output)
    if not bindings and pool_namespace is None:
        point(output, source.resolve())
        return
    # The binding table is compiler input. Python never decodes or edits
    # instruction bytes, payload fields or assembly spellings.
    options = list(codegen_options)
    if bindings:
        table = output.with_suffix('.bindings.csv')
        with table.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['old_id', 'new_id', 'payload_id_shifts'])
            writer.writerows((old, row['new_id'], row['payload_id_shifts'])
                             for old, row in sorted(bindings.items()))
        options.append('--koperation-bindings='+str(table.resolve()))
    if pool_namespace is not None:
        options.append('--aot-pool-namespace='+pool_namespace)
    from runtime.link.pipeline import emit, codegen_flags
    emit(output.parent, Path(ir) if ir else source.parent/'load.bc', output,
         codegen=codegen or 'bpf-codegen',
         name=output.stem+'-codegen',
         flags=[*codegen_flags(), '-stack-size-section', *options], strip_debug=True,
         source_invariants=source_invariants)


def prepare(entries, bindings, output, *, codegen=None):
    output.mkdir(parents=True, exist_ok=True)
    result = []
    for index, entry in enumerate(entries):
        obj = output/f'bound-{index}.o'
        relocate(entry['object'], obj, bindings, codegen=codegen,
                 ir=entry.get('ir') or str(Path(entry['object']).parent/'load.bc'))
        result.append({**entry, 'object': str(obj.resolve())})
    (output/'entries.json').write_text(json.dumps(result, indent=2)+'\n')
    (output/'pools.json').write_text(json.dumps({entry['object']: entry['constant_pool']
        for entry in result if entry.get('constant_pool')}, indent=2)+'\n')
    prepare_image(result, output, frame_reader=frames)
    prepare_export(output, output/'export')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('entries', 'bindings', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--codegen', type=Path, required=True)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.bindings.open()))
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in rows}
    prepare(json.loads(args.entries.read_text()), bindings, args.output.resolve(),
            codegen=args.codegen.resolve())


if __name__ == '__main__':
    main()
