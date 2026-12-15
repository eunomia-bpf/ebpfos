# SPDX-License-Identifier: GPL-2.0-only
"""Compare original and lowered objects from one prepared tree in a single safe guest."""
import csv
import gzip
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys

from runtime.tests.fixtures.safety_policy import component_files
from tools import toolchain
from tools.aot.elf import ELF, btf_extensions
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
RDTSC = 'bpf_ebpfos_x86_rdtsc'
CASES = json.loads((HERE / 'config.json').read_text())
BIN = Path('.build/toolchain/llvm-bpf/bin').resolve()


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def build(tree, out, packager, cases=CASES):
    providers = prepare(tree, out, cases)
    package(tree, out, packager, cases, providers)


def prepare(tree, out, cases):
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    names = sorted({n for group in cases.values() for n in group['inputs']})
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
            native, *names, stdout=stream)
    for name in names:
        ir = prepared / providers[name][0] / 'load.bc'
        rebound = out / (name + '.rebound.bc')
        run(BIN / 'census-unit', '--type-btf', native, ir, name, rebound)
        run('opt-18', '-load-pass-plugin=' + str(BIN / 'btf-types.so'),
            '-passes=ebpfos-btf-native-object-descriptions,verify', rebound, '-o', out / (name + '.bc'),
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)))

    return providers


def package(tree, out, packager, cases, providers):
    native = tree / 'inputs/native.vmlinux'
    for label, case in cases.items():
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
        with (work / 'requests.tsv').open('w') as stream:
            run(packager, '--warning-sites', ir, out / 'sites.tsv', work / 'lowered.bc', stdout=stream)
        for variant, source in [('original', ir), ('lowered', work / 'lowered.bc')]:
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
        if expected == 0:
            request, = result.stdout.splitlines()
            assert request.split('\t', 1)[0] == fields[0]
        print(name, result.returncode)

    def change(index, value):
        edited = fields.copy()
        edited[index] = value
        return '\t'.join(edited) + '\n'

    trial('unchanged', 0)
    # Retaining only one owner must not renumber its request to zero.
    trial('only-clock', 0, sites=row)
    trial('reordered', 0, sites=''.join(reversed(table.splitlines(keepends=True))))
    trial('negative-site', 2, sites=change(0, '-1'))
    trial('oversize-site', 2, sites=change(0, str(1 << 32)))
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


def calls(elf):
    """Resolve each direct call by section and byte range, including local bodies."""
    for index, section in enumerate(elf.sections):
        if section.header[1] != 9:  # SHT_REL
            continue
        target = section.header[7]
        code = elf.sections[target]
        if not (code.header[2] & 4):
            continue
        for offset, info in elf.relocation_entries(index):
            symbol = info >> 32
            name = elf.symbol_name(elf.symbols[symbol])
            if info & 0xffffffff != 10:  # R_BPF_64_32
                assert name != 'bpf_ebpfos_warn_once'
                continue
            assert code.data[offset] == 0x85
            (owner, start), = ((n, a) for _, n, sec, a, size in elf.functions()
                               if sec == target and a <= offset < a + size)
            yield owner, name, bool(elf.symbol_sections[symbol]), code, start, offset


def warning_calls(elf):
    sections = {s.name: s.data for s in elf.sections}
    records = btf_extensions(sections['.BTF.ext'], sections['.BTF'])
    lines = {bytes.fromhex(name).decode(): rows for kind, name, rows in records if kind == 'line'}
    for owner, name, local, code, start, offset in calls(elf):
        if name != 'bpf_ebpfos_warn_once':
            continue
        assert not local
        # Register moves may separate the constant from the call.
        pos = offset - 8
        while pos >= start and code.data[pos] == 0xbf and code.data[pos + 1] & 15 != 1:
            pos -= 8
        assert pos >= start and code.data[pos:pos + 4] == b'\xb4\x01\0\0'
        site = int.from_bytes(code.data[pos + 4:pos + 8], 'little')
        _, path, _, loc = max(row for row in lines[code.name] if start <= row[0] <= offset)
        yield site, owner, bytes.fromhex(path).decode(), loc >> 10, loc & 1023


def object_counts(work, variant):
    elf = ELF(work / (variant + '.o'), machine=247)
    native = sum(len(s.data) for s in elf.sections if s.name == '.bpf.native')
    slots = 0
    for section in elf.sections:
        if section.header[2] & 4:  # SHF_EXECINSTR includes local subprograms in .text
            assert len(section.data) % 8 == 0
            slots += len(section.data) // 8
    sites = list(warning_calls(elf))
    requests = (work / 'requests.tsv').read_text().splitlines()
    assert slots and requests and bool(native) == (variant == 'original')
    expected = []
    if variant == 'lowered':
        table = (work.parent / 'sites.tsv').read_text().splitlines()
        rows = {int(row[0]): row for row in (line.split('\t') for line in table)}
        assert len(rows) == len(table)
        for request in requests:
            site, owner, line, _ = request.split('\t')
            row = rows[int(site)]
            assert owner == row[-5] and line == row[3]
            expected.append((int(site), owner, row[2], int(line), int(row[4])))
    # Section order and basic-block layout can both differ from IR traversal.
    assert sorted(sites) == sorted(expected), (sites, expected)
    return native, slots, len(sites)


def compare(tree, out, cases=CASES):
    files = component_files(out)
    launch = ['set -e', 'export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1',
              '/bin/busybox mount -t bpf bpf /sys/fs/bpf',
              """/bin/busybox awk '$3=="bpf_ebpfos_warn_once" {seen=1} END {print seen+0}' """
              '/proc/kallsyms > /output/resident',
              """ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }"""]
    if any(RDTSC in case.get('blocked', ()) for case in cases.values()):
        launch.append("""/bin/busybox awk '$3=="ebpfos_kprog_rdtsc_component_service_set" """
                      """{seen=1} END {print seen+0}' /proc/kallsyms > /output/rdtsc""")
    for case in cases:
        for variant in ['original', 'lowered']:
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


def resident_diagnostic(case, lines, blocked, requests):
    if case in ('reno', 'cubic'):
        reason = {'reno': 'unsatisfied argument contract for tcp_slow_start arg#0',
                  'cubic': "invalid mem access 'trusted_ptr_or_null_'"}[case]
        assert any(reason in line for line in lines), (case, lines)
        return reason
    expected = {
        'fair': ['__dequeue_entity', '__update_load_avg_cfs_rq', '__update_load_avg_se', 'hrtick_start_fair'],
        'clock': ['_update_idle_rq_clock_pelt', 'sched_clock_cpu'],
    }
    edges = sorted(line.split('verified -> unverified: ')[1] for line in lines
                   if 'verified -> unverified: ' in line)
    targets = expected[case] if blocked is None else sorted(blocked)
    if not targets:
        # The last clock edge resolved. Use the site recorded for this build.
        site, owner, _, _ = requests.read_text().splitlines()[0].split('\t')
        reason = f'warning site not granted for {owner}:{site}'
        assert not edges and lines[0] == reason, (case, lines, reason)
        return reason
    assert edges == targets, (case, edges, targets)
    return 'unverified callees ' + ' '.join(edges)


def measurements(out, cases=CASES):
    def read(name):
        return gzip.open(out / 'paired' / (name + '.gz'), 'rt').read().strip()

    assert read('launch.rc') == '0'
    raw = out / 'paired'
    # Archives predating the symbol check still describe a single boot.
    resident = None
    if (raw / 'resident.gz').exists():
        resident = {'0': False, '1': True}[read('resident')]
    rdtsc = None
    if (raw / 'rdtsc.gz').exists():
        rdtsc = {'0': False, '1': True}[read('rdtsc')]
    missing = 'cannot find address for kernel function bpf_ebpfos_warn_once'
    for case, variant in product(cases, ('original', 'lowered')):
        label = case + '-' + variant
        counts = object_counts(out / case, variant)
        assert json.loads(read(label + '.list')) == []
        if read(label + '.rc') == '0':
            assert variant == 'lowered' and resident is not False, label
            resident = True
            result = json.loads(read(label + '.out'))
            assert result['policy'] == 'safe' and result['tier'] == 'verified'
            assert result['entry_tiers'] == {cases[case]['inputs'][0]: 'verified'}
            assert json.loads(read(label + '.rollback'))['rolled_back'] == result['id']
            yield case, variant, *counts, 1, 'verified'
        else:
            assert read(label + '.rc') == '1' and not (raw / (label + '.rollback.gz')).exists()
            error = read(label + '.err')
            if variant == 'original':
                expected = 'load failed: -EINVAL'
                assert expected in error, (label, error)
            else:
                log, = (raw / (label + '.logs')).glob('*/*.gz')
                lines = gzip.open(log, 'rt').read().splitlines()
                if resident is None:
                    resident = missing not in lines
                assert resident == (missing not in lines), label
                status = '-EACCES' if resident else '-EINVAL'
                assert 'load failed: ' + status in error, (label, error)
                blocked = cases[case].get('blocked')
                if resident and blocked and RDTSC in blocked:
                    if rdtsc is None:
                        # Older captures have no marker. Infer once and require both
                        # expanded clock cases from this boot to agree.
                        rdtsc = not any(line.endswith('verified -> unverified: ' + RDTSC)
                                        for line in lines)
                    if rdtsc:
                        blocked = [name for name in blocked if name != RDTSC]
                expected = (resident_diagnostic(case, lines, blocked, out / case / 'requests.tsv')
                            if resident else missing)
            yield case, variant, *counts, 0, expected


if __name__ == '__main__':
    if sys.argv[1] == '--report':
        _, _, job, output = sys.argv
        rows = list(measurements(Path(output)))
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['case', 'variant', 'native_bytes', 'instruction_slots', 'warning_calls',
                         'published', 'first_diagnostic', 'job'])
        for row in rows:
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
