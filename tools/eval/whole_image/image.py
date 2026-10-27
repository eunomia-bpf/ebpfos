"""Rebuild a committed L1 image in bounded node scratch, then run the census.

Canonical IR, BTF and images are borrowed in place. Only source and the small
kernel configuration are materialized. Temporary build files stay in --work.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[3]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')
sys.path.insert(0, str(ROOT))
from tools.eval.whole_image.scratch_space import ROOT as SCRATCH, CAP_BYTES, RESERVE_BYTES, allocated


from tools.eval.cli import command as evaluation_command

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=SCRATCH / 'image')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--pin', default='HEAD')
    parser.add_argument('--pahole', type=Path)
    parser.add_argument('--jobs', type=int, default=os.cpu_count())
    parser.add_argument('--max-build-gib', type=int, default=16)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--then-census', action='store_true')
    args = parser.parse_args()
    work = args.work.resolve()
    if not work.is_relative_to(SCRATCH):
        parser.error('regenerable image builds belong under ' + str(SCRATCH))
    source, image, temporary = work / 'source', work / 'image', work / 'tmp'
    for path in [work, args.out, args.report, temporary]:
        path.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, TMPDIR=str(temporary))
    pin = subprocess.check_output(['git', '-C', ROOT / 'kernel', 'rev-parse', args.pin], text=True).strip()
    state = dict(pin=pin, work=str(work), image=str(image), started_at=time.time(),
                 phase='building', external_scratch_bytes=allocated(work), canonical_assets_copied=0)

    def record(name, value):
        (args.out / (name + '.json.gz')).write_bytes(gzip.compress(json.dumps(value).encode()))

    def save():
        state['external_scratch_bytes'] = allocated(work)
        record('state', state)
        target = ROOT / '.build/wk-whole-kernel/image-restart-current.json'
        target.write_text(json.dumps(state, indent=2) + '\n')

    def run(label, command, cwd=ROOT):
        command = list(map(str, command))
        state.update(phase=label)
        save()
        record(label + '-command', dict(argv=command))
        stopped = threading.Event()
        with gzip.open(args.out / (label + '.log.gz'), 'wb') as log:
            process = subprocess.Popen(command, cwd=cwd, env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
            def monitor():
                while not stopped.wait(15):
                    size = allocated(work)
                    free = shutil.disk_usage(work).free
                    if size > args.max_build_gib * (1 << 30) or allocated(SCRATCH) >= CAP_BYTES - RESERVE_BYTES or free < (1 << 30):
                        record(label + '-disk-stop', dict(build_bytes=size, scratch_free_bytes=free))
                        os.killpg(process.pid, signal.SIGTERM)
                        return
            watcher = threading.Thread(target=monitor, daemon=True)
            watcher.start()
            try:
                for block in iter(lambda: process.stdout.read(65536), b''):
                    log.write(block)
                    log.flush()
                code = process.wait()
            finally:
                stopped.set()
                watcher.join()
        record(label + '-exit', dict(returncode=code))
        if code:
            raise RuntimeError(label + ' failed; compressed log retained')

    save()
    try:
        if not args.resume:
            source.mkdir(exist_ok=False)
            image.mkdir(exist_ok=False)
            # This is committed source, not an image or canonical IR copy.
            with subprocess.Popen(['git', '-C', ROOT / 'kernel', 'archive', pin], stdout=subprocess.PIPE) as archive:
                subprocess.run(['tar', '-xf', '-', '-C', source], stdin=archive.stdout, check=True)
                archive.stdout.close()
                if archive.wait():
                    raise RuntimeError('source archive failed')
            (image / '.config').write_bytes((CANONICAL / 'kernel.config').read_bytes())
        pahole = args.pahole.resolve() if args.pahole else work / 'pahole/build/pahole'
        if not pahole.exists():
            dependency = work / 'pahole/source'
            if not dependency.exists():
                run('pahole-source', ['git', 'clone', '--depth', '1', '--branch', 'v1.31',
                    '--recurse-submodules', '--shallow-submodules',
                    'https://git.kernel.org/pub/scm/devel/pahole/pahole.git', dependency])
            run('pahole-configure', ['cmake', '-S', dependency, '-B', pahole.parent, '-DCMAKE_BUILD_TYPE=Release'])
            run('pahole-build', ['cmake', '--build', pahole.parent, '-j', args.jobs])
        run('pahole-version', [pahole, '--version'])
        run('module-config', [source / 'scripts/config', '--file', image / '.config',
            '-e', 'MODULES', '-e', 'MODULE_UNLOAD', '-e', 'LIVEPATCH', '-d', 'UNWINDER_GUESS', '-e', 'UNWINDER_ORC'])
        make = ['make', '-C', source, 'O=' + str(image), 'LLVM=-18', 'LLVM_IAS=1',
                'PAHOLE=' + str(pahole), 'LD=ld.lld-18 --threads=2', '-j' + str(args.jobs)]
        run('configure', [*make, 'olddefconfig'])
        (args.out / 'config.gz').write_bytes(gzip.compress((image / '.config').read_bytes()))
        run('kernel-build', [*make, 'bzImage', 'modules'])
        run('libbpf-build', ['make', '-C', source / 'tools/lib/bpf', '-j' + str(args.jobs)])
        state.update(phase='built', completed_at=time.time(),
            image_sha256=hashlib.sha256((image / 'arch/x86/boot/bzImage').read_bytes()).hexdigest())
        save()
        (args.report / 'analysis.md').write_text(
            f"A committed-source image at kernel {pin} was rebuilt under `{work}` after the pod eviction; "
            "the canonical configuration adds module/livepatch support for the comparison arm. This is host "
            "preparation, with no new verifier admission or KVM link count. Canonical IR, BTF and images "
            f"were not copied; node scratch is capped at 40 GB across WK. Raw: `{args.out}/`; [CSV](results.csv).\n")
        (args.report / 'results.csv').write_text(
            'metric,value\nkernel_pin,' + pin + '\nexternal_scratch_bytes,' + str(allocated(work)) + '\nnode_scratch_cap_bytes,40000000000\ncanonical_assets_copied,0\nkvm_runs,0\n')
        if args.then_census:
            run('census-launch', [*evaluation_command(ROOT / 'tools/eval/whole_image/link_census.py'),
                '--kernel-build', image, '--jobs', args.jobs, '--guest-jobs', '4', '--detach'])
    except Exception as error:
        state.update(phase='failed', error=str(error))
        save()
        raise
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
