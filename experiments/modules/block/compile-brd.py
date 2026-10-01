#!/usr/bin/env python3
"""Try unchanged drivers/block/brd.c against the shared BPF arch port."""
import argparse
import importlib.util
import pathlib
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--object", action="store_true")
    parser.add_argument("--clang", default="clang")
    parser.add_argument("--mcpu", default="v3")
    parser.add_argument("--no-debug", action="store_true")
    args = parser.parse_args()
    root = pathlib.Path(__file__).resolve().parents[3]
    source = root / "kernel"
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    arch = root / "tools/componentizer/arch/ebpf"
    spec = importlib.util.spec_from_file_location("ebpf_arch_compile", arch / "compile.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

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
        "#define CONFIG_64BIT 1\n#define CONFIG_SMP 1\n#define CONFIG_NR_CPUS 4\n"
        "#define CONFIG_BLK_DEV_RAM 1\n#define CONFIG_BLK_DEV_RAM_COUNT 1\n"
        "#define CONFIG_BLK_DEV_RAM_SIZE 32768\n"
        "#define CONFIG_THREAD_INFO_IN_TASK 1\n#define CONFIG_TINY_RCU 1\n"
        "#define CONFIG_TINY_SRCU 1\n#define CONFIG_HZ_250 1\n#define CONFIG_HZ 250\n"
    )
    command = [
        args.clang, "--target=bpf", f"-mcpu={args.mcpu}", "-O2", "-nostdinc",
        "-D__KERNEL__", "-DMODULE", "-std=gnu11", "-fms-extensions",
        "-fno-strict-aliasing", "-I", str(arch / "include"),
        "-I", str(overlay), "-I", str(source / "include"),
        "-I", str(source / "include/uapi"),
        "-include", str(source / "include/linux/compiler-version.h"),
        "-include", str(source / "include/linux/kconfig.h"),
    ]
    if not args.no_debug:
        command.append("-g")
    module.generate_headers(source, out, command)
    command += (["-c"] if args.object else ["-S", "-emit-llvm"])
    command += [str(source / "drivers/block/brd.c"),
                "-o", str(out / ("brd.o" if args.object else "brd.ll"))]
    (out / ("object-command.txt" if args.object else "command.txt")).write_text(
        shlex.join(command) + "\n")
    result = subprocess.run(command, capture_output=True, text=True)
    (out / ("object.log" if args.object else "compile.log")).write_text(
        result.stdout + result.stderr)
    print(f"compile_exit={result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
