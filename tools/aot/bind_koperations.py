"""Relocate census KOperation IDs and their declared payload fields before admission."""
import argparse
import csv
import json
from pathlib import Path
import struct

from runtime.link.image import prepare as prepare_image
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.prepare import prepare as prepare_export


def relocate(source, output, bindings):
    image = ELF(source, machine=247)
    changed = 0
    for section in image.sections:
        if not section.header[2] & 4:
            continue
        code = bytearray(section.data)
        for offset in range(0, len(code), 8):
            if code[offset:offset+2] != b'\x85\x40':
                continue
            old = struct.unpack_from('<I', code, offset+4)[0]
            target = bindings.get(old)
            if target is None or not target['new_id']:
                raise ValueError('KOperation has no target image binding: '+str(old))
            if offset < 8 or code[offset-8] != 0xb7 or code[offset-7] >> 4 != 3:
                raise ValueError('KOperation lacks its compiler payload sidecar')
            at = offset-8
            payload = ((code[at+1] & 15) | (struct.unpack_from('<H', code, at+2)[0] << 4) |
                       (struct.unpack_from('<I', code, at+4)[0] << 20))
            shifts = target['payload_id_shifts']
            if shifts:
                matches = [shift for shift in range(52)
                           if shifts & (1 << shift) and payload >> shift == old]
                if len(matches) != 1:
                    raise ValueError('KOperation payload differs from its declared ID codec')
                shift = matches[0]
                payload = (target['new_id'] << shift) | (payload & ((1 << shift)-1))
                if payload >= 1 << 52:
                    raise ValueError('Rebound KOperation ID exceeds its payload field')
            code[at+1] = 0x30 | (payload & 15)
            struct.pack_into('<H', code, at+2, (payload >> 4) & 65535)
            struct.pack_into('<I', code, at+4, payload >> 20)
            struct.pack_into('<I', code, offset+4, target['new_id'])
            changed += 1
        section.data = bytes(code)
    if changed:
        image.write(output)
    else:
        Path(output).symlink_to(Path(source).resolve())
    return changed


def prepare(entries, bindings, output):
    output.mkdir(parents=True, exist_ok=True)
    result = []
    for index, entry in enumerate(entries):
        obj = output/f'bound-{index}.o'
        relocate(entry['object'], obj, bindings)
        result.append({**entry, 'object': str(obj.resolve())})
    (output/'entries.json').write_text(json.dumps(result, indent=2)+'\n')
    (output/'pools.json').write_text(json.dumps({entry['object']: entry['constant_pool']
        for entry in result if entry.get('constant_pool')}, indent=2)+'\n')
    prepare_image(result, output, frame_reader=frames)
    prepare_export(output, output/'export')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('entries', 'bindings', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.bindings.open()))
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in rows}
    prepare(json.loads(args.entries.read_text()), bindings, args.output.resolve())


if __name__ == '__main__':
    main()
