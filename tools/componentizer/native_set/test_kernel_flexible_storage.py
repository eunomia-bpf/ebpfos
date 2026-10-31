"""Kbuild retains initialized flexible tails without enlarging their C types."""
import ctypes as c
import os
import struct
import subprocess

import pytest

from tools.aot.elf import ELF


def library():
    lib = c.CDLL('libbpf.so.1')
    lib.btf__parse.argtypes = [c.c_char_p, c.c_void_p]
    lib.btf__parse.restype = c.c_void_p
    lib.btf__type_cnt.argtypes = [c.c_void_p]
    lib.btf__type_cnt.restype = c.c_uint
    lib.btf__type_by_id.argtypes = [c.c_void_p, c.c_uint]
    lib.btf__type_by_id.restype = c.POINTER(c.c_uint)
    lib.btf__name_by_offset.argtypes = [c.c_void_p, c.c_uint]
    lib.btf__name_by_offset.restype = c.c_char_p
    lib.btf__resolve_size.argtypes = [c.c_void_p, c.c_uint]
    lib.btf__resolve_size.restype = c.c_longlong
    lib.btf__raw_data.argtypes = [c.c_void_p, c.POINTER(c.c_uint)]
    lib.btf__raw_data.restype = c.c_void_p
    lib.btf__free.argtypes = [c.c_void_p]
    return lib


def cells(path):
    lib = library(); btf = lib.btf__parse(os.fsencode(path), None)
    assert btf and btf < 2**63
    result = {}
    try:
        for index in range(1, lib.btf__type_cnt(btf)):
            record = lib.btf__type_by_id(btf, index)
            if record[1] >> 24 & 31 != 15:
                continue
            for offset in range(record[1] & 65535):
                ident, at, size = record[3+offset*3:6+offset*3]
                var = lib.btf__type_by_id(btf, ident)
                name = lib.btf__name_by_offset(btf, var[0]).decode()
                result[name] = (lib.btf__resolve_size(btf, var[2]), size)
    finally:
        lib.btf__free(btf)
    return result


@pytest.mark.parametrize('case', ['ordinary', 'alias', 'stride', 'fixed', 'linkage', 'stale-linkage', 'tail-alias'])
@pytest.mark.parametrize('local', [False, True])
def test_kernel_flexible_storage(tmp_path, case, local):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    resolver = os.environ.get('WK_NATIVE_RESOLVE_BTFIDS')
    if not encoder or not resolver:
        pytest.skip('set WK_NATIVE_PAHOLE and WK_NATIVE_RESOLVE_BTFIDS')
    source = tmp_path / 'storage.c'
    renamed=case in ('linkage','stale-linkage')
    name='native_payload' if renamed else 'payload'
    source.write_text('''
struct flexible { unsigned long count; unsigned long tail[]; };
STORAGE struct flexible payload NAME={7,{11,13}};
struct cell { unsigned long value; const char *name; };
struct records { unsigned long count; struct cell tail[]; };
STORAGE struct records pointers={2,{{17,"a"},{19,"b"}}};
int main(void){return payload.count+pointers.count;}
'''.replace('NAME','__asm__("native_payload")' if renamed else '').replace('STORAGE','static' if local else '') + ('\nextern struct flexible alias __attribute__((alias("payload")));\n'
       if case == 'alias' else
       '\nasm(".local tail_alias\\n.type tail_alias,@object\\n.set tail_alias,payload+16\\n.size tail_alias,8");\n'
       if case=='tail-alias' else ''))
    image, raw = tmp_path / 'image', tmp_path / 'raw.btf'
    subprocess.run(['clang-18', '-g', '-O0', '-no-pie', source, '-o', image], check=True)
    if local and case=='stale-linkage':
        subprocess.run(['llvm-objcopy-18','--redefine-sym',
                        'native_payload=another_payload',image],check=True)
    subprocess.run([encoder, '-j1', '--btf_features=var,global_var',
        '--btf_encode_detached=' + str(raw), image], check=True)
    # Native DWARF reports sizeof(record), not the initialized tail's size.
    if local and case in ('alias','tail-alias','stale-linkage'):
        assert name not in cells(raw)
    else:
        assert cells(raw)[name] == (8, 8)
    if case == 'stride':
        elf = ELF(image, relocatable=False)
        data = bytearray(image.read_bytes())
        table = next(section for section in elf.sections if section.name == '.symtab')
        for index, symbol in enumerate(elf.symbols):
            if elf.symbol_name(symbol) == 'payload':
                struct.pack_into('<Q', data, table.header[4] + index * table.header[9] + 16, symbol[5]-1)
        image.write_bytes(data)
    if case == 'fixed':
        lib = library(); btf = lib.btf__parse(os.fsencode(raw), None)
        for index in range(1, lib.btf__type_cnt(btf)):
            record = lib.btf__type_by_id(btf, index)
            if record[1] >> 24 & 31 == 4 and lib.btf__name_by_offset(btf, record[0]) == b'flexible':
                array = lib.btf__type_by_id(btf, record[7])
                assert array[1] >> 24 & 31 == 3 and not array[5]
                array[5] = 1
                record[2] = 16
        for index in range(1, lib.btf__type_cnt(btf)):
            record = lib.btf__type_by_id(btf, index)
            if record[1] >> 24 & 31 != 15:
                continue
            for offset in range(record[1] & 65535):
                var = lib.btf__type_by_id(btf, record[3+offset*3])
                if lib.btf__name_by_offset(btf, var[0]) == b'payload':
                    record[5+offset*3] = 16
        size = c.c_uint(); data = lib.btf__raw_data(btf, c.byref(size))
        raw.write_bytes(c.string_at(data, size.value)); lib.btf__free(btf)
    if case=='stale-linkage' and not local:
        # A different name at the same address does not replace an explicit
        # declaration's symbol identity. The ordinary resolver must omit it.
        subprocess.run(['llvm-objcopy-18','--redefine-sym',
                        'native_payload=another_payload',image],check=True)
    subprocess.run(['llvm-objcopy-18', '--add-section=.BTF=' + str(raw), image], check=True)
    before = ELF(image, relocatable=False)
    subprocess.run([resolver, image], check=True)
    subprocess.run(['llvm-objcopy-18', '--update-section=.BTF=' + str(image) + '.BTF', image], check=True)
    after = ELF(image, relocatable=False)
    assert cells(image)['pointers'] == (8, 40)
    if case in ('ordinary','linkage'):
        assert cells(image)[name] == (8, 24)
    else:
        assert name not in cells(image)
    for left, right in zip(before.sections, after.sections):
        if left.header[2] & 2 and left.name != '.BTF':
            assert left.name == right.name and left.data == right.data
