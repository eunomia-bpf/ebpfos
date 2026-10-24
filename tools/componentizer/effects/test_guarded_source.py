#!/usr/bin/env python3
"""Check explicit guard edits of a complete Linux translation unit through RT.

This is a source-effects experiment, not verifier admission or execution.
"""
import argparse
import csv
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'source-command', 'kernel-build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv, data=None, cwd=ROOT, expected=0):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, text=True, capture_output=True, cwd=cwd)
        commands.append(dict(label=label, argv=argv, cwd=str(cwd), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert result.returncode == expected, (label, result.returncode, result.stderr)
        return result.stdout

    recipe = json.loads(args.source_command.read_text())
    recipe = [flag.replace('lib/math/rational', 'lib/xxhash').replace('"rational"', '"xxhash"')
              if flag.startswith('-DKBUILD_') else flag.replace('=rational', '=xxhash')
              if flag.startswith('-D__KBUILD_') else flag for flag in recipe]
    (out / 'source-command.json').write_text(json.dumps(recipe, indent=2))
    source = (ROOT / 'kernel/lib/xxhash.c').read_text()
    opening = 'void xxh64_reset(struct xxh64_state *statePtr, const uint64_t seed)\n{'
    copy = '\tmemcpy(statePtr, &state, sizeof(state));'
    assert source.count(opening) == source.count(copy) == 1
    edits = {
        'old': (source, True),
        # LLVM drops the old nocapture attribute for this pointer comparison.
        # Keep that observed refusal; guard containment cannot waive it.
        'null-guard': (source.replace(opening, opening + '\n\tif (!statePtr) return;'), False),
        'seed-guard': (source.replace(opening, opening + '\n\tif (!seed) return;'), True),
        'partial-update': (source.replace(copy, '\tstatePtr->v1 = state.v1;\n\tif (!seed) return;\n' + copy), False),
        'changed-value': (source.replace(opening, opening + '\n\tif (!statePtr) return;')
                         .replace('state.v1 = seed + PRIME64_1 + PRIME64_2;', 'state.v1 = seed + PRIME64_1;'), False),
    }
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                                '--system-libs', '--libs', 'support'], text=True))
    host = out / 'host-check'
    run('host-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/effects/test_contract_host.cpp',
                       *flags, '-std=c++17', '-fexceptions', '-o', host])
    old = None
    for name, (code, allowed) in edits.items():
        path, bitcode = out / (name + '.c'), out / (name + '.bc')
        path.write_text(code)
        run(name + '-compile', ['clang-18', *recipe, '-O2', '-g', '-fno-discard-value-names',
            '-emit-llvm', '-c', path, '-o', bitcode], cwd=args.kernel_build.resolve())
        effects_path = out / (name + '.json')
        run(name + '-effects', [args.reader.resolve(), '--input', bitcode, '--function', 'xxh64_reset',
            '--shared-state', '--output', effects_path])
        effect = json.loads(effects_path.read_text())
        assert effect['complete'], (name, effect['unresolved'])
        if old is None:
            old = effect
        verdict = compare(old, effect)
        actual = json.loads(run(name + '-host', [host], json.dumps(dict(old=old, new=effect))))
        assert verdict['allowed'] == actual['allowed'] == allowed, (name, verdict, actual)
        own = compare(effect, effect)
        self_host = json.loads(run(name + '-self-host', [host], json.dumps(dict(old=effect, new=effect))))
        assert own['allowed'] and self_host['allowed']
        if name == 'seed-guard':
            assert verdict.get('guarded_update'), verdict
        (out / (name + '-comparison.json')).write_text(json.dumps(
            dict(tool=verdict, host=actual, self_tool=own, self_host=self_host), indent=2))
        destination = out / (name + '-runtime')
        run(name + '-runtime', [sys.executable, ROOT / 'tools/rt.py', 'compatibility', '--old', out / 'old.bc',
            '--new', bitcode, '--reader', args.reader.resolve(), '--shared-state', '--function', 'xxh64_reset',
            '--out', destination], expected=0 if allowed else 1)
        receipt = json.loads((destination / 'comparison.json').read_text())
        assert receipt['allowed'] == allowed
        rows.append(dict(case=name, expected=int(allowed), tool=int(verdict['allowed']), host=int(actual['allowed']),
            checked_write_ranges=verdict.get('checked_write_ranges', 0), extension_used=int(verdict.get('extension_used', False)),
            compared=actual['compared'], guarded_update=int(verdict.get('guarded_update', False)), kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), self_comparisons=len(rows), source='kernel/lib/xxhash.c', kvm_runs=0)))


if __name__ == '__main__':
    main()
