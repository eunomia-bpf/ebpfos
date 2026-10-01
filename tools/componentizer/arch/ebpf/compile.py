#!/usr/bin/env python3
"""Compile an unmodified kernel C file with the out-of-tree BPF arch headers."""
import argparse
import os
import pathlib
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=pathlib.Path, required=True)
    parser.add_argument("--unit", choices=("eventfd", "pipe"), default="eventfd")
    parser.add_argument("--generated", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path)
    parser.add_argument("--object", action="store_true", help="diagnostic backend attempt")
    parser.add_argument("--package", action="store_true", help="select unit entry closure in LLVM")
    parser.add_argument("--cpu", default="v3", help="LLVM BPF CPU (default: v3)")
    args = parser.parse_args()
    if args.package and not args.plugin:
        parser.error("--package requires --plugin")
    root = pathlib.Path(__file__).resolve().parents[4]
    source = args.source.resolve()
    generated = args.generated.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "clang-version.txt").write_text(
        subprocess.run(["clang", "--version"], capture_output=True, text=True,
                       check=True).stdout
    )
    overlay = out / "overlay"
    asm = overlay / "asm"
    asm.mkdir(parents=True, exist_ok=True)
    (overlay / "generated").mkdir(exist_ok=True)
    for folder in (source / "include/asm-generic", source / "include/uapi/asm-generic"):
        for header in folder.glob("*.h"):
            link = asm / header.name
            if not link.exists():
                link.symlink_to(header)
    (overlay / "generated/autoconf.h").write_text(
        "#define CONFIG_64BIT 1\n#define CONFIG_SMP 1\n"
        "#define CONFIG_NR_CPUS 4\n"
        "#define CONFIG_EVENTFD 1\n"
        "#define CONFIG_THREAD_INFO_IN_TASK 1\n"
        "#define CONFIG_TINY_RCU 1\n#define CONFIG_TINY_SRCU 1\n"
        "#define CONFIG_HZ_250 1\n#define CONFIG_HZ 250\n"
    )
    command = [
        "clang", "--target=bpf", "-mcpu=" + args.cpu, "-O2", "-g",
        "-nostdinc", "-D__KERNEL__",
        "-std=gnu11", "-fms-extensions", "-fno-strict-aliasing",
        "-I", str(root / "tools/componentizer/arch/ebpf/include"),
        "-I", str(overlay), "-I", str(generated / "include"),
        "-I", str(source / "include"), "-I", str(source / "include/uapi"),
        "-I", str(generated / "include/generated/uapi"),
        "-include", str(source / "include/linux/compiler-version.h"),
        "-include", str(source / "include/linux/kconfig.h"),
        "-MD", "-MF", str(out / (args.unit + ".d")),
    ]
    if args.plugin:
        command.append("-fpass-plugin=" + str(args.plugin.resolve()))
    command += ["-c" if args.object else "-S"]
    if not args.object:
        command.append("-emit-llvm")
    command += [str(source / "fs" / (args.unit + ".c")), "-o",
                str(out / (args.unit + (".o" if args.object else ".ll")))]
    (out / ("object-command.txt" if args.object else "ir-command.txt")).write_text(
        shlex.join(command) + "\n"
    )
    env = os.environ.copy()
    env["Z_COMPONENTIZER_DIR"] = str(out)
    if args.package:
        env["Z_COMPONENT_PACKAGE"] = "1"
    result = subprocess.run(command, cwd=out, capture_output=True, text=True, env=env)
    (out / ("object.log" if args.object else "ir.log")).write_text(
        result.stdout + result.stderr
    )
    if (out / (args.unit + ".d")).exists():
        dependencies = (out / (args.unit + ".d")).read_text().replace("\\\n", " ").split()
        provided = []
        for path in dependencies:
            if path.startswith(str(root / "tools/componentizer/arch/ebpf/include/asm")):
                provided.append("override " + pathlib.Path(path).name)
            elif path.startswith(str(overlay / "asm")):
                provided.append("generic " + pathlib.Path(path).name)
        (out / "arch-headers.txt").write_text("\n".join(sorted(set(provided))) + "\n")
    print(f"compile_exit={result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
