"""Compare frozen objects with executed original LLVM constructors.

Reference libraries contain llvm-extract --recursive output, plus export wrappers.
Address normalization uses only LLVM-certified self-write locations; it never
scans bytes for guessed pointers. This host diagnostic is not KVM admission.
"""
import ctypes
import json
from pathlib import Path
import sys
sys.path.insert(0, 'tools/component-gen')
import target_successor_runtime as runtime

out = Path(sys.argv[1])
manifest = json.loads((out / 'runtime-image.manifest.json').read_text())
image = (out / 'successor-runtime.bin').read_bytes()
constructors = manifest['inputs']['cache_constructor_state']
pools = {p['name']: p for p in map(json.loads, (out / 'cache-pools.ndjson').read_text().splitlines())}
libs = [ctypes.CDLL('/tmp/cold-ctor-source-reference/' + name)
        for name in ('reference-v32.so', 'reference.so')]
rows = []
for record in constructors:
    recipe = record['recipe']
    pool = pools[record['cache']]
    size = pool['object_bytes']
    # Track the last source write to each byte, including partial overwrites.
    self_bytes = {}
    for w in recipe['writes']:
        for byte in range(w['bytes']):
            slot = w['offset'] + byte
            self_bytes.pop(slot, None)
            if w['kind'] == 'self':
                self_bytes[slot] = (w['target_offset'], byte)
    functions = [getattr(lib, 'reference_' + record['constructor']) for lib in libs]
    for fn in functions:
        fn.argtypes = [ctypes.c_void_p]
        fn.restype = None
    for index in range(pool['capacity']):
        address = (pool['object_base'] + index // pool['objects_per_folio'] * pool['folio_bytes']
                   + index % pool['objects_per_folio'] * pool['object_stride'])
        offset = address - runtime.HANDOFF_DIRECT_MAP_BASE - manifest['inputs']['physical_base']
        actual = image[offset:offset + size]
        assert len(actual) == size
        for fn in functions:
            guarded = ctypes.create_string_buffer(b'\xd3' * 32 + b'\0' * size + b'\xd3' * 32, size + 64)
            host = ctypes.addressof(guarded) + 32
            fn(host)
            assert bytes(guarded[:32]) == bytes(guarded[-32:]) == b'\xd3' * 32
            expected = bytearray(guarded[32:32 + size])
            for slot, (target, lane) in self_bytes.items():
                assert expected[slot] == (host + target).to_bytes(8, 'little')[lane]
                expected[slot] = (address + target).to_bytes(8, 'little')[lane]
            assert actual == expected, (record['cache'], index, next(i for i in range(size) if actual[i] != expected[i]))
    rows.append({'cache': record['cache'], 'constructor': record['constructor'],
                 'objects': pool['capacity'], 'bytes_per_object': size,
                 'source_versions': ['v32', 'v82'], 'whole_object_match': True})
assert len(rows) == 4
print(json.dumps({'status': 'PASS', 'objects': sum(r['objects'] for r in rows),
                  'constructors': rows, 'execution': 'host native original LLVM constructors',
                  'busybox_executed': False}, indent=2))
