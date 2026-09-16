"""Package LLVM-certified boot metadata objects; both aliases share runtime map1."""
import json
from pathlib import Path
import shlex
import struct
import subprocess
import tempfile

import source_component


def authenticated(path, manifest, name):
    file = path / name
    record = manifest['artifacts'].get(name, {})
    if record.get('sha256') != source_component.sha256_file(file):
        raise ValueError('published object input artifact identity differs')
    return file


def declarations(runtime):
    manifest = json.loads((runtime / 'runtime-image.manifest.json').read_text())
    if manifest.get('artifact_kind') != 'ebpfos-target-successor-runtime-image':
        raise ValueError('published object runtime input kind differs')
    pools = [json.loads(line) for line in authenticated(runtime, manifest, 'cache-pools.ndjson').read_text().splitlines()]
    return [dict(p['descriptor_source_binding'], object_access='read-only') for p in pools]


def transform(ir, runtime, stage, virtual_base, arena_bytes, vmlinux, bpftool):
    source = Path(__file__).with_name('ebpfos_published_roots.cpp')
    config = source_component.tool('llvm-config')
    compiler = source_component.tool('clang++-18')
    flags = shlex.split(subprocess.check_output([str(config), '--cxxflags', '--ldflags'], text=True))
    with tempfile.TemporaryDirectory(prefix='ebpfos-published-roots-') as temporary:
        binary = Path(temporary) / 'transform'
        command = [str(compiler), str(source), *flags, '-l:libLLVM.so.18.1', '-lstdc++', '-O2', '-o', str(binary)]
        subprocess.run(command, check=True, capture_output=True, text=True)
        declaration = stage / 'published-boot-declarations.json'
        declaration.write_bytes(source_component.canonical(declarations(runtime)))
        output, sidecar = stage / 'successor.published-roots.ll', stage / 'published-object-certificates.json'
        btf = stage / 'published-compiler-btf.json'
        btf.write_bytes(subprocess.check_output([str(bpftool), '-j', 'btf', 'dump', 'file', str(vmlinux), 'format', 'raw']))
        input_sha = source_component.sha256_file(ir)
        subprocess.run([str(binary), str(ir), str(declaration), str(output), str(sidecar), str(btf)],
                       check=True, capture_output=True, text=True)
        certificates = json.loads(sidecar.read_text())
        identity = {'source_sha256': source_component.sha256_file(source),
                    'compiler_sha256': source_component.sha256_file(compiler),
                    'driver_sha256': source_component.sha256_file(Path(__file__)),
                    'binary_sha256': source_component.sha256_file(binary),
                    'llvm_library_sha256': source_component.sha256_file(Path(subprocess.check_output([str(config), '--libdir'], text=True).strip()) / 'libLLVM.so.18.1'),
                    'llvm_version': subprocess.check_output([str(config), '--version'], text=True).strip(),
                    'input_llvm_sha256': input_sha,
                    'declarations_sha256': source_component.sha256_file(declaration),
                    'vmlinux_sha256': source_component.sha256_file(vmlinux),
                    'bpftool_sha256': source_component.sha256_file(bpftool),
                    'btf_sha256': source_component.sha256_file(btf)}
        roots = []
        for certificate in certificates:
            for role, symbol in [('object', certificate['arena_root_symbol']),
                                 ('canonical', certificate['canonical_identity_symbol'])]:
                roots.append({'identity': certificate['identity'] + ':' + role,
                              'arena_root_symbol': symbol, 'published_role': role,
                              'published_object': certificate, 'compiler': identity,
                              'mutability': 'successor-owned-writable-arena',
                              'runtime_virtual_base': virtual_base, 'runtime_arena_bytes': arena_bytes,
                              'lowering_count_policy': 'canonical-bpf-relocation-closure'})
        output.replace(ir)
        return roots


def bind(roots, pools, segments, symbols, data, virtual_base, arena_bytes):
    """Bind only exact source-declared persistent descriptor subobjects."""
    result = {}
    owners = {}
    roles = {}
    by_name = {p['name']: p for p in pools}
    if len(by_name) != len(pools):
        raise ValueError('published descriptor binding identity is ambiguous')
    for root in roots:
        certificate = root['published_object']
        role = root['published_role']
        if role not in {'object', 'canonical'} or root['identity'] in result:
            raise ValueError('published root role or identity is ambiguous')
        expected_symbol = certificate['arena_root_symbol' if role == 'object' else 'canonical_identity_symbol']
        if (role not in {'object', 'canonical'} or root['arena_root_symbol'] != expected_symbol or
                root['identity'] != certificate['identity'] + ':' + role or
                root['runtime_virtual_base'] != virtual_base or root['runtime_arena_bytes'] != arena_bytes or
                certificate['object_lifetime'] != 'persistent-boot-metadata' or
                certificate.get('object_access') != 'read-only-btf' or
                type(certificate.get('object_btf_id')) is not int or certificate['object_btf_id'] <= 0 or
                type(certificate.get('kfunc_btf_id')) is not int or certificate['kfunc_btf_id'] <= 0):
            raise ValueError('published descriptor source role or lifetime differs')
        pool = by_name.get(certificate['binding_identity'])
        if pool is None:
            raise ValueError('published descriptor lacks its boot binding')
        declaration = pool.get('descriptor_source_binding', {})
        for key in ('source_storage_symbol', 'source_storage_offset', 'object_type',
                    'object_lifetime', 'runtime_segment', 'binding_identity'):
            if certificate.get(key) != declaration.get(key):
                raise ValueError('published descriptor source declaration differs')
        width, alignment = certificate['object_bytes'], certificate['object_alignment']
        address = pool['cache']
        offset = address - virtual_base
        if (type(width) is not int or width <= 0 or type(alignment) is not int or alignment <= 0 or alignment & (alignment - 1) or
                width != pool.get('descriptor_bytes') or not alignment or pool.get('descriptor_placement_alignment', 0) % alignment or
                offset < 0 or offset + width > min(arena_bytes, len(data)) or address % alignment):
            raise ValueError('published descriptor typed extent differs')
        matching = [s for s in segments if s['name'] == certificate['runtime_segment']]
        if len(matching) != 1:
            raise ValueError('published descriptor persistent segment is absent')
        segment = matching[0]
        if (segment['permissions'] != 'rw' or segment['donor_resource'] is not False or
                not segment['virtual_offset'] <= offset <= segment['virtual_offset'] + segment['bytes'] - width):
            raise ValueError('published descriptor is outside its permanent storage')
        for arena in segments:
            if arena['name'] == 'successor-free-page-arena' and offset < arena['virtual_offset'] + arena['bytes'] and arena['virtual_offset'] < offset + width:
                raise ValueError('published descriptor overlaps reclaimable allocator memory')
        storage = [s for s in symbols if s.get('name') == certificate['source_storage_symbol'] and s.get('bytes', 0)]
        if len(storage) != 1:
            raise ValueError('published descriptor source storage is ambiguous')
        slot = certificate['source_storage_offset']
        if not 0 <= slot <= storage[0]['bytes'] - 8:
            raise ValueError('published descriptor source slot is out of bounds')
        place = storage[0]['virtual_offset'] + slot
        if not 0 <= place <= len(data) - 8:
            raise ValueError('published source slot escapes frozen storage')
        if struct.unpack_from('<Q', data, place)[0] != address:
            raise ValueError('published descriptor frozen source publication differs')
        identity = certificate['identity']
        if identity in owners and owners[identity] != (offset, width, certificate):
            raise ValueError('paired published roots disagree')
        for other, (start, size, _) in owners.items():
            if other != identity and offset < start + size and start < offset + width:
                raise ValueError('published descriptor identities overlap')
        owners[identity] = (offset, width, certificate)
        roles.setdefault(identity, set()).add(role)
        result[root['identity']] = {'offset': offset, 'bytes': width, 'canonical_address': address,
                                    'segment_identity': segment['id'], 'source_slot_offset': place,
                                    'role': role, 'arena_slot': 1}
    if any(value != {'object', 'canonical'} for value in roles.values()):
        raise ValueError('published object lacks paired relocation roles')
    return result


def cast_records(roots):
    return [{'identity': r['published_object']['identity'] + ':readonly-cast',
             'relocation_symbol': r['published_object']['readonly_cast_symbol'],
             'kfunc_symbol': 'bpf_rdonly_cast',
             'kfunc_btf_id': r['published_object']['kfunc_btf_id'],
             'object_btf_id': r['published_object']['object_btf_id'],
             'source_call_count': len(r['published_object']['observations']),
             'mutability': 'read-only-kernel-btf'}
            for r in roots if r['published_role'] == 'object'
            and r['published_object']['readonly_cast_symbol']]
