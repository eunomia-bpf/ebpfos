"""A configured image keeps available native IDs without requiring absent code."""
from pathlib import Path
import struct
import subprocess

from tools.aot.elf import ELF

ROOT = Path(__file__).resolve().parents[2]


def test_optional_catalogue_compacts_unresolved_ids_and_keeps_regular_sets(tmp_path):
    resolver = tmp_path/'resolver'
    resolver.mkdir()
    subprocess.run(['make', '-s', '-C', ROOT/'kernel/tools/bpf/resolve_btfids',
                    'OUTPUT='+str(resolver)+'/', '-j2'], check=True)
    # Use the real BTF macros with the tools' userspace type definitions.
    # Their kernel-only attribute include contributes no wire fields.
    include = tmp_path/'include/linux'
    include.mkdir(parents=True)
    (include/'compiler_attributes.h').write_text('#pragma once\n')
    source = tmp_path/'fixture.c'
    source.write_text('''
#define CONFIG_DEBUG_INFO_BTF 1
#include "'''+str(ROOT/'kernel/include/linux/btf_ids.h')+'''"
__attribute__((__used__,__noinline__)) long present(long x) { return x+1; }
BTF_KFUNCS_START_OPTIONAL(available)
BTF_ID_FLAGS(func, missing, 2)
BTF_ID_FLAGS(func, present, 1)
BTF_KFUNCS_END(available)
BTF_KFUNCS_START_OPTIONAL(absent)
BTF_ID_FLAGS(func, missing, 2)
BTF_KFUNCS_END(absent)
BTF_KFUNCS_START(required)
BTF_ID_FLAGS(func, missing, 2)
BTF_KFUNCS_END(required)
''')
    obj, image = tmp_path/'fixture.o', tmp_path/'fixture'
    subprocess.run(['clang-18', '-O1', '-g', '-gdwarf-4',
                    '-I'+str(tmp_path/'include'), '-I'+str(ROOT/'kernel/tools/include'), '-c', source, '-o', obj], check=True)
    subprocess.run(['ld.lld-18', '-e', 'present', obj, '-o', image], check=True)
    subprocess.run(['pahole', '-J', image], check=True)
    result = subprocess.run([resolver/'resolve_btfids', image], capture_output=True, text=True)
    (tmp_path/'resolver.log').write_text(result.stdout+result.stderr)
    result.check_returncode()
    elf = ELF(image, relocatable=False)
    # The upstream resolver writes the replacement section beside the ELF.
    resolved = Path(str(image)+'.BTF_ids').read_bytes()

    def table(name):
        symbol, area = next((symbol, elf.sections[section])
                           for symbol, section in zip(elf.symbols, elf.symbol_sections)
                           if elf.symbol_name(symbol) == name)
        offset = symbol[4]-area.header[3]
        count, flags = struct.unpack_from('<II', resolved, offset)
        return flags, [struct.unpack_from('<II', resolved, offset+8+i*8)
                       for i in range(count)]

    flags, entries = table('available')
    assert flags & 1 and len(entries) == 1
    assert entries[0][0] > 0 and entries[0][1] == 1
    assert table('absent')[1] == []
    assert table('required') == (1, [(0, 2)])
