"""The installed command builds, boots and rolls back a scoped syscall fixture."""
import gzip
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

import pytest

from tools.kvm_guest import case_option
from tools.release.bundle import prepare_assets, rootfs, manifest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = '''struct pt_regs;
__attribute__((noinline)) long __x64_sys_getpgid(const struct pt_regs *frame)
{
    return 63001;
}
char LICENSE[] __attribute__((section("license"),used)) = "GPL";
'''
CONTROLLER = r'''
import ctypes
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time

libc = ctypes.CDLL(None)
libc.syscall.restype = ctypes.c_long

def call():
    return libc.syscall(121, 0)

if sys.argv[1:] == ['worker']:
    for line in sys.stdin:
        if line.strip() == 'quit':
            break
        print(call(), flush=True)
    raise SystemExit(0)

def command(*arguments):
    start = time.monotonic_ns()
    result = subprocess.run(['ebpfos', *arguments], text=True, capture_output=True)
    elapsed = time.monotonic_ns() - start
    with Path('/output/commands.jsonl').open('a') as stream:
        stream.write(json.dumps(dict(argv=arguments,rc=result.returncode,stdout=result.stdout,
                                     stderr=result.stderr,elapsed_ns=elapsed))+'\n')
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.splitlines()[-1])

assert os.cpu_count() == 4
if sys.argv[1:]:
    built = command('component','build','syscall.c:__x64_sys_getpgid','--catalog','previous',
                    '--btf','/sys/kernel/btf/vmlinux','--out','syscall.component')
    assert built['id'] == json.loads(Path('previous/component.json').read_text())['id']
assert command('list') == []
group = Path('/sys/fs/cgroup/ebpfos_cli')
group.mkdir()
worker = subprocess.Popen([sys.executable, __file__, 'worker'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
observations = []
publications = rollbacks = 0

def inside():
    worker.stdin.write('call\n')
    worker.stdin.flush()
    return int(worker.stdout.readline())

def sample(phase):
    row = dict(phase=phase,inside=inside(),outside=call())
    observations.append(row)
    return row

try:
    (group/'cgroup.procs').write_text(str(worker.pid))
    original = sample('original')
    assert original['inside'] >= 0 and original['outside'] >= 0
    publication = command('publish','syscall.component','--scope','cgroup','--cgroup',str(group),*sys.argv[1:])
    publications = 1
    listing = command('list')
    assert len(listing) == 1 and listing[0]['id'] == publication['id']
    assert listing[0]['scope'] == 'cgroup' and listing[0]['cgroup'] == str(group)
    selected = sample('published')
    assert selected['inside'] == 63001
    assert selected['outside'] == original['outside']
    command('rollback',publication['id'])
    rollbacks = 1
    restored = sample('rollback')
    assert restored['inside'] == original['inside'] and restored['outside'] == original['outside']
    assert command('list') == []
    Path('/output/scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=1,rollbacks=1))+'\n')
    print(json.dumps(dict(cpus=4,observations=observations,publications=1,rollbacks=1)))
finally:
    Path('/output/scopes.json').write_text(json.dumps(dict(cpus=4,observations=observations,publications=publications,rollbacks=rollbacks))+'\n')
    logs = Path('syscall.component/verifier')
    if logs.is_dir():
        shutil.copytree(logs, '/output/verifier', dirs_exist_ok=True)
    worker.stdin.write('quit\n')
    worker.stdin.flush()
    assert worker.wait(timeout=5) == 0
    group.rmdir()
'''


def prepare(work):
    """Host preflight uses the shipped producer and installed console entry."""
    work.mkdir()
    case = work/'case'
    case.mkdir()
    (case/'syscall.c').write_text(SOURCE)
    (case/'run.py').write_text(CONTROLLER)
    # Complete scalar fixture, deliberately separate from Linux-source closure claims.
    component = dict(id='function:__x64_sys_getpgid',kind='function',
        members=['__x64_sys_getpgid'],entry_points=['__x64_sys_getpgid'],
        entry_bindings=[dict(function='__x64_sys_getpgid',target='__x64_sys_getpgid')])
    catalog = case/'catalog.json.gz'
    catalog.write_bytes(gzip.compress(json.dumps(dict(components=[component])).encode()))
    sdk = work/'bundle'
    prepare_assets(Path('/workspaces/store/trees/edit-loop-native'),catalog,
                   ROOT/'.build/toolchain/llvm-bpf/bin',sdk)
    rootfs(work,sdk)
    manifest(sdk)
    install = work/'installed'
    with (work/'install.log').open('w') as log:
        subprocess.run([sys.executable,'-m','pip','install','--no-build-isolation','--no-deps',
            '--target',install,str(ROOT)],check=True,stdout=log,stderr=subprocess.STDOUT)
    environment = dict(os.environ,PYTHONPATH=str(install))
    console = install/'bin/ebpfos'
    with (work/'build.log').open('w') as log:
        subprocess.run([console,'--bundle',sdk,'component','build','syscall.c:__x64_sys_getpgid',
            '--catalog',catalog,'--out','syscall.component'],cwd=case,env=environment,
            check=True,stdout=log,stderr=subprocess.STDOUT)
    (work/'prepared.json').write_text(json.dumps(dict(console=str(console),sdk=str(sdk),case=str(case),install=str(install)))+'\n')
    print(json.dumps(dict(host_builds=1,image_builds=0,prepared=str(work))))


@pytest.mark.guest
def test_incremental_hello(request, tmp_path, monkeypatch):
    """Build from a saved selection and source using the running guest's BTF."""
    from runtime.cli import main
    bundle = case_option(request, '--bundle', type=Path)
    previous = case_option(request, '--component', type=Path)
    if not bundle or not previous:
        pytest.skip('supply --bundle and a previous hello --component through --guest-config')
    bundle = bundle.resolve()
    policy = case_option(request, '--policy', default='safe')
    assert policy in ('safe', 'livepatch')
    image = request.config.getoption('--kernel-image')
    library = case_option(request, '--library', type=Path)
    out = request.config.getoption('--guest-results').resolve()
    vm = ['--bundle', str(bundle), 'vm', '--current-cli', '--out', str(out)]
    command = 'python3 run.py --policy '+policy
    if image:
        vm.extend(['--kernel-image', str(image.resolve())])
    if library:
        (tmp_path/'libcomponent.so').symlink_to(library.resolve())
        command += ' --library ./libcomponent.so'
    (tmp_path/'previous').mkdir()
    (tmp_path/'previous/component.json').symlink_to((previous/'component.json').resolve())
    (tmp_path/'syscall.c').symlink_to(ROOT/'examples/hello/syscall.c')
    (tmp_path/'run.py').write_text(CONTROLLER)
    monkeypatch.chdir(tmp_path)
    assert main([*vm, '--command', command]) == 0
    commands = gzip.decompress((out/'vm/commands.jsonl.gz').read_bytes()).splitlines()
    rows = [json.loads(line) for line in commands]
    assert [row['argv'][0] for row in rows] == ['component','list','publish','list','rollback','list']
    assert all(row['rc'] == 0 and row['elapsed_ns'] > 0 for row in rows)


@pytest.mark.guest
def test_installed_cli_cgroup(request):
    work = case_option(request,'--inputs',type=Path)
    if work is None:
        pytest.skip('supply the prepared CLI input directory through --guest-config')
    settings = json.loads((work/'prepared.json').read_text())
    output = request.config.getoption('--guest-results')
    assert output is not None
    output.mkdir(parents=True,exist_ok=True)
    environment = dict(os.environ,PYTHONPATH=settings['install'])
    with (output/'console.log').open('w') as log:
        result = subprocess.run([settings['console'],'--bundle',settings['sdk'],'vm','--image','aot',
            '--out',output,'--idle-timeout','180','--command','python3 run.py'],
            cwd=settings['case'],env=environment,stdout=log,stderr=subprocess.STDOUT)
    assert result.returncode == 0, (output/'console.log').read_text()[-4000:]
    data = json.loads(gzip.decompress((output/'vm/scopes.json.gz').read_bytes()))
    assert data['cpus'] == 4 and data['publications'] == data['rollbacks'] == 1
    assert len(data['observations']) == 3 and data['observations'][1]['inside'] == 63001
    (output/'readback.json').write_text(json.dumps(dict(data,kvm_guests=1,image='aot',observed_calls=6))+'\n')
