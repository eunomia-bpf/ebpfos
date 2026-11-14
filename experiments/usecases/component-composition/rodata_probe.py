#!/usr/bin/env python3
"""Boot the shared AOT image with selected kernel arguments and record completion.

The default rodata=off probe skips mark_rodata_ro; completion establishes
bootability for that parameter condition, without localizing the underlying
defect. A caller can omit that parameter for a protected-boot check.

usage: python3 experiments/usecases/component-composition/rodata_probe.py \
    --tree T --run NAME [--kernel-args 'rodata=off'] [--memory 8192]
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))

from tools.kvm_guest import guest  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--run', required=True)
    parser.add_argument('--kernel-args', default='rodata=off')
    parser.add_argument('--memory', type=int, default=8192)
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
    # guest() writes the transcript as <label>-serial.log.gz; the returned body
    # is the archive, not the console text, so read the file it records.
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