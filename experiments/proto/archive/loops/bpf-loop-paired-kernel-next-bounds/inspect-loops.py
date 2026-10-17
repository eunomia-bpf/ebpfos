#!/usr/bin/env python3
"""Read saved compiler output and stock logs without another guest run."""
import argparse
import csv
import gzip
import json
import re
import tarfile
from pathlib import Path


def compiled(text):
    instructions, encoded, relocations = {}, {}, []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$', line)
        if match:
            slot = int(match[1])
            instructions[slot] = re.sub(r' <[^<>\s]+>$', '', match[3])
            encoded[slot] = bytes.fromhex(match[2])
        match = re.match(r'^\s*([0-9a-f]+):\s+(R_\S+)\s+(\S+)', line)
        if match:
            relocations.append((int(match[1], 16), match[2], match[3]))
    return instructions, b''.join(encoded[slot] for slot in sorted(encoded)), relocations


def annotations(ir):
    lines = ir.splitlines()
    runtime = [line for line in lines if '@llvm.dbg.' not in line]
    debug = [line for line in lines if '@llvm.dbg.' in line]
    count = lambda selected: sum(len(re.findall(r'\bgetelementptr inbounds\b', line)) for line in selected)
    instructions = len(re.findall(r' = getelementptr inbounds ', ir))
    return dict(inbounds_gep_instructions=instructions,
                inbounds_runtime_constant_operands=count(runtime) - instructions,
                inbounds_debug_constant_operands=count(debug),
                inbounds_all_occurrences=count(lines))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    entries = list(csv.DictReader((args.csv_dir / 'admission.csv').open()))
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-paired-kernel-next-bounds.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in entries:
            name = entry['entry']
            instructions, text, relocations = compiled(gzip.decompress(
                (args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode())
            reference = name[0] + '35_guard_inline'
            _, reference_text, reference_relocations = compiled(gzip.decompress(
                (args.out / (reference + '-entry-disassembly.gz')).read_bytes()).decode())
            ordinal = entry['command_addressing'] == 'unmasked-ordinal'
            def selected(slots):
                return '; '.join(f'{slot}: {instructions[slot]}' for slot in slots)
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            ir_lines = [line.strip() for line in ir.splitlines()
                        if re.search(r' = (phi|icmp|add|and|lshr|sub|trunc|zext|sext|getelementptr)', line)]
            frontend = gzip.decompress((args.out / (name + '-frontend-ir.gz')).read_bytes()).decode()
            prior_raw = Path('results/proto-bpf-loop-paired-kernel-command-pointer-20261010')
            prior_name = name[0] + '33_guard_inline'
            _, prior_text, prior_relocations = compiled(gzip.decompress(
                (next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / prior_raw / (prior_name + '-entry-disassembly.gz')).read_bytes()).decode())
            member = members['0.' + name + '.verifier']
            log = archive.extractfile(member).read().decode().splitlines()
            branch = next((line for line in log if re.match(
                rf'^{69 if ordinal else 67}: \([0-9a-f]+\) if r8 != 0x0', line)), '')
            stack = [(slot, op) for slot, op in instructions.items() if 'r10' in op]
            rows.append(dict(entry=name, command_addressing=entry['command_addressing'],
                             bound=entry['max_visits'], command_ordinal_bits=entry['command_ordinal_bits'], command_ordinal_signedness=entry['command_ordinal_signedness'], entry_overflow_flags=entry['entry_overflow_flags'], group_pointer_bias_bytes=1 if ordinal else 0, same_form_reference=reference,
                             text_bytes=len(text), unequal_byte_offsets=';'.join(
                                 str(i) for i in range(max(len(text), len(reference_text)))
                                 if text[i:i+1] != reference_text[i:i+1]),
                             equal_relocations=int(relocations == reference_relocations),
                             compiler_guard=selected([7, 8, 9, 10, 52] if ordinal else [7, 8, 9, 10, 54]),
                             compiler_command_initialization=selected([13, 51, 53, 55, 57] if ordinal else [12, 14, 46, 53]),
                             compiler_progress=selected([56, 64, 67, 69] if ordinal else [55, 62, 65, 67]),
                             compiler_command_reads=selected([46, 109, 147] if ordinal else [48, 107, 145]),
                             compiler_command_addresses=selected([109, 147] if ordinal else [107, 145]),
                             compiler_stack_accesses='; '.join(f'{slot}: {op}' for slot, op in stack),
                             stack_loads=sum(op.startswith('r') for slot, op in stack),
                             stack_stores=sum(op.startswith('*') for slot, op in stack),
                             optimized_ir_values='; '.join(ir_lines), optimized_sext_i32=len(re.findall(r' = sext i32 ', ir)), optimized_inbounds_gep=len(re.findall(r' = getelementptr inbounds ', ir)),
                             **annotations(ir),
                             frontend_sext_i32=len(re.findall(r' = sext i32 ', frontend)),
                             frontend_add_nsw_i32=len(re.findall(r' = add nsw i32 ', frontend)),
                             frontend_add_nsw_i64=len(re.findall(r' = add nsw i64 ', frontend)),
                             prior_raw=str(prior_raw), prior_entry=prior_name, prior_entry_flags='-fno-strict-overflow',
                             equal_prior_unlinked_text=int(text == prior_text),
                             prior_unequal_byte_offsets=';'.join(str(i) for i in range(max(len(text), len(prior_text))) if text[i:i+1] != prior_text[i:i+1]),
                             equal_prior_relocations=int(relocations == prior_relocations),
                             verifier_log_bytes=member.size, detailed_trace=int(any(re.match(r'^\d+: \([0-9a-f]+\)', line) for line in log)),
                             first_verifier_guard=next((line for line in log if line.startswith('10: (')), ''),
                             first_verifier_loop_branch=branch))
    with (args.csv_dir / 'loop-code.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    annotation_rows = []
    previous_raw = Path('results/proto-bpf-loop-paired-kernel-command-pointer-20261010')
    previous_path = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / previous_raw
    samples = [(str(args.out), row['entry'], args.out) for row in rows]
    samples += [(str(previous_raw), form + str(bound) + '_guard_inline', previous_path)
                for form in ['o', 'p'] for bound in [33]]
    for raw, name, path in samples:
        ir = gzip.decompress((path / (name + '-optimized-ir.gz')).read_bytes()).decode()
        annotation_rows.append(dict(raw=raw, entry=name, **annotations(ir)))
    with (args.csv_dir / 'annotation-scope.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(annotation_rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(annotation_rows)
    (args.out / 'annotation-scope.json.gz').write_bytes(gzip.compress(json.dumps(annotation_rows, indent=2).encode()))
    flags = '\n'.join(f'kernel/Makefile:{i}: {line}' for i, line in enumerate((next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file()) / 'kernel/Makefile').read_text().splitlines(), 1) if line.startswith('KBUILD_CFLAGS') and '-fno-strict-overflow' in line) + '\n'
    (args.out / 'kernel-overflow-flags.txt.gz').write_bytes(gzip.compress(flags.encode()))
    (args.out / 'loop-code.json.gz').write_bytes(gzip.compress(json.dumps(rows, indent=2).encode()))
    (args.out / 'inspect-loops.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=row['entry'], detailed_trace=row['detailed_trace'],
                          log_bytes=row['verifier_log_bytes'], stack_loads=row['stack_loads'],
                          stack_stores=row['stack_stores'], unequal_byte_offsets=row['unequal_byte_offsets'])
                         for row in rows]))


if __name__ == '__main__':
    main()
