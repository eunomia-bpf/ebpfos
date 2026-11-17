"""Prepare two live versions of one discovered holder from the tree's census.

The closure is recomputed on the current tree: each entry method's census
unit (inputs/prepared/UNIT/load.bc) holds that method and the callees the
census still copies privately; every other callee is a direct native call.
The baseline version is the tree's own prepared object of each method, the
code the compiled image runs. The candidate applies one whole-closure
compiler transformation to every unit and re-emits it like the tree's
preparation step. As a changed version it takes option B's unchecked set of
the original unit, matched by field path (--source-invariants-from).

Transformations:
  unroll  the plan's route: version-object --unroll-count=4, then stock LLVM
          loop unrolling (runtime trip counts, partial unrolling)
  isa-v3  the same IR emitted for the BPF v3 instruction set instead of v4
  unroll-isa-v3  both

usage: python3 experiments/usecases/component-composition/version.py --tree T \
    --holder ID --transform unroll|isa-v3|unroll-isa-v3 --out DIR
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.link.image import prepare as prepare_image  # noqa: E402
from runtime.link.pipeline import codegen_flags, emit, run  # noqa: E402
from tools.aot.constant_pools import pool  # noqa: E402
from tools.aot.elf import ELF  # noqa: E402
from tools.aot.frames import frames  # noqa: E402


def defined_functions(bitcode):
    """Function bodies a census unit holds: its entry and its private copies."""
    text = subprocess.run(['llvm-nm-18', '--defined-only', str(bitcode)], capture_output=True,
                          text=True, check=True).stdout
    return sorted(fields[-1] for fields in map(str.split, text.splitlines())
                  if len(fields) >= 2 and fields[-2] in ('T', 't'))


def image_bindings(tree, unit, function):
    """KOperation ids for one unit's calls, resolved by name in the image.

    A unit's `load.bc` carries the BTF ids of the table its census frontend
    compiled against, and the guest resolves each kop call through the BTF the
    *running* image carries (`inputs/aot.vmlinux`), which numbers them
    differently. A numeric table keyed on one source BTF is not enough either:
    `inputs/native.btf` and `inputs/native.vmlinux` number the same operations
    at 71241 and 58570, and a unit carries whichever its frontend read -- a
    table from the other one leaves `KOperation has no target image binding or
    payload: 58686` and the emission dies with code 3 (measured 2026-11-16).

    So the ids are resolved by NAME through the reader the loader uses:
    `census-unit --bindings` names each of this unit's calls, and
    `koperation-ids` resolves that name in the image's BTF. Nothing here
    decodes an instruction or assumes a numbering.
    """
    from tools.aot.bind_koperations import target_bindings
    return target_bindings(unit/'load.bc', function, tree/'inputs/aot.vmlinux',
                           unit/'target-bindings', census=tree/'compiler/census-unit',
                           ids=tree/'compiler/koperation-ids')


def code(path):
    """Executable section bytes and BPF call kinds of one object."""
    sections = {section.name: section.data for section in
                ELF(path, machine=None, load_symbols=False).sections if section.header[2] & 4}
    calls = dict(local=0, kfunc=0, helper=0)
    for data in sections.values():
        for offset in range(0, len(data) - 7, 8):
            if data[offset] == 0x85:
                source = data[offset+1] >> 4
                calls['local' if source == 1 else 'kfunc' if source == 2 else 'helper'] += 1
    return sections, calls


def transform_commands(tree, kind, script=None):
    """The commands that rewrite one unit's IR.

    `agent:<path>` runs a caller-supplied script of commands, which is how a
    variant written for a scope enters the same path as a compiler
    transformation: the script receives {input} and {output} and produces the
    unit that is emitted, so nothing about preparation, emission or
    verification differs between an agent's version and a tool's.
    """
    if kind.startswith('agent:') and script:
        return [[argument.replace('{tree}', str(tree)) for argument in command]
                for command in json.loads(Path(script).read_text())]
    if kind.startswith('unroll'):
        return [[str(tree/'compiler/version-object'), '{input}', '{output}', '', '--unroll-count=4'],
                ['opt-18', '-passes=loop-unroll', '-unroll-runtime', '-unroll-allow-partial',
                 '{input}', '-o', '{output}']]
    return []


def candidate(tree, entry, kind, out, script=None, source_facts=None):
    """Transform one census unit and emit it as the tree's preparation does."""
    folder = Path(entry['object']).parent
    work = out/folder.name
    work.mkdir(parents=True, exist_ok=True)
    current = folder/'load.bc'
    for index, command in enumerate(transform_commands(tree, kind, script)):
        output = work/f'transform-{index}.bc'
        run(work, f'transform-{index}', [str(arg).replace('{input}', str(current)).replace(
            '{output}', str(output)) for arg in command])
        current = output
    facts = source_facts
    if facts is None:
        facts = work/'original-option-b.json'
        run(work, 'original-facts', [str(tree/'compiler/bpf-codegen'), '--source-invariant-facts='+str(facts),
                                     str(folder/'load.bc')])
    options = ['--aot-pool-namespace='+folder.name, '--source-invariants-from='+str(facts)]
    # This unit's own calls, resolved by name in the image that will run them
    # (see image_bindings): one table for every unit is a numbering the units
    # need not share.
    bindings = image_bindings(tree, folder, entry['program'])
    if bindings:
        table = work/'bindings.csv'
        with table.open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['old_id', 'new_id', 'payload_id_shifts'])
            writer.writerows((old, row['new_id'], row['payload_id_shifts'])
                             for old, row in sorted(bindings.items()))
        options.append('--koperation-bindings='+str(table))
    emitted = work/'emitted.o'
    emit(work, current, emitted, codegen=str(tree/'compiler/bpf-codegen'), name='codegen',
         flags=[*codegen_flags('v3' if kind.endswith('isa-v3') else 'v4'), '-stack-size-section', *options],
         strip_debug=True)
    present = pool(emitted, work/'bound.o', work/'constants.o')
    return {**{key: value for key, value in entry.items() if key != 'constant_pool'},
            'object': str(work/'bound.o'), **({'constant_pool': str(work/'constants.o')} if present else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--holder')
    inputs.add_argument('--entries', type=Path, action='append',
                        help='retained prepared entries instead of the shared holder inventory')
    parser.add_argument('--original-entries', type=Path, action='append',
                        help='original source packages supplying option B facts for changed inputs')
    parser.add_argument('--transform', required=True,
                        help='unroll | isa-v3 | unroll-isa-v3 | agent:PATH (a JSON list of '
                             'commands over {input}/{output})')
    parser.add_argument('--script', type=Path,
                        help='for --transform agent:PATH, the JSON command list')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tree = args.tree.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.entries:
        baseline = [entry for path in args.entries for entry in json.loads(path.read_text())]
        methods = [entry['target'] for entry in baseline]
        row, exported = None, {}
    else:
        row = next(row for row in csv.DictReader((tree/'inputs/components/components.csv').open())
                   if row['id'] == args.holder)
        methods = json.loads(row['holder_functions'])
        produced = {entry['target']: entry for entry in json.loads((tree/'inputs/prepared/entries.json').read_text())}
        exported = {entry['function']: entry['tier'] for entry in
                    json.loads((tree/'inputs/export/manifest.json').read_text())}
        baseline = [produced[name] for name in methods]
    from tools.common import thread_map, memory_workers
    jobs = memory_workers(None, root=out/'candidate-units')
    source_facts = None
    if args.original_entries:
        from runtime.link.source_proposal import original_facts
        originals = [entry for path in args.original_entries
                     for entry in json.loads(path.read_text())]
        source_facts = original_facts(originals, tree/'compiler/bpf-codegen',
                                      out/'original-facts', jobs=jobs)
    # Different retained packages can reuse the same numeric unit directory.
    # Independent emitters keep separate outputs even in that case.
    with thread_map(lambda item: candidate(tree, item[1], args.transform,
                    out/'candidate-units'/str(item[0]), args.script, source_facts),
                    list(enumerate(baseline)), jobs=jobs) as results:
        changed = list(results)
    prepare_image(baseline, out/'baseline', frame_reader=frames, pack_objects=True)
    prepare_image(changed, out/'candidate', frame_reader=frames, pack_objects=True)
    rows, closure = [], set()
    for name, old, new in zip(methods, baseline, changed):
        members = defined_functions(Path(old['object']).parent/'load.bc')
        closure.update(members)
        old_code, old_calls = code(old['object'])
        new_code, new_calls = code(new['object'])
        rows.append(dict(method=name, unit=Path(old['object']).parent.name, export_tier=exported.get(name, ''),
                         members=len(members), member_names=';'.join(members),
                         baseline_code_bytes=sum(map(len, old_code.values())),
                         candidate_code_bytes=sum(map(len, new_code.values())),
                         code_changed=old_code != new_code,
                         baseline_local_calls=old_calls['local'], candidate_local_calls=new_calls['local'],
                         candidate_kfunc_calls=new_calls['kfunc'], candidate_helper_calls=new_calls['helper']))
    with (out/'versions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(holder=args.holder, entries=(str(args.entries[0]) if len(args.entries)==1 else
                   list(map(str,args.entries))) if args.entries else None,
                   original_entries=list(map(str,args.original_entries or [])),
                   transform=args.transform, methods=len(methods),
                   discovery_members=int(row['members']) if row else None, closure_functions=len(closure),
                   closure=sorted(closure), changed_methods=sum(r['code_changed'] for r in rows),
                   baseline=str(out/'baseline/image.tsv'), candidate=str(out/'candidate/image.tsv'))
    (out/'versions.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: value for key, value in summary.items() if key != 'closure'}))


if __name__ == '__main__':
    main()
