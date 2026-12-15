# SPDX-License-Identifier: GPL-2.0-only
"""Compare original and lowered objects from one prepared tree in a single safe guest."""
from collections import Counter
import csv
import gzip
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

from sites import checked_calls, report
from runtime.tests.fixtures.safety_policy import component_files
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'config.json').read_text())
CONTROL = 'cubictcp_init'
BIN = Path('.build/toolchain/llvm-bpf/bin').resolve()


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def build(tree, out, packager):
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    names = sorted({n for group in CASES.values() for n in group['inputs']})
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, HERE / 'sites.py', native, *names, stdout=stream)
    for name in [CONTROL, *names]:
        ir = prepared / providers[name][0] / 'load.bc'
        rebound = out / (name + '.rebound.bc')
        run(BIN / 'census-unit', '--type-btf', native, ir, name, rebound)
        run('opt-18', '-load-pass-plugin=' + str(BIN / 'btf-types.so'),
            '-passes=ebpfos-btf-native-object-descriptions,verify', rebound, '-o', out / (name + '.bc'),
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)))

    control = dict(inputs=[CONTROL], members=[CONTROL])
    for label, case in {CONTROL: control, **CASES}.items():
        root, *callees = case['inputs']
        work = out / label
        work.mkdir()
        unit = providers[root][0]
        ir = out / (root + '.bc')
        manifest = work / 'component.json'
        manifest.write_text(json.dumps(dict(id=label, members=case['members'], entry_points=[root])))
        run(BIN / 'census-unit', '--bindings', ir, root, work / 'bindings.tsv')
        with (work / 'bindings.tsv').open() as src, (work / 'ids.csv').open('w') as dst:
            run(tree / 'compiler/koperation-ids', native, stdin=src, stdout=dst)
        if callees:
            run('llvm-link-18', ir, *['--override=' + str(out / (n + '.bc')) for n in callees],
                '-o', work / 'join.bc')
            ir = work / 'packed.bc'
            run(packager, '--ir', manifest, work / 'join.bc', ir)
        variants = {'original': ir}
        if label != CONTROL:
            variants['lowered'] = work / 'lowered.bc'
            with (work / 'requests.tsv').open('w') as stream:
                run(packager, '--warning-sites', ir, out / 'sites.tsv', variants['lowered'], stdout=stream)
        for variant, source in variants.items():
            obj = work / (variant + '.o')
            run(BIN / 'bpf-codegen', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
                '-stack-size-section', '--koperation-bindings=' + str(work / 'ids.csv'),
                '--aot-pool-namespace=' + unit, '--source-invariants', source, '-o', obj)
            asm = subprocess.check_output(['llvm-objdump-18', '-drh', obj], text=True)
            (work / (variant + '.asm')).write_text(asm)


def check_refusals(out, packager):
    """Change one property of the single clock warning in each trial."""
    work = out / 'refusals'
    work.mkdir()
    owner, = CASES['clock']['inputs']
    ir = subprocess.check_output(['llvm-dis-18', out / (owner + '.bc'), '-o', '-'], text=True)
    table = (out / 'sites.tsv').read_text()
    row, = (r for r in table.splitlines(keepends=True) if r.split('\t')[-5] == owner)
    fields = row.rstrip('\n').split('\t')
    call, = (line for line in ir.splitlines() if 'asm sideeffect' in line and '__bug_table' in line)
    fmt, file, line, flags, size = call.rsplit('(', 1)[1].split(')', 1)[0].split(', ')

    def trial(name, expected, source=ir, sites=table):
        path = work / name
        target = path.with_suffix('.bc')
        path.with_suffix('.ll').write_text(source)
        path.with_suffix('.tsv').write_text(sites)
        result = subprocess.run([packager, '--warning-sites',
                                 path.with_suffix('.ll'), path.with_suffix('.tsv'),
                                 target], capture_output=True, text=True)
        if result.returncode != expected or target.exists() != (expected == 0):
            raise RuntimeError((name, result.returncode, result.stderr))
        print(name, result.returncode)

    def change(index, value):
        edited = fields.copy()
        edited[index] = value
        return '\t'.join(edited) + '\n'

    trial('unchanged', 0)
    trial('missing', 3, sites=table.replace(row, ''))
    new_id = 1 + max(int(r.split('\t')[0]) for r in table.splitlines())
    trial('duplicate-location', 2, sites=table + change(0, str(new_id)))
    trial('duplicate-id', 2, sites=table + change(-5, owner + '_other'))
    for label, index in [('path', -4), ('column', -2), ('owner', -5)]:
        value = str(int(fields[index]) + 1) if label == 'column' else fields[index] + '_other'
        trial(label, 3, sites=table.replace(row, change(index, value)))
    for label, old, new in [('terminal', flags, 'i32 0'), ('plain', flags, 'i32 2305'),
                            ('width', size, 'i64 16'), ('line', line, 'i32 ' + str(int(fields[-3]) + 1)),
                            ('format', fmt, file)]:
        edited = call.replace(old, new, 1)
        assert edited != call
        trial(label, 3, source=ir.replace(call, edited))


def object_counts(work, variant):
    elf = ELF(work / (variant + '.o'), machine=247)
    native = sum(len(s.data) for s in elf.sections if s.name == '.bpf.native')
    slots = 0
    for section in elf.sections:
        if section.header[2] & 4:  # SHF_EXECINSTR includes local subprograms in .text
            assert len(section.data) % 8 == 0
            slots += len(section.data) // 8
    if work.name == CONTROL:
        assert slots and not native and variant == 'original'
        return native, slots, len(checked_calls(elf, []))
    with (work / 'requests.tsv').open() as stream:
        requests = list(csv.reader(stream, delimiter='\t'))
    assert slots and requests and bool(native) == (variant == 'original')
    calls = checked_calls(elf, requests if variant == 'lowered' else [])
    return native, slots, len(calls)


def pairs(include_control):
    if include_control:
        yield CONTROL, 'original'
    for case in CASES:
        yield case, 'original'
        yield case, 'lowered'


# Both sections come from the running guest. BTF alone does not identify
# the linked text and relative warning table.
CAPTURE = """set -e
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
"""


def check_image(raw, native):
    sections = ELF(native).sections
    for name, section in [('kernel.btf', '.BTF'), ('kernel.notes', '.notes')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (name + '.gz'), 'rb') as stream:
            if not expected or stream.read() != expected:
                raise ValueError(f'guest {name} differs from the selected native image')


def compare(tree, out):
    native = tree / 'inputs/native.vmlinux'
    with (out / 'resident.csv').open('w') as stream:
        report(native, out, stream)
    files = component_files(out)
    launch = [CAPTURE,
              'export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1',
              '/bin/busybox mount -t bpf bpf /sys/fs/bpf',
              """ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }"""]
    for case, variant in pairs(True):
        label = case + '-' + variant
        files[label + '/component.json'] = out / case / 'component.json'
        files[label + '/version.o'] = out / case / (variant + '.o')
        prefix = '/output/' + label
        launch += ['rc=0', f'ebpfos publish /{label} --policy safe --library /libcomponent.so '
                   f'--scope pid --pid $$ > {prefix}.out 2> {prefix}.err || rc=$?',
                   f'echo "$rc" > {prefix}.rc',
                   f'if [ "$rc" = 0 ]; then ebpfos rollback > {prefix}.rollback; fi',
                   f'if [ -d /{label}/verifier ]; then /bin/busybox mv /{label}/verifier {prefix}.logs; fi',
                   f'ebpfos list > {prefix}.list']
    guest(out / 'work', out, tree / 'inputs/native.bzImage', files, '\n'.join(launch), 'paired',
          memory_mib=1024, retire_staging=True)
    check_image(out / 'paired', native)


def measurements(out, *, include_control=True):
    def read(name):
        return gzip.open(out / 'paired' / (name + '.gz'), 'rt').read().strip()

    assert read('launch.rc') == '0'
    for case, variant in pairs(include_control):
        label = case + '-' + variant
        counts = object_counts(out / case, variant)
        assert json.loads(read(label + '.list')) == []
        if read(label + '.rc') == '0':
            result = json.loads(read(label + '.out'))
            assert result['policy'] == 'safe' and result['tier'] == 'verified'
            assert result['scope'] == 'pid' and result['pid'] > 0
            entry = CONTROL if case == CONTROL else CASES[case]['inputs'][0]
            assert result['entry_tiers'] == {entry: 'verified'}
            assert json.loads(read(label + '.rollback'))['rolled_back'] == result['id']
            yield case, variant, *counts, 1, 'verified'
        else:
            assert read(label + '.rc') == '1'
            error = read(label + '.err')
            for log in (out / 'paired' / (label + '.logs')).glob('*/*.gz'):
                error += gzip.open(log, 'rt').read()
            if case == CONTROL:
                raise ValueError(f'positive control failed: {error}')
            expected = ('cannot find address for kernel function bpf_ebpfos_warn_once'
                        if variant == 'lowered' else 'load failed: -EINVAL')
            assert expected in error, (label, error)
            yield case, variant, *counts, 0, expected


def growth_fields(report_path, elf, native):
    """Match the retained writers to the stores in their sole inlined callback."""
    with report_path.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    tcp, = (t for t in btf_dump(native) if t['kind'] == 'STRUCT' and t['name'] == 'tcp_sock')
    members = {m['name']: m['bits_offset'] for m in tcp['members'] if not m.get('bitfield_size')}
    fields = {}
    expected = Counter()
    for row in rows:
        if (row['function'] not in CASES['reno']['inputs'] or row['origin'] != 'argument'
                or row['argument'] != '0' or row['status'] != 'field' or row['type'] != 'tcp_sock'
                or row['size'] != '4' or row['atomic'] != '0'):
            raise ValueError(row)
        key = row['field_or_reason']
        field = int(row['btf_id']), int(row['offset']), int(row['size'])
        if field[0] != tcp['id'] or members.get(key) != field[1] * 8:
            raise ValueError(row)
        if fields.setdefault(key, field) != field:
            raise ValueError(row)
        expected[field[1]] += 1
    if set(fields) != {'snd_cwnd', 'snd_cwnd_cnt'} or len(expected) != 2:
        raise ValueError(fields)
    stores = Counter()
    for _, name, section, start, size in elf.functions():
        code = elf.sections[section].data[start:start + size]
        for op, _, offset, _ in struct.iter_unpack('<BBhi', code):
            if op & 7 in (2, 3):
                if name != 'grow_window' or op not in (0x62, 0x63):
                    raise ValueError((name, op, offset))
                stores[offset] += 1
    if stores != expected:
        raise ValueError((stores, expected))
    return sorted(fields.values())


def check_fields(raw, fields, native):
    def read(name):
        return gzip.open(raw / (name + '.gz'), 'rt').read().strip()

    log = read('fields.log')
    assert read('launch.rc') == '0', log[-1500:]
    check_image(raw, native)
    assert [arg for arg in read('cmdline').split() if arg.startswith('ebpfos_safe_writes=')] == [
        'ebpfos_safe_writes=tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt']
    bindings = list(csv.reader(read('fields.csv').splitlines()))
    assert bindings == [['read_socket', '0'], ['undo_window', '0'],
                        ['grow_window', '2', *(f'0:{t}:{o}:{n}' for t, o, n in fields)]], bindings
    assert "prog 'grow_window': failed to load" in log, log[-1500:]
    assert 'cannot find address for kernel function bpf_ebpfos_warn_once' in log, log[-1500:]
    assert 'processed 0 insns' in log, log[-1500:]


def recovery(tree, out):
    """Exercise the real TCP table with returning calls in its growth slot."""
    prepared = tree / 'inputs/prepared'
    units = json.loads((prepared / 'source-providers.json').read_text())['units']
    threshold = 'tcp_reno_ssthresh'
    bodies = ['tcp_reno_undo_cwnd', *CASES['reno']['inputs']]
    out.mkdir()
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, HERE / 'sites.py', tree / 'inputs/native.vmlinux',
            *CASES['reno']['inputs'], stdout=stream)
    run('make', '-f', HERE.parent / 'tcp-readers/Makefile', f'tree={tree}', f'out={out}',
        'slot=ssthresh', 'result=__u32', 'body=' + threshold, 'provider=' + units[threshold][0],
        'reno=' + ' '.join(units[name][0] for name in bodies),
        'field_objects=' + ' '.join(str(toolchain.path(name)) for name in
                                    ('field-authority.o', 'field-authority-load.o')),
        'packager=' + str(toolchain.path('native-component')), f'warning_sites={out}/sites.tsv')
    obj = out / 'tcp-reno.o'
    elf = ELF(obj, machine=247)
    assert not any(s.data for s in elf.sections if s.name == '.bpf.native')
    with (out / 'requests.tsv').open() as stream:
        requests = list(csv.reader(stream, delimiter='\t'))
    # Inlining preserves the request order, with a single containing callback.
    calls = checked_calls(elf, ((n, 'grow_window', line, op) for n, _, line, op in requests))
    assert len(set(calls)) == len(calls) == 4
    launch = CAPTURE + """/bin/busybox ip link set lo up
/run recovery > /output/safe.csv 2> /output/safe.log
"""
    guest(out / 'work', out, tree / 'inputs/native.bzImage',
          {'reno.o': obj, 'run': out / 'tcp-recovery'}, launch, 'recovery', retire_staging=True)
    check_image(out / 'recovery', tree / 'inputs/native.vmlinux')
    check_recovery(out / 'recovery')

    # After inlining the pointer comes from the callback context. Keep the
    # typed stores from before inlining, but bind only the surviving owner.
    native = tree / 'inputs/native.vmlinux'
    report_path = out / 'writes.tsv'
    run(toolchain.path('effect-field-writes'), '--input', out / 'tcp-reno-lowered.bc',
        '--btf', native, '--table', out / 'source-fields.tsv', '--report', report_path)
    fields = growth_fields(report_path, elf, native)
    table = out / 'fields.tsv'
    with table.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'btf_id', 'offset', 'size'])
        for field in fields:
            writer.writerow(['grow_window', *field])
    guest(out / 'work', out, tree / 'inputs/native.bzImage',
          {'reno.o': obj, 'run': out / 'tcp-recovery', 'fields.tsv': table},
          CAPTURE + '/run fields > /output/fields.csv 2> /output/fields.log\n',
          'fields', kernel_args='ebpfos_safe_writes=tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt',
          retire_staging=True)
    check_fields(out / 'fields', fields, native)


def check_recovery(raw):
    log = gzip.open(raw / 'safe.log.gz', 'rt').read()
    assert gzip.open(raw / 'launch.rc.gz', 'rt').read().strip() == '0', log[-2000:]
    assert "prog 'grow_window': failed to load" in log, log[-2000:]
    assert 'cannot find address for kernel function bpf_ebpfos_warn_once' in log, log[-2000:]
    with gzip.open(raw / 'safe.csv.gz', 'rt') as stream:
        rows = list(csv.DictReader(stream))
    names = {'read_socket', 'undo_window', 'hold_window'}
    assert {row['name'] for row in rows} == names
    for name in names:
        events = [row for row in rows if row['name'] == name]
        assert len({row['id'] for row in events}) == 1
        loss, refused = [row for row in events if row['phase'] in ('loss', 'refused')]
        assert loss['phase'] == 'loss' and dict(loss, phase='refused') == refused
        if name == 'hold_window':
            clean, = (row for row in events if row['phase'] == 'clean')
            assert int(clean['runs']) > 0
        else:
            assert int(loss['runs']) == int(name == 'read_socket')
            assert [int(row['runs']) for row in events if row['phase'] == 'recovery'] == [1, 2, 3]


if __name__ == '__main__':
    if sys.argv[1] == '--recovery':
        recovery(*(Path(arg).resolve() for arg in sys.argv[2:]))
    elif sys.argv[1] == '--report':
        _, _, job, output = sys.argv
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['case', 'variant', 'native_bytes', 'instruction_slots', 'warning_calls',
                         'published', 'first_diagnostic', 'job'])
        # Older captures have only the eight paired objects. If either
        # control artifact exists, require both the object and guest evidence.
        out = Path(output)
        control = (out / CONTROL).exists() or any((out / 'paired').glob(CONTROL + '-*'))
        for row in measurements(out, include_control=control):
            writer.writerow((*row, int(job)))
    else:
        tree, out = (Path(arg).resolve() for arg in sys.argv[1:])
        out.mkdir()
        packager = toolchain.path('native-component')
        build(tree, out, packager)
        check_refusals(out, packager)
        compare(tree, out)
        for row in measurements(out):
            print(*row)
