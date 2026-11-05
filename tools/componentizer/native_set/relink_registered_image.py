"""Relink native registration/header bodies using retained Linux objects in place.

This is an incremental native-image diagnostic, not a whole-image eBPF batch.
Linux's link, BTF, initcall, compression and boot-header tools remain in use.
"""
import argparse
import sys
from functools import partial
from tools.common import run_logged
from tools import toolchain
import gzip
import json
import os
from pathlib import Path
import re
import shlex
import struct
import subprocess
import shutil
try:
    from .compile_original_unit import without_source_declaration_plugin
except ImportError:  # Standalone metadata/test imports use the repository package.
    from tools.componentizer.native_set.compile_original_unit import without_source_declaration_plugin

LINK_OBJECTS = ("init/version-timestamp.o",)


def configured_dependencies(command, base, source):
    """Relocate configured compiler inputs, retaining their source identity."""
    base, source = Path(base), Path(source)
    original_source = str((base / "source").resolve())
    relocated = [("-I" + str(base / item[2:])
                  if item.startswith("-I") and len(item)>2 and not Path(item[2:]).is_absolute()
                  else item).replace(original_source, str(source)) for item in command
                 if not item.startswith(("-Wp,-MMD,", "-Wp,-MD,", "-Wp,-MT,"))]
    # Registration and inline-helper objects share declarations with retained
    # Linux objects. Debug-only mapping keeps __FILE__ and generated code intact.
    relocated.insert(1, "-fdebug-prefix-map=" + str(source) + "=" + original_source)
    return relocated


def retain_inlining_records(records, output, raw, *, replace=False):
    # Read first: a metadata-only relink can retain records from this folder.
    retained = [Path(record).read_bytes() for record in records]
    directory = Path(output)/'inlining'
    directory.mkdir(exist_ok=True)
    if replace:
        for record in directory.glob('*.yaml'):
            record.unlink()
    for index, contents in enumerate(retained):
        (directory/('retained-'+str(index)+'.yaml')).write_bytes(contents)
    for record in directory.glob('*.yaml'):
        (Path(raw)/(record.name+'.gz')).write_bytes(gzip.compress(record.read_bytes()))


def configured_objtool_command(base, obj):
    """Keep the actual configured unwind, IBT and validation options."""
    recipe = Path(base)/'.vmlinux.o.cmd'
    line = recipe.read_text().splitlines()[0].split(':=', 1)[1]
    lexer = shlex.shlex(line, posix=True, punctuation_chars=';&|')
    lexer.whitespace_split = True
    lexer.commenters = ''
    commands = [[]]
    for word in lexer:
        if word == ';':
            commands.append([])
        elif word in ['&&', '||', '&', '|']:
            raise ValueError('unsupported conditional native link recipe')
        else:
            commands[-1].append(word)
    stages = [words for words in commands if words and Path(words[0]).name == 'objtool']
    if len(stages) != 1 or not stages[0][-1].endswith('.o'):
        raise ValueError('native relink requires one saved final objtool stage')
    command = stages[0][:-1]
    if not Path(command[0]).is_absolute():
        command[0] = str(Path(base)/command[0])
    return [*command, str(obj)]


def metadata_compiler_flags(flags):
    """Linker-generated metadata has no native frontend selection job."""
    return [argument for argument in without_source_declaration_plugin(flags)
            if not str(argument).startswith('-fpass-plugin=')]


def capture_storage_declarations(flags, source, output, run):
    """Recover extern types from the configured C headers, without linking them.

    The ordinary source frontend retains every complete extern declaration.
    The storage completer still requires a real strong, sized ELF allocation
    and an exactly matching existing BTF scalar type for each description.
    """
    # The native build may retain callable bodies using its own frontend
    # plugin. This capture has no native-body selection job; use only the
    # declaration plugins below, just as we clear the native environment.
    flags = metadata_compiler_flags(flags)
    tools = Path(__file__).resolve().parent
    plugins = output / "storage-declarations"
    plugins.mkdir()
    llvm = shlex.split(subprocess.check_output(
        ["llvm-config-18", "--cxxflags", "--ldflags", "--system-libs",
         "--libs", "core", "passes"], text=True))
    library = Path(subprocess.check_output(
        ["llvm-config-18", "--libdir"], text=True).strip()) / "libclang-cpp.so.18.1"
    for name, libraries in (
        ("source-declarations", [library]),
        ("source-boundaries", ["-l:libbpf.so.1", "-lelf", "-lz"]),
    ):
        run(name + "-tool", ["clang++-18", *llvm, "-O1", "-std=c++17",
            "-shared", "-fPIC", "-Wl,-z,defs", "-I" + str(source / "tools/lib"),
            "-I" + str(source / "tools/include"),
            tools / (name.replace("-", "_") + ".cpp"), *libraries,
            "-o", plugins / (name + ".so")])
    destination = plugins / "source.bc"
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("EBPFOS_")}
    run("storage-declarations", [flags[0], "-I" + str(output / "native-list"), *flags[1:],
        # This is metadata input only. IPO would delete unused externs after
        # consuming their witnesses, including assembly-defined allocations.
        "-O0", "-fno-lto", "-emit-llvm", "-fno-eliminate-unused-debug-types",
        "-Xclang", "-load", "-Xclang", plugins / "source-declarations.so",
        "-Xclang", "-add-plugin", "-Xclang", "ebpfos-source-declarations",
        "-fpass-plugin=" + str(plugins / "source-boundaries.so"),
        "-c", source / "kernel/ebpfos/native_set.c", "-o", destination],
        env=environment)
    return destination


def link_object(base, name, replacements):
    """Select a refreshed Linux link input outside the archive, if supplied."""
    original = str(base / name)
    selected = [Path(row.split("=", 1)[1]).resolve() for row in replacements
                if row.split("=", 1)[0] == original]
    if len(selected) > 1:
        raise RuntimeError("multiple replacements for link object: " + original)
    if selected and not selected[0].is_file():
        raise RuntimeError("missing replacement link object: " + str(selected[0]))
    return selected[0] if selected else base / name


def storage_encoder_wrapper(encoder, *, btf_source=None, pahole=None, typed_globals=True, storage_btf=None,
                            storage_completer=None, storage_source=None, native_contracts=None):
    """Reuse linked BTF directly; only fresh DWARF encoding needs pahole."""
    prefix = "#!/usr/bin/env python3\nimport subprocess, sys\nargs = sys.argv[1:]\n"
    if btf_source is None:
        if pahole is None:
            raise ValueError("fresh DWARF encoding requires pahole")
        prefix += ("result = subprocess.run(" + repr([str(pahole.resolve())]) + " + args)\n"
                   "if result.returncode: raise SystemExit(result.returncode)\n")
    prefix += "target = next((x.split('=', 1)[1] for x in args if x.startswith('--btf_encode_detached=')), None)\n"
    if btf_source is not None:
        command = repr([str(encoder), str(btf_source.resolve())] +
                       ([str(storage_btf.resolve())] if storage_btf else [])) + " + [target]"
    else:
        command = (repr([str(encoder)]) + " + [args[-1], target] + " +
                   repr(["--typed-storage"] if typed_globals else []))
    if storage_source is not None and storage_completer is None:
        raise ValueError("storage declarations require storage completion")
    contracts = ""
    if native_contracts is not None:
        tool, body, registry, destination = (path.resolve() for path in native_contracts)
        contracts = ("if target:\n"
            "    result = subprocess.run(" + repr([str(tool), str(body)]) +
            " + [target] + " + repr([str(registry), str(destination), str(destination) + '.json']) + ")\n"
            "    if result.returncode: raise SystemExit(result.returncode)\n"
            "    from pathlib import Path\n"
            "    Path(" + repr(str(destination) + '.btf') + ").replace(target)\n")
    if storage_completer is not None:
        if not typed_globals:
            raise ValueError("storage completion requires typed globals")
        mode = '--retained-storage' if btf_source is not None else '--fresh-storage'
        return prefix + ("if target:\n"
            "    result = subprocess.run(" + command + ")\n"
            "    if result.returncode: raise SystemExit(result.returncode)\n"
            "    from pathlib import Path\n"
            "    temporary = target + '.complete'\n"
            "    result = subprocess.run(" + repr([str(storage_completer)]) +
            " + [args[-1], target, temporary, " + repr(mode) + "] + " +
            repr(["--source-storage=" + str(storage_source.resolve())] if storage_source else []) + ")\n"
            "    if result.returncode: raise SystemExit(result.returncode)\n"
            "    Path(temporary).replace(target)\n") + contracts
    if contracts:
        return prefix + ("if target:\n"
            "    result = subprocess.run(" + command + ")\n"
            "    if result.returncode: raise SystemExit(result.returncode)\n") + contracts
    return prefix + "if target: raise SystemExit(subprocess.call(" + command + "))\n"


def package_boot_image(base, source, output, run, saved, dependencies):
    """Package a linked ELF with Linux's retained compression/header tools."""
    boot = output / "arch/x86/boot"
    compressed = boot / "compressed"
    compressed.mkdir(parents=True)
    run("compression-input", ["llvm-objcopy-18", "-R", ".comment", "-S", output / "vmlinux", compressed / "vmlinux.bin"])
    data = (compressed / "vmlinux.bin").read_bytes()
    packed = run("linux-xz", ["sh", source / "scripts/xz_wrap.sh"],
                 env={**os.environ, "XZ": "xz", "SRCARCH": "x86"}, data=data)
    (compressed / "vmlinux.bin.xz").write_bytes(packed + struct.pack("<I", len(data)))
    (compressed / "piggy.S").write_bytes(run("linux-mkpiggy", [base / "arch/x86/boot/compressed/mkpiggy", "arch/x86/boot/compressed/vmlinux.bin.xz"]))
    command = dependencies(saved("arch/x86/boot/compressed/.piggy.o.cmd"))
    command[command.index("-o") + 1] = str(compressed / "piggy.o")
    command[-1] = str(compressed / "piggy.S")
    run("linux-piggy-object", command)
    for label, path, preserved in (
        ("linux-boot-link", "arch/x86/boot/compressed/.vmlinux.cmd", {"arch/x86/boot/compressed/piggy.o", "arch/x86/boot/compressed/vmlinux"}),
        ("linux-setup-link", "arch/x86/boot/.setup.elf.cmd", {"arch/x86/boot/header.o", "arch/x86/boot/setup.elf"}),
    ):
        command = [str(base / item) if item.startswith("arch/") and item not in preserved else item for item in saved(path)]
        if label == "linux-setup-link":
            symbols = run("linux-zoffset-symbols", ["llvm-nm-18", compressed / "vmlinux"]).decode()
            offsets = []
            for line in symbols.splitlines():
                match = re.fullmatch(r"([0-9a-fA-F]+) [a-zA-Z] (startup_32|efi.._stub_entry|efi(?:32)?_pe_entry|input_data|kernel_info|_end|_ehead|_text|_e?data|_e?sbat|z_.*)", line)
                if match:
                    offsets.append("#define ZO_" + match[2] + " 0x" + match[1])
            (boot / "zoffset.h").write_text("\n".join(offsets) + "\n")
            header = dependencies(saved("arch/x86/boot/.header.o.cmd"))
            header.insert(1, "-I" + str(boot))
            header[header.index("-o") + 1] = str(boot / "header.o")
            run("linux-header-object", header)
        run(label, command)
    run("linux-boot-binary", ["llvm-objcopy-18", "-O", "binary", "-R", ".note", "-R", ".comment", "-S", compressed / "vmlinux", boot / "vmlinux.bin"])
    run("linux-setup-binary", ["llvm-objcopy-18", "-O", "binary", boot / "setup.elf", boot / "setup.bin"])
    setup = (boot / "setup.bin").read_bytes()
    (boot / "bzImage").write_bytes(setup + b"\0" * (-len(setup) % 4096) + (boot / "vmlinux.bin").read_bytes())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "source", "native-set", "output", "raw"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--context-only-from", type=Path,
                        help="Repackage an owned linked image after adding stock context checks; keep native code and BTF unchanged")
    parser.add_argument("--pahole", type=Path,
                        help="DWARF encoder, required unless reusing linked BTF")
    parser.add_argument("--archive", type=Path,
                        help="Retained image archive; otherwise use the base archive")
    parser.add_argument("--initcall-archive", type=Path,
                        help="Original pre-aggregation archive for source initcall order")
    parser.add_argument("--retained-initcalls", type=Path,
                        help="Retain an earlier source order; resolve every selector against actual current initcalls")
    parser.add_argument("--replacement", action="append", default=[],
                        help="Retained-archive member suffix=rebuilt object; repeat for generic kernel changes")
    parser.add_argument("--extra-object", type=Path, action="append", default=[],
                        help="Additional diagnostic objects, linked with Linux's initcall ordering")
    parser.add_argument("--inline-header", action="append", default=[],
                        help="Original header included for retained inline bodies; repeat in include order")
    parser.add_argument("--prototype-set", type=Path,
                        help="Additional original header declarations retained without inline bodies")
    parser.add_argument("--prototype-header", action="append", default=[],
                        help="Original header for prototype retention; repeat in include order")
    parser.add_argument("--typed-globals", action=argparse.BooleanOptionalAction, default=True,
                        help="Describe non-struct VAR storage as a typed field at offset zero (default; --no-typed-globals reproduces legacy images)")
    parser.add_argument("--machine-object", type=Path,
                        help="Relink an unchanged aggregate machine object instead of rebuilding registrations")
    parser.add_argument("--resolution-only", action="store_true",
                        help="Emit stock whole-image LTO symbol resolutions and O0 IR, without a machine image")
    parser.add_argument("--save-link-resolution", action="store_true",
                        help="Retain the stock final LTO symbol resolutions with the native image")
    parser.add_argument("--lto-opt", type=int, choices=range(4), default=2,
                        help="Stock native LTO optimization level; does not change eBPF compilation or verification")
    parser.add_argument("--inlining-record", type=Path, action="append", default=[],
                        help="Retain compiler inlining records with an unchanged machine object")
    parser.add_argument("--btf-source", type=Path,
                        help="Its linked image BTF; append storage views without renumbering existing IDs")
    parser.add_argument("--interface-btf", type=Path,
                        help="Actual encoded BTF for new native interfaces; append their complete graphs to retained BTF")
    parser.add_argument("--interface-function", action="append", default=[],
                        help="New native function or type witness in interface-btf (repeatable)")
    parser.add_argument("--storage-btf", type=Path,
                        help="Fresh native storage descriptions to append to retained BTF using exact ELF/type matches")
    parser.add_argument("--storage-source", type=Path,
                        help="Original LLVM declarations for sized global scalar objects omitted from native DWARF")
    parser.add_argument("--native-body-ir", type=Path,
                        help="Complete native IR used for the unchanged machine object; infer checked user-address forwarding contracts before resolving IDs")
    parser.add_argument("--native-reference-ir", type=Path,
                        help="Complete native IR for the unchanged machine object; infer exact stock release forwarding contracts")
    parser.add_argument("--native-context-contracts", type=Path,
                        help="Generated positive source effects; add stock sleepability checks to registration metadata")
    parser.add_argument("--source-context-effects", type=Path, action="append", default=[],
                        help="Configured source effects: infer and enforce native context requirements against this linked image (repeatable)")
    parser.add_argument("--source-context-ir", type=Path,
                        help="Native module cut for source-context inference; defaults to the complete native contract IR")
    parser.add_argument("--stock-source-effects", type=Path, action="append", default=[],
                        help="Source-effect inventory for exact stock scope wrappers; generate checked source aliases (repeatable)")
    parser.add_argument("--refresh-exports", action="store_true", help="Regenerate ordinary kernel exports through stock modpost")
    args = parser.parse_args(argv)
    if args.source_context_effects and not (args.native_reference_ir or args.native_body_ir):
        parser.error("source-context-effects requires native-reference-ir or native-body-ir")
    if args.source_context_effects and args.native_context_contracts:
        parser.error("choose source-context-effects or precomputed native-context-contracts")
    if args.source_context_ir and not args.source_context_effects:
        parser.error("source-context-ir requires source-context-effects")
    if args.stock_source_effects and not (args.native_reference_ir or args.native_body_ir):
        parser.error("stock-source-effects requires the complete native-reference-ir or native-body-ir")
    if args.storage_btf and not args.btf_source:
        parser.error("storage-btf requires retained btf-source")
    if bool(args.interface_btf) != bool(args.interface_function):
        parser.error("interface-btf and interface-function require each other")
    if args.interface_btf and not args.btf_source:
        parser.error("interface-btf requires retained btf-source")
    if args.storage_source and not args.typed_globals:
        parser.error("storage-source requires typed-globals")
    if args.btf_source and not args.machine_object:
        parser.error("btf-source requires machine-object")
    if (args.native_body_ir or args.native_reference_ir) and not args.machine_object:
        parser.error("native IR contracts require the unchanged machine-object")
    if args.btf_source is None and args.pahole is None and args.context_only_from is None:
        parser.error("pahole is required without btf-source")
    # These separately linked objects are outside the retained machine object.
    standalone_replacements = all(
        item.split("=", 1)[0] in {str(args.base.resolve() / name) for name in LINK_OBJECTS}
        for item in args.replacement)
    if args.machine_object and ((args.replacement and not standalone_replacements) or args.extra_object or args.prototype_set):
        parser.error("unchanged machine-object mode cannot replace native objects")
    base, source = args.base.resolve(), args.source.resolve()
    output, raw = args.output.resolve(), args.raw.resolve()
    output.mkdir(parents=True, exist_ok=False)
    raw.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, command, env=None, data=None):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=output, env=env, input=data,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=1800)
        with gzip.open(raw / (label + ".log.gz"), "wb") as stream:
            stream.write(result.stdout + result.stderr)
        commands.append(dict(label=label, command=command, cwd=str(output),
                             rc=result.returncode))
        with gzip.open(raw / "native-link-commands.json.gz", "wt") as stream:
            json.dump(commands, stream, indent=2)
        print(label, result.returncode, flush=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
        return result.stdout
    run = partial(run_logged, commands=commands, argv_key='command', record_cwd=True, compress='named', record_compressed='named', log_first=True, announce=True, failure=lambda result, label, expected: RuntimeError(result.stderr.decode(errors='replace')[-2000:]))

    def saved(path):
        return shlex.split((base / path).read_text().splitlines()[0].split(":=", 1)[1].replace("$(pound)", "#"))

    def dependencies(command):
        return configured_dependencies(command, base, source)

    if args.context_only_from:
        if not args.native_context_contracts or args.source_context_effects:
            parser.error("context-only-from requires precomputed native-context-contracts")
        original = args.context_only_from.resolve()
        shutil.copyfile(original / "vmlinux", output / "vmlinux")
        for name in ("include", ".config"):
            retained = original / name if (original / name).exists() else base / name
            (output / name).symlink_to(retained, target_is_directory=retained.is_dir())
        encoder = output / "apply-context-flags"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'apply-context-flags', '--kernel-source', source, '--output', encoder], raw / ('native-context-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-context-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        run([encoder, output / 'vmlinux', args.native_context_contracts.resolve(), output / 'native-context-flags.json'], raw / ('native-context-flags' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-context-flags', env=None, input=None, cwd=output, timeout=1800).stdout
        registry = output / "native-list/linux/ebpfos_native_set.def"
        registry.parent.mkdir(parents=True)
        registry.write_bytes(args.native_set.read_bytes())
        package_boot_image(base, source, output, run, saved, dependencies)
        with gzip.open(raw / "native-link-script.py.gz", "wb") as stream:
            stream.write(Path(__file__).read_bytes())
        return

    for name in ("include", ".config", "scripts", "tools"):
        (output / name).symlink_to(base / name, target_is_directory=(base / name).is_dir())
    (output / "init").mkdir()
    (output / "init/version-timestamp.o").symlink_to(link_object(base, "init/version-timestamp.o", args.replacement))
    (output / ".vmlinux.export.o").symlink_to(base / ".vmlinux.export.o")
    (output / "vmlinux.lds").symlink_to(base / "arch/x86/kernel/vmlinux.lds")
    (output / "kernel/ebpfos").mkdir(parents=True)
    (output / "kernel/bpf").mkdir()
    (output / "kernel/bpf/helpers.o").symlink_to(base / "kernel/bpf/helpers.o")
    (output / "native-list/linux").mkdir(parents=True)
    (output / "native-list/linux/ebpfos_native_set.def").write_bytes(args.native_set.read_bytes())
    # The resolver embeds this same list, including the prototypes borrowed
    # from operations fields for assembly trampolines. A retained executable
    # still contains its old list even after native_set.o has been rebuilt.
    resolver_source = output / "native-resolver/source/tools/bpf/resolve_btfids"
    resolver_source.mkdir(parents=True)
    resolver_list = output / "native-resolver/source/include/linux"
    resolver_list.mkdir(parents=True)
    (resolver_list / "ebpfos_native_set.def").write_bytes(args.native_set.read_bytes())
    for name in ("main.c", "native_set.h"):
        (resolver_source / name).write_bytes((source / "tools/bpf/resolve_btfids" / name).read_bytes())
    resolver = output / "native-resolver"
    command = dependencies(saved("tools/bpf/resolve_btfids/.main.o.cmd"))
    command.insert(1, "-I" + str(source / "tools/bpf/resolve_btfids"))
    command[command.index("-o") + 1] = str(resolver / "main.o")
    command[-1] = str(resolver_source / "main.c")
    run(command, raw / ('native-resolver-object' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-resolver-object', env=None, input=None, cwd=output, timeout=1800).stdout
    command = saved("tools/bpf/resolve_btfids/.resolve_btfids-in.o.cmd")
    pipe = command.index("|")
    if command[0] != "printf" or command[pipe + 1] != "xargs" or command[1].count("%s") != 1:
        raise RuntimeError("unsupported saved resolver object-link command")
    members = [command[1].replace("%s", name).strip() for name in command[2:pipe]]
    original_main = str(base / "tools/bpf/resolve_btfids/main.o")
    if members.count(original_main) != 1:
        raise RuntimeError("saved resolver link must contain one original main.o")
    members = [str(resolver / "main.o") if name == original_main else name for name in members]
    command = command[pipe + 2:]
    command[command.index("-o") + 1] = str(resolver / "resolve_btfids-in.o")
    run([*command, *members], raw / ('native-resolver-objects' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-resolver-objects', env=None, input=None, cwd=output, timeout=1800).stdout
    run(['clang-18', resolver / 'resolve_btfids-in.o', '-o', resolver / 'resolve_btfids', base / 'tools/bpf/resolve_btfids/libbpf/libbpf.a', base / 'tools/bpf/resolve_btfids/libsubcmd/libsubcmd.a', '-lelf', '-lz'], raw / ('native-resolver-link' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-resolver-link', env=None, input=None, cwd=output, timeout=1800).stdout
    if args.machine_object:
        (output / "vmlinux.o").symlink_to(args.machine_object.resolve())
    else:
        for name in ("native_set", "native_inline"):
            command = dependencies(saved("kernel/ebpfos/." + name + ".o.cmd"))
            command.insert(1, "-I" + str(output / "native-list"))
            command[command.index("-o") + 1] = str(output / ("kernel/ebpfos/" + name + ".o"))
            command[-1] = str(source / ("kernel/ebpfos/" + name + ".c"))
            if name == "native_inline":
                command[-1:-1] = [item for header in args.inline_header for item in ("-include", header)]
            run(command, raw / (name + '-object' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label=name + '-object', env=None, input=None, cwd=output, timeout=1800).stdout

        extra_objects = [path.resolve() for path in args.extra_object]
        if args.prototype_set:
            declarations = output / "prototype-list/linux"
            declarations.mkdir(parents=True)
            (declarations / "ebpfos_native_set.def").write_bytes(args.prototype_set.read_bytes())
            command = dependencies(saved("kernel/ebpfos/.native_inline.o.cmd"))
            command.insert(1, "-I" + str(declarations.parent))
            prototype = output / "kernel/ebpfos/header_prototypes.o"
            command[command.index("-o") + 1] = str(prototype)
            command[-1] = str(Path(__file__).resolve().with_name("header_prototype_capture.c"))
            command[-1:-1] = [item for header in args.prototype_header for item in ("-include", header)]
            run(command, raw / ('header-prototypes-object' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='header-prototypes-object', env=None, input=None, cwd=output, timeout=1800).stdout
            extra_objects.append(prototype)
        archive = args.archive.resolve() if args.archive else base / "vmlinux.a"
        def retained_members(path):
            members = subprocess.check_output(["llvm-ar-18", "t", path], text=True).splitlines()
            rebuilt = ["native_set", "native_inline"]
            for name in rebuilt:
                suffix = "/kernel/ebpfos/" + name + ".o"
                members = [str(output / suffix[1:]) if member.endswith(suffix) else member for member in members]
            for replacement in args.replacement:
                suffix, path = replacement.split("=", 1)
                if suffix in {str(base / name) for name in LINK_OBJECTS}:
                    # The selected file is linked separately by Linux, never
                    # added to the archive or counted twice.
                    continue
                suffix = "/" + suffix.lstrip("/")
                path = Path(path).resolve()
                if not path.is_file() or sum(member.endswith(suffix) for member in members) != 1:
                    raise RuntimeError("replacement must identify one retained archive object: " + suffix)
                members = [str(path) if member.endswith(suffix) else member for member in members]
            return members

        members = retained_members(archive)
        members.extend(str(path) for path in extra_objects if str(path) not in members)
        run(['llvm-ar-18', 'cDPrST', 'vmlinux.a', *members], raw / ('thin-archive' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='thin-archive', env=None, input=None, cwd=output, timeout=1800).stdout
        order_archive = "vmlinux.a"
        if args.initcall_archive:
            # Linux's ordering script indexes counters within each original object.
            # Aggregating IR first merges equal counters from different C units;
            # its hash then silently drops unrelated initcalls, including rootfs.
            ordered = retained_members(args.initcall_archive.resolve())
            ordered.extend(map(str, extra_objects))
            order_archive = "initcall-order.a"
            run(['llvm-ar-18', 'cDPrST', order_archive, *dict.fromkeys(ordered)], raw / ('initcall-order-archive' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='initcall-order-archive', env=None, input=None, cwd=output, timeout=1800).stdout
        initcalls = run(['perl', source / 'scripts/generate_initcall_order.pl', order_archive], raw / ('initcall-order' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='initcall-order', env={**os.environ, 'NM': 'llvm-nm-18', 'objtree': str(output), 'PARALLELISM': '1'}, input=None, cwd=output, timeout=1800).stdout
        if args.retained_initcalls:
            import importlib.util
            spec = importlib.util.spec_from_file_location("retained_initcalls", Path(__file__).with_name("retained_initcalls.py"))
            helper = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(helper)
            symbols = run(['llvm-nm-18', '--defined-only', 'vmlinux.a'], raw / ('retained-initcall-symbols' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='retained-initcall-symbols', env=None, input=None, cwd=output, timeout=1800).stdout
            ordered, audit = helper.retained_order(args.retained_initcalls.read_text(), symbols.decode())
            initcalls = ordered.encode()
            with gzip.open(raw / "retained-initcalls.json.gz", "wt") as stream:
                json.dump(audit, stream, indent=2)
        (output / ".tmp_initcalls.lds").write_bytes(initcalls)
        inlining = output / "inlining"
        inlining.mkdir(exist_ok=True)
        for record in inlining.glob('*.yaml'):
            record.unlink()
        lto_output="resolved.bc" if args.resolution_only else "vmlinux.o"
        run(['ld.lld-18', '-m', 'elf_x86_64', '-mllvm', '-import-instr-limit=5', '-z', 'noexecstack', '-r', '-o', lto_output, '-T', '.tmp_initcalls.lds', '--whole-archive', 'vmlinux.a', '--no-whole-archive', '--start-group', '--end-group', '--opt-remarks-filename', inlining / 'inline.yaml', '--opt-remarks-format', 'yaml', '--opt-remarks-passes', '(inline|always-inline)', *(['--save-temps=resolution', '--lto-O0', '--plugin-opt=emit-llvm'] if args.resolution_only else ['--save-temps=resolution', '--lto-O' + str(args.lto_opt)] if args.save_link_resolution else ['--lto-O' + str(args.lto_opt)])], raw / ('lto-link' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='lto-link', env=None, input=None, cwd=output, timeout=1800).stdout
        if args.resolution_only or args.save_link_resolution:
            (raw/"link-resolution.txt.gz").write_bytes(gzip.compress((output/(lto_output+".resolution.txt")).read_bytes()))
        if args.resolution_only:
            print("Stock link resolution ready; no machine image",flush=True)
            return
        run(configured_objtool_command(base, 'vmlinux.o'), raw / ('objtool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='objtool', env=None, input=None, cwd=output, timeout=1800).stdout
    retain_inlining_records(args.inlining_record, output, raw, replace=bool(args.machine_object))
    flags = {}
    for mode, path in (("c", "kernel/ebpfos/.native_set.o.cmd"), ("asm", "arch/x86/kernel/.head_64.o.cmd")):
        command = dependencies(saved(path))
        at = command.index("-o")
        del command[at:at + 2]
        command.pop()
        command.remove("-c")
        flags[mode] = metadata_compiler_flags(command)
    (output / "compiler-flags.json").write_text(json.dumps(flags))
    if args.refresh_exports:
        # Regenerate normal Linux export records from the actual linked ELF.
        # Never write through the retained export-object symlink into base.
        configuration=dict(line.split('=',1) for line in (base/'include/config/auto.conf').read_text().splitlines() if '=' in line and not line.startswith('#'))
        options=[flag for name,flag in [('CONFIG_MODULES','-M'),('CONFIG_MODVERSIONS','-m'),
          ('CONFIG_BASIC_MODVERSIONS','-b'),('CONFIG_EXTENDED_MODVERSIONS','-x'),
          ('CONFIG_MODULE_SRCVERSION_ALL','-a')] if configuration.get(name)=='y']
        if configuration.get('CONFIG_SECTION_MISMATCH_WARN_ONLY')!='y':options.append('-E')
        run([base / 'scripts/mod/modpost', *options, '-o', 'vmlinux.symvers', 'vmlinux.o'], raw / ('native-export-modpost' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-export-modpost', env=None, input=None, cwd=output, timeout=1800).stdout
        (output / ".vmlinux.export.o").unlink()
        run([*flags['c'], '-fno-lto', '-c', output / '.vmlinux.export.c', '-o', output / '.vmlinux.export.o'], raw / ('native-export-object' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-export-object', env=None, input=None, cwd=output, timeout=1800).stdout
    wrapper = output / "configured-cc.py"
    wrapper.write_text("""#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
flags = json.loads(Path(__file__).with_name('compiler-flags.json').read_text())
args = sys.argv[1:]
raise SystemExit(subprocess.call(flags['c' if '-x' in args else 'asm'] + args))
""")
    wrapper.chmod(0o755)
    # Global VAR emission can retain pre-LTO source sizes and duplicate
    # allocation views. Prepare BTF against the same ELF pahole consumes,
    # before resolving IDs; stock BTF/verifier checks remain unchanged.
    btf_include = output / "native-resolver/include"
    btf_include.mkdir()
    (btf_include / "bpf").symlink_to(source / "tools/lib/bpf", target_is_directory=True)
    if args.interface_btf:
        # Keep every existing function/type ID and its contracts. Encoding a
        # new small native unit must not replace unrelated complete pointees
        # with the forward declarations emitted by its DWARF producer.
        appender = output / "native-resolver/append-function-types"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'append-function-types', '--kernel-source', source, '--output', appender], raw / ('interface-types-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='interface-types-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        retained_btf = output / "native-interface-types.btf"
        run([appender, args.btf_source, args.interface_btf, retained_btf, *args.interface_function], raw / ('interface-types' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='interface-types', env=None, input=None, cwd=output, timeout=1800).stdout
        args.btf_source = retained_btf
    global_vars = output / "native-resolver/prepare-global-vars"
    encoder_source = ("complete-global-vars" if args.storage_btf else
                      "append-storage-views" if args.btf_source else "prepare-global-vars")
    run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), encoder_source, '--kernel-source', source, '--output', global_vars], raw / ('global-vars-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='global-vars-tool', env=None, input=None, cwd=output, timeout=1800).stdout
    storage_completer = None
    if args.typed_globals:
        storage_completer = output / "native-resolver/complete-global-vars"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'complete-global-vars', '--kernel-source', source, '--output', storage_completer], raw / ('complete-global-vars-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='complete-global-vars-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        if args.storage_source is None:
            args.storage_source = capture_storage_declarations(flags["c"], source, output, run)
    native_contracts = None
    if args.native_body_ir:
        contract_tool = output / "native-resolver/infer-user-contracts"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'infer-user-contracts', '--kernel-source', source, '--output', contract_tool], raw / ('native-user-contracts-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-user-contracts-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        native_contracts = (contract_tool, args.native_body_ir, args.native_set,
                            output / "native-address-contracts")
    pahole = output / "configured-pahole.py"
    pahole.write_text(storage_encoder_wrapper(global_vars, btf_source=args.btf_source,
        pahole=args.pahole, typed_globals=args.typed_globals, storage_btf=args.storage_btf,
        storage_completer=storage_completer, storage_source=args.storage_source,
        native_contracts=native_contracts))
    pahole.chmod(0o755)
    environment = {**os.environ, "srctree": str(source), "objtree": str(output), "SRCARCH": "x86",
                   "MAKE": "true", "CC": str(wrapper), "CONFIG_SHELL": "/bin/sh", "NM": "llvm-nm-18",
                   "OBJCOPY": "llvm-objcopy-18", "PAHOLE": str(pahole),
                   "PAHOLE_FLAGS": "-j1 --btf_features=encode_force,var,global_var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs --btf_features=attributes --btf_features=layout --lang_exclude=rust",
                   "RESOLVE_BTFIDS": str(resolver / "resolve_btfids"), "KBUILD_LDS": "vmlinux.lds"}
    if args.btf_source:
        # This input already contains native contracts and the checked per-CPU
        # layout. Keep those records rather than applying the transformations
        # a second time; the standard resolver still resolves/patches IDs.
        retained_resolver = resolver / "resolve-retained.py"
        retained_resolver.write_text("#!/usr/bin/env python3\nimport subprocess, sys\n" +
            "args = [a for a in sys.argv[1:] if a != '--native-set']\n" +
            "if '--patch_btfids' not in args: args.insert(0, '--preserve-ids')\n" +
            "raise SystemExit(subprocess.call(" + repr([str(resolver / "resolve_btfids")]) + " + args))\n")
        retained_resolver.chmod(0o755)
        environment["RESOLVE_BTFIDS"] = str(retained_resolver)
        environment["VMLINUX_PERCPU_LAYOUT"] = "0"
    run([source / 'scripts/link-vmlinux.sh', 'ld.lld-18', '-m elf_x86_64 -mllvm -import-instr-limit=5 -z noexecstack', '-z max-page-size=0x200000 --build-id=sha1 --orphan-handling=warn', 'vmlinux.unstripped'], raw / ('linux-final-link' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linux-final-link', env=environment, input=None, cwd=output, timeout=1800).stdout
    context_source = args.native_context_contracts.resolve() if args.native_context_contracts else None
    reference_ir = args.native_reference_ir or args.native_body_ir
    effective_registry = args.native_set
    if args.source_context_effects:
        source_context_tool = output / "native-resolver/native-context-contracts"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'native-context-contracts', '--kernel-source', source, '--output', source_context_tool], raw / ('native-source-context-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-source-context-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        effective_registry = output / "native-source-contexts.def"
        context_source = output / "native-source-contexts.json"
        run([source_context_tool, args.source_context_ir or reference_ir, output / 'vmlinux.unstripped', args.native_set, '-', effective_registry, context_source, *args.source_context_effects], raw / ('native-source-contexts' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-source-contexts', env=None, input=None, cwd=output, timeout=1800).stdout
    if reference_ir:
        reference_tool = output / "native-resolver/native-reference-contracts"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'native-reference-contracts', '--kernel-source', source, '--output', reference_tool], raw / ('native-reference-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-reference-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        if context_source is None:
            context_source = output / "native-reference-input.json"
            context_source.write_text(json.dumps(dict(required_contexts=[])))
        reference_report = output / "native-reference-contracts.json"
        run([reference_tool, reference_ir, output / 'vmlinux.unstripped', effective_registry, context_source, output / 'native-reference-contracts.def', reference_report], raw / ('native-reference-contracts' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-reference-contracts', env=None, input=None, cwd=output, timeout=1800).stdout
        context_source = reference_report
        effective_registry = output / "native-reference-contracts.def"
    if context_source:
        context_tool = output / "native-resolver/apply-context-flags"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'apply-context-flags', '--kernel-source', source, '--output', context_tool], raw / ('native-context-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-context-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        run([context_tool, output / 'vmlinux.unstripped', context_source, output / 'native-context-flags.json'], raw / ('native-context-flags' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='native-context-flags', env=None, input=None, cwd=output, timeout=1800).stdout
    # Keep the generated source/release registry beside the image. Precomputed
    # contract callers still supply their corresponding registry as input.
    (output / "native-list/linux/ebpfos_native_set.def").write_bytes(effective_registry.read_bytes())
    if args.stock_source_effects:
        scope_tool = output / "native-resolver/stock-scope-aliases"
        run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'stock-scope-aliases', '--kernel-source', source, '--output', scope_tool], raw / ('stock-scope-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='stock-scope-tool', env=None, input=None, cwd=output, timeout=1800).stdout
        run([scope_tool, reference_ir, output / 'vmlinux.unstripped', effective_registry, output / 'stock-source-scopes.json', output / 'stock-source-scopes-report.json', *args.stock_source_effects], raw / ('stock-source-scopes' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='stock-source-scopes', env=None, input=None, cwd=output, timeout=1800).stdout
    # Kallsyms grows .rodata after the pahole input was linked. Rebind only
    # allocation coordinates against this final ELF; preserve nominal IDs and
    # the allocated .BTF span before compression or symbol stripping.
    linked_storage = output / "native-resolver/finalize-linked-storage"
    run([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'finalize-linked-storage', '--kernel-source', source, '--output', linked_storage], raw / ('linked-storage-tool' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linked-storage-tool', env=None, input=None, cwd=output, timeout=1800).stdout
    final_btf = output / ".tmp-final-storage.btf"
    run([linked_storage, output / 'vmlinux.unstripped', output / 'vmlinux.unstripped', final_btf], raw / ('linked-storage-coordinates' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linked-storage-coordinates', env=None, input=None, cwd=output, timeout=1800).stdout
    run(['llvm-objcopy-18', '--update-section', '.BTF=' + str(final_btf), 'vmlinux.unstripped'], raw / ('linked-storage-embed' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linked-storage-embed', env=None, input=None, cwd=output, timeout=1800).stdout
    run(['llvm-objcopy-18', '--set-section-flags', '.modinfo=noload', 'vmlinux.unstripped', 'vmlinux'], raw / ('linux-vmlinux' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linux-vmlinux', env=None, input=None, cwd=output, timeout=1800).stdout
    run(['llvm-objcopy-18', '--remove-section=.modinfo', 'vmlinux'], raw / ('linux-strip-modinfo' + '.log.gz'), record=raw / 'native-link-commands.json.gz', label='linux-strip-modinfo', env=None, input=None, cwd=output, timeout=1800).stdout
    package_boot_image(base, source, output, run, saved, dependencies)
    with gzip.open(raw / "native-link-script.py.gz", "wb") as stream:
        stream.write(Path(__file__).read_bytes())
