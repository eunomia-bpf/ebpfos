"""Drive the image's real verifier/JIT and inspect its relocatable ELF export."""
import csv
import gzip
import io
from pathlib import Path
import subprocess
import struct

import pytest

from tests.toolchain import libbpf
from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish, objtool
from tools.kvm_guest import case_option, guest

ROOT = Path(__file__).resolve().parents[3]


def _native_tree(request):
    image = request.config.getoption('--kernel-image')
    tree = request.config.getoption('--runtime-tree') or image.resolve().parent.parent
    native = tree/'inputs/native.bzImage'
    if native.is_file() and image.samefile(native):
        return tree


@pytest.mark.guest
def test_native_jit_export(request, tmp_path):
    """Check the standard exports using only the native build's own inputs."""
    tree = _native_tree(request)
    if tree is None:
        pytest.skip('native JIT exports require the matching runtime image')
    image = request.config.getoption('--kernel-image')
    config = tree/'build/.config'
    assert config.read_bytes() == (tree/'inputs/kernel.config').read_bytes()
    output = request.config.getoption('--guest-results')/'native-export'
    library = libbpf()
    live = tmp_path/'live-export'
    reference = tmp_path/'smoke-native.o'
    subprocess.run(['cc', '-O2', '-Wall', '-Werror', '-c', ROOT/'runtime/aot/smoke.bpf.c',
                    '-o', reference], check=True)
    subprocess.run(['cc', '-O2', '-static', '-Wall', '-Wextra', '-Werror',
                    '-I', library.parent.parent/'uapi', '-I', ROOT/'kernel/tools/lib',
                    '-idirafter', ROOT/'kernel/include/uapi',
                    ROOT/'verifier/runtime/aot/live_export.c', reference,
                    library, '-lelf', '-lz', '-lzstd', '-o', live], check=True)
    read = _run_exports(tmp_path, output, image, tree/'inputs/exporter', config,
                        tree/'build/tools/objtool/objtool', live=live)
    for mode in ('objects', 'patchable', 'symbols'):
        label = 'export' if mode == 'objects' else mode
        rows = list(csv.DictReader(io.StringIO(read('live-'+label+'.stdout').decode())))
        records = read(mode+'/objects.csv').splitlines()
        manifest = list(csv.DictReader(line.decode() for line in records))
        assert [r['program'] for r in rows] == [r['program'] for r in manifest if r['index'] == '0']
        for row in rows:
            assert row['before_rc'] == row['export_rc'] == row['after_rc'] == '0', row
            assert row['before'] == row['after'] == row['expected'], row
        assert read('live-'+mode+'/rows.csv').splitlines() == records[1:]
        for row in manifest:
            path = mode+'/'+row['file']
            assert read('live-'+path) == read(path), path


@pytest.mark.guest
def test_aot_jit_export(request, tmp_path):
    inputs = case_option(request, '--inputs', type=Path)
    if not inputs:
        pytest.skip('add the built relocation checks and export inputs to --guest-config')
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')/'aot-smoke'
    tree = _native_tree(request)
    tool = (tree/'build' if tree else ROOT/'.build/kernel-x86_64')/'tools/objtool/objtool'
    read = _run_exports(tmp_path, output, image, inputs, inputs/'kernel.config', tool,
                        checker=inputs/'check_relocations')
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


def _run_exports(tmp_path, output, image, inputs, config, tool, *, checker=None, live=None):
    output.mkdir(parents=True, exist_ok=True)
    files = {name: inputs/name for name in ('export', 'smoke.bpf.o', 'symbols.bpf.o')}

    def export_steps(driver, prefix):
        return [
            (prefix+'export', f'/{driver} /smoke.bpf.o /output/{prefix}objects'),
            (prefix+'patchable', f'AOTJIT_PATCHABLE_JUMPS=1 /{driver} /smoke.bpf.o /output/{prefix}patchable'),
            (prefix+'symbols', f'/{driver} /symbols.bpf.o /output/{prefix}symbols'),
        ]

    steps = export_steps('export', '')
    if live:
        files['live-export'] = live
        steps.extend(export_steps('live-export', 'live-'))
    if checker:
        files['check_relocations'] = checker
        steps.insert(0, ('helper-check', '/check_relocations --helpers /symbols.bpf.o'))
        steps.insert(-1, ('check', '/check_relocations /smoke.bpf.o'))
    launch = ''.join(f'{command} > /output/{label}.stdout 2> /output/{label}.stderr\n'
                     f'echo $? > /output/{label}.rc\n' for label, command in steps)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
          timeout_seconds=180, retire_staging=True)

    def read(path):
        return gzip.decompress((output/'run'/(path+'.gz')).read_bytes())

    for label, _ in steps:
        assert read(label+'.rc').strip() == b'0', read(label+'.stderr').decode()
    configuration = set(config.read_text().splitlines())

    def exports(directory, expected):
        rows = list(csv.DictReader(io.StringIO(read(directory+'/objects.csv').decode())))
        identities = [(r['program'], int(r['index']), r['function']) for r in rows]
        assert sorted(identities) == sorted(expected)
        assert len({r['file'] for r in rows}) == len(rows)
        objects = {}
        for row in rows:
            assert row['error'] == row['jit_error'] == row['tier'] == '0', row
            assert Path(row['file']).name == row['file']
            raw = tmp_path/row['file'] if directory == 'objects' else tmp_path/(directory+'-'+row['file'])
            raw.write_bytes(read(directory+'/'+row['file']))
            assert raw.stat().st_size == int(row['bytes'])
            elf = ELF(raw)
            assert [fn[1] for fn in elf.functions()] == [row['function']]
            finished = tmp_path/('checked-'+raw.name)
            finish(raw, finished)
            objtool(finished, tool, config, output/(raw.name+'.objtool.json'))
            if checker or 'CONFIG_UNWINDER_ORC=y' in configuration:
                assert any(s.name == '.orc_unwind' and s.data for s in ELF(finished).sections)
            objects[row['program'], row['function']] = elf
        return objects

    expected = [('smoke', 0, 'smoke'), ('smoke', 1, 'aot_smoke'),
                ('smoke', 2, 'aot_branch'), ('smoke', 3, 'aot_frame'),
                ('numeric', 0, 'numeric'), ('data_reference', 0, 'data_reference')]
    smoke = exports('objects', expected)['smoke', 'smoke']
    references = []
    for section in smoke.sections:
        if section.header[1] == 4:
            for offset in range(0, len(section.data), RELA.size):
                _, info, _ = RELA.unpack_from(section.data, offset)
                references.append(smoke.symbol_name(smoke.symbols[info >> 32]))
    assert 'aot_smoke' in references
    if 'CONFIG_MITIGATION_RETHUNK=y' in configuration:
        assert '__x86_return_thunk' in references
    else:
        assert '__x86_return_thunk' not in references
        tail = b'\xc3\xcc' if 'CONFIG_MITIGATION_SLS=y' in configuration else b'\xc3'
        _, _, text_index, _, _ = next(smoke.functions())
        assert smoke.sections[text_index].data.endswith(tail)

    branch = exports('patchable', expected)['smoke', 'aot_branch']
    found = False
    _, _, text_index, _, _ = next(branch.functions())
    text = branch.sections[text_index].data
    offsets = next(s.data for s in branch.sections if s.name == '.bpf.aot.offsets')
    offsets = struct.unpack('<'+'I'*(len(offsets)//4), offsets)
    external = set()
    for section in branch.sections:
        if section.header[1] == 4 and section.header[7] == text_index:
            external |= {RELA.unpack_from(section.data, at)[0] for at in range(0, len(section.data), RELA.size)}
    for begin, end in zip(offsets, offsets[1:]):
        if end - begin == 5 and text[begin] == 0xe9 and begin + 1 not in external:
            target = begin + 5 + struct.unpack_from('<i', text, begin + 1)[0]
            assert target in offsets
            found = True
    assert found, 'the JIT must retain a real five-byte internal jump slot'

    symbols = exports('symbols', [
        ('global_symbol', 0, 'global_symbol'), ('global_symbol', 1, 'percpu_address'),
        ('percpu_symbol', 0, 'percpu_symbol'), ('percpu_symbol', 1, 'percpu_address'),
        ('helper_addresses', 0, 'helper_addresses')])
    seen = {elf.symbol_name(sym) for elf in symbols.values() for sym in elf.symbols}
    assert {'runqueues', 'this_cpu_off'} <= seen
    return read
