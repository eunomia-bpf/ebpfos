#!/usr/bin/env python3
"""Prepare a historical stable TTY fix through the common source/link pipeline."""
import argparse
import base64
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
FUNCTION = 'tty_termios_encode_baud_rate'
UPSTREAM = 'fada18c48d774b9e837928ecdce6a5d5fdd11ee7'
STABLE = '49c90d012ab47625e0b41a1d8d49b3ce1ca8a5a7'
CLEAR = '\ttermios->c_cflag &= ~(CBAUD << IBSHIFT);\n'

def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode()))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frontend-tools', type=Path,
                        help='reuse a retained native-context frontend toolkit')
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(out/'launch.claim', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.write(descriptor, str(os.getpid()).encode())
    os.close(descriptor)
    started = time.monotonic_ns()
    status = 1
    try:
        work.mkdir(parents=True, exist_ok=True)
        # Borrow the image/BTF; retain only this selected upstream C unit.
        source_tree = ROOT/'kernel'
        fixed = (source_tree/'drivers/tty/tty_baudrate.c').read_text()
        assert fixed.count(CLEAR) == 1
        before = fixed.replace(CLEAR, '', 1)
        source_url = 'https://android.googlesource.com/kernel/common/+/' + STABLE + '?format=TEXT'
        upstream = base64.b64decode(urllib.request.urlopen(source_url, timeout=60).read())
        assert UPSTREAM.encode() in upstream and b'tty: fix termios input-speed encoding' in upstream
        (out/'stable-commit.txt.gz').write_bytes(gzip.compress(upstream))
        packed(out/'protocol.json.gz', dict(function=FUNCTION, upstream=UPSTREAM, stable=STABLE,
            source_url=source_url, historical_replay=True, image_already_contains_fix=True,
            change='reverse only the CIBAUD clearing statement for the before version',
            stage='common source compilation, real guest verification, entry preparation',
            livepatch='not measured; canonical CONFIG_MODULES is disabled',
            process_scope='not yet exercised; preparation is not a switch or benefit measurement'))
        base = json.loads(gzip.decompress((ROOT/'results/rt-storage-binding-source-batches-20261021-01/prepare-command.json.gz').read_bytes()))['argv']
        base[base.index('--functions-file')] = '--manifest'
        manifest = work/'manifest.json'
        rows = []
        for index, (version, text) in enumerate([('before', before), ('fixed', fixed)], 1):
            source = work/(version+'.c')
            source.write_text(text)
            (out/(version+'.c.gz')).write_bytes(gzip.compress(text.encode()))
            rows.append(dict(id=index, version=version, function=FUNCTION, source=str(source),
                source_build='/var/tmp/sc-native-inline-cr4-20261012/image',
                source_command='drivers/tty/.tty_baudrate.o.cmd', module='drivers/tty'))
        manifest.write_text(json.dumps(rows))
        selected = work/'selected.def'
        selected.write_bytes(gzip.decompress((ROOT/'results/rt-credential-write-source-batches-20261022-01/selected-user-write.def.gz').read_bytes()))
        image = Path('/var/tmp/rt-credential-write-source-batches-20261022-01/final-image')
        tools = Path('/var/tmp/rt-group-query-changing-credentials-20261022-01/repair')
        frontend = args.frontend_tools.resolve() if args.frontend_tools else work/'frontend-tools'
        if args.frontend_tools is None:
            build = subprocess.run(['python3', str(ROOT / 'tools/compiler.py'), 'native-set', 'build-native-contexts',
                                    str(frontend)], cwd=ROOT, capture_output=True)
            (out/'frontend-build.log.gz').write_bytes(gzip.compress(build.stdout+build.stderr))
            packed(out/'frontend-build-exit.json.gz', dict(returncode=build.returncode))
            build.check_returncode()
        registry = Path('/var/tmp/sc-native-inline-cr4-20261012/image/source/include/linux/ebpfos_native_set.def')
        (out/'native-registry.def.gz').write_bytes(gzip.compress(registry.read_bytes()))
        runtime_tools = work/'runtime-tools'
        runtime_tools.mkdir()
        rebuilt = {'entry-abi', 'entry-points', 'entry-points-emitted', 'register-entry',
                   'register-entry-tested', 'private-arguments', 'process-version-router'}
        for tool in (tools/'runtime-tools').iterdir():
            if tool.name not in rebuilt:
                (runtime_tools/tool.name).symlink_to(tool)
        build = subprocess.run(['python3', str(ROOT / 'tools/compiler.py'), 'component-link', 'build-entry',
                                str(runtime_tools)], cwd=ROOT, capture_output=True)
        (out/'entry-build.log.gz').write_bytes(gzip.compress(build.stdout+build.stderr))
        packed(out/'entry-build-exit.json.gz', dict(returncode=build.returncode))
        build.check_returncode()
        for flag, value in [('--manifest', manifest), ('--work', work/'pipeline'),
                ('--out', out/'pipeline'), ('--source-tree', source_tree),
                ('--source-plugin', frontend/'source-boundaries.so'),
                ('--compiler-tools', tools/'compiler-tools'), ('--runtime-tools', runtime_tools),
                ('--btf', image/'vmlinux'), ('--image', image/'arch/x86/boot/bzImage'),
                ('--native-set', selected), ('--native-registry', registry)]:
            base[base.index(flag)+1] = str(value)
        packed(out/'command.json.gz', dict(argv=base))
        with (work/'pipeline.log').open('wb') as stream:
            result = subprocess.run(base, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        (out/'pipeline.log.gz').write_bytes(gzip.compress((work/'pipeline.log').read_bytes()))
        (work/'pipeline.log').unlink()
        packed(out/'pipeline-exit.json.gz', dict(returncode=result.returncode))
        status = result.returncode
    finally:
        packed(out/'runner-exit.json.gz', dict(returncode=status, elapsed_ns=time.monotonic_ns()-started))
        (out/'run.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    return status

if __name__ == '__main__':
    raise SystemExit(main())
