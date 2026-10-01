#!/usr/bin/env python3
"""Compile an unmodified kernel C file with the out-of-tree BPF arch headers."""
import argparse
import os
import pathlib
import re
import shlex
import subprocess


def generate_headers(source, out, base_command):
    generated = out / "overlay/generated"
    timeconst = subprocess.run(["bc", "-q", str(source / "kernel/time/timeconst.bc")],
        input="250\n", capture_output=True, text=True, check=True)
    (generated / "timeconst.h").write_text(timeconst.stdout)
    for name, relative, guard, required in (
        ("bounds", "kernel/bounds.c", "__LINUX_BOUNDS_H__",
         {"NR_PAGEFLAGS", "MAX_NR_ZONES", "NR_CPUS_BITS", "SPINLOCK_SIZE"}),
        ("rq-offsets", "kernel/sched/rq-offsets.c", "__RQ_OFFSETS_H__",
         {"RQ_nr_pinned"}),
    ):
        assembly = out / (name + ".s")
        command = base_command + ["-MD", "-MF", str(out / (name + ".d")),
                                  "-S", str(source / relative), "-o", str(assembly)]
        (out / (name + "-command.txt")).write_text(shlex.join(command) + "\n")
        result = subprocess.run(command, capture_output=True, text=True)
        (out / (name + ".log")).write_text(result.stdout + result.stderr)
        result.check_returncode()
        definitions = re.findall(r'\.ascii\s+"->([A-Za-z_0-9]+) ([0-9]+) ',
                                 assembly.read_text())
        if not required <= {key for key, _ in definitions}:
            raise RuntimeError(f"BPF {name} assembly is missing required definitions")
        (generated / (name + ".h")).write_text(
            f"#ifndef {guard}\n#define {guard}\n"
            f"/* Generated from BPF-target {relative}. */\n" +
            "".join(f"#define {key} {value}\n" for key, value in definitions) +
            "#endif\n"
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=pathlib.Path, required=True)
    parser.add_argument("--unit", choices=("eventfd", "pipe", "brd"), default="eventfd")
    parser.add_argument("--generated", type=pathlib.Path,
                        help="optional Kbuild tree for generated UAPI headers")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--plugin", type=pathlib.Path, action="append")
    parser.add_argument("--object", action="store_true", help="diagnostic backend attempt")
    parser.add_argument("--package", action="store_true", help="select unit entry closure in LLVM")
    parser.add_argument("--f-mode", choices=("closure", "function"),
                        help="F lane: select one source function for a verifier probe")
    parser.add_argument("--f-function", help="F lane: source function to probe")
    parser.add_argument("--f-entry-section", choices=("socket", "syscall"),
                        default="socket", help="F lane: probe program type")
    parser.add_argument("--arena", action="store_true", help="move E2-owned scalar field accesses to arena AS1")
    parser.add_argument("--imports", action="store_true",
                        help="lower supported typed imports to scoped L1 services")
    parser.add_argument("--link-roots", action="store_true",
                        help="link the generic handle-to-arena-offset map and emit BPF ELF")
    parser.add_argument("--anchor", default="file.private_data",
                        help="typed native anchor for the owned object")
    parser.add_argument("--owned-fields", type=pathlib.Path,
                        help="E2 owned-state TSV (default: repository result)")
    parser.add_argument("--crossings", type=pathlib.Path,
                        help="E2 exact-crossings TSV (default: repository eventfd result)")
    parser.add_argument("--cpu", default="v3", help="LLVM BPF CPU (default: v3)")
    parser.add_argument("--preserve-functions", action="store_true",
                        help="keep source functions as separate definitions")
    args = parser.parse_args()
    if (args.package or args.arena or args.imports) and not args.plugin:
        parser.error("--package, --arena and --imports require --plugin")
    if bool(args.f_mode) != bool(args.f_function):
        parser.error("--f-mode and --f-function must be used together")
    if args.f_mode and (not args.plugin or args.package or args.arena):
        parser.error("--f-mode requires --plugin and excludes --package/--arena")
    if args.arena and "." not in args.anchor:
        parser.error("--anchor must be struct.field")
    if args.link_roots and (not args.arena or not args.package or args.object):
        parser.error("--link-roots requires --arena --package and LLVM IR output")
    root = pathlib.Path(__file__).resolve().parents[4]
    source = args.source.resolve()
    generated = args.generated.resolve() if args.generated else None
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
        "#define CONFIG_BLK_DEV_RAM 1\n#define CONFIG_BLK_DEV_RAM_COUNT 1\n"
        "#define CONFIG_BLK_DEV_RAM_SIZE 32768\n"
    )
    command = [
        "clang", "--target=bpf", "-mcpu=" + args.cpu, "-O2", "-g",
        "-nostdinc", "-D__KERNEL__",
        "-std=gnu11", "-fms-extensions", "-fno-strict-aliasing",
        "-I", str(root / "tools/componentizer/arch/ebpf/include"),
        "-I", str(overlay),
        "-I", str(source / "include"), "-I", str(source / "include/uapi"),
        "-include", str(source / "include/linux/compiler-version.h"),
        "-include", str(source / "include/linux/kconfig.h"),
    ]
    if args.preserve_functions:
        command.append("-fno-inline")
    if args.unit == "brd":
        command.append("-DMODULE")
    if generated:
        command[command.index("-include"):command.index("-include")] = [
            "-I", str(generated / "include/generated/uapi")]
    generate_headers(source, out, command)
    command += ["-MD", "-MF", str(out / (args.unit + ".d"))]
    for plugin in args.plugin or ():
        command.append("-fpass-plugin=" + str(plugin.resolve()))
    command += ["-c" if args.object else "-S"]
    if not args.object:
        command.append("-emit-llvm")
    source_file = (source / "drivers/block/brd.c" if args.unit == "brd"
                   else source / "fs" / (args.unit + ".c"))
    command += [str(source_file), "-o",
                str(out / (args.unit + (".o" if args.object else ".ll")))]
    (out / ("object-command.txt" if args.object else "ir-command.txt")).write_text(
        shlex.join(command) + "\n"
    )
    env = os.environ.copy()
    env["Z_COMPONENTIZER_DIR"] = str(out)
    if args.package:
        env["Z_COMPONENT_PACKAGE"] = "1"
    if args.imports:
        env["Z_COMPONENT_IMPORTS"] = "1"
        crossings = args.crossings or root / "experiments/e2-ownership/scale" / (args.unit + ".tsv")
        env["Z_CROSSINGS"] = str(crossings.resolve())
    if args.f_mode:
        env["F_COMPONENT_MODE"] = args.f_mode
        env["F_COMPONENT_FUNCTION"] = args.f_function
        env["F_ENTRY_SECTION"] = args.f_entry_section
    if args.arena:
        anchor_class, anchor_field = args.anchor.split(".", 1)
        env["Z_COMPONENT_ARENA"] = "1"
        env["Z_ANCHOR_CLASS"] = anchor_class
        env["Z_ANCHOR_FIELD"] = anchor_field
        owned_fields = args.owned_fields or root / "experiments/e2-ownership/sync/owned-state.tsv"
        env["Z_OWNED_FIELDS"] = str(owned_fields.resolve())
    result = subprocess.run(command, cwd=out, capture_output=True, text=True, env=env)
    (out / ("object.log" if args.object else "ir.log")).write_text(
        result.stdout + result.stderr
    )
    dependencies = []
    for name in (args.unit, "bounds", "rq-offsets"):
        dependency_file = out / (name + ".d")
        if dependency_file.exists():
            dependencies += dependency_file.read_text().replace("\\\n", " ").split()
    if dependencies:
        provided = []
        for path in dependencies:
            if path.startswith(str(root / "tools/componentizer/arch/ebpf/include/asm")):
                provided.append("override " + pathlib.Path(path).name)
            elif path.startswith(str(overlay / "asm")):
                provided.append("generic " + pathlib.Path(path).name)
        (out / "arch-headers.txt").write_text("\n".join(sorted(set(provided))) + "\n")
    if result.returncode == 0 and args.link_roots:
        roots_ir = out / "arena_roots.ll"
        linked_ir = out / "component.ll"
        commands = [
            ["clang", "--target=bpf", "-mcpu=" + args.cpu, "-O2", "-g",
             "-S", "-emit-llvm", str(root / "tools/componentizer/arena_roots.bpf.c"),
             "-o", str(roots_ir)],
            ["llvm-link", str(out / (args.unit + ".ll")), str(roots_ir),
             "-S", "-o", str(linked_ir)],
            ["opt", "-passes=verify", "-disable-output", str(linked_ir)],
            ["clang", "--target=bpf", "-mcpu=" + args.cpu, "-O2", "-g",
             "-c", str(linked_ir), "-o", str(out / "component.o")],
        ]
        (out / "link-command.txt").write_text(
            "\n".join(shlex.join(step) for step in commands) + "\n")
        with (out / "link.log").open("w") as log:
            for step in commands:
                linked = subprocess.run(step, capture_output=True, text=True)
                log.write(linked.stdout + linked.stderr)
                if linked.returncode:
                    print(f"link_exit={linked.returncode}")
                    return linked.returncode
    print(f"compile_exit={result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
