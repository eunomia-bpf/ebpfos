# SPDX-License-Identifier: GPL-2.0-only
"""Match the permanent text and format ranges without renumbering warnings."""
import struct
from types import SimpleNamespace

from tools.componentizer.component_link import warning_sites


def test_resident_warning_ranges(tmp_path, monkeypatch):
    # Include bytes on both sides of the bounds, so the byte checks alone
    # would accept every record. Only the third and fourth sites fit.
    records = bytearray()
    for pc, fmt in [(98, 200), (100, 199), (102, 200), (104, 201),
                    (106, 202), (108, 200), (110, 200)]:
        base = 300 + len(records)
        records.extend(struct.pack('<iiH2x', pc - base, fmt - (base + 4), 0x903))

    def section(name, start, data):
        return SimpleNamespace(name=name, header=(0, 0, 2, start), data=data)

    bounds = {'__start___bug_table': 300, '__stop___bug_table': 300 + len(records),
              '_stext': 100, '_etext': 109, '__start_rodata': 200, '__end_rodata': 202}
    symbols = [(name, 0, 0, 1, value, 0) for name, value in bounds.items()]
    symbols.append(('owner', 2, 0, 1, 98, 14))
    sections = [section('.text', 98, bytes.fromhex('0f0b') * 7),
                section('.rodata', 199, bytes(4)), section('__bug_table', 300, records)]
    image = SimpleNamespace(symbols=symbols, sections=sections, symbol_name=lambda s: s[0])
    monkeypatch.setattr(warning_sites, 'ELF', lambda path: image)
    monkeypatch.setattr(warning_sites, 'record_sizes', lambda *args: {'__bug_table': 12})
    assert list(warning_sites.candidates(tmp_path / 'image', {'owner'})) == [
        (2, 102, 'owner'), (3, 104, 'owner')]
