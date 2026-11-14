#!/usr/bin/env python3
"""Boot the shared AOT image with selected kernel arguments and record completion.

The default rodata=off probe skips mark_rodata_ro; completion establishes
bootability for that parameter condition, without localizing the underlying
defect. A caller can omit that parameter for a protected-boot check.

usage: python3 experiments/usecases/component-composition/rodata_probe.py \
    --tree T --run NAME [--kernel-args 'rodata=off'] [--memory 8192]
"""
import argparse
import fcntl
from contextlib import nullcontext
import gzip
import json
from datetime import datetime, timezone
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from tools.kvm_guest import guest  # noqa: E402
from tools.common import file_lock  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--kernel-args', default='rodata=off')
    parser.add_argument('--memory', type=int, default=8192)
    # pipeline_run.sh holds T/.lock EXCLUSIVE for the whole of a writer run,
    # through make and therefore through this probe. flock on a distinct open
    # description conflicts even inside one process tree, so a second SH open
    # here would wait on its own ancestor forever. The caller declares that
    # outer lease, and only that declaration skips the probe's own lock
    # (KOPS, 2026-11-14).
    #
    # This probe is the only lock-taking entry point invoked from a pipeline
    # recipe: the three correctness runners and the two composition runners are
    # not called from any .mk or .sh file, so they cannot inherit a lease and
    # need no declaration. Checked by search over .mk/.sh/.py for each path.
    parser.add_argument('--tree-lock-held', action='store_true')
    args = parser.parse_args()

    tree = args.tree.resolve()
    out = tree/'raw'/('rodata-probe-'+args.run)
    out.mkdir(parents=True, exist_ok=True)

    # The guest runs one command and records it; RT_COMPONENT_COMPLETE is the
    # marker the launcher waits for, so the script prints it last.
    script = '''#!/bin/sh
echo RODATA_PROBE begin
cat /proc/cmdline
echo RODATA_PROBE complete
echo RT_COMPONENT_COMPLETE
'''
    # files maps a name in the guest's / to a HOST PATH: kvm_guest copies it
    # with shutil.copyfile(source, target), so bytes raise FileNotFoundError.
    (out/'probe.sh').write_text(script)
    files = {'probe.sh': out/'probe.sh'}
    # The probe names the image it boots, and reads that identity inside the
    # tree's SHARED lock alongside the boot itself: after 800 replaces the
    # artifact, a boot in flight would otherwise be labelled with whichever
    # image happened to be there when the record was written (KOPS, 2026-11-14).
    held = nullcontext() if args.tree_lock_held else file_lock(tree/'.lock', fcntl.LOCK_SH)
    with held:
        image = tree/'inputs'/'aot.bzImage'
        stat = image.stat() if image.is_file() else None
        (out/'images.json').write_text(json.dumps(dict(aot=dict(
            size=stat.st_size if stat else None,
            mtime=datetime.fromtimestamp(stat.st_mtime, timezone.utc)
            .isoformat(timespec='seconds') if stat else None)), indent=1) + '\n')
        # A boot of the broken artifact panics, so guest() raises 'guest
        # incomplete' before returning. That IS the result the caller wants
        # (panic, RIP, no completion marker), so record it rather than propagate.
        try:
            guest(out/'staging', out, tree/'inputs/aot.bzImage', files,
                  'sh /probe.sh', 'probe',
                  memory_mib=args.memory, kernel_args=args.kernel_args,
                  timeout_seconds=600)
        except RuntimeError as error:
            if 'guest incomplete' not in str(error):
                raise
            (out/'incomplete.json').write_text(json.dumps(dict(reason=str(error))) + '\n')
    recorded = out/'probe-serial.log.gz'
    text = gzip.decompress(recorded.read_bytes()).decode(errors='replace') if recorded.is_file() else ''
    (out/'serial.log').write_text(text)
    result = {
        'kernel_args': args.kernel_args,
        'memory_mib': args.memory,
        'panic': 'Kernel panic' in text,
        'rip': next((line for line in text.splitlines() if 'RIP: 0010' in line), None),
        'cmdline_line': next((line for line in text.splitlines() if 'BOOT_IMAGE' in line), None),
        'complete': 'RODATA_PROBE complete' in text,
        'rt_complete': 'RT_COMPONENT_COMPLETE' in text,
        'serial_bytes': len(text),
        # A boot that completes can still carry warnings, so the flag-warning
        # count and the callbacks they name are recorded separately from
        # completion: 'returned with disabled interrupts' is printed once per
        # offending initcall, with its callee in the same line.
        'irq_warnings': text.count('returned with disabled interrupts'),
        'irq_warning_callbacks': sorted({
            line.split('returned with disabled interrupts')[0].split()[-1]
            for line in text.splitlines()
            if 'returned with disabled interrupts' in line}),
    }
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return 0 if result['rt_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())