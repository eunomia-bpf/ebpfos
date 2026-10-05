#!/usr/bin/env python3
"""Extract native-argument route units after whole-LTO callback discovery.

Use the same native-cut frontend as the canonical census. Discovering targets
on an already cut unit loses stores and initializers in other functions.
"""

import argparse
from pathlib import Path
import subprocess


def extract(source, output, selection, splitter, indirect_plugin,
            native_btf, native_addresses, denied_native_targets=None):
    output.mkdir(parents=True, exist_ok=True)
    annotated = output / 'indirect-candidates.bc'
    try:
        with (output / 'indirect-candidates.log').open('w') as log:
            subprocess.run([
                'opt', '-load-pass-plugin=' + str(indirect_plugin.resolve()),
                '-passes=ebpfos-indirect-candidates,verify', str(source.resolve()),
                '-o', str(annotated),
            ], stdout=log, stderr=subprocess.STDOUT, check=True)
        with (output / 'split.log').open('w') as log:
            command = [
                str(splitter.resolve()), '--input', str(annotated),
                '--out', str(output), '--selection-file', str(selection.resolve()),
                '--cut-native-callees', '--wide-abi-fallback',
                '--native-btf-functions', str(native_btf.resolve()),
                '--native-addresses', str(native_addresses.resolve()),
            ]
            if denied_native_targets:
                command += ['--denied-native-targets',
                            str(denied_native_targets.resolve())]
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    finally:
        # The whole module is large; the selected units are the retained output.
        annotated.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('input', 'output', 'selection-file', 'splitter',
                 'indirect-plugin', 'native-btf-functions', 'native-addresses'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--denied-native-targets', type=Path,
                        help='existing native-cut id/callee table; retain source for denied imports')
    args = parser.parse_args()
    extract(args.input, args.output, args.selection_file, args.splitter,
            args.indirect_plugin, args.native_btf_functions, args.native_addresses,
            args.denied_native_targets)


if __name__ == '__main__':
    main()
