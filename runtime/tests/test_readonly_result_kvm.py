"""Checked buffer results retain bounds, read-only rights and stable storage."""
from tools import toolchain
import csv
import errno
import gzip
import io
from pathlib import Path

import pytest
from runtime.tests.fixtures.safety_policy import build_driver, load_profiles, profile_inputs
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.aot.elf import btf_types
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_readonly_result(request,tmp_path, *, baseline=None):
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output=output/'readonly-result';output.mkdir(parents=True,exist_ok=True)
    library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'loader'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'loader':loader}
    source=output/'source.c'
    source.write_bytes((ROOT/'runtime/measure/readonly_result.bpf.c').read_bytes())
    generator=toolchain.path('test-whole_kernel-bpf_codegen')
    for case in range(13):
        bc=tmp_path/f'case-{case}.bc';obj=tmp_path/f'case-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', source, '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged([generator, bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
        tags=[t['name'] for t in btf_types(obj).values() if t['kind']==17 and t['name'].startswith('ret:ro_mem:')]
        assert (not tags) if case in (9,10) else tags and (case>2 or tags==['ret:ro_mem:4']),tags
    arms=[('baseline',Path(baseline),False)] if baseline else []
    arms.append(('candidate',image,True))
    for label,kernel,accepted in arms:
        selected=range(13) if accepted else range(1)
        launch='/loader '+('--execute ' if accepted else '')+'/case-0.o > /output/results.csv 2> /output/loader.log\n'
        if accepted:
            launch+='mv /output/control-0.verifier /output/positive.verifier\n'
            launch+='/loader '+' '.join(f'/case-{case}.o' for case in range(1,13))+' > /output/negative.csv 2> /output/negative.log\n'

        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        if accepted:
            rows+=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'negative.csv.gz').read_bytes()).decode())))
        assert len(rows)==len(selected)
        for case,row in zip(selected,rows):
            assert (row['loaded']=='1')==(accepted and case==0),row
            if accepted and case==0:
                assert row['run_error']=='0' and row['return_value']=='21',row

        if accepted:
            expected={3:'invalid access to map value',4:'read-only result requires stable unmanaged array storage',
                      5:'read-only result requires stable unmanaged array storage',
                      6:'read-only result requires stable unmanaged array storage',
                      11:'read-only result requires stable unmanaged array storage',12:'read from map forbidden'}
            for case,message in expected.items():
                log=gzip.decompress((output/label/f'control-{case-1}.verifier.gz').read_bytes()).decode()
                assert message in log,(case,log[-2000:])


@pytest.mark.guest
def test_argument_results(request,tmp_path, *, generator=None, baseline=None):
    """Exact input-relative results preserve caller bounds and provenance."""
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')/'argument-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'loader'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'loader':loader}
    if not generator:pytest.skip('production native-ABI backend required (generator argument)')
    positive={13:2,22:2,23:7,24:7,25:2};negative=[14,15,16,17,18,19,21]
    for case in [*positive,*negative]:
        before=tmp_path/f'before-{case}.bc'
        bc=tmp_path/f'argument-{case}.bc';obj=tmp_path/f'argument-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', before], commands=commands, record=output / 'build.json', record_output=True, text=True)
        # Preserve real calls and both input identities; IPO must not
        # specialize away a wrong-origin negative.
        run_logged(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged([generator, bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
        tags=[t['name']for t in btf_types(obj).values()if t['kind']==17]
        assert any(tag.startswith('ret:arg:')for tag in tags),(case,tags)
    arms=[('baseline',Path(baseline),False)]if baseline else[]
    arms.append(('candidate',image,True))
    for label,kernel,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/argument-{case}.o'for case in positive)+' > /output/positive.csv 2> /output/positive.log\n'
        launch+='mkdir /output/positive-verifiers; mv /output/control-*.verifier /output/positive-verifiers/\n'
        launch+='/loader '+' '.join(f'/argument-{case}.o'for case in negative)+' > /output/negative.csv 2> /output/negative.log\n'
        guest(tmp_path/label,output,kernel.resolve(),files,launch,label,
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()
        positives=list(csv.DictReader(io.StringIO(read('positive.csv'))))
        negatives=list(csv.DictReader(io.StringIO(read('negative.csv'))))
        assert len(positives)==len(positive) and len(negatives)==len(negative),(positives,negatives)
        assert all((row['loaded']=='1')==accepted for row in positives),positives
        assert all(row['loaded']=='0'for row in negatives),negatives
        if accepted:
            assert [row['run_error']for row in positives]==['0']*len(positive),positives
            assert [row['return_value']for row in positives]==list(map(str,positive.values())),positives
            for i in (1,6):
                assert 'result must retain its declared input pointer and offset'in read(f'control-{i}.verifier')


@pytest.mark.guest
def test_boolean_results(request,tmp_path, *, candidate=None, baseline=None):
    # Materialize the logical bit without granting a BTF byte-value range.
    output=request.config.getoption('--guest-results')/'boolean-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    if not candidate:pytest.skip('production native-ABI backend required (candidate argument)')
    arms=([('baseline',baseline,True)]if baseline else[])+[('candidate',candidate,True)]
    loader=tmp_path/'loader'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'loader':loader}
    for case in (26,27):
        source=tmp_path/f'boolean-{case}.bc';bc=tmp_path/f'prepared-{case}.bc'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', source], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', source, '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        for label,generator,_ in arms:
            obj=tmp_path/f'{label}-{case}.o';run_logged([generator, bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
    for label,_,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/{label}-{case}.o'for case in (26,27))+' > /output/results.csv 2> /output/loader.log\n'
        guest(tmp_path/label,output,request.config.getoption('--kernel-image').resolve(),
              files,launch,label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def read(name):
            return gzip.decompress((output/label/(name+'.gz')).read_bytes()).decode()
        rows=list(csv.DictReader(io.StringIO(read('results.csv'))))
        assert len(rows)==2 and all((row['loaded']=='1')==accepted for row in rows),rows
        if accepted:
            assert [row['return_value']for row in rows]==['0','1'],rows
            assert all(row['run_error']=='0'for row in rows),rows


@pytest.mark.guest
def test_nullable_argument_results(request,tmp_path, *, generator=None, baseline=None):
    """Exercise nullable results and the verifier's remaining memory refusals."""
    output=request.config.getoption('--guest-results')/'nullable-argument-results'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(library.parent),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I/usr/include/x86_64-linux-gnu']
    if generator is None:
        generator=toolchain.path('test-whole_kernel-bpf_codegen')
    loader=tmp_path/'loader'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/measure/owned_scalar_load.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands=commands, record=output / 'build.json', record_output=True, text=True)
    # NORULE removed the origin/annotation refusals exercised by cases 30-32.
    # Keep the memory controls that the pinned verifier still rejects.
    files={'loader':loader};positive={28:7,29:8};negative=range(33,37)
    for case in [*positive,*negative]:
        before=tmp_path/f'before-{case}.bc';bc=tmp_path/f'nullable-{case}.bc'
        obj=tmp_path/f'nullable-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/measure/readonly_result.bpf.c', '-o', before], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc], commands=commands, record=output / 'build.json', record_output=True, text=True)
        run_logged([generator, bc, '-o', obj], commands=commands, record=output / 'build.json', record_output=True, text=True);files[obj.name]=obj
        assert any(t['kind']==17 and t['name'].startswith('ret:arg_or_null:')
                   for t in btf_types(obj).values()),case
    arms=([('baseline',Path(baseline),False)]if baseline else[])
    arms.append(('candidate',request.config.getoption('--kernel-image'),True))
    for label,image,accepted in arms:
        launch='/loader '+('--execute 'if accepted else'')+' '.join(f'/nullable-{c}.o'for c in positive)+' > /output/positive.csv 2> /output/positive.log\n'
        launch+='mkdir /output/positive-verifiers; mv /output/control-*.verifier /output/positive-verifiers/\n'
        launch+='/loader '+' '.join(f'/nullable-{c}.o'for c in negative)+' > /output/negative.csv 2> /output/negative.log\n'
        guest(tmp_path/label,output,image.resolve(),files,launch,label,
              memory_mib=2048,timeout_seconds=240,retire_staging=True)
        def rows(name):
            return list(csv.DictReader(io.StringIO(gzip.decompress(
                (output/label/(name+'.csv.gz')).read_bytes()).decode())))
        positives=rows('positive');negatives=rows('negative')
        assert len(positives)==2 and len(negatives)==len(negative),(positives,negatives)
        assert all((r['loaded']=='1')==accepted for r in positives),positives
        assert all(r['loaded']=='0'for r in negatives),negatives
        if accepted:
            assert [r['return_value']for r in positives]==list(map(str,positive.values())),positives
            assert all(r['run_error']=='0'for r in positives),positives
            expected={0:'invalid mem access',1:'write into map forbidden',
                      2:'invalid access',3:'invalid mem access'}
            for i,message in expected.items():
                log=gzip.decompress((output/label/f'control-{i}.verifier.gz').read_bytes()).decode()
                assert message in log,(i,log[-3000:])


def _check_result_tags(obj, group, case):
    """Check the function and span of every emitted byte result before loading."""
    if group == 'readonly_result':
        sizes = {3: (64,), 7: (0,), 8: (4, 8), 9: (), 10: ()}.get(case, (4,))
        expected = [('get_bytes', f'ret:ro_mem:{size}') for size in sizes]
    elif group == 'readonly_native':
        # The forwarded slice skips ten bytes of the 17-byte native array.
        tag = {4: 'ret:ro_mem:18', 5: 'ret:ro_kernel_mem:2048', 6: 'ret:ro_mem:4',
               7: 'ret:ro_kernel_mem:16', 8: 'ret:ro_kernel_mem:1',
               9: 'ret:ro_mem:17'}.get(case, 'ret:ro_kernel_mem:17')
        expected = [('native_bytes', tag),
                    ('forward_bytes', 'ret:ro_kernel_mem:7' if case == 1 else tag)]
    else:
        assert group == 'readonly_chain'
        span = {1: 3, 4: 5}.get(case, 4)
        expected = [('leaf', 'ret:ro_mem:4'), ('borrow', 'ret:ro_mem:4'),
                    ('middle', f'ret:ro_mem:{span}'), ('outer', f'ret:ro_mem:{span}')]

    types = btf_types(obj)
    actual = []
    for tag in types.values():
        if tag['kind'] != 17 or not tag['name'].startswith('ret:'):
            continue
        target = types[tag['target']]
        # A function declaration has component index -1. Keep duplicate tags.
        assert target['kind'] == 12 and tag['payload'] == b'\xff' * 4, (obj.name, tag)
        actual.append((target['name'], tag['name']))
    assert sorted(actual) == sorted(expected), (obj.name, actual, expected)


@pytest.mark.guest
def test_readonly_admission(request, tmp_path):
    """Compare both policies on identical objects without executing a program."""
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
    cases = {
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
    image, output, run = profile_inputs(request, 'readonly-admission')
    driver, includes = build_driver(tmp_path, run)
    generator = toolchain.path('test-whole_kernel-bpf_codegen')
    files = {'driver': driver}
    expected = {}
    for group, rows in cases.items():
        source = ROOT/f'runtime/measure/{group}.bpf.c'
        for case, reasons in enumerate(rows):
            name = f'{group}-case-{case}'
            obj = tmp_path/f'{name}.o'
            bc = obj.with_suffix('.bc')
            run(['clang-18', '-target', 'bpf', '-O2', '-g', f'-DCASE={case}',
                 *includes, '-emit-llvm', '-c', source, '-o', bc])
            run([generator, bc, '-o', obj])
            _check_result_tags(obj, group, case)
            files[obj.name] = obj
            expected[name] = reasons

    for mode, flag in [('plain', ' --plain'), ('component', '')]:
        profiles = load_profiles(tmp_path/mode, image, output, files,
                                 [('', flag, list(expected))], mode, trusted_control=False)
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                safe, plain, component = expected[name]
                reason = safe if policy == 'safe' else (plain if mode == 'plain' else component)
                detail = (mode, policy, name, row, log[-1200:])
                if reason is None:
                    assert row['loaded'] == '1' and row['error'] == '0', detail
                else:
                    assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                    assert any(line.endswith(reason) for line in log.splitlines()), detail
                if policy == 'safe' and name == 'readonly_chain-case-1':
                    assert 'rdonly_mem(sz=4,imm=1)' in log and 'rdonly_mem(sz=3)' in log, detail
                if policy == 'safe' and name == 'readonly_native-case-1':
                    assert 'rdonly_mem(sz=17,imm=10)' in log, detail
                # The untagged control retains the actual map pointer in the caller.
                if policy == 'safe' and name == 'readonly_result-case-10':
                    assert 'in caller context' in log and '.data,' in log, detail

    _check_readonly_execution(tmp_path, output, image, files)


def _check_readonly_execution(tmp_path, output, image, files):
    # Only these six positive controls enter the execution guest. Admission
    # alone never selects a program for execution.
    results = {
        'readonly_result-case-0': 21,
        'readonly_native-case-0': 48, 'readonly_native-case-1': 97,
        'readonly_native-case-7': 0,
        'readonly_chain-case-0': 7, 'readonly_chain-case-1': 8,
    }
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
            assert values == [{'input': '0', 'result': str(value)}], (label, name, values)
