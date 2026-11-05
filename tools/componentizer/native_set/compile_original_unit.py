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
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from functools import partial
from tools.common import run_logged


def without_source_declaration_plugin(flags, *, arguments=None):
    """A new capture chooses this frontend's mode, not the saved job's mode."""
    result = []
    index = 0
    while index < len(flags):
        # Clang combines arguments for the same plugin action. The native
        # build uses abi-types; source captures need declaration witnesses too.
        if str(flags[index]) == '-Xclang' and index+3 < len(flags) and flags[index+2] == '-Xclang':
            option, value = str(flags[index+1]), str(flags[index+3])
            if ((option == '-load' and Path(value).name == 'source-declarations.so') or
                (option == '-add-plugin' and value == 'ebpfos-source-declarations') or
                option == '-plugin-arg-ebpfos-source-declarations'):
                if arguments is not None and option == '-plugin-arg-ebpfos-source-declarations':
                    arguments.append(value)
                index += 4
                continue
        result.append(flags[index])
        index += 1
    return result


def recipe_commands(recipe):
    """Parse Kbuild's compiler and objtool commands without executing a shell."""
    line = recipe.read_text().splitlines()[0].split(':=', 1)[1].replace('$(pound)', '#')
    lexer = shlex.shlex(line, posix=True, punctuation_chars=';&|')
    lexer.whitespace_split = True
    lexer.commenters = ''
    commands = [[]]
    for word in lexer:
        if word == ';':
            commands.append([])
        elif word in ('&&', '||', '&', '|'):
            raise ValueError('unsupported conditional saved build command')
        else:
            commands[-1].append(word)
    return [words for words in commands if words]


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


def relocate_source_command(build, saved, argv, source_tree, *, preserve_identity=False):
    """Move source inputs and includes while retaining generated build paths."""
    source = Path(saved[-1])
    if not source.is_absolute():
        source = build/source
    previous = configured_source_root(build, saved)
    source_tree = Path(source_tree).resolve()
    generated = previous == build and (build/'source').exists() and (build/'source').resolve() != build
    if generated:
        # Generated C belongs to the configured output tree, just as its
        # generated headers do. It is not an input in the relocated tree.
        previous = (build/'source').resolve()
    if previous.resolve() == build and source_tree != build:
        raise ValueError('source relocation requires separate source and generated build trees')
    if not generated:
        try:
            relative = source.relative_to(previous)
        except ValueError:
            relative = source.resolve().relative_to(previous.resolve())

    def move(word):
        # Prefix-map destinations are the image's debug/source identities.
        for option in ('-fdebug-prefix-map=', '-fmacro-prefix-map=', '-ffile-prefix-map='):
            if word.startswith(option):
                left, right = word[len(option):].split('=', 1)
                return option+move(left)+'='+right
        for option in ('-I', '-isystem', '-iquote', '-include', '-imacros', ''):
            value = word[len(option):] if word.startswith(option) else ''
            if value == str(previous) or value.startswith(str(previous)+'/'):
                return option+str(source_tree)+value[len(str(previous)):]
            if value and not value.startswith('-'):
                path = (build/value).resolve()
                if path.is_relative_to(previous.resolve()):
                    return option+str(source_tree/path.relative_to(previous.resolve()))
        return word

    # Layout discovery retains the image's original debug identities. Other
    # source compilers keep their saved explicit maps without adding a fallback.
    argv = [move(word) for word in argv]
    if preserve_identity:
        argv.insert(1, '-fdebug-prefix-map='+str(source_tree)+'='+str(previous))
    return source if generated else source_tree/relative, argv



def configured_command(build, command):
    argv = recipe_commands(build / command)[0]
    argv = [argument for argument in argv
            if not argument.startswith(("-Wp,-MMD,", "-Wp,-MD,", "-Wp,-MT,"))]
    if not argv or not Path(argv[0]).name.startswith("clang"):
        raise ValueError("configured source intake requires a Kbuild Clang command")
    return argv


def frontend_command(build, command, output, *, source=None, source_root=None,
                     preserve_identity=False):
    """Replay the configured optimized Source frontend with its path identity."""
    argv = configured_command(build, command)
    if source_root is not None:
        relocated, argv = relocate_source_command(build, argv, argv, source_root,
                                                  preserve_identity=preserve_identity)
        argv[-1] = str(relocated)
    argv[argv.index("-o") + 1] = str(output.resolve())
    if source:
        original = Path(argv[-1])
        if not original.is_absolute(): original = Path(build) / original
        argv[-1] = str(source.resolve())
        argv += ["-iquote", str(original.resolve().parent)]
    return argv + ["-fno-lto", "-emit-llvm", "-fno-eliminate-unused-debug-types"]


def preserve_source(build, command, output, plugin, run, *, source=None,
                    context_plugin=None, source_root=None):
    """Keep declared native boundaries before IPO; do not import the whole TU.

    Callers can extract a named root and use the common compiler afterwards.
    Importing this entire TU first could remove that root or reject an unrelated
    definition before the selected function reaches the compiler.
    """
    argv = without_source_declaration_plugin(frontend_command(
        build, command, output, source=source, source_root=source_root))
    argv += ["-fpass-plugin=" + str(plugin.resolve())]
    declarations = plugin.with_name("source-declarations.so")
    argv += ["-Xclang", "-load", "-Xclang", str(declarations.resolve()),
             "-Xclang", "-add-plugin", "-Xclang", "ebpfos-source-declarations"]
    if context_plugin:
        argv += ["-Xclang", "-load", "-Xclang", str(context_plugin.resolve()),
                 "-Xclang", "-add-plugin", "-Xclang", "ebpfos-source-context-effects"]
    run("preserve-source-calls", argv)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("build", "command", "source-plugin", "native-plugin",
                 "image", "output", "evidence"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source", type=Path,
                        help="Original source location, if its saved path moved")
    parser.add_argument("--source-tree", type=Path,
                        help="Refresh saved source/include paths while retaining build configuration")
    args = parser.parse_args(argv)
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
    run = partial(run_logged, commands=commands, label_key='stage', record_compressed=True, log_first=True, echo=True, failure=lambda result, label, expected: RuntimeError(result.stderr.decode(errors='replace')[-2000:]))

    preserve_source(build, args.command, output / "source.bc", args.source_plugin,
                    run, source=args.source, source_root=args.source_tree,
                    context_plugin=args.source_plugin.resolve().with_name("source-context.so")
                    if scopes.is_file() else None)
    run(['opt-18', '-load-pass-plugin=' + str(args.native_plugin.resolve()), '-passes=ebpfos-native-global-declarations,ebpfos-native-set,default<O2>,ebpfos-native-set,verify', output / 'source.bc', '-o', output / 'native.bc'], evidence / ('import-source-calls' + '.log.gz'), record=evidence / 'source-unit-commands.json.gz', label='import-source-calls', cwd=build, env=environment, timeout=180)
    for name in ("source.bc", "native.bc"):
        (evidence / (name + ".gz")).write_bytes(
            gzip.compress((output / name).read_bytes()))
