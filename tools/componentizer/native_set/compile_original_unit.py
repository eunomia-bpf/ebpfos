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


def configured_source_root(build, argv):
    """Locate saved source paths without relying on an archived source link."""
    original = Path(argv[-1])
    output = Path(argv[argv.index("-o") + 1]) if "-o" in argv else None
    relative = output.with_suffix(original.suffix) if output else None
    if (original.is_absolute() and relative is not None and
            not relative.is_absolute() and ".." not in relative.parts and
            output.suffix == ".o" and original.suffix == ".c" and
            original.parts[-len(relative.parts):] == relative.parts):
        return original.parents[len(relative.parts) - 1]
    if (build / "source").exists():
        return (build / "source").resolve()
    raise ValueError("cannot locate saved source root for header refresh")


def configured_command(build, command, *, source_root=None):
    saved = (build / command).read_text().splitlines()[0]
    argv = shlex.split(saved.split(":=", 1)[1].replace("$(pound)", "#"))
    argv = [argument for argument in argv
            if not argument.startswith(("-Wp,-MMD,", "-Wp,-MD,", "-Wp,-MT,"))]
    if not argv or not Path(argv[0]).name.startswith("clang"):
        raise ValueError("configured source intake requires a Kbuild Clang command")
    if source_root is not None:
        # Keep generated configuration includes relative to the saved build,
        # but move source headers and forced includes with the refreshed C TU.
        # A restored build may omit its source symlink. Kbuild records an
        # absolute input and a source-relative object path; use that pair to
        # recover the original root before replacing any include option.
        previous = str(configured_source_root(build, argv)) + "/"
        current = str(source_root.resolve()) + "/"
        source_options = ("-I", "-isystem", "-iquote", "-fmacro-prefix-map=",
                          "-fdebug-prefix-map=")
        argv = [argument.replace(previous, current)
                if argument.startswith(previous) or argument.startswith(source_options)
                else argument for argument in argv]
    return argv


def preserve_source(build, command, output, plugin, run, *, source=None,
                    context_plugin=None, source_root=None):
    """Keep declared native boundaries before IPO; do not import the whole TU.

    Callers can extract a named root and use the common compiler afterwards.
    Importing this entire TU first could remove that root or reject an unrelated
    definition before the selected function reaches the compiler.
    """
    argv = configured_command(build, command, source_root=source_root)
    argv[argv.index("-o") + 1] = str(output.resolve())
    if source:
        original = Path(argv[-1])
        if not original.is_absolute(): original = Path(build) / original
        argv[-1] = str(source.resolve())
        argv += ["-iquote", str(original.resolve().parent)]
    argv += ["-fno-lto", "-emit-llvm", "-fno-eliminate-unused-debug-types",
             "-fpass-plugin=" + str(plugin.resolve())]
    if source_root is not None:
        declarations = plugin.with_name("source-declarations.so")
        argv += ["-Xclang", "-load", "-Xclang", str(declarations.resolve()),
                 "-Xclang", "-add-plugin", "-Xclang", "ebpfos-source-declarations"]
    if context_plugin:
        argv += ["-Xclang", "-load", "-Xclang", str(context_plugin.resolve()),
                 "-Xclang", "-add-plugin", "-Xclang", "ebpfos-source-context-effects"]
    run("preserve-source-calls", argv)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "command", "source-plugin", "native-plugin",
                 "image", "output", "evidence"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source", type=Path,
                        help="Original source location, if its saved path moved")
    parser.add_argument("--source-tree", type=Path,
                        help="Refresh saved source/include paths while retaining build configuration")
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

    preserve_source(build, args.command, output / "source.bc", args.source_plugin,
                    run, source=args.source, source_root=args.source_tree,
                    context_plugin=args.source_plugin.resolve().with_name("source-context.so")
                    if scopes.is_file() else None)
    run("import-source-calls", [
        "opt-18", "-load-pass-plugin=" + str(args.native_plugin.resolve()),
        "-passes=ebpfos-native-global-declarations,ebpfos-native-set,default<O2>,ebpfos-native-set,verify",
        output / "source.bc", "-o", output / "native.bc"])
    for name in ("source.bc", "native.bc"):
        (evidence / (name + ".gz")).write_bytes(
            gzip.compress((output / name).read_bytes()))


if __name__ == "__main__":
    main()
