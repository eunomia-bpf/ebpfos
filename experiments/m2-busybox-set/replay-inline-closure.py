#!/usr/bin/env python3
"""Replay an archived C++/LLVM source-to-object chain for report accounting.

Python orchestrates tools and compares bytes; it neither parses nor emits IR.
Only the recorded tree fixture pipeline is supported here. Differences are
reported, not normalized away or accepted as equivalent. This is a diagnostic,
not a compiler correctness proof, admission or input to headline accounting.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import shlex
import subprocess
import tarfile
from canonical import selection
from source_btf_recheck import recheck

ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(archive, out, build):
    out.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as a:
        prefix = next(m.name.rsplit('/', 1)[0]+'/' for m in a.getmembers()
                      if m.name.count('/') == 1 and m.name.endswith('/summary.json'))
        recorded = {m.name[len(prefix):]: a.extractfile(m).read() for m in a.getmembers()
                    if m.isfile() and m.name.startswith(prefix) and m.name.count('/') == 1}
    manifest, _ = selection()
    commands = json.loads(recorded['commands.json'])
    by_label = {r['label']: r['argv'] for r in commands}
    source_projection = recheck(manifest, recorded, out/'source')
    # Preserve include relationships for the archived C++ sources.
    abi_source = ('tools/componentizer/abi/abi_debug_pass.cpp'
                  if any(str(arg).endswith('/abi/abi_debug_pass.cpp')
                         for arg in by_label['build-abi-debug'])
                  else 'tools/componentizer/abi_debug_pass.cpp')
    paths = {'closure_tool.cpp': 'experiments/v-verifier/closure_tool.cpp',
             'closure_asm_pass.cpp': 'experiments/v-verifier/closure_asm_pass.cpp',
             'asm_lifter.h': 'tools/componentizer/plan/asm_lifter.h',
             'mc_bit_update.h': 'tools/componentizer/plan/mc_bit_update.h',
             'abi_debug_pass.cpp': abi_source,
             'debug_linkage.h': 'tools/componentizer/debug_linkage.h',
             'pointer_low_bits.cpp': 'tools/componentizer/idioms/pointer_low_bits.cpp',
             'private_tag_facts.h': 'tools/componentizer/idioms/private_tag_facts.h',
             'private_argument_equalities.h': 'tools/componentizer/idioms/private_argument_equalities.h',
             'tree_closure_driver.c': 'experiments/v-verifier/tree_closure_driver.c'}
    if 'private_encoded_slots.h' in recorded:
        paths['private_encoded_slots.h'] = 'tools/componentizer/idioms/private_encoded_slots.h'
    for leaf, relative in paths.items():
        dest = build/'sources'/relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(recorded[leaf])
    fixture = build/'sources'/paths['tree_closure_driver.c']
    for leaf in ('closure.bc', 'types.h'):
        shutil.copy2(out/'source'/leaf, build/leaf)
    translated = []

    def translate(word):
        if word == str(ROOT/'.build/v-type-closures'):
            return str(build)
        if word.startswith(str(ROOT/'.build/v-type-closures')+'/'):
            return str(build/Path(word).name)
        relative = word.removeprefix(str(ROOT)+'/')
        if relative in paths.values():
            return str(build/'sources'/relative)
        return word

    def run(label):
        cmd = list(map(translate, by_label[label]))
        if label == 'build-driver':
            # Standard compiler path remapping for archived inputs. This does
            # not change C/LLVM semantics or normalize a produced object.
            cmd[1:1] = [f'-ffile-prefix-map={build / "sources"}={ROOT}',
                        f'-fdebug-prefix-map={build}={ROOT / ".build/v-type-closures"}']
        # Extraction was replayed separately using the saved matching raw BTF.
        translated.append({'label': label, 'argv': cmd})
        (out/'commands.json').write_text(json.dumps(translated, indent=2)+'\n')
        with (out/(label+'.log')).open('w') as log:
            subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)

    for label in ('build-mc', 'build-abi-debug', 'build-pointer-low-bits',
                  'lower-mc', 'build-driver', 'link-driver', 'inline-context'):
        run(label)
    shutil.copy2(build/'inline-context.bc', build/'linked.bc')
    run('optimize'); run('describe-final-abi')
    if 'recover-private-encoded-slots' in by_label:
        shutil.copy2(build/'final.bc', build/'before-private-encoded-slots.bc')
        run('recover-private-encoded-slots')
    shutil.copy2(build/'final.bc', build/'before-pointer-low-bits.bc')
    run('recover-pointer-low-bits'); run('emit-bpf')
    comparisons = {}
    for leaf in ('final.bc', 'closure.o'):
        data = (build/leaf).read_bytes()
        comparisons[leaf] = {'recorded_sha256': sha(recorded[leaf]),
                             'replayed_sha256': sha(data),
                             'byte_identical': data == recorded[leaf]}
    original = out/'recorded-closure.o'; original.write_bytes(recorded['closure.o'])
    replayed = out/'replayed-closure.o'; shutil.copy2(build/'closure.o', replayed)
    compare_source = out/'compare_load_sections.cpp'
    compare_source.write_bytes((ROOT/'tools/componentizer/idioms/compare_load_sections.cpp').read_bytes())
    compare_tool = build/'compare-load-sections'
    cmd = ['clang++-18', '-O2', '-std=c++17', str(compare_source), '-lelf', '-o', str(compare_tool)]
    with (out/'build-section-comparison.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    translated.append({'label': 'build-section-comparison', 'argv': cmd})
    cmd = [str(compare_tool), str(original), str(replayed)]
    with (out/'section-comparison.tsv').open('w') as output:
        compared = subprocess.run(cmd, stdout=output, check=False)
    if compared.returncode not in (0, 1):
        raise ValueError('object section comparison failed')
    translated.append({'label': 'compare-sections', 'argv': cmd})
    # Recompute call/debug-scope inventories from actual final bitcode using the
    # current read-only C++ tool; no source or IR text matching occurs here.
    tool = build/'inlined-bodies'
    inventory_source = out/'inlined_bodies.cpp'
    inventory_source.write_bytes((ROOT/'tools/componentizer/idioms/inlined_bodies.cpp').read_bytes())
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags',
        '--ldflags', '--system-libs', '--libs', 'core', 'irreader'], text=True))
    cmd = ['clang++-18', '-O2', *flags, '-std=c++17', str(inventory_source), '-o', str(tool)]
    with (out/'build-inventory.log').open('w') as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    translated.append({'label': 'build-inventory', 'argv': cmd})
    for flag, leaf in [(None, 'inlined-bodies.tsv'), ('--graph', 'final-closure.tsv')]:
        cmd = [str(tool), *([flag] if flag else []), str(build/'final.bc')]
        with (out/leaf).open('w') as output:
            subprocess.run(cmd, stdout=output, check=True)
    if (out/'final-closure.tsv').read_bytes() != recorded['final-closure.tsv']:
        raise ValueError('final graph differs')
    (out/'commands.json').write_text(json.dumps(translated, indent=2)+'\n')
    witness = {'source_projection': source_projection,
               'source_graph_sha256': sha(recorded['source-closure.tsv']),
               'final_graph_sha256': sha(recorded['final-closure.tsv']),
               'artifact_comparisons': comparisons,
               'required_elf_sections_identical': compared.returncode == 0,
               'fixture_source_sha256': sha(recorded['tree_closure_driver.c']),
               'headline_new_source_functions': 0,
               'scope': 'Source/BTF selection replay and object comparison only. Executable, relocation or BTF differences are not certified equivalent; inline scope evidence alone remains excluded by the unchanged join.'}
    (out/'replay-comparison.json').write_text(json.dumps(witness, indent=2)+'\n')
    return witness


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=ROOT/'.build/m2-inline-source')
    args = parser.parse_args()
    print(json.dumps(replay(args.archive, args.out, args.build)))
