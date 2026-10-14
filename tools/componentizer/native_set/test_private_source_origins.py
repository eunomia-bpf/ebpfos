#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Private native aliases need their owning C unit and definition, not a suffix."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exporter', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        w = Path(directory)
        header = 'static __attribute__((noinline)) long shared(long n) { return n + 1; }\n'

        def module(tree, unit='one/a.c', name='common.h', text=header):
            root = w / tree
            (root / 'include').mkdir(parents=True, exist_ok=True)
            (root / unit).parent.mkdir(parents=True, exist_ok=True)
            (root / 'include' / name).write_text(text)
            (root / unit).write_text(f'#include "../include/{name}"\nlong caller(long n) {{ return shared(n); }}\n')
            output = root / 'module.bc'
            subprocess.run(['clang-18', '-O0', '-g', '-emit-llvm', '-c', root / unit,
                            '-o', output], check=True)
            return output

        native = module('native')
        source = module('source')
        other_unit = module('other', 'two/b.c')
        other_file = module('other-file', name='different.h')
        other_line = module('other-line', text='\n' + header)
        (w / 'names.tsv').write_text('shared\texported\n')

        def check(source_ir, *, origin_unit='one/a.c', function='shared', expect=True):
            origins = [{'native_symbol': 'shared', 'function': function,
                        'relative_unit': origin_unit}]
            (w / 'origins.json').write_text(json.dumps(origins))
            result = subprocess.run([args.exporter.resolve(), native, w / 'names.tsv',
                                     w / 'out.bc', source_ir, w / 'origins.json'],
                                    capture_output=True, text=True, check=True)
            row = json.loads(result.stdout)[0]
            assert (row['status'] == 'exported') == expect, row
            output = subprocess.check_output(['llvm-dis-18', w / 'out.bc', '-o', '-'], text=True)
            assert ('define dso_local i64 @exported' in output) == expect
            assert ('@exported to ptr' in output or '@exported]' in output) == expect
            return row

        check(source)
        check(other_unit, origin_unit='two/b.c', expect=False)
        check(other_unit, expect=False)
        check(other_file, expect=False)
        check(other_line, expect=False)
        check(source, function='absent.123', expect=False)
        check(source, origin_unit='wrong/a.c', expect=False)
        # The source may use a compiler-local name; it still names the same
        # original C definition in this unit, not any other header instance.
        text = subprocess.check_output(['llvm-dis-18', source, '-o', '-'], text=True)
        (w / 'numbered.ll').write_text(text.replace('@shared(', '@shared.123('))
        subprocess.run(['llvm-as-18', w / 'numbered.ll', '-o', w / 'numbered.bc'], check=True)
        check(w / 'numbered.bc', function='shared.123')
        print('8 owning-unit/definition/numeric-name controls PASS')


if __name__ == '__main__':
    main()
