"""Collect paired admission records and run explicit positive controls separately."""
import csv
import errno
import gzip
import io
import json
import os
import struct
import subprocess
from pathlib import Path

from runtime.link.component_version import build_library
from runtime.tests.fixtures.asmjit import make_records
from tests.toolchain import ROOT, libbpf
from tools.eval.workloads.applications import python_runtime_files, runtime_dependencies
from tools.kvm_guest import guest
from tools.common import run_logged


def _fixture_includes(library):
    # bpf_helpers.h includes the bpf_helper_defs.h that the libbpf build
    # generates next to the archive; a fresh kernel checkout has none.
    return ['-I'+str(library.parent), '-I'+str(library.parent.parent/'uapi'),
            '-I'+str(ROOT/'kernel/tools/lib'),
            '-I'+str(ROOT/'kernel/tools/include/uapi'),
            '-I'+str(ROOT/'kernel/include/uapi'),
            '-I/usr/include/x86_64-linux-gnu']


def build_driver(tmp_path, run):
    library = libbpf()
    includes = _fixture_includes(library)
    driver = tmp_path/'driver'
    run(['cc', '-O2', '-static', *includes, ROOT/'runtime/tests/native_call_check.c',
         library, '-lelf', '-lz', '-lzstd', '-o', driver])
    return driver, includes


def read_tag(path, hook):
    """Match the sole word load to its source coordinate."""
    from tools.aot.elf import ELF, btf_extensions

    sections = {s.name: s.data for s in ELF(path, machine=247).sections}
    ext = btf_extensions(sections['.BTF.ext'], sections['.BTF'])
    (_, filename, _, coordinate), = [
        record for kind, section, records in ext
        if kind == 'line' and section == hook.encode().hex()
        for record in records if sections[hook][record[0]] == 0x61]
    return f'source:unchecked:{bytes.fromhex(filename).decode()}|{coordinate}'


def build_fixtures(tmp_path, run, cases):
    driver, includes = build_driver(tmp_path, run)
    files = {'driver': driver}
    # Compile the annotated control after its reference object.
    sources = {'parent_read_tagged': ('parent_read.o', 'kprobe/finish_task_switch'),
               'optional_tagged': ('optional.o', '.text'),
               'task_tagged': ('task.o', '.text')}
    for name in sorted(cases, key=lambda key: key in sources):
        case, _, _ = cases[name]
        flags = []
        if name in sources:
            reference, section = sources[name]
            tag = read_tag(files[reference], section)
            flags.append('-DREAD_TAG=' + json.dumps(tag))
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks',
             *includes, f'-DCASE={case}', *flags, '-c', ROOT/'runtime/tests/safety_policy_entry.c',
             '-o', obj])
        files[obj.name] = obj

        if name == 'native_record':
            # Same instructions as the admitted pair, plus an unreferenced
            # record from the existing native-sequence fixture.
            make_records(tmp_path)
            run(['llvm-objcopy-18', '--add-section', f'.bpf.native={tmp_path}/2.records', obj])
    return files, includes


def component_files(tmp_path):
    """Stage the publication command and its library for policy tests."""
    files = {'libcomponent.so': build_library(tmp_path/'library')}
    files.update(runtime_dependencies(files, ()))
    files.update(python_runtime_files())
    for path in ('runtime/cli.py', 'runtime/link/component_version.py',
                 'tools/toolchain/__init__.py', 'tools/common.py'):
        files[path] = ROOT/path
    return files


def ordinary_entries(tmp_path, files, entries):
    """Publish and roll back each ordinary entry under both policies."""
    files.update(component_files(tmp_path))
    setup = """/bin/busybox mount -t bpf bpf /sys/fs/bpf
ebpfos() { /usr/bin/python3.12 -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }
"""
    for name, obj in entries.items():
        catalog = tmp_path / f'{name}.json'
        catalog.write_text(json.dumps(dict(id=name, members=[name], entry_points=[name])))
        files[f'{name}/component.json'] = catalog
        files[f'{name}/version.o'] = obj
        for policy in ('safe', 'livepatch'):
            out = f'/output/{name}-{policy}'
            setup += f"""rc=0
ebpfos publish /{name} --policy {policy} --library /libcomponent.so --scope pid --pid $$ > {out}.out 2> {out}.err || rc=$?
echo "$rc" > {out}.rc
if [ "$rc" = 0 ]; then ebpfos rollback > {out}.rollback; fi
/bin/busybox mv /{name}/verifier {out}-logs
"""
    return setup + 'ebpfos list > /output/remaining.json\n'


def check_publications(raw, cases):
    def read(name):
        return gzip.decompress((raw / (name + '.gz')).read_bytes())

    assert json.loads(read('remaining.json')) == []
    for name, case in cases.items():
        for policy in ('safe', 'livepatch'):
            prefix = f'{name}-{policy}'
            rc = int(read(prefix + '.rc'))
            if policy in case:
                assert rc == 1, (prefix, rc)
                log, = (raw / (prefix + '-logs')).glob('*/0.gz')
                assert case[policy] in gzip.decompress(log.read_bytes()).decode(), prefix
            else:
                assert rc == 0, (prefix, read(prefix + '.err'))
                pub = json.loads(read(prefix + '.out'))
                assert pub['policy'] == policy and pub['entry_tiers'] == {name: 'verified'}
                assert pub['tier'] == 'verified' and pub['scope'] == 'pid'
                assert json.loads(read(prefix + '.rollback'))['rolled_back'] == pub['id']


def check_prepared_entries(request, tmp_path, tree, label, cases, *, required_operation=None):
    """Build ordinary entries and check both policies on the matching guest kernel."""
    from tools import toolchain
    from tools.aot.elf import ELF

    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results') / f'{label}-publication'
    output.mkdir(parents=True, exist_ok=True)
    census = toolchain.path('census-unit')
    plugin = toolchain.path('btf-types.so')
    codegen = toolchain.path('bpf-codegen')
    entries = {}
    for name in cases:
        unit = providers[name][0]
        work = tmp_path / name
        work.mkdir()
        typed, body = work / 'typed.bc', work / 'body.bc'
        subprocess.run([census, '--type-btf', native, prepared / unit / 'load.bc', name, typed],
                       check=True)
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                        '-passes=ebpfos-btf-native-object-descriptions,verify', typed, '-o', body],
                       env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)), check=True)
        subprocess.run([census, '--bindings', body, name, work / 'bindings.tsv'], check=True)
        with (work / 'bindings.tsv').open() as src, (work / 'ids.csv').open('w') as dst:
            subprocess.run([tree / 'compiler/koperation-ids', native], stdin=src, stdout=dst,
                           check=True)
        obj = work / 'version.o'
        subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                        '--koperation-bindings=' + str(work / 'ids.csv'), '--aot-pool-namespace=' + unit,
                        '--source-invariants', body, '-o', obj], check=True)
        sections = ELF(obj, machine=247).sections
        assert not any(s.data for s in sections if s.name == '.bpf.native')
        code, = (s.data for s in sections if s.name == 'component/' + name)
        assert code and len(code) % 8 == 0, name
        if required_operation is not None:
            assert (0x85, 0x40, 0, required_operation) in struct.iter_unpack('<BBhi', code), name
        entries[name] = obj

    files = {}
    launch = """set -e
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
""" + ordinary_entries(tmp_path, files, entries)
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, label,
          memory_mib=1024, retire_staging=True)
    raw = output / label
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
    sections = ELF(native).sections
    for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (filename + '.gz')) as stream:
            assert expected and stream.read() == expected
    check_publications(raw, cases)


def profile_inputs(request, directory):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output = output/directory
    output.mkdir(parents=True, exist_ok=True)
    return image, output, _record_commands(output/'commands.json')


def _record_commands(record):
    commands = []

    def run(argv):
        result = run_logged(argv, check=False, newline='\n', commands=commands,
                            record=record, record_output=True, text=True)
        assert result.returncode == 0, commands[-1]

    return run


def result_declarations(obj):
    """Keep the function identity and multiplicity of each return declaration."""
    from tools.aot.elf import btf_types

    types = btf_types(obj)
    actual = []
    for tag in types.values():
        if tag['kind'] != 17 or not tag['name'].startswith('ret:'):
            continue
        target = types[tag['target']]
        # A function declaration has component index -1. Keep duplicate tags.
        assert target['kind'] == 12 and tag['payload'] == b'\xff' * 4, (obj.name, tag)
        actual.append((target['name'], tag['name']))
    return actual


def loop_declarations(obj):
    """Keep every loop tag and require attachment to a whole function."""
    from tools.aot.elf import btf_types
    from tools.eval.whole_image.subprograms import source_name

    types = btf_types(obj)
    tags = []
    for tag in types.values():
        if tag['kind'] != 17 or not tag['name'].startswith('loop:'):
            continue
        target = types[tag['target']]
        assert target['kind'] == 12 and tag['payload'] == b'\xff' * 4, (obj, tag)
        tags.append((source_name(target['name']), tag['name']))
    return sorted(tags)


def check_loop_progress(row, log, *, bounded, progress):
    """Check both the verdict and the use of a protocol progress assumption."""
    rejected = not bounded and not progress
    expected = ('0', '-22') if rejected else ('1', '0')
    assert (row['loaded'], row['error']) == expected, (row, log[-800:])
    assert ('infinite loop detected' in log) == rejected, (row, log[-800:])
    assert ('kernel protocol loop state covered' in log) == progress, (row, log[-800:])
    assert ('relies on verifier option E;' in log) == progress, (row, log[-800:])


def check_inode_argument(log, callee, *, nullable):
    """Follow the acquired inode through the last call in the verification trace."""
    # The earlier liveness dump also contains call instructions.
    trace = log.split('\n0: ', 1)[-1]
    call = f'call {callee}#'
    assert trace.count(call) == 1 + (callee == 'igrab'), trace[-1200:]
    before, _, after = trace.rpartition(call)
    _, acquired, result = before.partition('call igrab#')
    assert acquired and 'R0=untrusted_ptr_or_null_inode(' in result, trace[-1200:]
    kind = 'untrusted_ptr_or_null_inode' if nullable else 'untrusted_ptr_inode'
    assert f'R1={kind}(' in result, trace[-1200:]
    return after


def contract_modes(request, tmp_path, directory, objects):
    """Load the same objects twice, varying only the component flag."""
    image, output, run = profile_inputs(request, directory)
    driver, _ = build_driver(tmp_path, run)
    files = {**objects, 'driver': driver}
    names = [name.removesuffix('.o') for name in objects]
    for label, component in [('loads', True), ('ordinary', False)]:
        yield load_objects(tmp_path, image, output, files, names, label, component=component)


def build_contract_objects(tmp_path_factory, pytestconfig, directory, source, cases):
    work = tmp_path_factory.mktemp(directory)
    # Module fixtures compile before the guest driver is built. Keep a separate
    # record so a failed compile survives even when the guest never starts.
    results = pytestconfig.getoption('--guest-results')
    output = results/directory if results else work
    output.mkdir(parents=True, exist_ok=True)
    run = _record_commands(output/'objects.json')
    includes = _fixture_includes(libbpf())
    files = {}
    for name, (defines, *_) in cases.items():
        obj = work/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes,
             *['-D'+flag for flag in defines], '-c', ROOT/'runtime/tests'/source, '-o', obj])
        files[obj.name] = obj
    return files


def run_contracts(request, tmp_path, directory, objects, cases, *, sleepable,
                  livepatch_refusals=None, setup=''):
    image, output, run = profile_inputs(request, directory)
    driver, _ = build_driver(tmp_path, run)
    groups = [('', ' --sleepable' if sleepable else '', list(cases))]
    profiles = _load_profiles(tmp_path, image, output, {**objects, 'driver': driver},
                              groups, 'loads', trusted_control=False, setup=setup)
    for policy, records in profiles.items():
        for name, (row, log) in records.items():
            reason = cases[name][1] if policy == 'safe' else (livepatch_refusals or {}).get(name)
            reject = reason is not None
            assert row['loaded'] == ('0' if reject else '1'), (policy, name, row, log[-1200:])
            if reject:
                assert int(row['error']) < 0 and reason in log, (name, row, log[-1200:])
            else:
                assert row['error'] == '0', row
    return profiles


def run_profiles(tmp_path, image, output, files, cases):
    names = list(cases)
    # The lock and RCU fixtures use sleepable syscall entries.
    sleepables = [name for name, (case, _, _) in cases.items()
                  if 1 <= case <= 6 or 12 <= case <= 17 or case in (53, 56)]
    plains = [name for name in names if name not in sleepables]
    groups = [('-plain', '', plains), ('-sleep', ' --sleepable', sleepables)]
    if 'native_record' in cases:
        # Both paths use the same object. Only the explicit clone supplies
        # the unused record to the kernel.
        files = {**files, '2.records': tmp_path/'2.records',
                 'native_explicit.o': files['native_record.o']}
        cases = {**cases, 'native_explicit': (2, '0', '1')}
        groups.append(('-explicit', ' --sleepable --explicit-record', ['native_explicit']))
    profiles = _load_profiles(tmp_path, image, output, files, groups, 'profiles',
                              trusted_control='b2_pair' in cases)
    for policy, records in profiles.items():
        results = {}
        for name, (row, _) in records.items():
            _, safe, livepatch = cases[name]
            expected = safe if policy == 'safe' else livepatch
            assert row['loaded'] == expected, (policy, name, row)
            if expected == '1':
                assert row['error'] == '0', row
            elif name == 'native_explicit':
                assert int(row['error']) == -errno.EINVAL, row
            else:
                assert int(row['error']) < 0, row
            results[name] = row['loaded']
        (output/f'{policy}-results.json').write_text(json.dumps(results, indent=2)+'\n')
    return {policy: {name: log for name, (_, log) in records.items()}
            for policy, records in profiles.items()}


def _load_profiles(tmp_path, image, output, files, groups, label, *, trusted_control, setup=''):
    launch = 'set -e\n' + setup
    for policy, flag in (('safe', '--safe'), ('livepatch', '')):
        for suffix, extra, group_names in groups:
            arguments = ' '.join('/'+name+'.o' for name in group_names)
            launch += (f'/driver {flag}{extra} {arguments} > /output/{policy}{suffix}.csv'
                       f' 2> /output/{policy}{suffix}.log\n'
                       f'echo $? > /output/{policy}{suffix}.rc\n')
            for index, name in enumerate(group_names):
                launch += (f'mv /output/control-{index}.verifier'
                           f' /output/{policy}-{name}.verifier\n')
    if trusted_control:
        # The control and the trusted request differ only in tier.
        launch += ('/driver --safe --sleepable --trusted /b2_pair.o > /output/safe-trusted.csv'
                   ' 2> /output/safe-trusted.log\n'
                   'echo $? > /output/safe-trusted.rc\n')
    guest(tmp_path/'guest', output, Path(image).resolve(), files, launch, label,
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0'

    def rows(prefix, expected):
        assert read(prefix+'.rc').strip() == '0', read(prefix+'.log')
        data = list(csv.DictReader(io.StringIO(read(prefix+'.csv'))))
        assert [r['object'] for r in data] == [f'/{n}.o' for n in expected], data
        assert all(r['runs'] == '0' for r in data), data
        return data

    if trusted_control:
        trusted, = rows('safe-trusted', ['b2_pair'])
        assert trusted['loaded'] == '0' and int(trusted['error']) == -errno.EINVAL, trusted
    profiles = {}
    for policy in ('safe', 'livepatch'):
        records = {}
        for suffix, _, members in groups:
            data = rows(policy + suffix, members)
            for name, row in zip(members, data, strict=True):
                records[name] = (row, read(f'{policy}-{name}.verifier'))
        profiles[policy] = records
    return profiles


def load_objects(tmp_path, image, output, files, names, label, *, component):
    '''Load only the selected objects under both policies, without executing them.'''
    selected = {f'{name}.o': files[f'{name}.o'] for name in names}
    selected['driver'] = files['driver']
    groups = [('', '' if component else ' --plain', list(names))]
    return _load_profiles(tmp_path/label, image, output, selected, groups, label,
                          trusted_control=False)


def check_readonly_arguments(tmp_path, output, image, files, positive, refusals, *,
                             livepatch=(), plain_only=(), load_only=None):
    """Check each compiled case under both policies before running the native controls."""
    load_only = load_only or {}
    assert positive.keys().isdisjoint(refusals)
    assert load_only.keys().isdisjoint(positive.keys() | refusals.keys())
    cases = {f'case-{i}': i for i in [*positive, *refusals, *load_only]}
    assert set(cases) == {name[:-2] for name in files if name.startswith('case-')}
    driver, _ = build_driver(tmp_path, _record_commands(output/'driver.json'))
    inputs = dict(files, driver=driver)
    for mode in ('plain', 'component'):
        profiles = load_objects(tmp_path, image, output, inputs, cases, mode,
                                component=mode == 'component')
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                case = cases[name]
                reject = (case in refusals if policy == 'safe' else
                          case in livepatch or (mode == 'plain' and case in plain_only))
                detail = (mode, policy, name, row, log[-1200:])
                if not reject:
                    assert row['loaded'] == '1' and row['error'] == '0', detail
                    if case in load_only:
                        load_only[case](log)
                    continue
                code, *messages = refusals[case]
                assert row['loaded'] == '0' and int(row['error']) == code, detail
                for message in messages:
                    assert any(line.endswith(message) for line in log.splitlines()), detail

    results = {f'case-{i}': value for i, value in positive.items()}
    check_readonly_execution(tmp_path, output, image, inputs, results)


def readonly_result_cases():
    """Expected read-only verdicts for paired and default program loads."""
    storage = 'safe policy: read-only result requires stable read-only storage'
    write = 'cannot write into rdonly_mem'
    short = 'mem_size=4 off=4 size=1'
    end = 'mem_size=17 off=17 size=1'
    scalar = "invalid mem access 'scalar'"
    # Indexed by CASE. Columns are safe (both modes), plain livepatch,
    # component livepatch. None means that the load must succeed.
    ok = (None, None, None)
    readonly = (write, write, None)
    unstable = (storage, None, None)
    return {
        'readonly_result': [
            ok, (short, short, short), readonly,
            ('value_size=12 off=0 size=64', None, None),
            unstable, unstable, unstable,
            ('safe policy: invalid read-only result size', None, None),
            ('safe policy: conflicting read-only result contract', None, None),
            (scalar, scalar, scalar), ok, unstable, unstable,
        ],
        'readonly_native': [
            ok, ok, (end, end, end), readonly,
            ('mem_size=17 off=0 size=18', None, None), unstable, unstable, ok,
            ('safe policy: invalid scalar result span off=0 size=1', None, None),
            ('safe policy: invalid scalar result span off=0 size=17', None, None),
        ],
        'readonly_chain': [
            ok, ok, unstable, unstable, ('mem_size=4 off=0 size=5', None, None), readonly,
        ],
    }


def check_default_results(directory, group, cases):
    """Match load-only controls against the plain livepatch column."""
    expected = readonly_result_cases()[group]
    with gzip.open(directory / 'negative.csv.gz', 'rt') as stream:
        rows = list(csv.DictReader(stream))
    for index, (case, row) in enumerate(zip(cases, rows, strict=True)):
        assert row['case'] == f'/case-{case}.o' and 'run_error' not in row, row
        _, plain, _ = expected[case]
        if plain is None:
            assert row['loaded'] == '1' and row['error'] == '0', row
        else:
            log = gzip.decompress((directory / f'control-{index}.verifier.gz').read_bytes()).decode()
            assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, row
            assert any(line.endswith(plain) for line in log.splitlines()), (row, log[-1200:])


def check_readonly_execution(tmp_path, output, image, files, results):
    # An accepted load alone must never select a program for execution.
    objects = [f'{name}.o' for name in results]
    inputs = {name: files[name] for name in ['driver', *objects]}
    args = ' '.join('/' + obj for obj in objects)
    profiles = {'safe': '--safe', 'livepatch': '',
                'safe-plain': '--safe --plain', 'livepatch-plain': '--plain'}
    launch = 'set -e\n'
    for label, flags in profiles.items():
        launch += (f'/driver {flags} --execute --iterations 1 {args}'
                   f' > /output/{label}.csv 2> /output/{label}.log\n')
        for index, name in enumerate(results):
            launch += (f'mv /output/run-{index}.csv /output/{label}-{name}.csv\n'
                       f'mv /output/control-{index}.verifier /output/{label}-{name}.verifier\n')
    guest(tmp_path/'execution', output, Path(image).resolve(), inputs, launch, 'execution',
          memory_mib=2048, timeout_seconds=240, retire_staging=True)

    def read(name):
        return gzip.decompress((output/'execution'/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0', read('kernel.log')[-2000:]
    for label in profiles:
        rows = list(csv.DictReader(io.StringIO(read(label+'.csv'))))
        for row, (name, value) in zip(rows, results.items(), strict=True):
            assert row == {'object': f'/{name}.o', 'loaded': '1', 'error': '0', 'runs': '1'}, row
            values = list(csv.DictReader(io.StringIO(read(f'{label}-{name}.csv'))))
            if isinstance(value, range):
                assert len(values) == 1 and values[0]['input'] == '0', (label, name, values)
                assert int(values[0]['result']) in value, (label, name, values)
            else:
                assert values == [{'input': '0', 'result': str(value)}], (label, name, values)
