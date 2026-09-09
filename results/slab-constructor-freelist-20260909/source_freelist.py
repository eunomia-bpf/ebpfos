"""Host diagnostic: execute pinned SLUB helpers over actual runtime bytes.

Only the four source helpers execute here, with the current non-KASAN,
non-hardened profile and narrow C type declarations. This is not a whole
allocator test or KVM/BusyBox evidence.
"""
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0, 'tools/component-gen')
import target_successor_runtime as runtime
import source_component

out = Path(sys.argv[1] if len(sys.argv) > 1 else '.build/selfhost-successor-layout-runtime-slab-constructor-20260909')
manifest = json.loads((out / 'runtime-image.manifest.json').read_text())
raw = (out / 'successor-runtime.bin').read_bytes()
specs = {s['name']: s for s in runtime.compiled_cache_specs(Path('.build/selfhost-successor-load-image-compiler-kvm-v32/successor.resolved.ll'))}
base = manifest['inputs']['virtual_base']
layout = runtime.dwarf_struct(Path('.build/kernel-x86_64-selfhost-successor/vmlinux'), Path('/usr/bin/llvm-dwarfdump-18'), 'kmem_cache')
config = Path('.build/kernel-x86_64-selfhost-successor/.config').read_text().splitlines()
assert not any(k + '=y' in config for k in ('CONFIG_KASAN', 'CONFIG_SLAB_FREELIST_HARDENED'))
source = Path('kernel/mm/slub.c').read_text()
source = source[source.index('static inline freeptr_t freelist_ptr_encode('):source.index('/*\n * See comment in calculate_sizes().')]
header = '#include <stdint.h>\ntypedef struct { unsigned long v; } freeptr_t;\nstruct kmem_cache { char pad[%d]; unsigned int offset; };\n#define kasan_reset_tag(p) (p)\n' % layout['members']['offset']['offset']
with tempfile.TemporaryDirectory(prefix='ebpfos-source-freelist-') as tmp:
    tmp = Path(tmp)
    (tmp / 'helpers.c').write_text(header + source + '\nvoid put(struct kmem_cache *s, void *p, void *n) { set_freepointer(s,p,n); }\nvoid *get(struct kmem_cache *s, void *p) { return get_freepointer(s,p); }\n')
    subprocess.run(['cc', '-shared', '-fPIC', '-O2', '-o', str(tmp / 'helpers.so'), str(tmp / 'helpers.c')], check=True)
    lib = ctypes.CDLL(str(tmp / 'helpers.so'))
    lib.put.argtypes = [ctypes.c_void_p] * 3
    lib.get.argtypes = [ctypes.c_void_p] * 2
    lib.get.restype = ctypes.c_void_p
    image = ctypes.create_string_buffer(raw, len(raw))
    host = ctypes.addressof(image)
    def field(cache, name):
        off = cache + layout['members'][name]['offset']
        return int.from_bytes(raw[off:off + 4], 'little')
    checked = 0
    offset_mismatches = []
    for line in (out / 'cache-pools.ndjson').read_text().splitlines():
        pool = json.loads(line)
        cache = pool['cache'] - base
        off = field(cache, 'offset')
        size, stride = pool['object_bytes'], field(cache, 'size')
        if field(cache, 'inuse') != (size + 7) // 8 * 8:
            offset_mismatches.append((pool['name'], 'inuse'))
        expected = ((size + 7) // 8 * 8 if specs.get(pool['name'], {}).get('constructor')
                    else size // 2 // 8 * 8)
        if off != expected:
            offset_mismatches.append((pool['name'], off, expected))
        assert off + 8 <= stride
        if not pool['constructor_initialized']:
            continue
        for i in range(pool['capacity']):
            ptr = pool['object_base'] + i // pool['objects_per_folio'] * pool['folio_bytes'] + i % pool['objects_per_folio'] * stride
            index = ptr - runtime.HANDOFF_DIRECT_MAP_BASE - manifest['inputs']['physical_base']
            before = bytes(image[index:index + size])
            nxt = pool['object_base'] if i else 0
            lib.put(host + cache, host + index, nxt)
            assert (lib.get(host + cache, host + index) or 0) == nxt
            assert bytes(image[index:index + size]) == before, (pool['name'], i, 'freelist write corrupted constructor payload')
            checked += 1
    assert not offset_mismatches, offset_mismatches
    result = {'status': 'PASS', 'constructed_objects_round_tripped': checked, 'kernel_revision': subprocess.check_output(['git', '-C', 'kernel', 'rev-parse', 'HEAD'], text=True).strip(), 'source_helpers_sha256': source_component.sha256_bytes(source.encode()), 'runtime_sha256': source_component.sha256_bytes(raw), 'execution': 'host compiled source freelist helpers only', 'busybox_executed': False}
    assert checked > 0
    print(json.dumps(result, indent=2))
