#!/usr/bin/env python3
"""Preserve and import registered native calls in one configured Linux C unit.

Use before linking eBPF source modules. The original native kernel build stays
unchanged. LLVM plugins perform the transformations; this tool replays Kbuild's
Clang command and records diagnostics. It starts no image batch or guest.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shlex
import subprocess


def configured_command(build, command):
    saved = (build / command).read_text().splitlines()[0]
    argv = shlex.split(saved.split(":=", 1)[1].replace("$(pound)", "#"))
    return [argument for argument in argv
            if not argument.startswith(("-Wp,-MMD,", "-Wp,-MD,", "-Wp,-MT,"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "command", "source-plugin", "native-plugin",
                 "image", "output", "evidence"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source", type=Path,
                        help="Original source location, if its saved path moved")
    args = parser.parse_args()
    build, output = args.build.resolve(), args.output.resolve()
    image, evidence = args.image.resolve(), args.evidence.resolve()
    output.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ,
                   "EBPFOS_NATIVE_SET": str(image / "native-list/linux/ebpfos_native_set.def"),
                   "EBPFOS_TYPE_BTF": str(image / "vmlinux"),
                   "EBPFOS_NATIVE_INLINE_IR": str(image / "kernel/ebpfos/native_inline.o")}
    scopes = image / "stock-source-scopes.json"
    if scopes.is_file():
        environment["EBPFOS_STOCK_SOURCE_SCOPES"] = str(scopes)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=build, env=environment,
                                capture_output=True, timeout=180)
        (evidence / (label + ".log.gz")).write_bytes(
            gzip.compress(result.stdout + result.stderr))
        commands.append({"stage": label, "argv": argv, "rc": result.returncode})
        (evidence / "source-unit-commands.json.gz").write_bytes(
            gzip.compress(json.dumps(commands, indent=2).encode()))
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
        if result.stdout:
            print(result.stdout.decode(errors="replace"), end="", flush=True)

    command = configured_command(build, args.command)
    command[command.index("-o") + 1] = str(output / "source.bc")
    if args.source:
        command[-1] = str(args.source.resolve())
    command += ["-fno-lto", "-emit-llvm", "-fno-eliminate-unused-debug-types",
                "-fpass-plugin=" + str(args.source_plugin.resolve())]
    if scopes.is_file():
        context_plugin = args.source_plugin.resolve().with_name("source-context.so")
        command += ["-Xclang", "-load", "-Xclang", str(context_plugin), "-Xclang", "-add-plugin",
                    "-Xclang", "ebpfos-source-context-effects"]
    run("preserve-source-calls", command)
    run("import-source-calls", [
        "opt-18", "-load-pass-plugin=" + str(args.native_plugin.resolve()),
        "-passes=ebpfos-native-global-declarations,ebpfos-native-set,default<O2>,ebpfos-native-set,verify",
        output / "source.bc", "-o", output / "native.bc"])
    for name in ("source.bc", "native.bc"):
        (evidence / (name + ".gz")).write_bytes(
            gzip.compress((output / name).read_bytes()))


if __name__ == "__main__":
    main()
