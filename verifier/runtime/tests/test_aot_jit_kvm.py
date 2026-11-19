"""Drive the image's real verifier/JIT and inspect its relocatable ELF export."""
import csv
import gzip
import io
from pathlib import Path
import subprocess
import struct

import pytest

from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish, objtool
from tools.kvm_guest import case_option, guest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.guest
def test_aot_jit_export(request, tmp_path):
    supplied = case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add the built export driver and smoke object to --guest-config')
    inputs = Path(supplied)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output / 'aot-smoke'
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs/name for name in ['export', 'check_relocations', 'smoke.bpf.o', 'symbols.bpf.o']}
    launch = '/check_relocations --helpers /symbols.bpf.o > /output/helper-check.stdout 2> /output/helper-check.stderr\necho $? > /output/helper-check.rc\n/export /smoke.bpf.o /output/objects > /output/export.stdout 2> /output/export.stderr\necho $? > /output/export.rc\nAOTJIT_PATCHABLE_JUMPS=1 /export /smoke.bpf.o /output/patchable > /output/patchable.stdout 2> /output/patchable.stderr\necho $? > /output/patchable.rc\n/check_relocations /smoke.bpf.o > /output/check.stdout 2> /output/check.stderr\necho $? > /output/check.rc\n/export /symbols.bpf.o /output/symbols > /output/symbols.stdout 2> /output/symbols.stderr\necho $? > /output/symbols.rc\n'
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)
    def read(path):
        return gzip.decompress((output/'run'/(path+'.gz')).read_bytes())
    assert read('helper-check.rc').strip() == b'0', read('helper-check.stderr').decode()
    helper_checks = list(csv.DictReader(io.StringIO(read('helper-checks.csv').decode())))
    assert helper_checks and all(row['passed'] == '1' for row in helper_checks)
    helper_rows = list(csv.DictReader(io.StringIO(read('helper-live.csv').decode())))
    helper_row, = helper_rows
    assert helper_row['tier'] == '0' and helper_row['error'] == '0'
    helper_path = tmp_path/'helper-addresses.o'
    helper_path.write_bytes(read(helper_row['file']))
    helper = ELF(helper_path)
    helper_relocations = set()
    for section in helper.sections:
        if section.header[1] == 4:
            for at in range(0, len(section.data), RELA.size):
                _, info, addend = RELA.unpack_from(section.data, at)
                helper_relocations.add((helper.symbol_name(helper.symbols[info >> 32]),
                                        info & 0xffffffff, addend))
    aliases = list(csv.DictReader(io.StringIO(read('helper-aliases.csv').decode())))
    for role in ('current_task', 'cpu_number'):
        names = {row['symbol'] for row in aliases if row['role'] == role}
        assert any((name, 1, 0) in helper_relocations for name in names), (role, helper_relocations)
    assert read('export.rc').strip() == b'0', read('export.stderr').decode()
    assert read('check.rc').strip() == b'0', read('check.stderr').decode()
    for label, name, relocation in [('self-reference', 'self_reference', (1, 0)),
                                    ('self-call', 'self_call', (4, -4))]:
        self_rows = list(csv.DictReader(io.StringIO(read(label+'.csv').decode())))
        self_row, = self_rows
        assert self_row['function'] == name
        assert self_row['tier'] == '1' and self_row['error'] == '0'
        normal = b'load_rc=-22\n' if label == 'self-call' else b'load_rc=-7\n'
        assert read(label+'-normal.log').startswith(normal)
        self_object = tmp_path/(label+'.o')
        self_object.write_bytes(read(self_row['file']))
        self_elf = ELF(self_object)
        self_relocs = []
        for section in self_elf.sections:
            if section.header[1] == 4:
                for at in range(0, len(section.data), RELA.size):
                    _, info, addend = RELA.unpack_from(section.data, at)
                    self_relocs.append((self_elf.symbol_name(self_elf.symbols[info >> 32]),
                                        info & 0xffffffff, addend))
        assert (name, *relocation) in self_relocs
    bindings = list(csv.DictReader(io.StringIO(read('symbol-checks.csv').decode())))
    assert bindings and all(row['passed'] == '1' for row in bindings)
    btf_object = tmp_path/'btf-id.o'
    btf_object.write_bytes(read('btf-id.o'))
    btf_elf = ELF(btf_object)
    assert any(btf_elf.symbol_name(sym) == '__ebpfos_btf_id_func____bpf_call_base' for sym in btf_elf.symbols)
    rows = list(csv.DictReader(io.StringIO(read('objects/objects.csv').decode())))
    assert len(rows) == 6 and all(row['error'] == '0' and row['tier'] == '0' for row in rows)
    functions = {}
    for row in rows:
        raw = tmp_path/row['file']
        raw.write_bytes(read('objects/'+row['file']))
        elf = ELF(raw)
        names = [function for _, function, _, _, _ in elf.functions()]
        assert len(names) == 1
        functions[names[0]] = elf
        finished = tmp_path/('checked-'+row['file'])
        finish(raw, finished)
        objtool(finished, ROOT/'.build/kernel-x86_64/tools/objtool/objtool',
                inputs/'kernel.config', output/(row['file']+'.objtool.json'))
        assert any(section.name == '.orc_unwind' and section.data for section in ELF(finished).sections)
    assert set(functions) == {'smoke', 'aot_smoke', 'aot_branch', 'aot_frame', 'numeric', 'data_reference'}
    smoke = functions['smoke']
    references = []
    for section in smoke.sections:
        if section.header[1] == 4:
            for offset in range(0, len(section.data), RELA.size):
                _, info, _ = RELA.unpack_from(section.data, offset)
                references.append(smoke.symbol_name(smoke.symbols[info >> 32]))
    assert 'aot_smoke' in references
    configuration = set((inputs/'kernel.config').read_text().splitlines())
    if 'CONFIG_MITIGATION_RETHUNK=y' in configuration:
        assert '__x86_return_thunk' in references
    else:
        assert '__x86_return_thunk' not in references
        tail = b'\xc3\xcc' if 'CONFIG_MITIGATION_SLS=y' in configuration else b'\xc3'
        _, _, text_index, _, _ = next(smoke.functions())
        assert smoke.sections[text_index].data.endswith(tail)

    assert read('patchable.rc').strip() == b'0', read('patchable.stderr').decode()
    patchable = list(csv.DictReader(io.StringIO(read('patchable/objects.csv').decode())))
    found = False
    for row in patchable:
        path = tmp_path/('patchable-'+row['file'])
        path.write_bytes(read('patchable/'+row['file']))
        elf = ELF(path)
        functions = list(elf.functions())
        if functions[0][1] != 'aot_branch':
            continue
        text = elf.sections[functions[0][2]].data
        offsets = next(s.data for s in elf.sections if s.name == '.bpf.aot.offsets')
        offsets = struct.unpack('<'+'I'*(len(offsets)//4), offsets)
        external = set()
        for section in elf.sections:
            if section.header[1] == 4 and section.header[7] == functions[0][2]:
                external |= {RELA.unpack_from(section.data, at)[0] for at in range(0, len(section.data), RELA.size)}
        for begin, end in zip(offsets, offsets[1:]):
            if end - begin == 5 and text[begin] == 0xe9 and begin + 1 not in external:
                target = begin + 5 + struct.unpack_from('<i', text, begin + 1)[0]
                assert target in offsets
                found = True
    assert found, 'the JIT must retain a real five-byte internal jump slot'

    numeric_path = tmp_path/'numeric-address.o'
    numeric_path.write_bytes(read('numeric-address.o'))
    numeric = ELF(numeric_path)
    assert '__bpf_call_base' not in [numeric.symbol_name(sym) for sym in numeric.symbols], 'an integer with address-shaped bits is not a symbolic reference'
    value = int(read('numeric-value'))
    decoded = subprocess.check_output(['llvm-objdump-18', '-d', '--no-print-imm-hex',
                                       str(numeric_path)], text=True)
    signed = value if value < 1 << 63 else value - (1 << 64)
    assert f'${signed},' in decoded, decoded

    data_path = tmp_path/'native-data.o'
    data_path.write_bytes(read('native-data.o'))
    data = ELF(data_path)
    references = []
    for section in data.sections:
        if section.header[1] == 4:
            for at in range(0, len(section.data), RELA.size):
                _, info, _ = RELA.unpack_from(section.data, at)
                references.append((data.symbol_name(data.symbols[info >> 32]), info & 0xffffffff))
    assert ('jiffies_64', 1) in references

    assert read('symbols.rc').strip() == b'0', read('symbols.stderr').decode()
    symbols = list(csv.DictReader(io.StringIO(read('symbols/objects.csv').decode())))
    seen = set()
    for row in symbols:
        path = tmp_path/('symbols-'+row['file'])
        path.write_bytes(read('symbols/'+row['file']))
        elf = ELF(path)
        seen |= {elf.symbol_name(sym) for sym in elf.symbols}
    assert {'runqueues', 'this_cpu_off'} <= seen
