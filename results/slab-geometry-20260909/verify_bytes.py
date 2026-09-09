"""Independently decode the generated pool and compiled Linux layouts."""
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0, 'tools/component-gen')
import source_component
import target_successor_runtime as runtime

output = Path(sys.argv[1] if len(sys.argv) > 1 else '.build/selfhost-successor-layout-runtime-slab-geometry-20260909')
vmlinux = Path('.build/kernel-x86_64-selfhost-successor/vmlinux')
dwarfdump = Path('/usr/bin/llvm-dwarfdump-18')
read_rows = lambda name: [json.loads(line) for line in (output / name).read_text().splitlines()]
manifest = json.loads((output / 'runtime-image.manifest.json').read_text())
image = (output / 'successor-runtime.bin').read_bytes()
base = manifest['inputs']['virtual_base']
assert manifest['inputs']['generator_sha256'] == source_component.sha256_file(Path('tools/component-gen/target_successor_runtime.py'))
segments = {r['name']: r for r in read_rows('runtime-segments.ndjson')}
vmemmap = segments['successor-allocator-vmemmap']['virtual_offset']
arena = segments['successor-free-page-arena']['virtual_offset']
direct = runtime.HANDOFF_DIRECT_MAP_BASE + manifest['inputs']['physical_base'] + arena
pools = read_rows('cache-pools.ndjson')
layouts = {name: runtime.dwarf_struct(vmlinux, dwarfdump, name) for name in
           ('kmem_cache', 'slub_percpu_sheaves', 'slab_sheaf', 'kmem_cache_node', 'node_barn', 'kmem_cache_per_node_ptrs', 'reciprocal_value')}
slab = {name: runtime.dwarf_nested_member(vmlinux, dwarfdump, 'slab', name, ('freelist_counters',))['offset'] for name in ('slab_cache', 'counters', '__page_type', '__page_refcount')}
page_info = runtime.dwarf_nested_member(vmlinux, dwarfdump, 'page', 'compound_info')['offset']
folio = {name: runtime.dwarf_nested_member(vmlinux, dwarfdump, 'folio', name)['offset'] for name in ('_flags_1', '_large_mapcount', '_entire_mapcount')}
def u(offset, width=8):
    return int.from_bytes(image[offset:offset + width], 'little')
def member(kind, name):
    return layouts[kind]['members'][name]['offset']
objects_seen = set()
folios_seen = set()
rows = []
for pool in pools:
    cache = pool['cache'] - base
    stride = u(cache + member('kmem_cache', 'size'), 4)
    order = u(cache + member('kmem_cache', 'oo'), 4) >> 16
    folio_bytes = 4096 << order
    count = folio_bytes // stride
    assert u(cache + member('kmem_cache', 'oo'), 4) & 65535 == count
    assert pool['folio_bytes'] == folio_bytes and pool['objects_per_folio'] == count
    assert pool['capacity'] == pool['folio_count'] * count
    assert (pool['object_base'] - runtime.HANDOFF_DIRECT_MAP_BASE) % folio_bytes == 0
    recip = cache + member('kmem_cache', 'reciprocal_size')
    mult = u(recip + member('reciprocal_value', 'm'), 4)
    sh1 = u(recip + member('reciprocal_value', 'sh1'), 1)
    sh2 = u(recip + member('reciprocal_value', 'sh2'), 1)
    for name, kind, lists in [('node', 'kmem_cache_node', ('partial',)), ('barn', 'node_barn', ('sheaves_full', 'sheaves_empty'))]:
        ptr = u(cache + member('kmem_cache', 'per_node') + member('kmem_cache_per_node_ptrs', name))
        assert ptr != 0
        for field in lists:
            off = ptr - base + member(kind, field)
            assert u(off) == u(off + 8) == base + off
        for field in (('nr_partial',) if name == 'node' else ('nr_full', 'nr_empty')):
            # Require actual available counter names, without guessing layout.
            if field in layouts[kind]['members']:
                assert u(ptr - base + member(kind, field), 8 if name == 'node' else 4) == 0
    for slab_index in range(pool['folio_count']):
        head_page = (pool['object_base'] - direct + slab_index * folio_bytes) // 4096
        head = vmemmap + head_page * 64
        for tail_index in range(1, 1 << order):
            tail = head + tail_index * 64
            assert u(tail + page_info) - 1 == base + head
            assert u(tail + slab['__page_type'], 4) == 0xffffffff
            assert u(tail + slab['__page_refcount'], 4) == 0
    for cpu in pool['percpu_sheaves']:
        sheaf = u(cpu['cpu_sheaves'] - base + member('slub_percpu_sheaves', 'main')) - base
        assert u(sheaf + member('slab_sheaf', 'cache')) == pool['cache']
        assert u(sheaf + member('slab_sheaf', 'size'), 4) == cpu['capacity']
        for j in range(cpu['capacity']):
            index = cpu['object_first'] + j
            ptr = u(sheaf + member('slab_sheaf', 'objects') + j * 8)
            expected = pool['object_base'] + (index // count) * folio_bytes + (index % count) * stride
            assert ptr == expected and ptr not in objects_seen
            objects_seen.add(ptr)
            last_page = (ptr + pool['object_bytes'] - 1 - direct) // 4096
            expected_head = vmemmap + ((pool['object_base'] - direct + (index // count) * folio_bytes) // 4096) * 64
            if last_page != (expected_head - vmemmap) // 64:
                assert u(vmemmap + last_page * 64 + page_info) - 1 == base + expected_head
            relative = ptr - pool['object_base']
            in_folio = relative % folio_bytes
            assert in_folio + pool['object_bytes'] <= folio_bytes
            t = (in_folio * mult) >> 32
            assert (t + ((in_folio - t) >> sh1)) >> sh2 == index % count
            page = (ptr - direct) // 4096
            head_page = (pool['object_base'] - direct + (index // count) * folio_bytes) // 4096
            head = vmemmap + head_page * 64
            if page != head_page:
                assert u(vmemmap + page * 64 + page_info) - 1 == base + head
            assert u(head + slab['slab_cache']) == pool['cache']
            assert u(head + slab['counters']) == count * 0x10001
            assert u(head + slab['__page_type'], 4) == 0xf5000000
            assert u(head + slab['__page_refcount'], 4) == 0
            folios_seen.add(head)
            if order:
                assert u(head) & (1 << 6)
                assert u(head + folio['_flags_1']) & 255 == order
                assert u(head + folio['_large_mapcount'], 4) == 0xffffffff
                assert u(head + folio['_entire_mapcount'], 4) == 0xffffffff
    rows.append({k: pool[k] for k in ('name', 'requested_capacity', 'capacity', 'folio_order', 'objects_per_folio', 'folio_count', 'pages')})
constructors = manifest['inputs']['cache_constructor_state']
assert len(constructors) == sum(p['constructor_initialized'] for p in pools)
for ctor in constructors:
    pool = next(p for p in pools if p['name'] == ctor['cache'])
    for index in range(pool['capacity']):
        ptr = pool['object_base'] + (index // pool['objects_per_folio']) * pool['folio_bytes'] + (index % pool['objects_per_folio']) * pool['object_stride']
        for field in ctor['list_offsets']:
            offset = arena + ptr - direct + field
            assert u(offset) == u(offset + 8) == ptr + field
assert len(objects_seen) == sum(p['capacity'] for p in pools)
assert len(image) <= 25165824
result = {'status': 'PASS', 'objects': len(objects_seen), 'folios': len(folios_seen), 'pools': len(pools), 'constructor_objects': sum(c['objects'] for c in constructors), 'compound_tail_pages': sum(p['folio_count'] * ((1 << p['folio_order']) - 1) for p in pools), 'bytes': len(image), 'pool_pages': sum(p['pages'] for p in pools), 'vmlinux_sha256': source_component.sha256_file(vmlinux), 'generator_sha256': manifest['inputs']['generator_sha256'], 'runtime_sha256': source_component.sha256_bytes(image), 'layouts': layouts, 'slab_offsets': slab, 'folio_offsets': folio, 'capacities': rows, 'busybox_executed': False}
Path(sys.argv[2] if len(sys.argv) > 2 else 'results/slab-geometry-20260909/actual-bytes.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ('layouts', 'slab_offsets', 'folio_offsets', 'capacities')}))
