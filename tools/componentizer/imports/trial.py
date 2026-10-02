#!/usr/bin/env python3
"""Link same-build C providers into P closures and retry BPF codegen."""
import argparse
import base64
import collections
import concurrent.futures
import csv
import gzip
import hashlib
import os
import pathlib
import re
import resource
import shlex
import subprocess

from compile_in import compile_commands, compile_ir, linked_objects, symbol_index


def run(command, log, env=None):
    with log.open("w") as stream:
        return subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT,
                              env=env, check=False,
                              preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CORE, (0, 0))).returncode == 0


def defined(ir, name):
    return re.search(r"^define .*@" + re.escape(name) + r"\(",
                     ir, re.MULTILINE) is not None


def roots(ir):
    return re.findall(r"^define (?!internal |private )[^\n]*@([^\s(]+)\(",
                      ir, re.MULTILINE)


def read_ir(path):
    if path.exists():
        return path.read_text()
    with gzip.open(str(path) + ".gz", "rt") as stream:
        return stream.read()


def writable_definitions(ir):
    """Native IR globals with storage, excluding declarations and constants."""
    result = []
    for line in ir.splitlines():
        match = re.match(r'^@((?:"(?:\\.|[^"])*"|[^\s=]+))\s*=\s*(.*)$', line)
        if not match:
            continue
        body = match.group(2)
        if re.search(r'\bexternal\b', body.split('global', 1)[0]):
            continue
        if re.search(r'\b(?:global|common)\b', body) and not re.search(r'\bconstant\b', body):
            result.append(match.group(1))
    return sorted(result)


def module_assembly(ir):
    """Group retained module assembly and note direct IR references."""
    rows = []
    active = None
    section_start = re.compile(r'^\.(?:push)?section\s+("[^"]+"|[^,\s]+)\s*,\s*"([^"]+)"')
    for raw in re.findall(r'^module asm "(.*)"$', ir, re.MULTILINE):
        line = re.sub(r'\\([0-9A-Fa-f]{2})',
                      lambda match: chr(int(match.group(1), 16)), raw)
        stripped = line.strip()
        start = section_start.match(stripped)
        if start:
            if active:
                rows.append(active)
            section, flags = start.groups()
            active = (section.strip('"'), 'machine_candidate' if 'x' in flags
                      else 'unclassified', [line])
        elif active:
            active[2].append(line)
        elif stripped:
            rows.append(('', 'unclassified', [line]))
        if active and ('.previous' in stripped or stripped.startswith('.popsection')):
            rows.append(active)
            active = None
    if active:
        rows.append(active)
    code = "\n".join(line for line in ir.splitlines()
                     if not line.startswith(("module asm ", "declare ", "define ", "!", ";")))
    result = []
    for section, kind, lines in rows:
        assembly = "\n".join(lines)
        symbols = re.findall(r'(?m)^\s*\.globl\s+([\w.$]+)', assembly)
        symbol = symbols[0] if len(symbols) == 1 else ""
        reference = (bool(re.search(r'(?<![\w.$])' + re.escape(symbol) + r'(?![\w.$])', code))
                     if symbol else False)
        result.append((section, kind, lines, symbol, reference))
    return result


def machine_c_roots(ir):
    """C definitions referenced by executable native module assembly."""
    definitions = set(re.findall(r'^define [^\n]*@([^\s(]+)\(', ir, re.MULTILINE))
    references = set()
    for _, kind, lines, _, _ in module_assembly(ir):
        if kind == "machine_candidate":
            references.update(re.findall(r'[A-Za-z_.$][\w.$]*', "\n".join(lines)))
    return definitions & references


def merge_module_assembly(out, units):
    with (out / "module-assembly.tsv").open("w") as stream:
        stream.write("unit\tsection\tclass\tform_id\tsymbol\tir_reference\tassembly_b64\n")
        for unit in units:
            path = out / "components" / unit / "module-assembly.tsv"
            if not path.exists():
                continue
            with path.open() as input_stream:
                for row in csv.DictReader(input_stream, delimiter="\t"):
                    stream.write(f"{unit}\t{row['section']}\t{row['class']}\t"
                                 f"{row['form_id']}\t{row['symbol']}\t"
                                 f"{row['ir_reference']}\t{row['assembly_b64']}\n")


def provider_slices(target, provider_roots, provider_files, plugin,
                    resolve_machine_c=False):
    """Keep only each import and its same-translation-unit call closure."""
    paths = []
    with (target / "provider-slices.tsv").open("w") as stream:
        stream.write("object\troots\tir\n")
        for obj, names in sorted(provider_roots.items()):
            selected = set(names)
            if resolve_machine_c:
                selected.update(machine_c_roots(read_ir(provider_files[obj])))
            object_id = hashlib.sha256(str(obj).encode()).hexdigest()[:16]
            roots_id = hashlib.sha256("\0".join(sorted(selected)).encode()).hexdigest()[:16]
            sliced = target / f"provider-{object_id}-{roots_id}.ll"
            if not sliced.exists():
                command = ["opt", "-load-pass-plugin=" + str(plugin),
                           "-passes=u-provider-closure,globaldce,verify",
                           "-S", str(provider_files[obj]), "-o", str(sliced)]
                log = target / f"provider-{object_id}-{roots_id}.log"
                env = {**os.environ, "U_PROVIDER_ROOTS": ",".join(sorted(selected))}
                if not run(command, log, env):
                    return None
                for old in target.glob(f"provider-{object_id}-*.ll"):
                    if old != sliced:
                        old.unlink()
            paths.append(str(sliced))
            stream.write(f"{obj}\t{','.join(sorted(selected))}\t{sliced}\n")
    return paths


def in_compiled_subtree(source, source_root, subtrees):
    if not subtrees:
        return True
    try:
        parts = pathlib.Path(source).resolve().relative_to(source_root).parts
    except ValueError:
        return False
    return any(parts[:len(tree)] == tree for tree in subtrees)


def guest_c_promotions(guest, previous, commands, definitions, source_root, out):
    """Map each guest's first missing-BTF symbol to its same-build C source."""
    object_units = collections.defaultdict(set)
    for path in (previous / "components").rglob("component.o"):
        digest = hashlib.sha256(path.read_bytes()).digest()
        object_units[digest].add(str(path.parent.relative_to(previous / "components")))
    missing = {}
    case = None
    for line in (guest / "guest.log").read_text(errors="replace").splitlines():
        if line.startswith("F_CASE_BEGIN "):
            case = line.split()[1]
        match = re.search(r"failed to find BTF for extern '([^']+)'", line)
        if case and match:
            missing.setdefault(case, match.group(1))
    promotions = {}
    with (out / "guest-c-promotions.tsv").open("w") as stream:
        stream.write("case\tunit\timport\tsource\tstatus\n")
        for case, name in sorted(missing.items()):
            path = guest / "rootfs" / "objects" / (case + ".o")
            units = object_units[hashlib.sha256(path.read_bytes()).digest()] if path.exists() else set()
            unit = next(iter(units)) if len(units) == 1 else ""
            matches = definitions[name]
            source = commands[next(iter(matches))][0] if len(matches) == 1 else ""
            try:
                subtree = pathlib.Path(source).resolve().relative_to(source_root).parts
            except ValueError:
                subtree = ()
            status = ("same_build_c" if unit and subtree else
                      "unmatched_object" if not unit else
                      "ambiguous_c" if len(matches) > 1 else "no_same_build_c")
            if status == "same_build_c":
                promotions[unit] = subtree
            stream.write(f"{case}\t{unit}\t{name}\t{source}\t{status}\n")
    return promotions


def build_one(unit, p_round, imports, providers, compiled, out, table, arena,
              extra_ir, subprogram_plugin, build=None, commands=None,
              definitions=None, depth=0, provider_roots=None,
              provider_files=None, source_root=None, subtrees=(),
              include_root_directory=False, closed_leaves=None,
              resolve_machine_c=False):
    original = p_round / "components" / unit
    target = out / "components" / unit
    key = unit.name
    target.mkdir(parents=True, exist_ok=True)
    if depth == 0:
        (target / "recursion.tsv").unlink(missing_ok=True)
        for path in target.glob("provider-*.ll"):
            path.unlink()
    lower_command = shlex.split((original / "lower-command.txt").read_text())
    source = lower_command[lower_command.index("-S") + 1]
    own_source = str(source).split("/sources/", 1)[-1].removesuffix("/source.ll") + ".c"
    active_subtrees = subtrees
    if include_root_directory:
        active_subtrees = (*subtrees, pathlib.Path(own_source).parent.parts)
    if not pathlib.Path(source).exists():
        substitute = target / "source.ll"
        substitute.write_text(read_ir(pathlib.Path(source)))
        source = str(substitute)
    if provider_roots is None:
        provider_roots = collections.defaultdict(set)
        provider_files = {}
        for name in imports[key]:
            if name.startswith("__SCT__"):
                continue
            row = providers[name]
            leaf = (closed_leaves or {}).get(name)
            inside = in_compiled_subtree(row["source"], source_root, active_subtrees)
            if (row["resolution"] != "same_build_c" or
                    row["source"].endswith("/" + own_source) or
                    not (leaf or inside)):
                continue
            obj = pathlib.Path(row["object"])
            if inside and compiled[row["object"]]["status"] != "compiled":
                continue
            provider_roots[obj].add(name)
            # A full in-cut TU must retain all its selected callbacks. A
            # closed leaf bundle is only an out-of-cut substitute.
            provider_files[obj] = (pathlib.Path(compiled[row["object"]]["ir"])
                                   if inside else leaf)
    sliced = provider_slices(target, provider_roots, provider_files, subprogram_plugin,
                             resolve_machine_c)
    if sliced is None:
        return unit, "provider_slice_failed", 0, 0, 0
    provider_ir = sorted(set(sliced) | set(map(str, extra_ir)))
    linked = target / "linked.ll"
    if not run(["llvm-link", source, *provider_ir, "-S", "-o", str(linked)],
               target / "link.log"):
        return unit, "link_failed", 0, 0, 0
    plugin = next(word.split("=", 1)[1] for word in lower_command
                  if word.startswith("-load-pass-plugin="))
    passes = next(word.split("=", 1)[1] for word in lower_command
                  if word.startswith("-passes="))
    native = target / "native-closure.ll"
    original_roots = set(roots(read_ir(original / "pre-abi.ll")))
    entry_roots = set(original_roots)
    if resolve_machine_c:
        entry_roots.update(machine_c_roots(read_ir(linked)))
    with (target / "machine-c-roots.tsv").open("w") as stream:
        stream.write("symbol\n")
        if resolve_machine_c:
            for name in sorted(entry_roots - original_roots):
                stream.write(name + "\n")
    env = {**os.environ, "P_X86_ROOTS": ",".join(sorted(entry_roots)),
           "P_X86_TABLE": str(table.resolve())}
    if not run(["opt", "-load-pass-plugin=" + plugin, "-passes=" + passes,
                "-S", str(linked), "-o", str(native)], target / "lower.log", env):
        return unit, "lower_failed", 0, 0, 0
    subprograms = target / "subprograms.ll"
    if not run(["opt", "-load-pass-plugin=" + str(subprogram_plugin),
                "-passes=u-global-subprograms,verify", "-S", str(native),
                "-o", str(subprograms)], target / "subprograms.log"):
        return unit, "subprogram_failed", 0, 0, 0
    text = subprograms.read_text()
    with (target / "module-assembly.tsv").open("w") as stream:
        stream.write("section\tclass\tform_id\tsymbol\tir_reference\tassembly_b64\n")
        for section, kind, lines, symbol, reference in module_assembly(text):
            assembly = "\n".join(lines)
            form_id = hashlib.sha256(assembly.encode()).hexdigest()[:16]
            stream.write(f"{section}\t{kind}\t{form_id}\t{symbol}\t"
                         f"{int(reference)}\t"
                         f"{base64.b64encode(assembly.encode()).decode()}\n")
    resolved = sum(defined(text, name) for name in imports[key])
    with (target / "imports.tsv").open("w") as stream:
        stream.write("import\tstatus\n")
        for name in sorted(imports[key]):
            stream.write(f"{name}\t{'compiled' if defined(text, name) else 'remaining'}\n")
    # Unlowered inline assembly and x86 intrinsics are KOperation candidates.
    asm_rows = []
    current = ""
    pattern = re.compile(r'\basm(?: sideeffect)?(?: alignstack)?(?: inteldialect)? '
                         r'"([^"]*)", "([^"]*)"')
    for line in text.splitlines():
        function = re.match(r"^define [^\n]*@([^\s(]+)\(", line)
        if function:
            current = function.group(1)
        if not re.search(r"\b(?:call|callbr)\b[^\n]*\basm\b", line):
            continue
        form = pattern.search(line)
        assembly, constraints = form.groups() if form else (line, "")
        form_id = hashlib.sha256((assembly + "\0" + constraints).encode()).hexdigest()[:16]
        asm_rows.append((current, form_id, assembly, constraints, line.strip()))
    with (target / "koperations.tsv").open("w") as stream:
        stream.write("function\tform_id\tasm_b64\tconstraints_b64\tcall_b64\n")
        for function, form_id, assembly, constraints, call in asm_rows:
            encode = lambda value: base64.b64encode(value.encode()).decode()
            stream.write(f"{function}\t{form_id}\t{encode(assembly)}\t"
                         f"{encode(constraints)}\t{encode(call)}\n")
    inline_asm = len(asm_rows)
    intrinsics = len(set(re.findall(r"@llvm\.(?:x86|read_register|write_register)[^\s(]*", text)))
    bitcode = target / "native-closure.bc"
    # Module-assembly relocations are inventoried above, separately from C
    # call imports. llvm-nm on this copy sees only IR-level unresolved names.
    inventory = "\n".join(line for line in text.splitlines()
                          if not line.startswith("module asm ")) + "\n"
    with (target / "assemble.log").open("w") as log:
        assembled = subprocess.run(["llvm-as", "-o", str(bitcode)], input=inventory,
                                   text=True, stdout=log, stderr=subprocess.STDOUT)
    if assembled.returncode == 0:
        scan = subprocess.run(["llvm-nm", "-u", str(bitcode)], text=True,
                              capture_output=True)
        if scan.returncode:
            # llvm-nm cannot parse modules with some still-unlowered x86 asm.
            names = set(re.findall(r"^declare [^\n]*@([^\s(]+)\(", text,
                                   re.MULTILINE))
            names.update(re.findall(r'^@([^\s=]+) = external ', text,
                                    re.MULTILINE))
            (target / "frontier-method.txt").write_text("IR declarations; llvm-nm failed\n")
        else:
            names = {line.split()[-1] for line in scan.stdout.splitlines()}
            (target / "frontier-method.txt").write_text("llvm-nm after omitting module asm from inventory\n")
        with (target / "frontier.tsv").open("w") as stream:
            stream.write("import\n")
            for name in sorted(names):
                stream.write(name + "\n")
        with (target / "donor-edges.tsv").open("w") as stream:
            stream.write("import\tsource\tobject\tbinding\n")
            if commands:
                for name in sorted(names):
                    if name.startswith("__SCT__"):
                        continue
                    if len(definitions[name]) != 1:
                        continue
                    obj = next(iter(definitions[name]))
                    source_path = commands[obj][0]
                    if not in_compiled_subtree(source_path, source_root, active_subtrees):
                        stream.write(f"{name}\t{source_path}\t{obj}\tunbound\n")
        if build and names:
            fresh = collections.defaultdict(set)
            for name in names:
                if name.startswith("__SCT__"):
                    continue
                if len(definitions[name]) != 1:
                    continue
                obj = next(iter(definitions[name]))
                if (commands[obj][0].endswith("/" + own_source) or
                        not ((closed_leaves or {}).get(name) or
                             in_compiled_subtree(commands[obj][0], source_root, active_subtrees)) or
                        name in provider_roots.get(obj, ())):
                    continue
                fresh[obj].add(name)
            added = []
            for obj, new_names in sorted(fresh.items()):
                if obj not in provider_files:
                    inside = in_compiled_subtree(commands[obj][0], source_root,
                                                 active_subtrees)
                    if inside:
                        compiled_obj = compile_ir(build, out.resolve(), obj, *commands[obj])
                        if compiled_obj[-1] != "compiled":
                            continue
                        provider_files[obj] = compiled_obj[2]
                    else:
                        provider_files[obj] = next(
                            (closed_leaves or {}).get(name) for name in new_names
                            if (closed_leaves or {}).get(name))
                provider_roots[obj].update(new_names)
                added.append((obj, new_names))
            if added:
                if depth >= 100:
                    (target / "recursion-limit.txt").write_text(
                        "100 provider expansion rounds reached; closure incomplete\n")
                    return unit, "recursion_limit", resolved, inline_asm, intrinsics
                with (target / "recursion.tsv").open("a") as stream:
                    for obj, new_names in added:
                        stream.write(f"{depth + 1}\t{commands[obj][0]}\t"
                                     f"{','.join(sorted(new_names))}\n")
                # Each hop rebuilds from the root plus its provider list.
                # Keep raw logs and inventories, but release the prior IR.
                for suffix in ("*.ll", "*.bc"):
                    for path in target.glob(suffix):
                        if not path.name.startswith("provider-"):
                            path.unlink()
                return build_one(unit, p_round, imports, providers, compiled, out,
                                 table, arena, extra_ir,
                                 subprogram_plugin, build, commands, definitions,
                                 depth + 1, provider_roots, provider_files,
                                 source_root, subtrees, include_root_directory,
                                 closed_leaves, resolve_machine_c)
    state = writable_definitions(text)
    with (target / "state.tsv").open("w") as stream:
        stream.write("global\troot\n")
        for name in state:
            stream.write(f"{name}\tunadmitted\n")
    if state:
        return unit, "unadmitted_state", resolved, inline_asm, intrinsics
    abi_linked = target / "abi-linked.ll"
    if not run(["llvm-link", str(subprograms), str(arena), "-S", "-o", str(abi_linked)],
               target / "abi-link.log"):
        return unit, "abi_link_failed", resolved, inline_asm, intrinsics
    abi_command = shlex.split((original / "abi-command.txt").read_text())
    abi_plugin = next(word.split("=", 1)[1] for word in abi_command
                      if word.startswith("-load-pass-plugin="))
    lowered = target / "lowered.ll"
    if not run(["opt", "-load-pass-plugin=" + abi_plugin,
                "-passes=ebpfos-arena-abi,verify", "-S", str(abi_linked),
                "-o", str(lowered)], target / "abi.log"):
        return unit, "abi_failed", resolved, inline_asm, intrinsics
    obj = target / "component.o"
    if not run(["llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                str(lowered), "-o", str(obj)], target / "codegen.log"):
        return unit, "codegen_failed", resolved, inline_asm, intrinsics
    return unit, "codegen_pass", resolved, inline_asm, intrinsics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--p-round", type=pathlib.Path, required=True)
    parser.add_argument("--bindings", type=pathlib.Path, required=True)
    parser.add_argument("--providers", type=pathlib.Path, required=True)
    parser.add_argument("--compiled", type=pathlib.Path, required=True)
    parser.add_argument("--table", type=pathlib.Path, required=True)
    parser.add_argument("--arena", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--unit", help="retry one component path relative to components/")
    parser.add_argument("--extra-ir", type=pathlib.Path, action="append", default=[],
                        help="IR provider reached by the next recursive frontier")
    parser.add_argument("--build", type=pathlib.Path,
                        help="same-build Kbuild tree for recursive provider discovery")
    parser.add_argument("--source-root", type=pathlib.Path,
                        help="source tree used for --compiled-subtree boundaries")
    parser.add_argument("--compiled-subtree", action="append", default=[],
                        help="source path prefix to compile in; outside C calls become unbound donor edges")
    parser.add_argument("--include-root-directory", action="store_true",
                        help="compile C from each root source directory")
    parser.add_argument("--closed-leaves", type=pathlib.Path,
                        help="same-build, state-free out-of-cut C closures")
    parser.add_argument("--resolve-machine-c", action="store_true",
                        help="retain C definitions referenced by executable module assembly")
    parser.add_argument("--guest-frontier", type=pathlib.Path,
                        help="guest run whose first missing BTF C imports should be compiled in")
    parser.add_argument("--prior-trial", type=pathlib.Path,
                        help="component objects submitted by --guest-frontier")
    parser.add_argument("--compact", action="store_true",
                        help="remove regenerated intermediate IR after recording outcomes")
    args = parser.parse_args()
    if (args.compiled_subtree or args.include_root_directory) and (not args.source_root or not args.build):
        parser.error("source boundaries require --source-root and --build")
    if bool(args.guest_frontier) != bool(args.prior_trial) or (
            args.guest_frontier and (not args.source_root or not args.build)):
        parser.error("--guest-frontier requires --prior-trial, --source-root and --build")
    source_root = args.source_root.resolve() if args.source_root else None
    subtrees = tuple(pathlib.Path(value).parts for value in args.compiled_subtree)
    subprogram_plugin = args.out.resolve() / "u-global-subprograms.so"
    subprogram_plugin.parent.mkdir(parents=True, exist_ok=True)
    llvm_flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes"],
        text=True).split()
    command = ["clang++", "-fPIC", "-shared", *llvm_flags,
               str(pathlib.Path(__file__).with_name("subprograms.cpp")),
               "-o", str(subprogram_plugin)]
    if not run(command, args.out / "subprogram-build.log"):
        parser.error("global subprogram pass build failed; see subprogram-build.log")
    build_path = args.build.resolve() if args.build else None
    commands = compile_commands(build_path) if build_path else None
    definitions = symbol_index(commands, members=linked_objects(build_path)) if commands else None
    promotions = (guest_c_promotions(args.guest_frontier, args.prior_trial,
                                     commands, definitions, source_root, args.out)
                  if args.guest_frontier else {})
    with args.bindings.open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    imports = collections.defaultdict(set)
    for row in rows:
        imports[row["unit"]].add(row["import"])
    with args.providers.open() as stream:
        providers = {row["import"]: row for row in csv.DictReader(stream, delimiter="\t")}
    with args.compiled.open() as stream:
        compiled = {row["object"]: row for row in csv.DictReader(stream, delimiter="\t")}
    closed_leaves = {}
    if args.closed_leaves:
        with args.closed_leaves.open() as stream:
            closed_leaves = {row["import"]: pathlib.Path(row["ir"])
                             for row in csv.DictReader(stream, delimiter="\t")
                             if row["status"] in ("closed_c", "donor_c")}
    units = sorted(path.parent.relative_to(args.p_round / "components")
                   for path in (args.p_round / "components").glob("**/component.o"))
    if args.unit:
        units = [unit for unit in units if str(unit) == args.unit]
        if not units:
            parser.error("--unit does not name a codegen object")
    args.out.mkdir(parents=True, exist_ok=True)
    def build(unit):
        unit_subtrees = subtrees + ((promotions[str(unit)],)
                                    if str(unit) in promotions else ())
        return build_one(unit, args.p_round, imports, providers, compiled,
                         args.out, args.table, args.arena, args.extra_ir,
                         subprogram_plugin, build_path, commands, definitions,
                         source_root=source_root, subtrees=unit_subtrees,
                         include_root_directory=args.include_root_directory,
                         closed_leaves=closed_leaves,
                         resolve_machine_c=args.resolve_machine_c)
    if args.compact:
        results = []
        for unit in units:
            results.append(build(unit))
            for path in (args.out / "components" / unit).glob("*.ll"):
                path.unlink()
            for path in (args.out / "components" / unit).glob("*.bc"):
                path.unlink()
            for path in (args.out / "providers").rglob("*.ll"):
                path.unlink()
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(build, units))
    merge_module_assembly(args.out, units)
    with (args.out / "coverage.tsv").open("w") as stream:
        stream.write("unit\tstatus\tresolved_original_imports\tremaining_original_imports\tinline_asm_calls\tx86_intrinsics\tunbound_donor_edges\n")
        for unit, status, resolved, assembly, intrinsics in results:
            donor_path = args.out / "components" / unit / "donor-edges.tsv"
            donor_count = sum(1 for _ in donor_path.open()) - 1 if donor_path.exists() else 0
            stream.write(f"{unit}\t{status}\t{resolved}\t{len(imports[unit.name]) - resolved}"
                         f"\t{assembly}\t{intrinsics}\t{donor_count}\n")
    counts = collections.Counter(row[1] for row in results)
    print(f"objects={len(results)} resolved occurrences={sum(row[2] for row in results)} "
          + " ".join(f"{key}={value}" for key, value in sorted(counts.items())))


if __name__ == "__main__":
    main()
