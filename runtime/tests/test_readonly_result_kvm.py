"""Checked buffer results retain bounds, read-only rights and stable storage."""
from tools import toolchain
import csv
import errno
import gzip
import io
from pathlib import Path

import pytest
from runtime.tests.fixtures.safety_policy import (
    build_driver, check_readonly_execution, load_objects, profile_inputs, result_declarations,
)
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.aot.elf import ELF, btf_types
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


def _argument_objects(request, tmp_path, directory, group, cases, generator, baseline):
    image, output, run = profile_inputs(request, directory)
    driver, includes = build_driver(tmp_path, run)
    if generator is None:
        generator = toolchain.path('bpf-codegen' if group == 'argument' else
                                   'test-whole_kernel-bpf_codegen')
    files = {'driver': driver}
    for name, case in cases.items():
        # Keep the calls and distinct input identities intact through optimization.
        before = tmp_path/f'before-{case}.bc'
        bc = tmp_path/f'{name}.bc'
        obj = tmp_path/f'{name}.o'
        run(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes',
             '-g', f'-DCASE={case}', *includes, '-emit-llvm', '-c',
             ROOT/'runtime/measure/readonly_result.bpf.c', '-o', before])
        run(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc])
        run([generator, bc, '-o', obj])
        _check_result_tags(obj, group, case)
        files[obj.name] = obj

    if baseline:
        # Compare only the original controls on the optional older image.
        loader = tmp_path/'loader'
        run(['cc', '-O2', '-static', *includes, ROOT/'runtime/measure/owned_scalar_load.c',
             libbpf(), '-lelf', '-lz', '-lzstd', '-o', loader])
        objects = [f'{name}.o' for name in cases
                   if group == 'argument' or cases[name] in (28, 29, 33, 34, 35, 36)]
        args = ' '.join('/' + obj for obj in objects)
        guest(tmp_path/'baseline', output, Path(baseline).resolve(),
              {'loader': loader, **{obj: files[obj] for obj in objects}},
              f'/loader {args} > /output/results.csv 2> /output/loader.log\n',
              'baseline', memory_mib=2048, timeout_seconds=240, retire_staging=True)
        with gzip.open(output/'baseline/results.csv.gz', 'rt') as stream:
            rows = list(csv.DictReader(stream))
        assert [row['case'] for row in rows] == ['/' + obj for obj in objects]
        assert all(row['loaded'] == '0' for row in rows), rows

    return image, output, files


@pytest.mark.guest
def test_argument_results(request, tmp_path, *, generator=None, baseline=None):
    """Only the actual borrowed stack address can cross a safe return."""
    positive = {13: 2, 22: 2, 23: 7, 24: 7, 25: 2}
    stack = (-errno.EINVAL, 'cannot return stack pointer to the caller')
    refusals = {
        14: stack,  # second input
        15: stack,  # wrong displacement
        16: stack,  # callee local
        17: (-errno.EACCES, "invalid mem access 'scalar'"),
        18: (-errno.EACCES, 'invalid read from stack R0 off=127 size=1'),
        19: (-errno.EACCES, 'write into map forbidden, value_size=12 off=1 size=1'),
        20: stack,  # wrong displacement on the stack-passed seventh argument
        21: stack,  # one branch returns the second input
    }
    cases = {f'argument-{i}': i for i in sorted(positive.keys() | refusals.keys())}
    image, output, files = _argument_objects(request, tmp_path, 'argument-results',
                                             'argument', cases, generator, baseline)

    def instructions(case):
        obj = ELF(files[f'argument-{case}.o'], machine=247)
        return {s.name: s.data for s in obj.sections if s.header[2] & 4}

    # Only the claimed offset should distinguish this pair.
    assert instructions(20) == instructions(25)
    for mode in ('plain', 'component'):
        profiles = load_objects(tmp_path, image, output, files, cases, mode,
                                component=mode == 'component')
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                case = cases[name]
                detail = mode, policy, name, row, log[-1600:]
                if policy == 'safe':
                    expected = refusals.get(case)
                    calls = 2 if case == 22 else 1
                    assert log.count('in caller context: argument result') == calls, detail
                    assert 'is global and assumed valid' not in log, detail
                    if case in (13, 22, 23, 25):
                        target = 'fp[0]-4' if case == 23 else 'fp[0]-3'
                        exits = log.split('returning from callee:')[1:]
                        assert len(exits) == calls, detail
                        for depth, state in enumerate(reversed(exits), 1):
                            assert state.lstrip().startswith(f'frame{depth}: R0={target} '), detail
                else:
                    expected = refusals.get(case) if case in (18, 19) else None
                if expected is None:
                    assert (row['loaded'], row['error']) == ('1', '0'), detail
                else:
                    code, reason = expected
                    assert row['loaded'] == '0' and int(row['error']) == code, detail
                    assert any(line.endswith(reason) for line in log.splitlines()), detail

    check_readonly_execution(tmp_path, output, image, files,
                             {f'argument-{i}': value for i, value in positive.items()})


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
def test_nullable_argument_results(request, tmp_path, *, generator=None, baseline=None):
    """Verify actual returns when argument identity, offset or nullability is disputed."""
    cases = {f'nullable-{i}': i for i in range(28, 38)}
    image, output, files = _argument_objects(request, tmp_path, 'nullable-argument-results',
                                             'nullable', cases, generator, baseline)
    for mode in ('plain', 'component'):
        profiles = load_objects(tmp_path, image, output, files, cases, mode,
                                component=mode == 'component')
        for policy, records in profiles.items():
            for name, (row, log) in records.items():
                case = cases[name]
                detail = mode, policy, name, row, log[-1600:]
                reason = {
                    34: 'write into map forbidden, value_size=12 off=0 size=4',
                    35: 'invalid access to map value, value_size=8 off=8 size=4',
                }.get(case)
                if policy == 'safe':
                    assert "('nullable_result') in caller context: argument result" in log, detail
                    assert "('nullable_result') is global and assumed valid" not in log, detail
                    if case == 37:
                        reason = "invalid mem access 'scalar'"
                    if case in (30, 31, 36):
                        returned = log.partition('returning from callee:')[2]
                        assert any(line.startswith('from ') and ': R0=map_value(' in line and
                                   'vs=8,imm=4)' in line.split(' R0=')[1].split()[0]
                                   for line in returned.splitlines()), detail
                elif case in (33, 37) or (case == 36 and mode == 'plain'):
                    reason = "invalid mem access 'map_value_or_null'"
                if reason is None:
                    assert (row['loaded'], row['error']) == ('1', '0'), detail
                else:
                    assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                    assert any(line.endswith(reason) for line in log.splitlines()), detail

    check_readonly_execution(tmp_path, output, image, files,
                             {'nullable-28': 7, 'nullable-29': 8})


def _check_result_tags(obj, group, case):
    """Check the function and span of every emitted byte result before loading."""
    if group == 'argument':
        expected = [('argument_result', 'ret:arg:0:-1' if case == 23 else 'ret:arg:0:1')]
        if case == 22:
            expected.append(('forward_argument', 'ret:arg:0:1'))
        elif case == 24:
            expected.append(('nullable_argument', 'ret:arg:0:0'))
        elif case in (20, 25):
            expected.append(('stack_argument', 'ret:arg:6:2' if case == 20 else 'ret:arg:6:1'))
    elif group == 'nullable':
        expected = [('nullable_result', f'ret:arg_or_null:1:{4 if case == 36 else 0}')]
        if case == 32:
            expected.append(('nullable_result', 'ret:arg:1:0'))
    elif group == 'readonly_result':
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

    actual = result_declarations(obj)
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

    for mode in ('plain', 'component'):
        profiles = load_objects(tmp_path, image, output, files, expected, mode,
                                component=mode == 'component')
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

    results = {
        'readonly_result-case-0': 21,
        'readonly_native-case-0': 48, 'readonly_native-case-1': 97,
        'readonly_native-case-7': 0,
        'readonly_chain-case-0': 7, 'readonly_chain-case-1': 8,
    }
    check_readonly_execution(tmp_path, output, image, files, results)
