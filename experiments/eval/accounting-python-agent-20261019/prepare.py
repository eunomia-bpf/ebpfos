"""Freeze an accounting policy transfer before any application timing."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
from publication import submit

STATE = ROOT / '.build/wk-whole-kernel/accounting-python-current.json'


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))


def main():
    assert not STATE.exists(), 'retain the first attempt'
    begin = time.monotonic_ns()
    name = 'wk-accounting-python-' + time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    work, raw = ROOT / '.build/wk-whole-kernel' / name, ROOT / 'results' / name
    work.mkdir(); raw.mkdir()
    state = dict(build=str(work), raw=str(raw), phase='preparing', actual_KVM_boots=0)
    STATE.write_text(json.dumps(state))
    (HERE / 'analysis.md').write_text(
        '# Accounting policy in a packaged interpreter\n\n'
        f'Raw: `{raw.relative_to(ROOT)}/`. Preparation only; no application benefit or keep is claimed. '
        'The agent offers the existing eight-GID copy variant of the hook-free '
        '`__x64_sys_getgroups` entry to unmodified Ubuntu CPython 3.12 running the '
        'provided credential-vector client. This is a purpose-built application-level '
        'client of a packaged interpreter, not a third-party production service, '
        'new source proposal, or new linked name. Each job performs 256 os.getgroups '
        'requests and compares every complete ordered vector of 4,097 IDs. Python '
        'allocation, validation, process startup and the complete shared job protocol '
        'remain inside application wall time. The ordinary aligned syscall loop and '
        'cooperative selection API are separate scopes.\n\n'
        'The frozen plan uses four rounds/eight samples (32 matched pairs), 5% gain, '
        '24 qualifying wins and payback within 1,024 actual future jobs, with native '
        'Linux, unchanged compiled code and an unselected native sibling. One counted '
        'control and three independent probe-free prices bracketed by native-only '
        'controls are required. Every sample and actual future choice is retained. '
        'The shared controller, not this reader, decides keep/rollback. Known current '
        'preparation and counted-control costs are charged; historical RT source/kernel '
        'construction and untimed work remain excluded and unamortized.\n\n'
        'Existing source-derived objects, native storage and real compiled callees '
        'are reused; each active boot verifies both actual versions. The borrowed '
        'fdc2 image uses four CPUs/4GiB, unchanged 1M instruction limit and inherited '
        '2048 subprogram cap versus upstream 256. No kernel/verifier change, placeholder '
        'body, canonical input copy, or whole-image epoch is introduced. No sched_ext '
        'hook exists for this accounting entry. [Plan](plan.json), [inputs](inputs.csv), '
        '[preparation](preparation.csv).\n')
    table(HERE, 'progress', [dict(stage='preparation; execution pending', actual_KVM_boots=0,
                                      keeps=0, new_linked_names=0)])
    submit(ROOT, [HERE/'analysis.md', HERE/'progress.csv', Path(__file__), HERE/'credential_client.py'],
           note='WK starts a fixed packaged-interpreter accounting transfer, existing source variant; execution pending, no new name or benefit claimed.')
    base = ROOT / '.build/rt-distinct-components-image-20261018-01/groups-demo'
    files = {}
    for i, source in enumerate([base/'original/entry/functions.json',
                                base/'bulk/source-private-tail/entry/functions.json']):
        rows = json.loads(source.read_text())
        assert len(rows) == 1 and rows[0]['status'] == 'emitted'
        for key, suffix in [('object', '.o'), ('fields', '.tsv')]:
            name = f'v{i}{suffix}'; files[name] = rows[0][key]; rows[0][key] = '/' + name
        catalog = work / f'catalog-v{i}.json'
        catalog.write_text(json.dumps(rows)); files[catalog.name] = str(catalog)
    files.update({'function-link': str(base/'controller/controller'),
                  'manager.o': str(base/'controller/function_entries.bpf.o'),
                  'task-manager.o': str(base/'controller/task_views.bpf.o'),
                  'observer.o': str(base/'observer.o')})
    sys.path.insert(0, str(HERE))
    from repair_controller import rebuild_controller
    controller = rebuild_controller(work, raw)
    files['function-link'] = str(controller/'controller')
    measure = build_measurement(work/'measurement', raw/'measurement-build')
    launcher = work/'groups-init.c'
    launcher.write_text('#include <grp.h>\n#include <unistd.h>\nint main(int argc,char **argv){'
                        '(void)argc;gid_t ids[4097];for(int i=0;i<4097;i++)ids[i]=i;'
                        'if(setgroups(4097,ids))return 101;argv[0]="/function-measure-real";'
                        'execv(argv[0],argv);return 102;}\n')
    commands = [
        ['clang-18', '-O2', '-static', str(launcher), '-o', str(work/'groups-init')],
        ['clang-18', '-O2', '-static', '-Wall', '-Wextra', '-Werror',
         str(ROOT/'experiments/eval/accounting-bulk-agent-20261019/getgroups_cost.c'),
         '-o', str(work/'getgroups-cost')]]
    for i, argv in enumerate(commands):
        p = subprocess.run(argv, capture_output=True)
        (raw/f'build-{i}.json.gz').write_bytes(gzip.compress(
            json.dumps(dict(argv=argv, rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr, mtime=0))
        p.check_returncode()
    stdlib = work/'python-stdlib.zip'
    with zipfile.ZipFile(stdlib, 'w', zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(Path('/usr/lib/python3.12/encodings').glob('*.py')):
            archive.write(p, 'encodings/'+p.name)
    python = Path('/usr/bin/python3.12')
    files.update({'function-measure': str(work/'groups-init'), 'function-measure-real': str(measure),
                  'getgroups-cost': str(work/'getgroups-cost'), 'python3': str(python),
                  'python-stdlib.zip': str(stdlib), 'credential_client.py': str(HERE/'credential_client.py')})
    for name in ['libm.so.6', 'libz.so.1', 'libexpat.so.1', 'libc.so.6']:
        files[name] = str(Path('/lib/x86_64-linux-gnu')/name)
    files['ld.so'] = '/lib64/ld-linux-x86-64.so.2'
    # Diagnostic only: host execution establishes packaging/output, never KVM admission.
    p = subprocess.run([str(python), '-S', str(HERE/'credential_client.py'), '256'],
                       capture_output=True, preexec_fn=lambda: os.setgroups(range(4097)))
    packed(raw/'host-client-control.json.gz', dict(rc=p.returncode, stdout=p.stdout.decode(),
           stderr=p.stderr.decode(), scope='host packaging/output diagnostic; no KVM or performance credit'))
    p.check_returncode(); assert p.stdout == b'256 4097 8390656\n'
    sample = work/'sample-plan.json'
    sample.write_text(json.dumps([dict(function='__x64_sys_getgroups', slot=0, result_bits=64, scalar_differential=False)]))
    files[sample.name] = str(sample)
    preparation_ns = time.monotonic_ns()-begin
    known = work/'known-cost.ns'; known.write_text(str(preparation_ns)); files[known.name] = str(known)
    application = ['/bin/busybox', 'env', 'PYTHONHOME=/', 'PYTHONPATH=/python-stdlib.zip',
                   '/ld.so', '--library-path', '/', '/python3', '-S', '/credential_client.py', '256']
    plan = dict(scope='task', resident_versions=True, native_peer=True, job_counts=True,
        functions=['__x64_sys_getgroups'], clock='CLOCK_MONOTONIC', rounds=4, samples=8, warmups=1,
        reverse_rounds=True, phases=[dict(name='native'), dict(name='original', catalog='/catalog-v0.json'),
        dict(name='native'), dict(name='proposal', catalog='/catalog-v1.json'), dict(name='native')],
        workloads=[dict(name='python-credentials', argv=application),
                   dict(name='ordinary-getgroups', argv=['/getgroups-cost', '@OUTPUT@'])],
        evolution=dict(proposal='proposal', reference='original', workload='python-credentials',
                       future_jobs=1024, minimum_gain=.05, minimum_win_fraction=.75,
                       known_cost_file='/known-cost.ns'))
    pp = work/'plan.json'; pp.write_text(json.dumps(plan)); files[pp.name] = str(pp)
    (HERE/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    session = dict(image=str(base.parent/'image-imports71/arch/x86/boot/bzImage'), files=files,
        controller='function-link', manager='manager.o', task_manager='task-manager.o',
        catalog='catalog-v0.json', measurement='plan.json',
        count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json', RT_LINK_COUNT_OBJECT='/observer.o'),
        memory_mib=4096, timeout_seconds=900)
    (HERE/'session.json').write_text(json.dumps(session, indent=2)+'\n')
    table(HERE, 'inputs', [dict(name=n, path=str(p), bytes=Path(p).stat().st_size,
                              sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest()) for n,p in files.items()])
    table(HERE, 'preparation', [dict(elapsed_ns=preparation_ns, clock='CLOCK_MONOTONIC',
        scope='current prepared graph intake, shared client and application packaging; historical RT source/kernel work unamortized',
        host_client_control=1, kernel_source_recompiles=0, new_source_variants=0)])
    packed(raw/'setup.json.gz', dict(state=state, plan=plan, session=session))
    (raw/'prepare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    state.update(phase='fixed plan prepared; KVM pending', preparation_ns=preparation_ns)
    STATE.write_text(json.dumps(state))
    submit(ROOT, [p for p in HERE.iterdir() if p.is_file()],
           note='WK freezes CPython credential application: 256 full-vector requests/job, 32 pairs, 5%/24 wins/payback in1024 future jobs; fresh source-derived loads pending, host-only output control passed.')
    print(json.dumps(state), flush=True)


if __name__ == '__main__': main()
