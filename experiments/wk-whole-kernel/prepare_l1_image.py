#!/usr/bin/env python3
"""Build a committed generic kernel without the shared checkout's private fixtures."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from kernel_comparison import configuration_delta

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value, sort_keys=True).encode()))


def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            sha.update(block)
    return sha.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin', required=True)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--link-threads', type=int, default=1,
                        help='host LLD threads; independent of Make jobs and verifier limits')
    parser.add_argument('--refresh', action='store_true', help='queue an L1 descriptor refresh after the current baseline and single-plugin timing, without redoing the initial stock comparison')
    parser.add_argument('--resume', action='store_true', help='continue the same interrupted committed-source build without replacing its evidence')
    parser.add_argument('--rebuild', action='store_true',
                        help='with --resume, repeat a completed build under a corrected host recipe and retain its evidence')
    args = parser.parse_args()
    pin = subprocess.check_output(['git', '-C', str(ROOT / 'kernel'), 'rev-parse', args.pin], text=True).strip()
    build = ROOT / '.build' / ('wk-typed-store-' + pin[:9])
    source, image = build / 'source', build / 'image'
    raw = ROOT / 'results' / ('wk-typed-store-image-' + pin[:9])
    stem = ROOT / 'docs/history/wk-runs' / ('wk-typed-store-image-' + pin[:9])
    started = time.monotonic()
    state = dict(scope='host-only committed-kernel image preparation; no KVM or whole-image verdict',
                 pin=pin, source=str(source), kernel_build=str(image), jobs=args.jobs,
                 link_threads=args.link_threads,
                 canonical_configuration=str(CANONICAL / 'kernel.config'),
                 configuration_delta=None, state='building', queued=False, canonical_assets_copied=False,
                 private_fixture_source=False, refresh=args.refresh)
    commands = []
    if args.resume:
        with gzip.open(raw / 'state.json.gz', 'rt') as stream:
            previous = json.load(stream)
        with gzip.open(raw / 'commands.json.gz', 'rt') as stream:
            commands = json.load(stream)
        if previous['pin'] != pin or (previous['state'] == 'built' and not args.rebuild):
            raise RuntimeError('resume requires this same unfinished committed image')
        state.update(previous)
        attempt = state.get('resume_count', 0) + 1
        state.update(state='building', jobs=args.jobs, link_threads=args.link_threads,
                     queued=False, resume_count=attempt, elapsed_seconds=0)
        first = raw / (('rebuilt-' if args.rebuild else 'interrupted-') + str(attempt))
        first.mkdir()
        for name in ['state.json.gz', 'commands.json.gz', 'control.py.gz', 'configuration.log.gz', 'image-build.log.gz']:
            if (raw / name).exists():
                (raw / name).rename(first / name)
        if not source.is_dir() or not (image / '.config').is_file():
            raise RuntimeError('interrupted source/configuration missing; do not reconstruct silently')
    else:
        source.mkdir(parents=True, exist_ok=False)
        image.mkdir()
        raw.mkdir()
    state['controller_pid'] = os.getpid()

    def report():
        packed(raw / 'state.json.gz', state)
        packed(raw / 'commands.json.gz', commands)
        with stem.with_suffix('.csv').open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['key', 'value', 'raw_evidence'])
            for key, value in state.items():
                writer.writerow([key, json.dumps(value, sort_keys=True), 'state.json.gz'])
            for n, command in enumerate(commands):
                writer.writerow([f'command_{n}', json.dumps(command), 'commands.json.gz'])
        stem.with_suffix('.md').write_text(
            '# WK: committed generic L1 image preparation\n\n'
            f"Raw: `{raw.relative_to(ROOT)}/`; [host build/configuration/queue CSV]({stem.name}.csv). "
            f"Generic kernel pin `{pin}` is built from its committed archive into `{image.relative_to(ROOT)}`. "
            'The committed archive excludes any uncommitted checkout changes without overwriting another lane. '
            'Canonical IR/BTF/images are referenced in place and never copied. '
            'Only canonical configuration is copied. LLVM 18 and the existing upstream-global-function pahole build '
            f"use the usual Kbuild recipes, with {state['jobs']} Make jobs and {state['link_threads']} LLD threads. "
            'This is a host build, not execution evidence.\n\n'
            f"State: **{state['state']}**; queue installed: **{state['queued']}**. "
            f"Elapsed current host attempt: {state.get('elapsed_seconds',0):.3f}s "
            '(excluding interruption and any earlier attempt). '
            f"Actual configuration difference: `{json.dumps(state['configuration_delta'],sort_keys=True)}`. "
            f"Failure, if any: `{state.get('failure','none')}`.\n\n"
            + ('On successful build with unchanged configuration, a request refreshes the sole WK guest after its current '
            'baseline and queued single-plugin timing finish. The new source compiler consumes matching descriptor BTF; '
            'old numeric bindings, source field tables and verdicts are not replayed across images. '
            'The previously published stock/L1 comparison remains distinct; this new image has no KVM verdict yet.\n\n'
            if state.get('refresh') else
            'On successful build with unchanged configuration, a request switches the sole WK controller '
            'only after its current stock arm finishes its named-verdict audit and publication. The new '
            '`--kernel-build ... --compare-stock CURRENT --watch` invocation freezes that stock compiler, '
            'compiles freshly against the new descriptor BTF, and publishes both stock and L1 verdicts. '
            'Image-local numeric bindings and exact verdict keys cannot cross images. Limits remain unchanged. '
            'No L1 admission, closure, runtime execution or boot result is available from this build. '
            'The request retains the current complete stock result for the later comparison. '
            'Compressed build logs, state, commands, configuration comparison and this source retain the recipe.\n\n')
            + f"Resumes: {state.get('resume_count',0)}. Previous attempts' exact logs and prior states "
            'remain under `interrupted-N/` or `rebuilt-N/`; absence of an exit record establishes neither a compiler refusal '
            'nor an OOM cause. The resumed controller runs detached from tool transport, reusing the same '
            'committed source/configuration and finished Kbuild objects.\n')

    def command(argv, name):
        commands.append([str(arg) for arg in argv])
        report()
        print('building committed L1 phase: ' + name, flush=True)
        with gzip.open(raw / (name + '.log.gz'), 'wb') as log:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for block in iter(lambda: process.stdout.read(65536), b''):
                log.write(block)
            code = process.wait()
        if code:
            raise RuntimeError(f'{name} exited {code}; full compressed log retained')

    (raw / 'control.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    report()
    try:
        if not args.resume:
            commands.append(['git', '-C', str(ROOT / 'kernel'), 'archive', pin])
            archive = subprocess.Popen(commands[-1], stdout=subprocess.PIPE)
            extract = subprocess.run(['tar', '-xf', '-', '-C', str(source)], stdin=archive.stdout)
            archive.stdout.close()
            if archive.wait() or extract.returncode:
                raise RuntimeError('committed source extraction failed')
        assert not (source / 'kernel/ebpfos/memory_control.c').exists()
        if not args.resume:
            shutil.copyfile(CANONICAL / 'kernel.config', image / '.config')
        make = ['make', '-C', str(source), 'O=' + str(image), 'LLVM=-18',
                'LD=ld.lld-18 --threads=' + str(args.link_threads),
                'PAHOLE=' + str(ROOT / '.build/pahole-globals-upstream/build/pahole'), '-j' + str(args.jobs)]
        command([*make, 'olddefconfig'], 'configuration')
        state['configuration_delta'] = configuration_delta(CANONICAL / 'kernel.config', image / '.config')
        if state['configuration_delta']:
            raise RuntimeError('generic image configuration differs from canonical; request not queued')
        command(['make', '-C', str(source / 'tools/lib/bpf'), '-j' + str(args.jobs)], 'libbpf-build')
        state['libbpf_archive'] = str(source / 'tools/lib/bpf/libbpf.a')
        state['libbpf_sha256'] = digest(Path(state['libbpf_archive']))
        command([*make, 'bzImage'], 'image-build')
        state.update(state='built', image_sha256=digest(image / 'arch/x86/boot/bzImage'),
                     btf_sha256=digest(image / 'vmlinux'))
        marker = ROOT / '.build/wk-whole-kernel' / ('guest-refresh.json' if state.get('refresh') else 'kernel-transition.json')
        temporary = marker.with_suffix('.new.json')
        temporary.write_text(json.dumps(dict(kernel_build=str(image), pin=pin), sort_keys=True))
        temporary.replace(marker)
        state['queued'] = True
    except Exception as error:
        state.update(state='failed', failure=str(error))
        raise
    finally:
        state['elapsed_seconds'] = time.monotonic() - started
        report()
        paths = [str(stem.with_suffix('.md').relative_to(ROOT)), str(stem.with_suffix('.csv').relative_to(ROOT))]
        while (ROOT / '.git/index.lock').exists():
            time.sleep(1)
        subprocess.run(['git', 'add', '--', *paths], cwd=ROOT, check=True)
        subprocess.run(['git', 'commit', '--only', '-m', 'wk: record generic typed-store image build and sequential handoff', '--', *paths], cwd=ROOT, check=True)
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        for attempt in range(6):
            if subprocess.run(['git', 'push', 'origin', 'main'], cwd=ROOT).returncode == 0:
                break
            subprocess.run(['git', 'fetch', 'origin', 'main'], cwd=ROOT, check=True)
            if subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'origin/main'], cwd=ROOT).returncode == 0:
                break
            time.sleep(2)
        else:
            raise RuntimeError('image evidence push failed; raw retained')
        print(json.dumps(state), flush=True)


if __name__ == '__main__':
    main()
