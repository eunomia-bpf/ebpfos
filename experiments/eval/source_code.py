#!/usr/bin/env python3
"""Compare retained guest JIT bytes with the matching native memory predicate."""
import argparse
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'rt-live'))
from machine_code import instructions
from budget_report import rows, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--native-revised', type=Path, help='also decode the same policy compiled into native Linux')
    parser.add_argument('--prefix', default='source', help='name a separate CSV for this comparison')
    args = parser.parse_args(); raw = args.raw
    out = raw/'code'; out.mkdir(exist_ok=True)
    guest = raw/'ordinary/repeat-00/compiled-plain'
    collected = []

    def decode(label, name, data, address=0):
        binary = out/(label+'-'+name+'.bin'); binary.write_bytes(data)
        command = ['objdump', '--insn-width=16', '-D', '-b', 'binary', '-m', 'i386:x86-64', '--adjust-vma='+str(address), str(binary)]
        text = subprocess.check_output(command, text=True)
        (out/(label+'-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()))
        return list(instructions(text))

    def record(version, name, decoded, length):
        mnemonics = [row[2].split()[0] for row in decoded]
        collected.append(dict(version=version, function=name, bytes=length, decoded_instructions=len(decoded), calls=sum(x.startswith('call') for x in mnemonics), conditional_branches=sum(x.startswith('j') and x != 'jmp' for x in mnemonics), clears_of_rsi_rdx_rcx_r8=sum(bool(re.fullmatch(r'xor\s+%(esi|edx|ecx|r8d),%\1', row[2])) for row in decoded), pushes=sum(x.startswith('push') for x in mnemonics), pops=sum(x.startswith('pop') for x in mnemonics), returns=sum(x.startswith('ret') for x in mnemonics)))

    for version, label in [('original', 'first'), ('revised', 'second')]:
        stem = 'is_mergeable_anon_vma-'+label
        exports = rows(guest/(stem+'.exports.csv.gz'))
        data = gzip.decompress((guest/(stem+'.jit.gz')).read_bytes()); offset = 0
        for row in exports:
            count = int(row['jit_bytes']); body = data[offset:offset+count]; offset += count
            decoded = decode(version, row['function'], body, int(row['address']))
            record(version, row['function'], decoded, count)
        assert offset == len(data), 'export extents must describe the measured guest bytes'
    commands = []
    with tempfile.TemporaryDirectory(prefix='ev-native-code-') as temporary:
        for policy, path in [('original', args.native), ('revised', args.native_revised)]:
            if path is None: continue
            if path.suffix == '.gz':
                decoded_path = Path(temporary)/(policy+'.elf')
                decoded_path.write_bytes(gzip.decompress(path.read_bytes())); path = decoded_path
            command = ['objdump', '--insn-width=16', '-d', '--disassemble=is_mergeable_anon_vma', str(path)]
            native = subprocess.check_output(command, text=True); commands.append(command)
            name = 'native-is_mergeable_anon_vma' if policy == 'original' else 'native-revised-is_mergeable_anon_vma'
            (out/(name+'.asm.gz')).write_bytes(gzip.compress(native.encode()))
            decoded = list(instructions(native))
            record('native-'+policy, 'is_mergeable_anon_vma', decoded, sum(len(row[1])//2 for row in decoded))
    (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(dict(native=commands, native_inputs=[str(args.native), str(args.native_revised) if args.native_revised else None], jit_guest=str(guest), disassembler=subprocess.check_output(['objdump', '--version'], text=True))).encode()))
    write(HERE/('overhead/'+args.prefix+'-code.csv'), collected)
    print(json.dumps(collected, indent=2))


if __name__ == '__main__': main()
