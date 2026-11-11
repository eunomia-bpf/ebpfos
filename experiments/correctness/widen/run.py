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
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest  # noqa: E402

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
    results = {}
    for arm in ('native', 'aot'):
        work = out/('work-'+arm)
        work.mkdir(exist_ok=True)
        guest(work, out/arm, tree/'inputs'/(arm+'.bzImage'), {'zero_pages': binary}, LAUNCH, 'run',
              memory_mib=2048, timeout_seconds=900, retire_staging=True)
        archive = tarfile.open(out/arm/'run-output.tar.gz')
        results[arm] = (archive.extractfile('./zero_pages.rc').read().decode().strip(),
                        archive.extractfile('./zero_pages.out').read().decode())
    same = results['native'] == results['aot']
    clean = all('nonzero=0' in line or 'bad=0' in line or not ('nonzero' in line or 'bad=' in line)
                for line in results['aot'][1].splitlines())
    (out/'result.txt').write_text('native rc=%s\n%s\naot rc=%s\n%s\nsame=%s clean=%s\n' % (
        results['native'][0], results['native'][1], results['aot'][0], results['aot'][1], same, clean))
    print('same=%s clean=%s rc=%s/%s' % (same, clean, results['native'][0], results['aot'][0]))
    sys.exit(0 if same and clean and results['aot'][0] == '0' else 1)


if __name__ == '__main__':
    main()
