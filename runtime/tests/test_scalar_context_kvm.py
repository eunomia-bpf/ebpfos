"""Native scalar context assumptions keep one checked object and its bounds."""
import csv
import gzip
import io
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT=Path(__file__).resolve().parents[2]

@pytest.mark.guest
def test_scalar_context(request,tmp_path, *, supplied=None, scalar_context_baseline=None):
    if not supplied:pytest.skip('source-built module required (supplied argument)')
    inputs=Path(supplied);output=request.config.getoption('--guest-results')/'scalar-context'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    loader=tmp_path/'check'
    run_logged(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/scalar_context_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
    files={'check':loader}
    for case in range(22):
        obj=tmp_path/f'case-{case}.o'
        run_logged(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', f'-DCASE={case}', *includes, '-c', ROOT / 'runtime/tests/scalar_context_entry.bpf.c', '-o', obj], newline='\n', commands=commands, record=output / 'build.json', record_output=True, text=True)
        files[obj.name]=obj
    arms=[]
    if baseline:=scalar_context_baseline:
        arms.append(('baseline',Path(baseline),inputs/'before-module/scalar_context_fixture.ko',False))
    arms.append(('candidate',request.config.getoption('--kernel-image'),inputs/'module/scalar_context_fixture.ko',True))
    observed=[]
    for label,image,module,accepted in arms:
        guest(tmp_path/label,output,image,{**files,'fixture.ko':module},
              '/bin/busybox insmod /fixture.ko\n/check '+
              ' '.join(f'/case-{case}.o' for case in range(22))+
              ' > /output/results.csv 2> /output/loader.log\n',
              label,memory_mib=2048,timeout_seconds=240,retire_staging=True)
        rows=list(csv.DictReader(io.StringIO(gzip.decompress((output/label/'results.csv.gz').read_bytes()).decode())))
        observed.append((label,accepted,rows))
    for label,accepted,rows in observed:
        assert len(rows)==22,rows
        for row in rows:
            case=int(row['case']);positive=case<4 or case in (16,19)
            assert (row['loaded']=='1')==(accepted and positive),(label,row)
            if row['loaded']=='1':
                assert row['tier']=='0' and int(row['verified_insns'])>0,row
                assert row['observed']==('0' if case==19 else '18'),row
                log=gzip.decompress((output/label/f'case-{case}.verifier.gz').read_bytes()).decode()
                assert 'relies on verifier option B' in log


@pytest.mark.guest
def test_trampoline_publication(request, tmp_path):
    """Observe replacement, result tuples and sleeping retirement through C callers."""
    import subprocess
    from runtime.native.native_build import observer_module

    tree = request.config.getoption('--runtime-tree')
    if tree is None:
        image = request.config.getoption('--kernel-image')
        if image and image.parts[-2:] == ('inputs', 'native.bzImage'):
            tree = image.absolute().parent.parent
        if tree is None or not (tree/'build/.config').is_file():
            pytest.skip('provide --runtime-tree for the matching module build')

    build = tree/'build'
    module = tmp_path/'module'
    fixture = observer_module(build, tree/'kernel', module,
                              fixture=ROOT/'runtime/tests/scalar_context_fixture.c',
                              pahole=ROOT/'scripts/pahole-globals.sh')
    loader, obj = module/'trampoline-check', module/'trampoline.o'
    subprocess.run(['make', '-C', str(module), '-f', str(ROOT/'runtime/tests/scalar_context.mk'),
                    'ROOT='+str(ROOT), 'SDK='+str(tree/'toolchain/llvm-bpf'),
                    'trampoline-tools'], check=True)
    output = request.config.getoption('--guest-results')
    launch = """set -e
/bin/busybox insmod /fixture.ko
/check --trampoline > /output/controller.stdout 2> /output/controller.stderr
"""
    config = (build/'.config').read_text().splitlines()
    unload_disabled = '# CONFIG_MODULE_UNLOAD is not set' in config
    if unload_disabled:
        # Confirm the disposable guest agrees with the build configuration.
        launch += """if /bin/busybox rmmod scalar_context_fixture 2>/output/module-unload.stderr; then
    exit 1
fi
"""
    else:
        launch += '''waited=0
while ! /bin/busybox rmmod scalar_context_fixture 2>/output/module-unload.stderr; do
 /bin/busybox cat /sys/module/scalar_context_fixture/refcnt >> /output/module-reference-drain.log
 test "$waited" -lt 30
 /bin/busybox sleep 1
 waited=$((waited+1))
done
'''
    guest(tmp_path/'guest', output, tree/'inputs/native.bzImage',
          {'check': loader, 'trampoline.o': obj, 'fixture.ko': fixture},
          launch, 'trampoline', memory_mib=2048, cpus=4, timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((output/'trampoline'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip() == '0', read('controller.stderr')
    if unload_disabled:
        assert read('module-unload.stderr').strip().endswith('Function not implemented')
    rows = list(csv.DictReader(io.StringIO(read('trampoline.csv'))))
    assert rows and all(row['passed']=='1' for row in rows), rows[-10:]
    checks = [row['check'] for row in rows]
    assert {'exit_second_word', 'sleeping_body_leased', 'body_reclaimed_after_return',
            'original_body_bytes_restored', 'original_pair_bytes_restored'} <= set(checks)
    # Two bodies and three observers must all drain, even without module unload.
    assert checks.count('all_closed_programs_reclaimed') == 5
