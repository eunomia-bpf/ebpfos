#!/usr/bin/env python3
"""Native link-resolution counterexample and suspended-call binding controls."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess

SOURCE = r'''
#include <stdint.h>
__attribute__((noinline)) uint64_t child(uint64_t n, uint64_t seed) {
  while (n--) seed = seed * 33 + n;
  return seed;
}
__attribute__((noinline)) uint64_t middle(uint64_t n, uint64_t seed) {
  return child(n, seed) + 9;
}
__attribute__((noinline)) uint64_t root(uint64_t n, uint64_t seed) {
  return middle(n, seed) + 11;
}
'''
CONTROL = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
uint64_t root(uint64_t, uint64_t);
uint64_t step(uint64_t, uint64_t, void *) __asm__("root.group");
int main(void) {
  unsigned completed = 0, differences = 0, pending = 0;
  for (unsigned n = 0; n < 100; ++n) {
    uint64_t record[1024] = {0}, status = 0;
    unsigned calls = 0;
    while (!status && calls++ < 1000) {
      status = step(n, 19, record); pending += !status;
    }
    if (status != 1) return 2;
    differences += root(n, 19) != record[1]; ++completed;
  }
  printf("completed=%u differences=%u pending=%u\n", completed, differences, pending);
  return differences != EXPECT_DIFFERENCE;
}
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--before-tool', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    rows, commands = [], []

    def run(label, argv, success=True):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (out/(label+'.log.gz')).write_bytes(gzip.compress((result.stdout+result.stderr).encode()))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if success: result.check_returncode()
        return result

    (out/'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-S', out/'source.c', '-o', out/'source.ll'])
    original = (out/'source.ll').read_text()

    def linkage(text, name, kind):
        lines = text.splitlines(True)
        matches = [i for i, line in enumerate(lines) if line.startswith('define ') and '@'+name+'(' in line]
        assert len(matches) == 1, (name, matches)
        i = matches[0]
        lines[i] = lines[i].replace('define dso_local ', 'define ', 1).replace('define ', 'define '+kind+' ', 1)
        return ''.join(lines)

    def lower(label, text, tool, expected=None):
        source = out/(label+'.ll'); result = out/(label+'.bc')
        source.write_text(text)
        run(label+'-verify', ['opt-18', '-passes=verify', source, '-disable-output'])
        result.unlink(missing_ok=True)
        process = run(label, [tool, '--input', source, '--function', 'root',
                             '--callee', 'middle', '--callee', 'child',
                             '--quantum', '16', '--out', result], success=expected is None)
        if expected:
            assert process.returncode and expected in process.stderr, (label, process.stderr)
            assert not result.exists(), label
        rows.append(dict(case=label, refused=bool(process.returncode), expected=expected or 'emitted', passed=True))
        return result

    def execute(label, bitcode, difference, override=False):
        (out/(label+'-control.c')).write_text(CONTROL.replace('EXPECT_DIFFERENCE', str(difference)))
        run(label+'-object', ['llc-18', '-filetype=obj', bitcode, '-o', out/(label+'.o')])
        command = ['clang-18', '-O2', '-no-pie', out/(label+'.o'), out/(label+'-control.c')]
        if override:
            (out/'override.c').write_text('#include <stdint.h>\nuint64_t child(uint64_t n,uint64_t seed) { return 0x12345678ULL+n+seed; }\n')
            command.append(out/'override.c')
        command += ['-o', out/(label+'-control')]
        run(label+'-link', command)
        print(label+': '+run(label+'-execute', [out/(label+'-control')]).stdout.strip())

    valid = lower('fixed', original, args.tool)
    execute('fixed', valid, 0)
    weak = linkage(original, 'child', 'weak')
    if args.before_tool:
        before = lower('before-weak', weak, args.before_tool)
        execute('before-weak', before, 100, override=True)
    for name in ('root', 'middle', 'child'):
        for kind in ('weak', 'linkonce', 'available_externally'):
            lower(name+'-'+kind, linkage(original, name, kind), args.tool,
                  'unbound_suspended_source_definition')
    # A retained definition may have equivalent ODR copies; they are not an
    # unconstrained native override. Keep those valid bodies available.
    for kind in ('weak_odr', 'linkonce_odr'):
        lower('child-'+kind, linkage(original, 'child', kind), args.tool)
    emitted = run('fixed-read', ['llvm-dis-18', valid, '-o', '-']).stdout
    for kind in ('weak', 'available_externally'):
        lower('existing-step-'+kind, linkage(emitted, 'child.step', kind), args.tool,
              'unbound_returning_implementation_definition')
    (out/'controls.json').write_text(json.dumps(rows, indent=2)+'\n')
    print(str(len(rows))+' suspended binding controls passed')


if __name__ == '__main__':
    main()
