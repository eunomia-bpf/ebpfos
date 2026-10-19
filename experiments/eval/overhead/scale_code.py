#!/usr/bin/env python3
"""Inspect the actual timed JIT roots and their matching native code."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'experiments/rt-live'))
from machine_code import instructions


def read(path):
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == '.gz' else data


def ir_body(path, name):
    text = subprocess.check_output(['llvm-dis-18', str(path), '-o', '-'], text=True)
    found = re.search(r'^define [^\n]*@(?:"'+re.escape(name)+r'"|'+re.escape(name)+r')\([^\n]*\{\n', text, re.M)
    if not found: return ''
    return text[found.end():text.find('\n}', found.end())]


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ['raw', 'manifest', 'native', 'costs', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--largest', type=int, default=12)
    p.add_argument('--function', action='append', default=[], help='additional diagnostic control with a measured input class')
    p.add_argument('--ir-archive', type=Path, help='retained derived IR; permits readback after build retirement')
    a = p.parse_args()
    a.work.mkdir(parents=True, exist_ok=True); a.out.mkdir(parents=True, exist_ok=True)
    manifest = {r['function']:r for r in json.loads(read(a.manifest))}
    costs = list(csv.DictReader(a.costs.open()))
    selected = sorted([r for r in costs if r['delta_ns']], key=lambda r: -float(r['delta_ns']))[:a.largest]
    for name in a.function:
        if name not in {r['function'] for r in selected}:
            selected.extend(r for r in costs if r['function'] == name and r['delta_ns'])
    native_symbols = {}
    for line in subprocess.check_output(['llvm-nm-18', '-n', '--defined-only', a.native], text=True).splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[1].lower() == 't': native_symbols[int(parts[0], 16)] = parts[2]
    counts, edges = [], []
    archive = zipfile.ZipFile(a.ir_archive) if a.ir_archive else None
    for cost in selected:
        name = cost['function']
        row = manifest[name]
        terminal = Path(row['object']).with_name('component-final.bc')
        body = ''
        if archive and 'prepared/'+name+'.bc' in archive.namelist():
            descriptor = os.memfd_create('scale-code-ir')
            try:
                with os.fdopen(descriptor,'wb',closefd=False) as stream: stream.write(archive.read('prepared/'+name+'.bc'))
                body = ir_body(Path('/proc')/str(os.getpid())/'fd'/str(descriptor), name)
            finally: os.close(descriptor)
        elif terminal.is_file(): body = ir_body(terminal, name)
        root_calls = re.findall(r'\bcall\b[^\n]*?@([^\s(]+)\(', body)
        checked_reads = sum(n.startswith('__ebpfos_read_') for n in root_calls)
        checked_writes = sum(n.startswith('__ebpfos_write_') for n in root_calls)
        null_guards = len(re.findall(r'br i1 %null\.use', body))
        loop_lines = sum(bool(re.search(r'loop\.(?:budget|count|remaining|context|backedge|exhausted)|ebpfos\.loop', line)) for line in body.splitlines())
        frame_bytes = sum(int(n)*8 for n in re.findall(r'%[^\n=]*loop\.context[^\n=]*= alloca \[(\d+) x i64\]', body))
        for boot in sorted(a.raw.glob('repeat-*/compiled-*')):
            exports = boot/(name+'.exports.csv.gz'); jit = boot/(name+'.jit.gz')
            if not exports.is_file() or not jit.is_file(): continue
            functions = list(csv.DictReader(io.StringIO(read(exports).decode())))
            original = next((r for r in functions if r['function'] == name), None)
            if not original: continue
            symbols = {int(r['address']):r['function'] for r in functions}
            offset, length = int(original['jit_offset']), int(original['jit_bytes'])
            binary = a.work/(boot.parent.name+'-'+boot.name+'-'+name+'.bin')
            binary.write_bytes(read(jit)[offset:offset+length])
            native = subprocess.check_output(['objdump', '--insn-width=16', '-d', '--disassemble='+name, a.native], text=True)
            compiled = subprocess.check_output(['objdump', '--insn-width=16', '-D', '-b', 'binary', '-m', 'i386:x86-64', '--adjust-vma='+original['address'], binary], text=True)
            for form, text in [('native', native), ('compiled', compiled)]:
                (a.work/(binary.stem+'-'+form+'.asm.gz')).write_bytes(gzip.compress(text.encode()))
                insns = list(instructions(text)); boundaries = 0; backward = 0; loop_checks = 0; outlined_groups = 0
                for address, encoded, mnemonic in insns:
                    data = bytes.fromhex(encoded); destination = None
                    if len(data) == 5 and data[0] in (0xe8, 0xe9):
                        destination = address+5+int.from_bytes(data[1:], 'little', signed=True)
                        destination &= (1 << 64)-1
                        target = symbols.get(destination, native_symbols.get(destination, hex(destination)))
                        loop_check = form == 'compiled' and target == 'arch_bpf_timed_may_goto'
                        group = form == 'compiled' and '.bounded.group' in target
                        boundary = form == 'compiled' and destination in native_symbols and not loop_check
                        boundaries += boundary
                        loop_checks += loop_check; outlined_groups += group
                        edges.append(dict(function=name, repeat=boot.parent.name, arm=boot.name, form=form,
                            address=hex(address), instruction=mnemonic, target=target, native_boundary=int(boundary),
                            loop_check=int(loop_check), outlined_loop_group=int(group)))
                    if mnemonic.startswith('j'):
                        branch = re.search(r'\b(?:0x)?([0-9a-f]{8,})\b', mnemonic)
                        if branch and int(branch[1], 16) < address: backward += 1
                counts.append(dict(function=name, repeat=boot.parent.name, arm=boot.name, form=form,
                    machine_instructions=len(insns), machine_bytes=sum(len(encoded)//2 for _,encoded,_ in insns),
                    call_instructions=sum(m.startswith('call') for _,_,m in insns), native_boundary_edges=boundaries,
                    jit_loop_check_edges=loop_checks, outlined_loop_group_edges=outlined_groups,
                    conditional_branches=sum(m.startswith('j') and not m.startswith('jmp') for _,_,m in insns), backward_branches=backward,
                    push_pop_instructions=sum(m.startswith(('push','pop')) for _,_,m in insns),
                    stack_memory_instructions=sum(bool(re.search(r'\(%r(?:sp|bp)\)',m)) for _,_,m in insns),
                    root_ir_available=int(bool(body)) if form == 'compiled' else '',
                    root_checked_read_calls=checked_reads if form == 'compiled' and body else '',
                    root_checked_write_calls=checked_writes if form == 'compiled' and body else '',
                    root_explicit_null_guards=null_guards if form == 'compiled' and body else '',
                    root_loop_state_mentions=loop_lines if form == 'compiled' and body else '',
                    root_loop_frame_bytes=frame_bytes if form == 'compiled' and body else '',
                    observed_class_delta_ns=cost['delta_ns'], observed_class_ratio=cost['ratio']))
            binary.unlink()
    if archive: archive.close()
    for name, values in [('scale-code-counts.csv', counts), ('scale-code-edges.csv', edges)]:
        if not values: continue
        with (a.out/name).open('w') as stream:
            writer = csv.DictWriter(stream, list(values[0]), lineterminator='\n'); writer.writeheader(); writer.writerows(values)
        if (a.out/name).stat().st_size > 1000000: raise ValueError('partition code extract: '+name)
    print('inspected',len(selected),'timed functions;',len(counts),'native/JIT bodies; no execution')


if __name__ == '__main__':
    main()
