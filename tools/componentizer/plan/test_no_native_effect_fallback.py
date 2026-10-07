#!/usr/bin/env python3
"""A recorded native-effect rule must leave unsupported assembly visible."""
import argparse
import base64
import csv
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def llvm_string(value):
    return ''.join('\\' + format(byte, '02X') for byte in value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    table = ROOT / 'experiments/p-planner/x86-asm-table-round2-trial.tsv'
    with table.open() as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        fields = reader.fieldnames
        row = next(row for row in reader
                   if row['lowering'] == 'import:bpf_ebpfos_effect_cpu_rdmsr')
    assembly = base64.b64decode(row['asm_or_intrinsic_b64'])
    constraints = base64.b64decode(row['constraints_b64'])
    with tempfile.TemporaryDirectory(prefix='no-native-effect-') as directory:
        work = Path(directory)
        with (work / 'table.tsv').open('w') as stream:
            writer = csv.DictWriter(stream, fields, delimiter='\t')
            writer.writeheader()
            writer.writerow(row)
        source = '''target triple = "x86_64-pc-linux-gnu"
define { i64, i64 } @probe(i32 %selector) {
  %value = call { i64, i64 } asm sideeffect "ASSEMBLY", "CONSTRAINTS"(i32 %selector)
  ret { i64, i64 } %value
}
'''.replace('ASSEMBLY', llvm_string(assembly)).replace('CONSTRAINTS', llvm_string(constraints))
        (work / 'source.ll').write_text(source)
        result = subprocess.run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=p-x86-lower,verify', '-S', str(work / 'source.ll'),
            '-o', str(work / 'lowered.ll')], check=True, text=True, capture_output=True,
            env=dict(os.environ, P_X86_TABLE=str(work / 'table.tsv')))
        print(result.stderr, end='')
        final = (work / 'lowered.ll').read_text()
        assert 'bpf_ebpfos_effect_cpu_rdmsr' not in final, final
        assert 'asm sideeffect' in final and '__ex_table' in final, final
        print('NO_NATIVE_EFFECT_FALLBACK_PASS recorded RDMSR import rule emits no native effect; unsupported assembly and exception metadata remain visible; no BPF load or KVM claim')


if __name__ == '__main__':
    main()
