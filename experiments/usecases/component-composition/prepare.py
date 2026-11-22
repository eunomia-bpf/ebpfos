"""Prepare a filesystem component after make updates this tree's Source units."""
import argparse
import csv
import json
import os
import subprocess
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.link.components import Components

SUBSYSTEM_QUERY = ('fromstream(2|truncate_stream(inputs|select(.[0][0]=="components"))) | '
                   'select($wanted[0][.root_function // ""] or '
                   'any(.entry_points[]?; $wanted[0][.]))')


def executable_sections(entries):
    from tools.aot.elf import ELF
    return [{section.name: section.data for section in
             ELF(path, machine=None, load_symbols=False).sections if section.header[2] & 4}
            for path in sorted({entry['object'] for entry in entries})]


def subsystem_catalog(tree, prefixes, out):
    """Select all compiler-discovered roots in a source subsystem, not one holder."""
    from tools.aot.tree import modules
    from tools.common import thread_map
    out.mkdir(parents=True, exist_ok=True)
    def names(path):
        with path.open() as stream:
            return [r['function'] for r in csv.DictReader(stream, delimiter='\t')
                    if any(prefix in '/'+r.get('source', '').lstrip('/') for prefix in prefixes)]
    with thread_map(names, sorted((tree/'inputs/inventory').glob('*/functions.tsv'))) as results:
        wanted = {name: True for group in results for name in group}
    selected = out/'source-functions.json'
    selected.write_text(json.dumps(wanted)+'\n')
    listed = modules(tree)
    command = [str(tree/'compiler/link-units'), str(listed[0]),
        str(tree/'inputs/native.vmlinux'), '--components', '--after-initmem',
        '--inline-inputs', str(tree/'inputs/link.json'),
        *[arg for module in listed[1:] for arg in ('--source-module', str(module))]]
    # Stream one discovered component at a time. This avoids loading the full,
    # heavily overlapping catalog into Python just to select a subsystem.
    components = []
    with (out/'discovery.log').open('w') as log:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log) as reader:
            with subprocess.Popen(['jq', '-nc', '--stream', '--slurpfile', 'wanted', str(selected), SUBSYSTEM_QUERY],
                                  stdin=reader.stdout, stdout=subprocess.PIPE, text=True) as selector:
                reader.stdout.close()
                for line in selector.stdout:
                    components.append(json.loads(line))
                if selector.wait():
                    raise subprocess.CalledProcessError(selector.returncode, selector.args)
            if reader.wait():
                raise subprocess.CalledProcessError(reader.returncode, reader.args)
    catalog = Components(dict(components=components))
    catalog.write(out/'catalog.json')
    (out/'selection.json').write_text(json.dumps(dict(source_prefixes=prefixes,
        source_functions=len(wanted), components=len(components),
        selection='all matching source roots and holders; no replaceability filter',
        scope='compiler-discovered subsystem closures; actual native exceptions and publication remain measured'))+'\n')
    return catalog


def prepare(tree, config, *, catalog=None, out=None):
    from tools import toolchain
    from runtime.link.image_source import compile_components
    from runtime.link.pipeline import run
    tree = Path(tree).resolve()
    catalog_path = tree/'inputs/components/selection/catalog.json.gz'
    selected = catalog if catalog is not None else Components.open(catalog_path)
    components = selected.list()
    out = Path(out) if out is not None else tree/'inputs/usecases/components'
    out.mkdir(parents=True, exist_ok=True)
    selected.report(out/'selection')
    (out/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    original_image = tree/'inputs/native.vmlinux'
    compiler = tree/'compiler'
    packager = toolchain.path('test-component_link-native_component')
    version = toolchain.path('test-component_link-version_object')
    transforms = [[version, '{input}', '{output}', '', '--unroll-count='+str(config['unroll_count'])],
                  ['opt-18', '-passes=loop-unroll', '-unroll-runtime',
                   '-unroll-allow-partial', '{input}', '-o', '{output}']]
    results, texts = {}, {}
    # Option B: the baseline closure is the unmodified image and records its
    # unchecked field paths; the transformed candidate takes that set.
    facts = out/'baseline'/'option-b-facts.json'
    scopes = {'baseline': ['--source-invariants', '--source-invariant-facts='+str(facts)],
              'candidate': ['--source-invariants-from='+str(facts)]}
    for phase, commands in [('baseline', []), ('candidate', transforms)]:
        folder = out/phase
        entries, native = compile_components(selected, None, folder, codegen_options=scopes[phase],
            units=tree/'units/compilation.json', linker=compiler/'linker',
            jobs=int(config.get('jobs') or os.environ.get('JOBS', os.cpu_count() or 1)),
            driver=compiler/'driver', codegen=compiler/'bpf-codegen', packager=packager,
            native_image=original_image, environment={'EBPFOS_TYPE_BTF': str(original_image)},
            transforms=commands)
        texts[phase] = executable_sections(entries)
        for index, path in enumerate(sorted({entry['object'] for entry in entries})):
            run(folder, 'disassembly-'+str(index), ['llvm-objdump-18', '-dr', path])
        results[phase] = dict(entries=len(entries), objects=len(texts[phase]), native=native,
            code_bytes=sum(len(code) for obj in texts[phase] for code in obj.values()),
            package=str(folder/'files.json'))
    result = dict(catalog=str(out/'selection/catalog.json.gz'), components=[c['id'] for c in components],
        members=len({m for c in components for m in c['members']}),
        private_members=len({m for c in components for m in c['private_members']}),
        entry_points=len({m for c in components for m in c['entry_points']}),
        versions=results,
        executable_code_changed=(texts['baseline'] != texts['candidate']
                                 if texts['baseline'] and texts['candidate'] else None))
    (out/'preparation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('config.json'))
    parser.add_argument('--source-prefix', action='append', help='all roots of these subsystems from the restored Source inventory')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(tree=str(args.tree), source_prefix=args.source_prefix,
            out=str(args.out), compiler='existing component producer only',
            image_build=False, selection='all subsystem roots, not the largest holder')))
        return
    catalog = subsystem_catalog(args.tree, args.source_prefix, args.out/'discovery') if args.source_prefix else None
    prepare(args.tree, json.loads(args.config.read_text()), catalog=catalog, out=args.out)


if __name__ == '__main__':
    main()
