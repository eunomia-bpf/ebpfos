"""Refuse publication of a function that has no live entry in the Native image.

A function the compiler inlined at every call site keeps an out-of-line body
that nothing reaches. A version of it would be built, verified and published
without ever running. The check looks, for every text target of a package, for
a call, jump, address load or data pointer into the target body from outside
that body. A target without one is refused; the compiler's inline records name
the function that holds the inlined code, which is the component to publish.
"""
from pathlib import Path

import numpy as np
from elftools.elf.elffile import ELFFile

KERNEL = 0xffffffff80000000
WRAP = 1 << 64
SUFFIXES = ('.constprop.', '.isra.', '.part.')


def signed(address):
    return address-WRAP if address >= WRAP//2 else address


def inline_callers(records):
    """Map each inlined callee to the functions its code was inlined into."""
    callers, fields = {}, {}

    def commit():
        if fields.get('name') in ('Inlined', 'AlwaysInline') and fields.get('callee') and fields.get('function'):
            callers.setdefault(fields['callee'], set()).add(fields['function'])
        fields.clear()
    with Path(records).open(errors='replace') as stream:
        for line in stream:
            if line.startswith('--- '):
                commit()
            elif line.startswith('Function:'):
                fields['function'] = line.split(':', 1)[1].strip().strip("'")
            elif line.startswith('Name:'):
                fields['name'] = line.split(':', 1)[1].strip()
            elif line.lstrip().startswith('- Callee:') and 'callee' not in fields:
                fields['callee'] = line.split(':', 1)[1].strip().strip("'")
    commit()
    return callers


def upward(function, callers):
    """Every function whose body holds, directly or through others, the inlined code."""
    seen, queue = set(), [function]
    while queue:
        for caller in callers.get(queue.pop(), ()):
            if caller != function and caller not in seen:
                seen.add(caller)
                queue.append(caller)
    return seen


class Image:
    """Function bodies and loaded bytes of one linked Native image."""

    def __init__(self, path):
        self.stream = Path(path).open('rb')
        self.elf = ELFFile(self.stream)
        self.bodies = {}
        for section in self.elf.iter_sections():
            if section.name == '.symtab':
                for symbol in section.iter_symbols():
                    if symbol['st_info']['type'] == 'STT_FUNC' and symbol['st_size']:
                        self.bodies.setdefault(symbol.name, []).append(
                            (symbol['st_value'], symbol['st_size']))

    def body(self, name):
        found = list(self.bodies.get(name, ()))
        for other, ranges in self.bodies.items():
            if other.startswith(name) and other[len(name):].startswith(SUFFIXES):
                found += ranges
        return found

    def referenced(self, names):
        """Names with a reference into one of their bodies from outside it."""
        wanted = {}
        for name in names:
            for start, size in self.body(name):
                wanted.setdefault(start, (name, size))
        live = set()
        if not wanted:
            return live
        addresses = np.array(sorted(map(signed, wanted)), dtype=np.int64)

        def hit(source, target):
            source, target = source % WRAP, target % WRAP
            name, size = wanted[target]
            if not target <= source < target+size:
                live.add(name)
        for section in self.elf.iter_sections():
            flags, base = section['sh_flags'], signed(section['sh_addr'])
            if not flags & 2 or section['sh_type'] != 'SHT_PROGBITS':
                continue
            data = section.data()
            if flags & 4 and not section.name.startswith(('.init', '.exit')):
                self._text(data, base, wanted, addresses, hit)
            elif not flags & 4 and len(data) >= 8:
                words = np.frombuffer(data[:len(data)//8*8], dtype='<u8').astype(np.int64)
                for index in np.nonzero(np.isin(words, addresses))[0]:
                    hit(base+8*int(index), int(words[index]))
        return live

    @staticmethod
    def _text(data, base, wanted, addresses, hit):
        text = np.frombuffer(data, dtype=np.uint8)
        if len(text) < 8:
            return
        words = np.ndarray(len(text)-3, dtype='<u4', buffer=data, strides=(1,))
        spot = np.arange(2, len(words))
        one, two = text[spot-1], text[spot-2]
        relative = (one == 0xe8) | (one == 0xe9) | ((one & 0xc7) == 0x05) | \
            ((two == 0x0f) & ((one & 0xf0) == 0x80))
        near = spot[relative]
        goal = base+near+4+words[near].view('<i4').astype(np.int64)
        found = np.isin(goal, addresses)
        for source, target in zip(base+near[found], goal[found]):
            hit(int(source), int(target))
        short = {address & 0xffffffff: address for address in wanted if address >= KERNEL}
        spot = np.arange(0, len(words))
        for index in spot[np.isin(words[spot], np.array(list(short), dtype=np.uint32))]:
            hit(base+int(index), short[int(words[index])])


def refused_entries(targets, image, records=None):
    """Map each target without a live entry to the reason it is refused."""
    names = sorted(set(targets))
    binary = Image(image)
    live = binary.referenced(names)
    dead = [name for name in names if name not in live]
    if not dead:
        return {}
    callers = inline_callers(records) if records and Path(records).is_file() else {}
    candidates = {name: upward(name, callers) for name in dead}
    live |= binary.referenced(sorted(set().union(*candidates.values())))
    refused = {}
    for name in dead:
        holders = sorted(candidates[name] & live)
        if holders:
            refused[name] = f"{name} is inlined into {', '.join(holders)}; publish a version of {' or '.join(holders)}"
        else:
            refused[name] = (f"{name} has no live entry in the image (no call or address reference to its body) "
                             "and no inline holder is recorded")
    return refused


def require_live_entries(targets, image, records=None):
    """Raise ValueError naming the holder of each target without a live entry."""
    refused = refused_entries(targets, image, records)
    if refused:
        raise ValueError('; '.join(refused.values()))
