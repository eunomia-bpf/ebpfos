#!/usr/bin/env python3
"""Compile exact source-descriptor atomic lowering for the existing KVM runner."""
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import atomic_source_lowering as atomic
import elf_audit
import target_successor_image as image

output = Path(sys.argv[1]).resolve()
output.mkdir()
providers = [json.loads(line) for line in (ROOT / '.build/selfhost-successor-component-graph-v71/providers.ndjson').read_text().splitlines()]
selected = []
for mode, (operation, constraints, signature, bits) in atomic.CONTRACTS.items():
    candidates = [p for p in providers if p.get('semantic_descriptor', {}).get('template') == atomic.PREFIX + operation
                  and p['semantic_descriptor']['constraints'] == constraints
                  and p['semantic_descriptor']['signature'] == signature]
    if not candidates:
        raise SystemExit('actual source descriptor missing: ' + mode)
    alias = {'add64':'source_add', 'subzero64':'source_subzero', 'xadd32':'source_xadd', 'cmpxchg64':'source_cmpxchg'}.get(mode, 'source_' + mode)
    selected.append(dict(candidates[0], symbol=alias))
source = output / 'input.ll'
# Exercise dominating sibling-field alignment across a live branch and join,
# without a parameter alignment claim. Both branch outcomes execute in KVM.
operation = Path(__file__).with_name('operation.ll').read_text()
operation = operation.replace('ptr align 8 %p', 'ptr %p').replace(
    'entry:', 'entry:\n  %sibling = getelementptr i8, ptr %p, i64 8\n'
    '  %aligned = load volatile i64, ptr %sibling, align 8\n'
    '  %selector_slot = getelementptr i8, ptr %p, i64 16\n'
    '  %selector = load volatile i64, ptr %selector_slot, align 1\n'
    '  %marker = getelementptr i8, ptr %p, i64 24\n'
    '  %choose = icmp eq i64 %selector, 0\n'
    '  br i1 %choose, label %left, label %right\n'
    'left:\n  store volatile i64 17, ptr %marker, align 1\n'
    '  br label %joined\n'
    'right:\n  store volatile i64 23, ptr %marker, align 1\n'
    '  br label %joined\njoined:')
for mode in ('add32', 'sub32', 'subzero32', 'addnegative32'):
    result_type = 'void' if mode in ('add32', 'sub32') else 'i8'
    operation = operation.replace('declare void @source_add(', f'declare {result_type} @source_{mode}(ptr, i32, ptr)\ndeclare void @source_add(')
operation = operation.replace('  %result = alloca', """  %flagword = getelementptr i8, ptr %p, i64 8
  call void @source_add32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_sub32(ptr %flagword, i32 1, ptr %flagword)
  %zero32 = call i8 @source_subzero32(ptr %flagword, i32 4, ptr %flagword)
  %negative32 = call i8 @source_addnegative32(ptr %flagword, i32 -1, ptr %flagword)
  %wrapped32 = call i8 @source_addnegative32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 2147483647, ptr %flagword)
  %overflow32 = call i8 @source_addnegative32(ptr %flagword, i32 1, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 -2147483648, ptr %flagword)
  call void @source_add32(ptr %flagword, i32 4, ptr %flagword)
  %result = alloca""")
operation = operation.replace('  ret i64 %return', """  %z32 = icmp eq i8 %zero32, 1
  %n32 = icmp eq i8 %negative32, 1
  %w32 = icmp eq i8 %wrapped32, 0
  %zn32 = and i1 %z32, %n32
  %o32 = icmp eq i8 %overflow32, 1
  %wo32 = and i1 %w32, %o32
  %all32 = and i1 %zn32, %wo32
  %all = and i1 %all32, %ok
  %final = zext i1 %all to i64
  ret i64 %final""")
# BPF requires the fixed stack allocation in the function entry block.
allocation = '  %result = alloca { i8, i64 }, align 8\n'
operation = operation.replace(allocation, '').replace('entry:\n', 'entry:\n' + allocation)
source.write_text(atomic.annotate_accesses(operation, selected))
flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
subprocess.run(['clang++', '-std=c++17', '-I' + str(ROOT / 'tools/component-gen'),
                str(Path(__file__).with_name('transform.cpp')), *flags,
                '-l:libLLVM.so.18.1', '-o', str(output / 'transform')], check=True)
result = subprocess.run([str(output / 'transform'), str(source), str(output / 'transformed.ll')],
                        capture_output=True, text=True, check=True)
(output / 'lowering.txt').write_text(result.stdout)
if result.stdout.strip() != '14':
    raise SystemExit('expected all fourteen atomic source calls to lower')
subprocess.run(['opt-18', '-passes=verify', '-disable-output', str(output / 'transformed.ll')], check=True)
image.compile_bpf_image((ROOT / '.build/llvm19/usr/bin/clang-19').resolve(),
                        output / 'transformed.ll', output / 'operation.o', 512, bpf_cpu='v3')
parsed = elf_audit.parse_elf(output / 'operation.o', allow_duplicate_section_names=True)
section = next(s for s in parsed['sections'] if s['name'] == '.text')
if any(r['target'] == '.text' for r in parsed['relocations']):
    raise SystemExit('atomic operation retains unresolved source calls')
body = (output / 'operation.o').read_bytes()[section['offset']:section['offset'] + section['size']]
# The sole loader prefix supplies a live map-value pointer; all atomic bytes are LLVM generated.
root = struct.pack('<BBhiBBhi', 0x18, 0x21, 0, 1, 0, 0, 0, 0)
(output / 'operation.bin').write_bytes(root + body)
print('LLVM_SOURCE_ATOMIC_FIXTURE_PASS ' + result.stdout.strip())
