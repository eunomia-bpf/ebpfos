#!/usr/bin/env python3
"""Native per-CPU templates must survive preparation before GS lowering."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--btf', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='wk-load-driver-percpu-') as tmp:
        work = Path(tmp)
        source = work / 'source.c'
        source.write_text('''
unsigned cpu_word __attribute__((section(".data..percpu..hot"))) = 23;
unsigned ordinary_word __attribute__((section(".init.data"))) = 41;
unsigned read_cpu_word(void) {
  unsigned value;
  asm volatile("movl %%gs:%1, %0" : "=r"(value) : "m"(cpu_word));
  return value + ordinary_word;
}
''')
        subprocess.run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', source,
                        '-o', work/'source.bc'], check=True)
        printed = {}
        for label, driver in [('baseline', args.baseline), ('fixed', args.driver)]:
            output = work / (label + '.bc')
            subprocess.run([driver, '--input', work/'source.bc', '--entry',
                            'read_cpu_word', '--btf', args.btf, '--out', output], check=True)
            subprocess.run(['opt-18', '-passes=verify', output, '-disable-output'], check=True)
            printed[label] = subprocess.check_output(
                ['llvm-dis-18', output, '-o', '-'], text=True)
        for label in printed:
            ordinary = next(line for line in printed[label].splitlines()
                            if line.startswith('@ordinary_word ='))
            assert 'section' not in ordinary
        baseline = next(line for line in printed['baseline'].splitlines()
                        if line.startswith('@cpu_word ='))
        fixed = next(line for line in printed['fixed'].splitlines()
                     if line.startswith('@cpu_word ='))
        assert 'section' not in baseline
        assert 'section ".data..percpu..hot"' in fixed
        assert 'i32 23' in fixed and '!dbg' in fixed
        # Exactly the lost placement fact changes; all bodies, initializers,
        # test arguments and debug records must remain identical.
        normalize = lambda text: re.sub(r'^; ModuleID =.*\n', '', text, flags=re.M)
        assert normalize(printed['fixed'].replace(', section ".data..percpu..hot"', '')) == normalize(printed['baseline'])
    print('CPU section retained; ordinary placement removed; source and test entry unchanged')


if __name__ == '__main__':
    main()
