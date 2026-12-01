"""Untimed reads of a stopped release worker's existing entry_set journal."""
import struct


def journal_snapshot(read, work, layout):
    """Read only declared slots, retaining raw bytes and per-program failures.

    The caller supplies a stopped callback's actual work argument and its
    same-image BTF offsets. This neither changes references nor retires code.
    """
    offsets = layout['offsets']
    base = work - offsets['entry_set.release_work'] - offsets['delayed_work.work']
    result = dict(work=work, base=base, arrays=[], programs=[], errors=[])
    fields = {'count': (4, False), 'code_count': (4, False), 'active': (4, False),
              'published': (1, False), 'programs': (8, False), 'code_programs': (8, False)}
    size = max(offsets['entry_set.'+name]+width for name, (width, _) in fields.items())
    raw = read(base, size)
    if len(raw) != size:
        raise ValueError('short journal header read')
    result['header_hex'] = raw.hex()
    header = {name: int.from_bytes(raw[offsets['entry_set.'+name]:
                                      offsets['entry_set.'+name]+width], 'little', signed=signed)
              for name, (width, signed) in fields.items()}
    result['header'] = header
    pointers = set()
    for name, count in [('programs', header['count']*2), ('code_programs', header['code_count'])]:
        address = header[name]
        array = dict(name=name, address=address, declared_slots=count, chunks=[], slots=[])
        result['arrays'].append(array)
        if not count:
            continue
        if not address:
            array['error'] = 'nonzero slot count with NULL array pointer'
            continue
        try:
            # RSP memory packets are bounded; the last read ends exactly at
            # the declared allocation, including partial final packets.
            for begin in range(0, count*8, 1024):
                width = min(1024, count*8-begin)
                data = read(address+begin, width)
                if len(data) != width:
                    raise ValueError('short program array read')
                array['chunks'].append(dict(offset=begin, bytes=width, hex=data.hex()))
                for (pointer,) in struct.iter_unpack('<Q', data):
                    array['slots'].append(pointer)
                    if pointer:
                        pointers.add(pointer)
        except Exception as error:
            array['error'] = repr(error)
    for pointer in sorted(pointers):
        record = dict(address=pointer)
        result['programs'].append(record)
        try:
            raw = read(pointer+offsets['bpf_prog.aux'], 8)
            if len(raw) != 8:
                raise ValueError('short bpf_prog.aux read')
            aux = int.from_bytes(raw, 'little')
            record.update(aux=aux, aux_pointer_hex=raw.hex())
            size = max(offsets['bpf_prog_aux.id']+4, offsets['bpf_prog_aux.refcnt']+8)
            raw = read(aux, size)
            if len(raw) != size:
                raise ValueError('short bpf_prog_aux read')
            record['aux_hex'] = raw.hex()
            start = offsets['bpf_prog_aux.id']
            record['id'] = int.from_bytes(raw[start:start+4], 'little')
            start = offsets['bpf_prog_aux.refcnt']
            record['refcnt'] = int.from_bytes(raw[start:start+8], 'little', signed=True)
        except Exception as error:
            record['error'] = repr(error)
    return result


def observe_journal_hit(observer, row, layout):
    """Use the existing QEMU all-stop hardware observer; writes no guest data."""
    row['journal_layout'] = layout
    row['journal_scope'] = ('One stopped worker-entry journal and declared reference arrays; '
                            'not object ownership, originating composition or physical reclamation proof')
    def read(address, width):
        reply = observer.request(f'm{address:x},{width:x}')
        if reply.startswith('E'):
            raise OSError('RSP memory read: '+reply)
        return bytes.fromhex(reply)
    try:
        observer.register_number('rdi')
        offset, width = observer.offsets['rdi']
        work = int.from_bytes(bytes.fromhex(row['registers_reply'][offset*2:(offset+width)*2]), 'little')
        row['journal_work_argument'] = work
        # Check that the actual argument's saved callback is this armed
        # function before interpreting the containing journal's memory.
        saved = read(work+layout['work_function_offset'], 8)
        row['journal_saved_function_hex'] = saved.hex()
        row['journal_argument_matches_callback'] = int.from_bytes(saved, 'little') == row['address']
        if row['journal_argument_matches_callback']:
            row['journal'] = journal_snapshot(read, work, layout)
        task = row.get('observed_task')
        if task:
            row['journal_task_mm'] = int.from_bytes(read(task+layout['offsets']['task_struct.mm'], 8), 'little')
            row['journal_task_active_mm'] = int.from_bytes(read(task+layout['offsets']['task_struct.active_mm'], 8), 'little')
    except Exception as error:
        row['journal_observer_error'] = repr(error)
