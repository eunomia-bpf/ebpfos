"""Use the C shared-state checker for loaded component rule admission."""
import ctypes as C
import errno


class Field(C.Structure):
    _fields_ = [('name', C.c_char_p), ('meaning', C.c_char_p),
                ('offset', C.c_uint32), ('bits', C.c_uint32),
                ('accept_min', C.c_uint64), ('accept_max', C.c_uint64),
                ('write_min', C.c_uint64), ('write_max', C.c_uint64), ('writes', C.c_int)]


class Contract(C.Structure):
    _fields_ = [('object', C.c_char_p), ('layout', C.c_char_p), ('protocol', C.c_char_p),
                ('fields', C.POINTER(Field)), ('count', C.c_size_t)]


class Error(C.Structure):
    _fields_ = [('object', C.c_char_p), ('field', C.c_char_p), ('reason', C.c_char_p)]


def _text(value):
    return value.encode()


def _contract(data):
    fields = []
    for row in data['fields']:
        numbers = [int(row[key]) for key in ('offset', 'bits', 'accept_min', 'accept_max', 'write_min', 'write_max')]
        if any(n < 0 or n >= 1 << (32 if i < 2 else 64) for i, n in enumerate(numbers)):
            raise ValueError('state contract integer outside its representation')
        fields.append(Field(_text(row['name']), _text(row['meaning']), *numbers, int(row['writes'])))
    array = (Field * len(fields))(*fields)
    return Contract(_text(data['object']), _text(data['layout']), _text(data['protocol']), array, len(fields))


def admit(library, families):
    """The first family for an object supplies its original. All later fragments
    naming that object are checked against the same original, so splitting a
    writer set across components cannot hide incompatible stores.

    Called only after actual program loading. Failure rejects a publication,
    never a compiled function or its verifier-selected tier.
    """
    check = library.rt_state_admit_peer
    check.argtypes = [C.POINTER(Contract), C.POINTER(Contract), C.POINTER(Error)]
    check.restype = C.c_int
    originals = {}
    for family in families:
        if not family:
            raise ValueError('a shared-state family must include its original')
        contracts = [_contract(row) for row in family]
        original = originals.setdefault(contracts[0].object, contracts[0])
        for peer in contracts:
            error = Error()
            if check(C.byref(original), C.byref(peer), C.byref(error)):
                detail = ': '.join(value.decode() for value in
                                   (error.object, error.field, error.reason) if value)
                raise OSError(errno.EPROTO, detail)
