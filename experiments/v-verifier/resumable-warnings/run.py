# SPDX-License-Identifier: GPL-2.0-only
"""Compare original and lowered objects from one prepared tree in a single safe guest."""
import csv
import gzip
from itertools import product
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

from runtime.tests.fixtures.safety_policy import component_files
from tools import toolchain
from tools.aot.elf import ELF
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'config.json').read_text())
BIN = Path('.build/toolchain/llvm-bpf/bin').resolve()


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


CONTROL = 'cubictcp_init'
SEGMENTS = '__accumulate_pelt_segments'
LEAVES = ('tcp_slow_start', 'tcp_cong_avoid_ai', '_update_idle_rq_clock_pelt')


def build(tree, out, packager, *, entries=False):
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    names = sorted({n for group in CASES.values() for n in group['inputs']})
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
            native, *names, stdout=stream)
    groups = CASES.copy()
    if entries:
        groups[CONTROL] = dict(inputs=[CONTROL], members=[CONTROL])
        names.append(CONTROL)
    for name in names:
        ir = prepared / providers[name][0] / 'load.bc'
        rebound = out / (name + '.rebound.bc')
        run(BIN / 'census-unit', '--type-btf', native, ir, name, rebound)
        run('opt-18', '-load-pass-plugin=' + str(BIN / 'btf-types.so'),
            '-passes=ebpfos-btf-native-object-descriptions,verify', rebound, '-o', out / (name + '.bc'),
            env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)))

    for label, case in groups.items():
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
        if label not in (CONTROL, SEGMENTS):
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


def check_leaf_locations(work, elf, offsets, sites, expected):
    """Block placement can move a cold call ahead of its source predecessor."""
    owner = work.name
    functions = list(elf.functions())
    _, name, section, start, size = functions[0]
    assert len(functions) == 1 and name == owner
    assert len(set(sites)) == len(sites) and sorted(sites) == sorted(expected)
    with (work.parent / 'sites.tsv').open() as stream:
        records = {int(key): fields for key, *fields in csv.reader(stream, delimiter='\t')}
    cmd = ['llvm-symbolizer-18', '--output-style=JSON', '--inlines',
           '--obj=' + str(work / 'lowered.o')]
    locations = json.loads(subprocess.check_output(cmd + [hex(pos) for _, pos in offsets]))
    for (sec, pos), site, loc in zip(offsets, sites, locations, strict=True):
        assert sec == section and start <= pos < start + size and int(loc['Address'], 16) == pos
        frames = loc['Symbol']
        # Local block labels can hide the outer function name. Use the
        # enclosing ELF function above and keep every source coordinate.
        fields = []
        for i, frame in enumerate(frames):
            function = owner if i == len(frames) - 1 else frame['FunctionName']
            fields.extend([function, frame['FileName'], str(frame['Line']),
                           str(frame['Column']), str(frame['Discriminator'])])
        assert records[site] == fields, (site, fields, records[site])


def object_counts(work, variant):
    elf = ELF(work / (variant + '.o'), machine=247)
    native = sum(len(s.data) for s in elf.sections if s.name == '.bpf.native')
    slots = 0
    for section in elf.sections:
        if section.header[2] & 4:  # SHF_EXECINSTR includes local subprograms in .text
            assert len(section.data) % 8 == 0
            slots += len(section.data) // 8
    sites, offsets = [], []
    for index, section in enumerate(elf.sections):
        if section.header[1] != 9:  # SHT_REL
            continue
        code = elf.sections[section.header[7]]
        if not (code.header[2] & 4):
            continue
        for offset, info in elf.relocation_entries(index):
            if elf.symbol_name(elf.symbols[info >> 32]) == 'bpf_ebpfos_warn_once':
                assert info & 0xffffffff == 10 and code.data[offset] == 0x85  # R_BPF_64_32, CALL
                # In these fixtures, the only intervening instructions
                # between the site constant and the call are register moves.
                pos = offset - 8
                while pos >= 0 and code.data[pos] == 0xbf and code.data[pos + 1] & 15 != 1:
                    pos -= 8
                assert pos >= 0 and code.data[pos:pos + 4] == b'\xb4\x01\0\0'
                offsets.append((section.header[7], offset))
                sites.append(int.from_bytes(code.data[pos + 4:pos + 8], 'little'))
    requests = (work / 'requests.tsv').read_text().splitlines()
    assert slots and requests and bool(native) == (variant == 'original')
    expected = [int(row.split('\t')[0]) for row in requests] if variant == 'lowered' else []
    if work.name in LEAVES and variant == 'lowered':
        check_leaf_locations(work, elf, offsets, sites, expected)
    else:
        assert sites == expected
    return native, slots, len(sites)


def entry_pairs(boot):
    if boot != 'paired':
        yield CONTROL, 'original'
    if boot.startswith('omit-'):
        for name in LEAVES:
            yield name, 'lowered'
    else:
        for case in CASES:
            yield case, 'original'
            if case != SEGMENTS:
                yield case, 'lowered'


def compare(tree, out, files=None, *, boot='paired', grants=''):
    entries = boot != 'paired'
    files = files.copy() if files is not None else component_files(out)
    launch = ['set -e', 'export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1',
              '/bin/busybox mount -t bpf bpf /sys/fs/bpf',
              """ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }"""]
    if entries:
        launch += ['test "$(/bin/busybox cat /proc/sys/kernel/panic_on_warn)" = 0',
                   '/bin/busybox cat /sys/kernel/notes > /output/kernel.notes',
                   '/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf',
                   '/bin/busybox sleep 180 &', 'target=$!', 'echo "$target" > /output/target']
    for case, variant in entry_pairs(boot):
        label = case + '-' + variant
        files[label + '/component.json'] = out / case / 'component.json'
        files[label + '/version.o'] = out / case / (variant + '.o')
        prefix = '/output/' + label
        launch += ['rc=0', f'ebpfos publish /{label} --policy safe --library /libcomponent.so '
                   f'--scope pid --pid {"$target" if entries else "$$"} > {prefix}.out 2> {prefix}.err || rc=$?',
                   f'echo "$rc" > {prefix}.rc',
                   f'if [ "$rc" = 0 ]; then ebpfos rollback > {prefix}.rollback; fi',
                   f'if [ -d /{label}/verifier ]; then /bin/busybox mv /{label}/verifier {prefix}.logs; fi',
                   f'ebpfos list > {prefix}.list']
    if entries:
        launch += ['kill -0 "$target"', 'kill "$target"']
    guest(out / 'work', out, tree / 'inputs/native.bzImage', files, '\n'.join(launch), boot, kernel_args=grants,
          memory_mib=1024, retire_staging=True)


def entry_boots(out):
    requests = {}
    for case, spec in CASES.items():
        work = out / case
        object_counts(work, 'original')
        object_counts(work, 'lowered')
        with (work / 'requests.tsv').open() as f:
            requests[case] = [f"{spec['inputs'][0]}:{int(r[0])}" for r in csv.reader(f, delimiter='\t')]
    grants = [key for keys in requests.values() for key in keys]
    assert len(grants) == len(set(grants))
    yield 'default', '', requests
    option = 'ebpfos_safe_warn_once='
    yield 'granted', option + ','.join(grants), {}
    # Omit one site per independent entry. Other owners keep their grants
    # for the same sites, including the two TCP callers.
    for i in range(max(len(requests[name]) for name in LEAVES)):
        missing = {name: requests[name][i:i + 1] for name in LEAVES}
        omitted = {key for keys in missing.values() for key in keys}
        yield f'omit-{i}', option + ','.join(k for k in grants if k not in omitted), missing


def entry_result(raw, case, variant, missing, read):
    label = case + '-' + variant
    assert json.loads(read(label + '.list')) == []
    status = read(label + '.rc')
    owner = CONTROL if case == CONTROL else CASES[case]['inputs'][0]
    if case in (CONTROL, SEGMENTS) or (case in LEAVES and variant == 'lowered' and not missing.get(case)):
        assert status == '0', (label, read(label + '.err'))
        result = json.loads(read(label + '.out'))
        assert result['scope'] == 'pid' and result['pid'] == int(read('target'))
        assert result['policy'] == 'safe' and result['tier'] == 'verified'
        assert result['entry_tiers'] == {owner: 'verified'}
        assert json.loads(read(label + '.rollback'))['rolled_back'] == result['id']
        return 'verified'
    assert status == '1' and not (raw / (label + '.rollback.gz')).exists(), label
    error = read(label + '.err')
    if variant == 'original':
        assert 'load failed: -EINVAL' in error, error
        return 'native payload'
    assert 'load failed: -EACCES' in error, error
    log, = (raw / (label + '.logs')).glob('*/*.gz')
    details = gzip.open(log, 'rt').read().splitlines()
    if case in LEAVES:
        reason, = (line for line in details if line.startswith('warning site not granted for '))
        assert reason.removeprefix('warning site not granted for ') in missing[case], reason
        return reason
    if case in SCHEDULER_EDGES:
        edges = sorted(line.split('verified -> unverified: ')[1] for line in details
                       if 'verified -> unverified: ' in line)
        expected = SCHEDULER_EDGES[case]
        assert edges == sorted(expected), details
        return 'unverified callees ' + ' '.join(edges)
    reason = {'reno': 'unsatisfied argument contract for tcp_slow_start arg#0',
              'cubic': "invalid mem access 'trusted_ptr_or_null_'"}[case]
    assert any(reason in line for line in details), details
    return reason


def scheduler_bodies(work, variant='lowered'):
    """Compare by function, since the internal body moves to .text."""
    obj = ELF(work / (variant + '.o'), machine=247)
    assert not any(s.data for s in obj.sections if s.name == '.bpf.native')
    defined = {name for _, name, *_ in obj.functions()}
    bodies = {}
    for _, name, sec, start, size in obj.functions():
        assert name not in bodies and size and size % 8 == 0
        relocs = []
        for index, rel in enumerate(obj.sections):
            if rel.header[1] != 9 or rel.header[7] != sec:
                continue
            for pos, info in obj.relocation_entries(index):
                if not start <= pos < start + size:
                    continue
                symbol = obj.symbols[info >> 32]
                target = obj.symbol_name(symbol)
                if info & 0xffffffff == 10:  # R_BPF_64_32
                    assert bool(symbol[3]) == (target in defined), (name, target)
                relocs.append((pos - start, info & 0xffffffff, target))
        bodies[name] = obj.sections[sec].data[start:start + size], sorted(relocs)
    return bodies


# A list preserves repeated calls to the same symbol.
SCHEDULER_EDGES = {
    'clock': ['sched_clock_cpu', '_update_idle_rq_clock_pelt'],
    'with_idle': ['sched_clock_cpu'],
    'with_cpu': ['sched_clock', 'sched_clock', 'bpf_ebpfos_x86_rdtsc'],
    'with_clock': ['bpf_ebpfos_x86_rdtsc'],
    'fair': ['__dequeue_entity', '__update_load_avg_se', 'hrtick_start_fair', '__update_load_avg_cfs_rq'],
    'with_dequeue': ['__rb_erase_color', '__update_load_avg_se', 'hrtick_start_fair', '__update_load_avg_cfs_rq'],
    'with_erase': ['__update_load_avg_se', 'hrtick_start_fair', '__update_load_avg_cfs_rq'],
    'with_entity_avg': [SEGMENTS, '__do_trace_pelt_se_tp', 'hrtick_start_fair', '__update_load_avg_cfs_rq'],
    'with_segments': ['__do_trace_pelt_se_tp', 'hrtick_start_fair', '__update_load_avg_cfs_rq'],
    'with_cfs_avg': ['__do_trace_pelt_se_tp', 'hrtick_start_fair', '__SCT__tp_func_pelt_cfs_tp'],
    'with_tick': ['__do_trace_pelt_se_tp', '__SCT__tp_func_pelt_cfs_tp', '__resched_curr', 'hrtick_start'],
}


def scheduler_groups(name, tree):
    """Keep the entry fixed as each requested source definition is linked."""
    if name == 'fair':
        root = 'set_next_task_fair'
        steps = [('with_dequeue', '__dequeue_entity'), ('with_erase', '__rb_erase_color'),
                 ('with_entity_avg', '__update_load_avg_se'), ('with_segments', SEGMENTS),
                 ('with_cfs_avg', '__update_load_avg_cfs_rq'), ('with_tick', 'hrtick_start_fair')]
    elif name == 'clock':
        root = 'update_rq_clock'
        steps = [('with_idle', '_update_idle_rq_clock_pelt'), ('with_cpu', 'sched_clock_cpu'),
                 ('with_clock', 'sched_clock')]
    else:
        raise ValueError(name)
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    groups, inputs, members = {}, [], []
    for label, callee in [(name, root), *steps]:
        inputs.append(callee)
        # Some units supply private definitions with build-specific names.
        path = prepared / providers[callee][0] / 'load.bc'
        symbols = subprocess.check_output(['llvm-nm-18', '--defined-only', path], text=True)
        definitions = [row.split()[-1] for row in symbols.splitlines()
                       if len(row.split()) == 3 and row.split()[1] in ('T', 't')]
        assert callee in definitions
        members.extend(fn for fn in definitions if fn not in members)
        groups[label] = dict(inputs=inputs.copy(), members=members.copy())
    return groups


def pelt_values(tree, source, out, *, replay):
    """Run the same prepared calculation in a test context with explicit inputs."""
    from runtime.tests.fixtures.safety_policy import _fixture_includes
    from tests.toolchain import libbpf

    leaf = source / SEGMENTS
    body = source / (SEGMENTS + '.bc')
    obj = out / 'samples.o'
    inputs = out / 'samples.bin'
    periods = [*range(1, 2019), 2**32 - 1, 2**32, 2**63, 2**64 - 1]
    samples = list(product(periods, (1, 512, 1024), (0, 511, 1023)))
    data = b''.join(struct.pack('<QII', *row) for row in samples)
    if not replay:
        library = libbpf()
        includes = _fixture_includes(library)
        driver = out / 'check'
        slot, joined, inlined = (out / (name + '.bc') for name in ('input', 'linked', 'inlined'))
        run('cc', '-O2', '-Wall', '-Wextra', '-static', *includes, HERE / 'pelt.c',
            library, '-lelf', '-lz', '-lzstd', '-o', driver)
        run('clang-18', '-target', 'bpf', '-O2', '-g', '-fshort-wchar', *includes,
            '-emit-llvm', '-c', HERE / 'pelt.c', '-o', slot)
        run('llvm-link-18', '--only-needed', slot, body, '-o', joined)
        run('opt-18', '-passes=forceattrs,internalize,always-inline,globaldce,verify',
            f'-force-remove-attribute={SEGMENTS}:noinline', f'-force-attribute={SEGMENTS}:alwaysinline',
            '-internalize-public-api-list=contribution,LICENSE', joined, '-o', inlined)
        run(BIN / 'bpf-codegen', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj',
            '--koperation-bindings=' + str(leaf / 'ids.csv'), inlined, '-o', obj)
        inputs.write_bytes(data)
    assert inputs.read_bytes() == data
    header = Path('kernel/kernel/sched/sched-pelt.h').read_text()
    table = [int(v, 16) for v in re.findall(r'0x[0-9a-fA-F]+', header)]
    assert len(table) == 32 and '#define LOAD_AVG_PERIOD 32' in header
    maximum = int(re.search(r'#define LOAD_AVG_MAX (\d+)', header).group(1))
    standalone = scheduler_bodies(leaf, 'original')
    assert set(standalone) == {SEGMENTS}
    assert standalone[SEGMENTS] == scheduler_bodies(source / 'with_segments')[SEGMENTS]
    for path in (leaf / 'original.o', source / 'with_segments/lowered.o', obj):
        elf = ELF(path, machine=247)
        assert not any(s.data for s in elf.sections if s.name == '.bpf.native')
        constants, = (s.data for s in elf.sections if s.name == '.rodata')
        assert constants == struct.pack('<32I', *table)
    assert [f[1] for f in elf.functions()] == ['contribution']
    if not replay:
        guest(out / 'work', out, tree / 'inputs/native.bzImage',
              {'samples.o': obj, 'inputs': inputs, 'check': driver},
              'set -e\n/bin/busybox cat /sys/kernel/notes > /output/kernel.notes\n'
              '/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf\n'
              '/check < /inputs > /output/results.csv 2> /output/check.log\n',
              'values', retire_staging=True)
    raw = out / 'values'
    sections = ELF(tree / 'inputs/native.vmlinux').sections
    check_image(raw, sections)
    assert gzip.open(raw / 'launch.rc.gz', 'rt').read().strip() == '0'
    log = gzip.open(raw / 'kernel.log.gz', 'rt').read()
    assert not any(m in log for m in ('BUG:', 'Oops:', 'WARNING:', 'Kernel panic'))

    def decay(x, p):
        return 0 if p > 2016 else ((x >> (p // 32)) * table[p % 32]) >> 32

    with gzip.open(raw / 'results.csv.gz', 'rt') as stream:
        for (n, a, b), row in zip(samples, csv.reader(stream), strict=True):
            expected = decay(a, n) + maximum - decay(maximum, n) - 1024 + b
            assert tuple(map(int, row)) == (n, a, b, expected), (row, expected)
    print('PELT samples', len(samples))


def scheduler(tree, out, *, replay):
    for name in ('clock', 'fair'):
        groups = scheduler_groups(name, tree)
        CASES.clear()
        CASES.update(groups)
        if name == 'fair':
            CASES[SEGMENTS] = dict(inputs=[SEGMENTS], members=[SEGMENTS])
        work = out / name
        if not replay:
            work.mkdir(parents=True)
            build(tree, work, toolchain.path('native-component'), entries=True)
        previous, grants = {}, []
        for label, spec in groups.items():
            folder = work / label
            assert json.loads((folder / 'component.json').read_text()) == dict(
                id=label, members=spec['members'], entry_points=spec['inputs'][:1])
            assert object_counts(folder, 'original')[0] > 0
            current = scheduler_bodies(folder)
            assert current.keys() == set(spec['members']), (label, current.keys())
            for fn, body in previous.items():
                assert current[fn] == body, (label, fn)
            previous = current
            requests = list(csv.reader((folder / 'requests.tsv').read_text().splitlines(), delimiter='\t'))
            assert sum(target == 'bpf_ebpfos_warn_once' for _, relocs in current.values()
                       for _, _, target in relocs) == len(requests) > 0
            for site, owner, _, _ in requests:
                assert owner in current
                grants.append(f"{spec['inputs'][0]}:{int(site)}")
        args = 'ebpfos_safe_warn_once=' + ','.join(dict.fromkeys(grants))
        check_entries(tree, work, replay=replay, boots=[('scheduler', args, {})])

    pelt_values(tree, out / 'fair', out, replay=replay)


def clock_pair(tree, out, *, replay):
    """Hold the entry and policy fixed while supplying one real callee."""
    idle = '_update_idle_rq_clock_pelt'
    entry = CASES['clock']['inputs'][0]
    CASES.clear()
    for label, names in [('clock', [entry]), (idle, [idle]), ('with_idle', [entry, idle])]:
        CASES[label] = dict(inputs=names, members=names)
    if not replay:
        out.mkdir()
        build(tree, out, toolchain.path('native-component'), entries=True)
    sites = {}
    for case in CASES:
        work = out / case
        with (work / 'requests.tsv').open() as stream:
            sites[case] = [(int(n), owner) for n, owner, _, _ in csv.reader(stream, delimiter='\t')]
        assert object_counts(work, 'original')[0] > 0
        if case != 'with_idle':
            assert object_counts(work, 'lowered')[0] == 0
    assert len(sites['clock']) == 1 and sites['clock'][0][1] == entry
    assert len(sites[idle]) == 3 and all(owner == idle for _, owner in sites[idle])
    assert sites['with_idle'] == sites['clock'] + sites[idle]
    caller = scheduler_bodies(out / 'clock')
    callee = scheduler_bodies(out / idle)
    assert set(caller) == {entry} and set(callee) == {idle}
    assert sum(target == idle for _, _, target in caller[entry][1]) == 1
    assert scheduler_bodies(out / 'with_idle') == {**caller, **callee}
    keys = [f'{entry}:{n}' for n, _ in sites['with_idle']]
    keys.extend(f'{idle}:{n}' for n, _ in sites[idle])
    args = 'ebpfos_safe_warn_once=' + ','.join(keys)
    check_entries(tree, out, replay=replay, boots=[('linked', args, {})])


def check_image(raw, sections):
    for name, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        assert expected and gzip.open(raw / (name + '.gz'), 'rb').read() == expected


def check_entries(tree, out, *, replay=False, boots=None):
    sections = ELF(tree / 'inputs/native.vmlinux').sections
    files = None if replay else component_files(out)
    for boot, args, missing in (entry_boots(out) if boots is None else boots):
        if not replay:
            compare(tree, out, files, boot=boot, grants=args)
        raw = out / boot

        def read(name):
            return gzip.open(raw / (name + '.gz'), 'rt').read().strip()

        assert read('launch.rc') == '0'
        check_image(raw, sections)
        assert [a for a in read('cmdline').split() if a.startswith('ebpfos_safe_warn_once=')] == args.split()
        assert not any(m in read('kernel.log') for m in ('WARNING:', 'BUG:', 'Oops:', 'Kernel panic'))
        for case, variant in entry_pairs(boot):
            verdict = entry_result(raw, case, variant, missing, read)
            print(boot, case, variant, verdict, sep='\t')


def measurements(out):
    def read(name):
        return gzip.open(out / 'paired' / (name + '.gz'), 'rt').read().strip()

    assert read('launch.rc') == '0'
    for case, variant in product(CASES, ('original', 'lowered')):
        label = case + '-' + variant
        counts = object_counts(out / case, variant)
        assert json.loads(read(label + '.list')) == []
        if read(label + '.rc') == '0':
            result = json.loads(read(label + '.out'))
            assert result['policy'] == 'safe' and result['tier'] == 'verified'
            assert result['entry_tiers'] == {CASES[case]['inputs'][0]: 'verified'}
            assert json.loads(read(label + '.rollback'))['rolled_back'] == result['id']
            yield case, variant, *counts, 1, 'verified'
        else:
            assert read(label + '.rc') == '1'
            error = read(label + '.err')
            for log in (out / 'paired' / (label + '.logs')).glob('*/*.gz'):
                error += gzip.open(log, 'rt').read()
            expected = ('cannot find address for kernel function bpf_ebpfos_warn_once'
                        if variant == 'lowered' else 'load failed: -EINVAL')
            assert expected in error, (label, error)
            yield case, variant, *counts, 0, expected


if __name__ == '__main__':
    if sys.argv[1] in ('--scheduler', '--replay-scheduler'):
        tree, out = (Path(arg).resolve() for arg in sys.argv[2:])
        scheduler(tree, out, replay=sys.argv[1] == '--replay-scheduler')
    elif sys.argv[1] in ('--clock-pair', '--replay-clock-pair'):
        tree, out = (Path(arg).resolve() for arg in sys.argv[2:])
        clock_pair(tree, out, replay=sys.argv[1] == '--replay-clock-pair')
    elif sys.argv[1] in ('--entries', '--replay-entries'):
        for name in LEAVES:
            CASES[name] = dict(inputs=[name], members=[name])
        tree, out = (Path(arg).resolve() for arg in sys.argv[2:])
        replay = sys.argv[1] == '--replay-entries'
        if not replay:
            out.mkdir()
            packager = toolchain.path('native-component')
            build(tree, out, packager, entries=True)
            check_refusals(out, packager)
        check_entries(tree, out, replay=replay)
    elif sys.argv[1] == '--report':
        _, _, job, output = sys.argv
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(['case', 'variant', 'native_bytes', 'instruction_slots', 'warning_calls',
                         'published', 'first_diagnostic', 'job'])
        for row in measurements(Path(output)):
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
