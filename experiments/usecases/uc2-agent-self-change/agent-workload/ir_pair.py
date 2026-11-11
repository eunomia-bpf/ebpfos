"""Admission of an unmodified function and of its unchecked variant, both as changed versions.

The E7 route compiles a whole translation unit again, and the optimizer then inlines
differently from the image's LTO (d_alloc_cursor: __d_alloc is inlined and its result is
a scalar), so even the unmodified function is refused there. This takes the function's
retained LLVM from the tree's census (inputs/prepared/<id>/load.bc), which the tree's own
verdict was made on, and gives both variants only the original's unchecked set
(--source-invariants-from the facts of the original):
  control: the retained IR as it is,
  bad: the same IR with its first test of a pointer against NULL made constant, so the
       code after the test dereferences a pointer the original checked.
Both go through the census's relocation, pools and verify-only guest load
(tools.aot.census_export --verify-only) and the loader's logs are the result.

usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  python3 ir_pair.py --tree T --function d_alloc_cursor --out DIR
"""
import argparse
import csv
import gzip
import io
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.aot.bind_koperations import relocate  # noqa: E402
from tools.aot.constant_pools import pool  # noqa: E402

csv.field_size_limit(1 << 30)


def unchecked_variant(text, function):
    """The IR of FUNCTION with its first `icmp eq/ne ptr %x, null` replaced by a constant
    that sends the branch down the path where the pointer is not NULL."""
    head = re.search(r'^define [^\n]*@'+re.escape(function)+r'\(', text, re.M)
    if not head:
        raise SystemExit('no definition of '+function)
    end = text.index('\n}\n', head.start())
    body = text[head.start():end]
    match = re.search(r'icmp (eq|ne) ptr %[\w.]+, null', body)
    if not match:
        raise SystemExit('no test of a pointer against NULL in '+function)
    # Not NULL: for `eq` the test is false, for `ne` it is true.
    constant = 'icmp ne ptr null, null' if match[1] == 'eq' else 'icmp eq ptr null, null'
    return text[:head.start()]+body.replace(match[0], constant, 1)+text[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--function', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tree, out, inputs = args.tree.resolve(), args.out.resolve(), args.tree.resolve()/'inputs'
    out.mkdir(parents=True, exist_ok=True)
    unit = next(row['id'] for row in csv.DictReader((inputs/'prepared/preparation.csv').open())
                if row['function'] == args.function)
    folder = inputs/'prepared'/unit
    codegen = tree/'compiler/bpf-codegen'
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in csv.DictReader((tree/'raw/bindings.log').open())}
    facts = out/'facts.json'
    subprocess.run([str(codegen), '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '--source-invariants',
                    '--source-invariant-facts='+str(facts), str(folder/'load.bc'), '-o', str(out/'own.o')],
                   check=True, capture_output=True)
    original = subprocess.run(['llvm-dis-18', str(folder/'load.bc'), '-o', '-'], check=True,
                              capture_output=True, text=True).stdout
    (out/'bad.ll').write_text(unchecked_variant(original, args.function))
    subprocess.run(['llvm-as-18', str(out/'bad.ll'), '-o', str(out/'bad.bc')], check=True)
    variants = {'control': (95001, folder/'load.bc'), 'bad': (95002, out/'bad.bc')}
    files = json.loads((inputs/'prepared/export/files.json').read_text())
    rows = []
    # A plan holds one entry per target function: each variant is its own census.
    for arm, (number, ir) in variants.items():
        keep = {name: path for name, path in files.items() if name == 'field-authority.tsv'}
        work = out/arm
        work.mkdir(exist_ok=True)
        bound = work/'bound.tmp.o'
        relocate(folder/'bound.o', bound, bindings, codegen=codegen, ir=ir, pool_namespace=arm+'-'+unit,
                 codegen_options=['--source-invariants-from='+str(facts)])
        present = pool(bound, work/'bound.o', work/'constants.o')
        name, frames = 'object-0_%d.o' % number, 'frames-0_%d.tsv' % number
        keep[name] = str(work/'bound.o')
        keep[frames] = str(inputs/'prepared'/('frames-'+unit+'.tsv'))
        (work/'image.tsv').write_text('\t'.join([name, args.function, args.function, 'auto', frames])+'\n')
        keep['image.tsv'] = str(work/'image.tsv')
        (work/'files.json').write_text(json.dumps(keep, indent=2)+'\n')
        (work/'pools.json').write_text(json.dumps(
            {str(work/'bound.o'): str(work/'constants.o')} if present else {}, indent=2)+'\n')
        command = [sys.executable, '-m', 'tools.aot.census_export', '--verify-only',
                   '--files', str(work/'files.json'), '--constant-pools', str(work/'pools.json'),
                   '--driver', str(inputs/'exporter/image_export'), '--kernel-image', str(inputs/'native.bzImage'),
                   '--run', str(work/'guests'), '--output', str(work/'census'),
                   '--native', str(inputs/'native.o'), '--objtool', str(tree/'build/tools/objtool/objtool'),
                   '--config', str(tree/'kernel.config'), '--source-config', str(tree/'kernel.config'),
                   '--baseline-manifest', str(inputs/'export/manifest.json')]
        subprocess.run(command, cwd=ROOT)
        for loads in sorted(work.glob('guests/batch-*/run/objects/loads.csv.gz')):
            for row in csv.DictReader(io.StringIO(gzip.decompress(loads.read_bytes()).decode(errors='replace'))):
                rows.append(dict(variant=arm, tier=row['tier'], error=row['verified_error'],
                                 log=' | '.join(row.get('rejection', '').splitlines()[:6])))
    (out/'result.json').write_text(json.dumps(rows, indent=1)+'\n')
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
