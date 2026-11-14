"""Kernel zeroing and memory-fill paths, Native against the compiled image.

A static program (zero_pages.c) touches fresh anonymous pages, reads /dev/zero at every
length and alignment, and maps a hole of a tmpfs file; every result line is compared
between the Native guest and the compiled guest, and both must report no nonzero byte.
It is the guest-level check of the eight-byte store widening of REP STOS and memset
(host differentials: tools/componentizer/plan/test_asm_string_store.py,
test_memset_loops.py).

usage (queue: python3 -m tools.jobs submit --kvm --lane CORE -- ...):
  python3 experiments/correctness/widen/run.py --tree T --out DIR
"""
import argparse
import gzip
import subprocess
import sys
import json
from datetime import datetime, timezone
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock  # noqa: E402
import fcntl  # noqa: E402

LAUNCH = '''exec 2>/output/controller.stderr
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /tmp /dev
/bin/busybox mount -t tmpfs none /tmp
/zero_pages > /output/zero_pages.out 2>&1
echo $? > /output/zero_pages.rc
/bin/busybox dmesg > /output/dmesg
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    binary = out/'zero_pages'
    subprocess.run(['gcc', '-O1', '-static', str(Path(__file__).with_name('zero_pages.c')), '-o', str(binary)], check=True)
    results, incomplete = {}, {}
    # Identity and both launches under the tree's SHARED lock, so a rebuild
    # cannot replace an image between the stat and the second boot
    # (KOPS, 2026-11-14).
    with file_lock(tree/'.lock', fcntl.LOCK_SH):
        # Identity is read inside the lock, so it names the images the guest
        # below actually boots.
        identity = {}
        for arm in ('native', 'aot'):
            image = tree/'inputs'/(arm+'.bzImage')
            stat = image.stat() if image.is_file() else None
            identity[arm] = dict(size=stat.st_size if stat else None,
                                 mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
                                 .isoformat(timespec='seconds') if stat else None)
        (out/'images.json').write_text(json.dumps(identity, indent=1) + '\n')
        for arm in ('native', 'aot'):
            work = out/('work-'+arm)
            work.mkdir(exist_ok=True)
            try:
                guest(work, out/arm, tree/'inputs'/(arm+'.bzImage'), {'zero_pages': binary},
                      LAUNCH, 'run', memory_mib=2048, timeout_seconds=900, retire_staging=True)
            except RuntimeError as error:
                if 'guest incomplete' not in str(error):
                    raise
                # guest() raises before writing run-output.tar.gz, and a reused
                # output directory can hold a stale one; read neither.
                incomplete[arm] = str(error)
                results[arm] = ('', '')
                continue
            archive = tarfile.open(out/arm/'run-output.tar.gz')
            results[arm] = (archive.extractfile('./zero_pages.rc').read().decode().strip(),
                            archive.extractfile('./zero_pages.out').read().decode())
    # Two arms that both died have equal empty results; that is not agreement.
    compared = bool(results['native'][0] and results['aot'][0])
    same = compared and results['native'] == results['aot']
    clean = all('nonzero=0' in line or 'bad=0' in line or not ('nonzero' in line or 'bad=' in line)
                for line in results['aot'][1].splitlines())
    (out/'result.txt').write_text('native rc=%s\n%s\naot rc=%s\n%s\nsame=%s compared=%s clean=%s\n' % (
        results['native'][0] or 'absent', results['native'][1],
        results['aot'][0] or 'absent', results['aot'][1], same, compared, clean))
    if incomplete:
        (out/'incomplete.json').write_text(json.dumps(incomplete, indent=1) + '\n')
    print('same=%s compared=%s clean=%s rc=%s/%s' % (
        same, compared, clean, results['native'][0] or 'absent', results['aot'][0] or 'absent'))
    sys.exit(0 if (same and clean and results['aot'][0] == '0') else 1)


if __name__ == '__main__':
    main()
