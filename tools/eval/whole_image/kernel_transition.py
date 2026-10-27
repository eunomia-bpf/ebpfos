"""Switch the sole controller at a completed stock boundary, freezing that arm."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys


from tools.eval.cli import command as evaluation_command

def pending(args, runner):
    marker = runner.ROOT / '.build/wk-whole-kernel/kernel-transition.json'
    if args.limit or runner.CACHE is None or not marker.exists():
        return
    baseline = runner.CACHE.run
    with gzip.open(baseline / 'identity.json.gz', 'rt') as stream:
        identity = json.load(stream)
    if identity.get('kernel_build'):
        return
    # The comparison consumes a completed named-verdict audit, not an early
    # compiler or selected-subset checkpoint.
    with gzip.open(baseline / 'whole-run-audit.json.gz', 'rt') as stream:
        json.load(stream)
    request = json.loads(marker.read_text())
    build = Path(request['kernel_build']).resolve()
    from kernel_comparison import configuration_delta
    changes = configuration_delta(runner.CANONICAL / 'kernel.config', build / '.config')
    if changes:
        raise RuntimeError('approved guest transition requires unchanged configuration: ' + str(changes))
    for path in [build / 'vmlinux', build / 'arch/x86/boot/bzImage']:
        if not path.is_file():
            raise RuntimeError('guest transition image build is incomplete: ' + str(path))
    argv = [*evaluation_command(str(runner.ROOT / 'tools/eval/whole_image/run.py')), '--jobs', str(args.jobs),
            '--batch-size', str(args.batch_size), '--watch', '--kernel-build', str(build),
            '--compare-stock', str(baseline)]
    if args.load_jobs is not None:
        argv.extend(['--load-jobs', str(args.load_jobs)])
    if args.publish:
        argv.append('--publish')
    marker.rename(marker.with_suffix('.running.json'))
    print('completed stock arm; switching sole controller to matching L1 compilation: ' + str(build), flush=True)
    os.execv(sys.executable, argv)


def refresh(args, runner):
    """Adopt new L1 descriptors after the completed baseline/timing boundary."""
    marker = runner.ROOT / '.build/wk-whole-kernel/guest-refresh.json'
    if args.limit or runner.CACHE is None or not marker.exists():
        return
    baseline = runner.CACHE.run
    with gzip.open(baseline / 'whole-run-audit.json.gz', 'rt') as stream:
        json.load(stream)
    request = json.loads(marker.read_text())
    build = Path(request['kernel_build']).resolve()
    from kernel_comparison import configuration_delta
    changes = configuration_delta(runner.CANONICAL / 'kernel.config', build / '.config')
    if changes:
        raise RuntimeError('guest refresh requires unchanged configuration: ' + str(changes))
    for path in [build / 'vmlinux', build / 'arch/x86/boot/bzImage']:
        if not path.is_file():
            raise RuntimeError('guest refresh image build is incomplete: ' + str(path))
    for key, path in [('image_sha256', build/'arch/x86/boot/bzImage'),
                      ('btf_sha256', build/'vmlinux')]:
        expected = request.get(key)
        if expected:
            with path.open('rb') as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            if actual != expected:
                raise RuntimeError('queued guest artifact changed: ' + str(path))
    archive = request.get('libbpf_archive')
    if archive:
        archive = Path(archive).resolve()
        if not archive.is_file():
            raise RuntimeError('guest refresh libbpf archive is missing: ' + str(archive))
    # Fresh source compilation consumes the new descriptor BTF. Never replay
    # numeric KOperation bindings or the old image's permission table.
    argv = [*evaluation_command(str(runner.ROOT / 'tools/eval/whole_image/run.py')), '--jobs', str(args.jobs),
            '--batch-size', str(args.batch_size), '--watch', '--kernel-build', str(build)]
    # Native preparation belongs to the explicitly queued registered image,
    # never an inherited list from the preceding verifier guest.
    for name in ('native_set', 'native_preparation_set', 'native_boundary_data', 'native_support'):
        if request.get(name):
            argv.extend(['--'+name.replace('_', '-'), str(Path(request[name]).resolve())])
    if args.load_jobs is not None:
        argv.extend(['--load-jobs', str(args.load_jobs)])
    if args.publish:
        argv.append('--publish')
    if archive:
        os.environ['EBPFOS_LIBBPF_ARCHIVE'] = str(archive)
    marker.rename(marker.with_suffix('.running.json'))
    print('completed baseline/timing; refreshing sole guest descriptors: ' + str(build), flush=True)
    os.execv(sys.executable, argv)
