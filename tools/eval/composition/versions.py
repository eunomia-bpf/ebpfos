"""Build a holder's image version and its neighbouring-release version, both
through the image's own compiler path, and compare their machine code.

Both versions are compiled from the same source file by the same recipe and
pass groups; the only difference is that the candidate's definitions of the
holder's own functions are the neighbouring release's text. So the pair
isolates the implementation change: nothing else in the file, the headers,
the configuration or the compiler differs.

The output is one package per version with the same shape the entry
transaction consumes (image.tsv plus objects), and one row per function
recording whether its source definition changed, its code size in both
versions and how many instructions differ.

usage: versions.py --tree T --holder ID --release vX.Y --scope components-view --out DIR
"""
import argparse
import csv
import difflib
import json
from pathlib import Path
import re
import subprocess
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tools.eval.composition.alternate import release_text, scan, splice  # noqa: E402
from tools.aot.elf import ELF  # noqa: E402
from tools.aot.outputs import write_if_changed  # noqa: E402


def disassembly(path, work):
    """One entry per function, holding every instruction of its body.

    `llvm-objdump` prints a header for each basic-block label it synthesizes
    (`0000000000000078 <LBB0_8>:`) as well as for each function, so a body
    that starts a header on any `<...>` line is cut off at its first branch.
    The object's own function symbols say which headers are functions.
    """
    text = subprocess.run(['llvm-objdump-18', '-d', '--no-show-raw-insn', str(path)],
                          capture_output=True, text=True, check=True).stdout
    functions = {}
    symbols = {name for _, name, _, _, _ in ELF(path, machine=None).functions()}
    current = None
    for line in text.splitlines():
        header = re.match(r'^[0-9a-f]+ <(.+)>:$', line.strip())
        if header and header.group(1) in symbols:
            current = header.group(1)
            functions[current] = []
        elif header:
            # A basic-block label: it names no function, so it neither starts
            # one nor contributes an instruction to the current body.
            continue
        elif current and line.strip():
            # A branch line ends in its target's label (`goto +0x35 <LBB0_25>`);
            # dropping every line that holds a `<` drops every branch, so a body
            # that differs only in a branch's shape reads as identical.
            functions[current].append(re.sub(r'\s+', ' ', line.split('\t')[-1].strip()))
    return functions


def call_kinds(path):
    """BPF call kinds in one object's executable sections.

    A call instruction's source field says what it reaches: 1 a BPF-to-BPF
    call (a direct jump to another subprogram of the same object), 2 a kfunc,
    0 a classic helper. This is the count the claim's "ordinary interior calls
    remain direct" sentence rests on, so it is measured from the object that
    is actually loaded, not from the source.
    """
    sections = [section.data for section in
                ELF(path, machine=None, load_symbols=False).sections
                if section.header[2] & 4]
    kinds = dict(local=0, kfunc=0, helper=0, other=0)
    for data in sections:
        for offset in range(0, len(data) - 7, 8):
            if data[offset] == 0x85:
                source = data[offset+1] >> 4
                kinds[{1: 'local', 2: 'kfunc', 0: 'helper'}.get(source, 'other')] += 1
    return kinds


def build(tree, out, path, names, candidate_text, label):
    """Compile one version of one source file through the existing proposal path."""
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    source = out/label/'source'/path
    source.parent.mkdir(parents=True, exist_ok=True)
    write_if_changed(source, candidate_text)
    overlay = out/label/('overlay-'+Path(path).name+'.json')
    write_if_changed(overlay, json.dumps(dict(version=0, roots=[dict(type='file',
        name=str(tree/'kernel'/path), **{'external-contents': str(source)})])))
    recipe = Path(path).parent/('.'+Path(path).with_suffix('.o').name+'.cmd')
    work = out/label/path
    # The overlay is kept for the include path, and the translation unit is
    # passed explicitly: clang-18 ignores an overlay's external-contents at the
    # schema the build accepts (version 0), measured 2026-11-12, so a splice
    # that relied on the overlay alone compiled the image's own text.
    # compile_proposal runs the census packaging and returns its entries, so
    # they are packaged once. Preparing them again wrote a 47-byte stub with
    # the right symbol and no body, and that is what the loader refused
    # (measured 2026-11-12). The package directory is out/'prepared'.
    entries = compile_proposal(tree, recipe, names, work, overlay=overlay, source=source,
        original=label != 'baseline',
        codegen_options=('--source-invariants',) if label == 'baseline' else None)
    # Relocation re-emits LLVM rather than editing BPF instructions. Carry
    # the exact same original-source scope through that second emission.
    source_options = (() if label == 'baseline' else
        ('--source-invariants-from='+str(work/'original/facts/option-b-facts.json'),))
    # Each unit's emitted object carries unresolved constant pools; binding
    # them is what turns program.o into a loadable body. Without it the
    # packaged object is a 124-byte stub with LBB labels and no function
    # (measured 2026-11-12), which the loader refuses with -EINVAL.
    # Pools are not the only thing to bind. A unit's KOperation calls carry the
    # BTF ids of the table the census frontend compiled against, and the guest
    # resolves them through the BTF the compiled image carries, which numbers
    # them differently: one operation in this package is 71220 in the source
    # and 53435 in the image, and 71220 is `kref_put` there. `find_kfunc_desc`
    # then returns a descriptor that is not a KOperation and
    # `bpf_prog_kop_requirements` refuses it with a bare -EFAULT
    # (kernel/bpf/verifier.c:3224-3233), which reaches the loader as -14 with
    # no verifier message.
    #
    # The ids are resolved by NAME, through the same reader the loader uses
    # (`TargetBindings`: census `--bindings` names each unit's calls, then
    # koperation-ids resolves that name in the image's BTF). A numeric table
    # keyed on one source BTF is not enough: `inputs/native.btf` and
    # `inputs/native.vmlinux` number the same operations 71241 and 58570, and
    # a unit compiled through the census carries whichever of the two its
    # frontend read. Measured 2026-11-16: the numeric native.btf table left
    # `KOperation has no target image binding or payload: 58686` and the
    # emission failed with code 3.
    from tools.aot.bind_koperations import relocate, target_bindings
    from tools.aot.constant_pools import pool
    bound = []
    for entry in entries:
        emitted = Path(entry['object'])
        relocated = emitted.parent/'relocated.tmp.o'
        bindings = target_bindings(emitted.parent/'load.bc', entry['program'],
                                   tree/'inputs/aot.vmlinux', emitted.parent/'target-bindings',
                                   census=tree/'compiler/census-unit',
                                   ids=tree/'compiler/koperation-ids')
        relocate(emitted, relocated, bindings, codegen=tree/'compiler/bpf-codegen',
                 pool_namespace=emitted.parent.name, source_invariants=label == 'baseline',
                 codegen_options=source_options)
        out_o = emitted.parent/'bound.o'
        present = pool(relocated, out_o, emitted.parent/'constants.o')
        bound.append({**{key: value for key, value in entry.items() if key != 'constant_pool'},
                      'tier': 'verified', 'object': str(out_o),
                      **({'constant_pool': str(emitted.parent/'constants.o')} if present else {})})
    return bound, work


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--holder', required=True)
    parser.add_argument('--release', required=True)
    parser.add_argument('--scope', default='components-view')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT/'kernel')
    parser.add_argument('--whole-closure', action='store_true',
                        help='splice every definition of the closure, so the version differs across it')
    parser.add_argument('--agent-source', type=Path,
                        help='a file holding an agent-authored definition of the holder; its '
                             'text replaces the image definition in the candidate, through '
                             'the same splice, compile and verifier path as a release')
    parser.add_argument('--accepted', type=Path,
                        help='probe_release.py accepted.json: take each file from the furthest release it accepts')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    inputs = tree/'inputs'/args.scope
    row = next(row for row in csv.DictReader((inputs/'components.csv').open())
               if row['id'] == args.holder)
    holders = json.loads(row['holder_functions'])
    if args.whole_closure:
        # The closure, not only the holder's entries: the version must differ
        # across the closure (operator, 2026-11-12).
        from runtime.link.components import Components
        catalog = Components.open(inputs/'selection'/'catalog.json.gz').list()
        closure = {name for component in catalog for name in component['members']}
        holders = sorted(set(holders) | closure)
    # A member declared in a header has no translation unit of its own; the
    # image took its definition through whichever .c file included it, so only
    # members with a .c source of their own are spliced here.
    sources = {line['function']: line['file'].replace('/ebpfos/source/', '')
               for line in csv.DictReader((inputs/'function-sources.csv').open())
               if line['function'] in holders and line['file'].endswith('.c')}
    out.mkdir(parents=True, exist_ok=True)
    rows, packages = [], {'baseline': {}, 'candidate': {}}
    accepted = json.loads(args.accepted.read_text()) if args.accepted else {}
    used = {}
    for path in sorted(set(sources.values())):
        names = sorted(name for name in holders if sources.get(name) == path)
        original = (tree/'kernel'/path).read_text()
        # A file whose further release the image's headers refuse keeps the
        # nearest one they accept, so one refused definition does not take the
        # file's other definitions out of the version.
        choice = accepted.get(path) if accepted else None
        # accepted.json maps a file either to its accepted releases or to the
        # single furthest one; both shapes name the release to use.
        release = (choice if isinstance(choice, str) else (choice or [args.release])[0]) \
            if accepted else args.release
        used[path] = release
        # An agent-authored definition enters through the same splice: only the
        # definition text differs, so preparation, compilation and
        # verification are the image's own path in both versions.
        if args.agent_source:
            agent = args.agent_source.resolve()
            if len(names) != 1:
                raise SystemExit('--agent-source needs one definition; the holder has %s'
                                 % ', '.join(names))
            other = agent.read_text()
            release, used[path] = 'agent', 'agent'
        else:
            other = release_text(args.kernel, release, path)
        updated, replaced, missing = splice(original, other, names, whole=args.whole_closure)
        baseline_entries, baseline_work = build(tree, out, path, names, original, 'baseline')
        candidate_entries, candidate_work = build(tree, out, path, names, updated, 'candidate')
        bound = {'baseline': baseline_entries, 'candidate': candidate_entries}
        # compile_proposal writes one package per source file under
        # <work>/prepared: files.json names every member the loader's plan
        # references (image.tsv, functions.tsv, operations.tsv, frames), beside
        # the objects themselves. The loader resolves a plan's relative names
        # beside the plan, so the pair has to hand over that whole package and
        # not only the object: with the object alone there is no image.tsv, the
        # plan is empty and image-link loads 0 functions (measured 2026-11-15:
        # scoped.py drycheck, loader.log "verified 0 trusted 0 native 0").
        def packaged(work):
            return json.loads((work/'prepared'/'files.json').read_text())
        kinds = {label: call_kinds(next(Path(path_in) for name, path_in
                                         in sorted(packaged(work).items())
                                         if name.endswith('.o')))
                 for label, work in (('baseline', baseline_work),
                                      ('candidate', candidate_work))}
        # The package names the emitted object, which still carries the source
        # image's koperation ids: the loader resolves BPF_PSEUDO_KFUNC_CALL
        # against the running image's own BTF, and an id minted for
        # native.vmlinux names a different type there (71194 is FUNC
        # bpf_ebpfos_kop_current_task in native.btf and VAR kprobe_funcs in the
        # isolation image's BTF; the call failed with "kernel btf_id 71194 is
        # not a function", measured 2026-11-15). build() already relocated
        # every emitted object into bound.o through the same name-resolving
        # table the loader uses, so the object member has to be that bound
        # object. Text size and instruction count are identical (0xba0, 1711
        # instructions), so the plan's frames stay valid.
        bound_objects = {label: {Path(entry['object']).parent: Path(entry['object'])
                                  for entry in bound[label]}
                         for label in ('baseline', 'candidate')}
        # The plan beside files.json names its object (image.tsv's first field,
        # "object-0.o"), and the guest resolves that name beside the plan, so
        # the published member must both carry that name and hold the bound
        # text. A copy under the plan's own name does both without moving or
        # deleting anything compile_proposal wrote.
        for label, work in (('baseline', baseline_work), ('candidate', candidate_work)):
            published = work/'published'
            published.mkdir(exist_ok=True)
            unit_files = {}
            for name, path_in in packaged(work).items():
                chosen = Path(path_in)
                if name.endswith('.o'):
                    # files.json names a symlink beside the plan that points at
                    # the unit's object; the bound objects are keyed by the
                    # unit's own folder, so resolve before looking up.
                    chosen = bound_objects[label].get(chosen.resolve().parent, chosen)
                    # copyfile rewrites the same file in place, so a rerun
                    # needs no unlink and make still sees the new mtime.
                    shutil.copyfile(chosen, published/Path(path_in).name)
                    chosen = published/Path(path_in).name
                unit_files[name] = str(chosen)
                packages[label][name + '-' + Path(path).name] = str(chosen)
            # The same published objects can enter a focused normal-only
            # export without a composition guest or another re-emission.
            write_if_changed(published/'files.json', json.dumps(unit_files, indent=2)+chr(10))
        def objects(work):
            return disassembly(next(Path(path_in) for name, path_in
                                    in sorted(packaged(work).items())
                                    if name.endswith('.o')), out)
        base_code, cand_code = objects(baseline_work), objects(candidate_work)
        before_spans, after_spans = scan(original), scan(updated)
        for name in names:
            before = [span for span in before_spans if span[0] == name]
            after = [span for span in after_spans if span[0] == name]
            source_changed = bool(before and after and
                                  original[before[0][1]:before[0][2]] != updated[after[0][1]:after[0][2]])
            mine = base_code.get(name, [])
            theirs = cand_code.get(name, [])
            differing = sum(1 for line in difflib.unified_diff(mine, theirs, lineterm='', n=0)
                            if line[:1] in '+-' and not line.startswith(('+++', '---')))
            rows.append(dict(holder=args.holder, release=args.release, source_file=path,
                             function=name, source_changed=source_changed, spliced=name in replaced,
                             baseline_instructions=len(mine), candidate_instructions=len(theirs),
                             differing_instruction_lines=differing,
                             baseline_bytes=sum(len(line) for line in mine),
                             candidate_bytes=sum(len(line) for line in theirs),
                             baseline_symbol=name in base_code, candidate_symbol=name in cand_code,
                             baseline_local_calls=kinds['baseline']['local'],
                             candidate_local_calls=kinds['candidate']['local'],
                             candidate_kfunc_calls=kinds['candidate']['kfunc'],
                             candidate_helper_calls=kinds['candidate']['helper']))
    for label in packages:
        (out/label/'files.json').write_text(json.dumps(packages[label], indent=2)+chr(10))
    with (out/'versions.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = dict(holder=args.holder, release=args.release, scope=args.scope,
                   per_file_release=used if accepted else {},
                   whole_closure=bool(args.whole_closure),
                   functions=[row['function'] for row in rows],
                   spliced=sorted({row['function'] for row in rows if row['spliced']}),
                   source_changed=sorted({row['function'] for row in rows if row['source_changed']}),
                   code_changed=sorted({row['function'] for row in rows
                                        if row['differing_instruction_lines']}),
                   baseline=str(out/'baseline/files.json'), candidate=str(out/'candidate/files.json'))
    (out/'versions.json').write_text(json.dumps(summary, indent=2)+chr(10))
    print(json.dumps(summary))
    return 0 if summary['code_changed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
