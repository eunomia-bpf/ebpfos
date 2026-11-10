"""Prepare a filesystem component after make updates this tree's Source units."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.link.components import Components


def executable_sections(entries):
    from tools.aot.elf import ELF
    return [{section.name: section.data for section in
             ELF(path, machine=None, load_symbols=False).sections if section.header[2] & 4}
            for path in sorted({entry['object'] for entry in entries})]


def prepare(tree, config):
    from tools import toolchain
    from runtime.link.image_source import compile_components
    from runtime.link.pipeline import run
    tree = Path(tree).resolve()
    catalog_path = tree/'inputs/components/selection/catalog.json.gz'
    catalog = Components.open(catalog_path)
    component, = catalog.list()
    selected = Components(dict(components=[component]))
    out = tree/'inputs/usecases/components'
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
            driver=compiler/'driver', codegen=compiler/'bpf-codegen', packager=packager,
            native_image=original_image, environment={'EBPFOS_TYPE_BTF': str(original_image)},
            transforms=commands)
        texts[phase] = executable_sections(entries)
        for index, path in enumerate(sorted({entry['object'] for entry in entries})):
            run(folder, 'disassembly-'+str(index), ['llvm-objdump-18', '-dr', path])
        results[phase] = dict(entries=len(entries), objects=len(texts[phase]), native=native,
            code_bytes=sum(len(code) for obj in texts[phase] for code in obj.values()),
            package=str(folder/'files.json'))
    result = dict(catalog=str(catalog_path), component=component['id'],
        members=len(component['members']), private_members=len(component['private_members']),
        entry_points=len(component['entry_points']), imports=component['imports'],
        discovery_replaceable=component['replaceable'], versions=results,
        executable_code_changed=(texts['baseline'] != texts['candidate']
                                 if texts['baseline'] and texts['candidate'] else None))
    (out/'preparation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=Path(__file__).with_name('config.json'))
    args = parser.parse_args()
    prepare(args.tree, json.loads(args.config.read_text()))


if __name__ == '__main__':
    main()
