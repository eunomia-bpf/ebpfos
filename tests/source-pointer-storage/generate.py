#!/usr/bin/env python3
"""Generate actual source-closure lowering for the upstream KVM execution probe."""
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import elf_audit
import target_successor_image as image
spec = importlib.util.spec_from_file_location('storage_tests', ROOT / 'tests/test_source_pointer_storage.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
case = module.SourcePointerStorageTests
output = Path(sys.argv[1]).resolve()
output.mkdir()
case.setUpClass()
try:
    test = case()
    assert test.check('''define i64 @run(ptr %choice) {
 %bits = load volatile i64, ptr %choice
 %choose = icmp ne i64 %bits, 0
 %p = select i1 %choose, ptr @a, ptr @b
 store volatile ptr %p, ptr @slot
 %live = load volatile ptr, ptr @slot
 %value = load i64, ptr %live
 ret i64 %value
}''') == (1, 2, 1)
    (output / 'input.ll').write_bytes((case.path / 'input.ll').read_bytes())
    subprocess.run([str(case.binary), str(output / 'input.ll'), 'all', str(output / 'transformed.ll')], check=True)
finally:
    case.tearDownClass()
subprocess.run(['opt', '-passes=verify', '-disable-output', str(output / 'transformed.ll')], check=True)
image.compile_bpf_image((ROOT / '.build/llvm19/usr/bin/clang-19').resolve(), output / 'transformed.ll', output / 'operation.o', 512, bpf_cpu='v3')
parsed = elf_audit.parse_elf(output / 'operation.o', allow_duplicate_section_names=True)
(output / 'relocations.json').write_text(json.dumps(parsed['relocations'], indent=2))
section = next(s for s in parsed['sections'] if s['name'] == '.text')
body = bytearray((output / 'operation.o').read_bytes()[section['offset']:section['offset'] + section['size']])
data = next(s for s in parsed['sections'] if s['name'] == '.data')
assert {s['name']: s['value'] for s in parsed['symbols'] if s['name'] in {'a', 'b', 'slot'}} == {'a': 0, 'b': 8, 'slot': 16}
for relocation in parsed['relocations']:
    if relocation['target'] != '.text': continue
    assert relocation['type'] == 1 and relocation['symbol_section_index'] == data['index']
    offset = relocation['offset']
    assert body[offset] == 0x18 and body[offset + 8] == 0
    addend = struct.unpack_from('<i', body, offset + 4)[0]
    assert addend in (0, 8, 16)
    body[offset + 1] = (body[offset + 1] & 15) | 0x20
    struct.pack_into('<i', body, offset + 4, 1)
    struct.pack_into('<i', body, offset + 12, addend)
# Context is a live map word distinct from the source's static object fields.
prefix = struct.pack('<BBhiBBhi', 0x18, 0x21, 0, 1, 0, 0, 0, 24)
(output / 'operation.bin').write_bytes(prefix + body)
print('SOURCE_POINTER_STORAGE_FIXTURE_PASS')
