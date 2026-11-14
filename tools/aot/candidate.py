"""Boot a candidate AOT image, then install it only if that boot passed.

`tools/aot/build.py --stage <dir>` leaves the image products in the job's own
raw folder and touches nothing in `inputs/`. This module is the step between
that stage and the installed image:

    candidate.py boot    --stage DIR --raw DIR      assert the candidate boots
    candidate.py install --stage DIR --inputs DIR   copy it in, if it booted

Why it exists: before this, `_build` copied `aot.bzImage` straight into
`inputs/`, so a link that produced a panicking kernel destroyed the image that
had been booting. On 2026-11-13 that cost every boot-dependent measurement
seventeen hours (coordination.md, 2026-11-14). A candidate now replaces the
installed image only after it boots, and a failed candidate stays in `raw/`
(raw is never deleted) while `inputs/` keeps the image that worked.

The boot is the same `tools/kvm_guest` launch every other guest uses, so a
pass here means the image reaches userspace and runs an unmodified binary, not
merely that the kernel decompressed. The pass condition is both:

  - the serial log contains `RT_COMPONENT_COMPLETE`, and
  - the serial log contains no `BUG:`, `Oops:` or `Kernel panic` line.

`install` re-checks that the candidate's own boot receipt says pass, so running
it twice, or after a failure, cannot install an unbooted image.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

from tools.aot.outputs import replace_if_changed

PRODUCTS = ('aot.vmlinux', 'aot.bzImage', 'kernel.config')
FAILURE_MARKS = ('BUG:', 'Oops:', 'Kernel panic', 'general protection fault')


def _probe():
    """What the candidate image must reach: userspace, a mounted /output, and a
    program that ran. `guest()` writes the guest's own init, which runs this
    launch, then exports /output and prints the completion mark itself - so the
    launch must not power off, or the export never happens (job 835, 2026-11-14).
    `files` maps a name in the guest filesystem to a host path."""
    script = ('/bin/busybox cat /proc/version > /output/version\n'
              '/bin/busybox cat /proc/cpuinfo > /output/cpuinfo\n'
              '/bin/busybox nproc > /output/nproc\n')
    return script, {}


def boot(stage, raw, *, memory_mib=2048, timeout_seconds=600, cpus=4):
    from tools.kvm_guest import guest
    stage, raw = Path(stage).resolve(), Path(raw).resolve()
    image = stage/'aot.bzImage'
    if not image.is_file():
        raise SystemExit('no candidate image at %s' % image)
    raw.mkdir(parents=True, exist_ok=True)
    out = raw/'candidate-boot'
    passed, serial = False, ''
    launch, files = _probe()
    try:
        guest(raw, out, image, files, launch, 'candidate-boot',
              memory_mib=memory_mib, timeout_seconds=timeout_seconds, cpus=cpus)
        passed = True
    except RuntimeError as error:
        passed = False
        serial = str(error)
    # guest() packs the serial transcript as <label>-serial.log.gz beside the label
    # directory; read what it actually wrote, not a guessed name.
    logs = sorted(out.glob('*-serial.log*')) if out.is_dir() else []
    body = ''
    for log in logs:
        if log.suffix == '.gz':
            import gzip
            body += gzip.open(log, 'rt', errors='replace').read()
        else:
            body += log.read_text(errors='replace')
    body += serial
    found = [mark for mark in FAILURE_MARKS if mark in body]
    complete = 'RT_COMPONENT_COMPLETE' in body
    if found:
        passed = False
    if not complete:
        passed = False
    receipt = dict(candidate=str(image), raw=str(out), passed=passed,
                   complete_mark=complete, failure_marks=found,
                   product_sizes={name: (stage/name).stat().st_size
                                  for name in PRODUCTS if (stage/name).is_file()})
    (raw/'candidate-boot.json').write_text(json.dumps(receipt, indent=2)+'\n')
    return passed, receipt


def install(stage, inputs, raw):
    """Copy the candidate products into `inputs/`, only if its boot receipt passed."""
    stage, inputs, raw = Path(stage).resolve(), Path(inputs).resolve(), Path(raw).resolve()
    receipt_path = raw/'candidate-boot.json'
    if not receipt_path.is_file():
        raise SystemExit('no boot receipt at %s: boot the candidate first' % receipt_path)
    receipt = json.loads(receipt_path.read_text())
    if not receipt.get('passed'):
        raise SystemExit('candidate did not boot (%s); inputs/ left as it was'
                         % ', '.join(receipt.get('failure_marks') or ['no completion mark']))
    inputs.mkdir(parents=True, exist_ok=True)
    for name in PRODUCTS:
        source = stage/name
        if source.is_file():
            replace_if_changed(source, inputs/name)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    for name in ('boot', 'install'):
        sub = actions.add_parser(name)
        sub.add_argument('--stage', type=Path, required=True,
                         help="the candidate directory build.py --stage wrote")
        sub.add_argument('--inputs', type=Path,
                         help="the tree's inputs/ to install into (install only)")
        sub.add_argument('--raw', type=Path, required=True,
                         help='the job\'s own raw folder for the boot receipt')
        if name == 'boot':
            sub.add_argument('--memory-mib', type=int, default=2048)
            sub.add_argument('--cpus', type=int, default=4)
            sub.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    if args.action == 'boot':
        passed, receipt = boot(args.stage, args.raw, memory_mib=args.memory_mib,
                               cpus=args.cpus, timeout_seconds=args.timeout)
        print(json.dumps(receipt, indent=2))
        return 0 if passed else 1
    if not args.inputs:
        raise SystemExit('install needs --inputs')
    print(json.dumps(install(args.stage, args.inputs, args.raw), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())