"""ELF/BTF inspection and storage extents used by compiler fixture assertions."""
from tools.aot.elf import btf_types
from tools.aot.elf import sections
import struct


def storage_size(types, identity):
    item = types[identity]
    if item['kind'] in (8, 9, 10, 11, 18):
        return storage_size(types, item['target'])
    if item['kind'] == 3:
        element, _, count = struct.unpack('<III', item['payload'])
        return count * storage_size(types, element)
    if item['kind'] in (1, 4, 5, 6, 16, 19):
        return item['target']
    raise AssertionError('expected a sized BTF storage type: ' + repr(item))
