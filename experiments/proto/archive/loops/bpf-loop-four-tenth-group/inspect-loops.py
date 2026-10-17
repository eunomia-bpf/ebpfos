#!/usr/bin/env python3
"""Inspect ordinary compiler output and retained stock logs without another load."""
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv-dir', type=Path, required=True)
    args = parser.parse_args()
    root = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
    previous = Path('results/proto-bpf-loop-four-next-bounds-20261010')
    rows = []
    with tarfile.open(args.out / 'kvm/bpf-loop-four-tenth-group.tar.gz', 'r:gz') as archive:
        members = {m.name.removeprefix('./'): m for m in archive if m.isfile()}
        for entry in csv.DictReader((args.csv_dir / 'admission.csv').open()):
            name = entry['entry']
            instructions, text, relocations = compiled(gzip.decompress(
                (args.out / (name + '-entry-disassembly.gz')).read_bytes()).decode())
            reference = name[0] + '41_guard_inline'
            _, ref_text, ref_relocs = compiled(gzip.decompress(
                (args.out / (reference + '-entry-disassembly.gz')).read_bytes()).decode())
            prior_name = name[0] + '39_guard_inline'
            _, prior_text, prior_relocs = compiled(gzip.decompress(
                (root / previous / (prior_name + '-entry-disassembly.gz')).read_bytes()).decode())
            ir = gzip.decompress((args.out / (name + '-optimized-ir.gz')).read_bytes()).decode()
            frontend = gzip.decompress((args.out / (name + '-frontend-ir.gz')).read_bytes()).decode()
            log_member = members['0.' + name + '.verifier']
            log = archive.extractfile(log_member).read().decode().splitlines()
            select = lambda predicate: '; '.join(f'{slot}: {op}' for slot, op in instructions.items() if predicate(op))
            stack = [op for op in instructions.values() if 'r10' in op]
            plain = len(re.findall(r' = getelementptr inbounds ', ir))
            runtime = sum(len(re.findall(r'\bgetelementptr inbounds\b', line)) for line in ir.splitlines() if '@llvm.dbg.' not in line)
            debug = sum(len(re.findall(r'\bgetelementptr inbounds\b', line)) for line in ir.splitlines() if '@llvm.dbg.' in line)
            rows.append(dict(entry=name,visit_group_width=entry['visit_group_width'],bound=entry['max_visits'],remainder_placement=entry['remainder_placement'],
                text_bytes=len(text),same_form_reference=reference,
                unequal_guard_byte_offsets=';'.join(str(i) for i in range(max(len(text),len(ref_text))) if text[i:i+1]!=ref_text[i:i+1]),
                equal_reference_relocations=int(relocations==ref_relocs),
                compiler_command_reads=select(lambda op:'*(u8 *)' in op),
                compiler_branches=select(lambda op:op.startswith('if ') or op.startswith('goto ')),
                compiler_arithmetic=select(lambda op:any(s in op for s in [' += ',' -= ',' >>= ',' /= ',' %= ',' *= '])),
                compiler_stack_accesses=select(lambda op:'r10' in op),
                stack_loads=sum(op.startswith('r') for op in stack),stack_stores=sum(op.startswith('*') for op in stack),
                optimized_unsigned_divisions=len(re.findall(r' = udiv ',ir)),optimized_unsigned_remainders=len(re.findall(r' = urem ',ir)),
                inbounds_gep_instructions=plain,inbounds_runtime_constant_operands=runtime-plain,inbounds_debug_constant_operands=debug,
                frontend_add_nsw_i32=len(re.findall(r' = add nsw i32 ',frontend)),frontend_add_nsw_i64=len(re.findall(r' = add nsw i64 ',frontend)),
                prior_raw=str(previous),prior_entry=prior_name,equal_prior_unlinked_text=int(text==prior_text),prior_unequal_guard_byte_offsets=';'.join(str(i) for i in range(max(len(text),len(prior_text))) if text[i:i+1]!=prior_text[i:i+1]),equal_prior_relocations=int(relocations==prior_relocs),
                verifier_log_bytes=log_member.size,detailed_trace=int(any(re.match(r'^\d+: \([0-9a-f]+\)',line) for line in log)),
                first_verifier_guard=next((line for line in log if line.startswith('10: (')),''),
                first_verifier_count_mask=next((line for line in log if line.startswith('7: (57)')),''),
                first_verifier_remainder=next((line for line in log if line.startswith('15: (57) r8 &= 3' if name.startswith('q') else '16: (57) r2 &= 3')),''),
                first_verifier_loop_guard=next((line for line in log if line.startswith('157: (a5) if r2 < 0x4' if name.startswith('q') else '18: (a5) if r7 < 0x4')),''),
                first_verifier_quotient=next((line for line in log if line.startswith('158: (77) r2 >>= 2' if name.startswith('q') else '25: (77) r7 >>= 2')),''),
                first_verifier_loop_decrement=next((line for line in log if line.startswith('171: (07) r2 += -1' if name.startswith('q') else '38: (07) r7 += -1')),''),
                first_verifier_loop_continuation=next((line for line in log if line.startswith('173: (55) if r2 != 0x0' if name.startswith('q') else '40: (55) if r7 != 0x0')),''),
                first_negative_group_count=next((line for line in log if re.match(r'^171: .*; R2=-[0-9]+$' if name.startswith('q') else r'^38: .*; R7=-[0-9]+$',line)),''),
                last_negative_group_count=next((line for line in reversed(log) if re.match(r'^171: .*; R2=-[0-9]+$' if name.startswith('q') else r'^38: .*; R7=-[0-9]+$',line)),''),
                verifier_tail='\n'.join(log[-10:])))
    with (args.csv_dir/'loop-code.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    series = []
    for path, bounds in [(root / previous, [37, 38, 39]), (args.out, [39, 40, 41, 42])]:
        source = json.loads(gzip.decompress((path / 'audit.json.gz').read_bytes()))
        for row in source['loads']:
            if int(row['max_visits']) not in bounds or row['remainder_placement'] != 'last':
                continue
            series.append(dict(raw=str(previous) if path == root / previous else str(args.out),
                **{key: row[key] for key in ['entry','max_visits','remainder_placement','rc','processed','limit','max_states_per_insn','total_states','peak_states','mark_read','translated_slots','jit_bytes','entry_jit_bytes']}))
    with (args.csv_dir/'bound-series.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(series[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(series)
    (args.out/'bound-series.json.gz').write_bytes(gzip.compress(json.dumps(series,indent=2).encode()))
    (args.out/'loop-code.json.gz').write_bytes(gzip.compress(json.dumps(rows,indent=2).encode()))
    (args.out/'inspect-loops.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    print(json.dumps([dict(entry=r['entry'],log_bytes=r['verifier_log_bytes'],stack_loads=r['stack_loads'],stack_stores=r['stack_stores'],equal_prior_text=r['equal_prior_unlinked_text']) for r in rows]))


if __name__ == '__main__':
    main()
