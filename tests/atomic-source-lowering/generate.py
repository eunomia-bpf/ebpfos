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
    alias = {'add64':'source_add', 'subzero64':'source_subzero', 'xadd32':'source_xadd', 'cmpxchg64':'source_cmpxchg'}[mode]
    selected.append(dict(candidates[0], symbol=alias))
source = output / 'input.ll'
# Exercise inferred sibling-field alignment, without a parameter alignment claim.
operation = Path(__file__).with_name('operation.ll').read_text()
operation = operation.replace('ptr align 8 %p', 'ptr %p').replace(
    'entry:', 'entry:\n  %sibling = getelementptr i8, ptr %p, i64 8\n'
    '  %aligned = load volatile i64, ptr %sibling, align 8')
source.write_text(atomic.annotate_accesses(operation, selected))
flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags'], text=True).split()
subprocess.run(['clang++', '-std=c++17', '-I' + str(ROOT / 'tools/component-gen'),
                str(Path(__file__).with_name('transform.cpp')), *flags,
                '-l:libLLVM.so.18.1', '-o', str(output / 'transform')], check=True)
result = subprocess.run([str(output / 'transform'), str(source), str(output / 'transformed.ll')],
                        capture_output=True, text=True, check=True)
(output / 'lowering.txt').write_text(result.stdout)
if result.stdout.strip() != '5':
    raise SystemExit('expected all five atomic source calls to lower')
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
