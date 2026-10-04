#!/usr/bin/env python3
"""Run the cut compiler with the proven static-stack-snapshot lowering.

This keeps the shared whole-kernel driver untouched while other lanes edit it.
The LLVM transform is applied immediately before BPF codegen, and only a
module with a proven removable stack snapshot replaces the codegen input.
"""

import argparse
import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DRIVER = ROOT / "tools/componentizer/whole_kernel/run.py"


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--static-stack-plugin", type=Path, required=True)
    parser.add_argument("--driver", type=Path, default=DEFAULT_DRIVER)
    args, remaining = parser.parse_known_args()
    plugin = args.static_stack_plugin.resolve()
    driver_path = args.driver.resolve()
    if not plugin.is_file():
        parser.error(f"plugin does not exist: {plugin}")

    sys.path.insert(0, str(DEFAULT_DRIVER.parent))
    spec = importlib.util.spec_from_file_location("whole_kernel_cut_driver", driver_path)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    original_command = driver.command

    def command(argv, log, env=None, timeout=120):
        argv = list(argv)
        if argv and str(argv[0]) == "llc" and any(
                form in argv for form in ("-filetype=obj", "-filetype=asm")):
            source = Path(argv[-3])
            if source.suffix == ".bc":
                lowered = source.with_name(source.stem + "-static-stack.bc")
                pass_log = Path(log).with_name("static-stack-" + Path(log).name)
                rc = original_command(
                    ["opt", "-load-pass-plugin=" + str(plugin),
                     "-passes=ebpfos-static-stack-save,verify", source,
                     "-o", lowered], pass_log, env, timeout)
                if rc:
                    return rc
                if "V_STATIC_STACK_REMOVED\t" in pass_log.read_text():
                    argv[-3] = lowered
                else:
                    lowered.unlink()
        return original_command(argv, log, env, timeout)

    driver.command = command
    sys.argv = [str(driver_path), *remaining]
    driver.main()


if __name__ == "__main__":
    main()
