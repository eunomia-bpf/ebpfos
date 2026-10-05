#!/usr/bin/env python3
"""Generate all real-argument entries for one partially compiled component.

Reuse R's entry/accessor compiler rules and the pinned cut's P/U/I passes.
Kernel bodies are extracted together before lowering. Unselected callees stay
counted native imports. Ownership is supplied by the caller's M3/call-graph
plan, not inferred from successful compilation.
"""
import argparse
import csv
import fcntl
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/componentizer/function_route"))
from entry import build_entry, build_arg_helper  # noqa: E402
from field_contract import contract, stage_store  # noqa: E402
from generate import parse_btf, tagged_pointer_args  # noqa: E402
from timing import collectors  # noqa: E402
from member_abi import lowered_members  # noqa: E402
import importlib.util
discovery_spec = importlib.util.spec_from_file_location(
    "lk_discovery", ROOT / "tools/componentizer/discovery/generate.py")
discovery = importlib.util.module_from_spec(discovery_spec)
discovery_spec.loader.exec_module(discovery)
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import canonicalize_bpf_assembly  # noqa: E402


def stage_member_store(ir, symbol, field):
    # Namespace the inserted source call and declaration before processing
    # another member, whose staged effect uses a distinct generated helper.
    return re.sub(r"\bebpfos_function_field_writeback\b",
                  "lk_" + symbol + "_field_writeback", stage_store(ir, symbol, field))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--members", type=Path, required=True)
    entry_selection = parser.add_mutually_exclusive_group()
    entry_selection.add_argument("--exports", type=Path, help="component entries, separately from internal members")
    entry_selection.add_argument("--derive-exports", action="store_true",
                                 help="derive entries from native linkage, address uses and outside callers")
    parser.add_argument("--component", help="M3 candidate id; explicit subsets remain diagnostics")
    parser.add_argument("--manifest", type=Path,
                        default=ROOT / "experiments/m3-components/manifest.json.gz")
    parser.add_argument("--static-members", type=Path)
    parser.add_argument("--component-imports", type=Path,
                        help="typed L1 bridge records from import-bridges.py")
    parser.add_argument("--time-calls", help="diagnostic clock pairs around existing calls to this source symbol")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cut", type=Path, default=ROOT / ".build/lk-component-linker/cut")
    parser.add_argument("--canonical", type=Path, default=Path("/workspaces/canonical/20261004-f696333e3"))
    parser.add_argument("--source-ir", type=Path,
                        help="whole-kernel IR with compiler candidate metadata (default: canonical linked IR)")
    parser.add_argument("--route", type=Path, default=ROOT / ".build/r-f696-route")
    parser.add_argument("--signatures", type=Path,
                        help="real-argument entry signatures (default: route's 129-entry set)")
    parser.add_argument("--shared-args", type=Path,
                        help="shared argument accessor bindings for the loading image")
    parser.add_argument("--abi-plugin", type=Path,
                        help="ABI lowering plugin (default: cut's abi.so)")
    parser.add_argument("--abi-debug-plugin", type=Path,
                        help="describe generated ABI parameters and actual linkage before codegen")
    parser.add_argument("--section-plugin", type=Path,
                        help="boot-alternative selector (default: cut's sections.so)")
    parser.add_argument("--section-features", type=Path,
                        help="loading guest's CPU features (default: canonical feature-bits.tsv)")
    parser.add_argument("--x86-plugin", type=Path,
                        help="P instruction lowering plugin (default: cut's p.so)")
    parser.add_argument("--address-plugin", type=Path,
                        help="R's LLVM analysis for address-only pointer arguments")
    parser.add_argument("--indirect-plugin", type=Path,
                        help="typed indirect dispatch plugin (default: cut's indirect.so)")
    parser.add_argument("--lower-wide-arithmetic", action="store_true",
                        help="apply R's generic wide multiply comparison/shift rules")
    parser.add_argument("--join-scopes", action="store_true",
                        help="report explicit cross-function scope pairs and keep caller-held members static")
    parser.add_argument("--scope-pairs", type=Path,
                        help="native scope inventory; add paired partners as internal members")
    parser.add_argument("--bpftool", type=Path, default=ROOT / ".build/tools/s-bpftool/bpftool")
    parser.add_argument("--native-addresses", type=Path,
                        help="addresses for the loading image (default: canonical snapshot)")
    parser.add_argument("--kop-ids", type=Path,
                        help="KOperation BTF ids for the loading image (default: canonical snapshot)")
    args = parser.parse_args()
    work = ROOT / ".build/lk-component-linker/route"
    work.mkdir(parents=True, exist_ok=True)
    # Every variant reuses this directory; never race IR stages from two builds.
    build_lock = (work / "build.lock").open("w")
    fcntl.flock(build_lock, fcntl.LOCK_EX)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in ("component.o", "entries.tsv", "members.tsv", "timings.tsv", "address-arguments.json"):
        (args.out / name).unlink(missing_ok=True)
    members = sorted(set(args.members.read_text().split()))
    requested_members = set(members)
    planned_pairs = []
    if args.scope_pairs:
        with args.scope_pairs.open() as pairs:
            planned_pairs = [r for r in csv.DictReader(pairs, delimiter='\t') if r['entry'] in requested_members]
        members = sorted(requested_members | {r[k] for r in planned_pairs for k in ('open_function','close_function')})
        args.join_scopes = True
    source_members = work / 'source-members.txt'
    source_members.write_text('\n'.join(members) + '\n')
    static_members = set(args.static_members.read_text().split()) if args.static_members else set()
    if not static_members <= set(members):
        raise ValueError("static members outside selected component")
    exports = sorted(set(args.exports.read_text().split())) if args.exports else sorted(requested_members)
    if args.derive_exports:
        subprocess.run([str(ROOT / '.build/lk-component-linker/link'), '--input',
                        str(args.source_ir or args.canonical / 'linked-ir.bc'), '--members', str(source_members.resolve()),
                        '--out', str(work / 'unused.bc'), '--graph', str(work / 'unused.tsv'),
                        '--inventory', str(args.out / 'entry-census.tsv')], check=True)
        with (args.out / 'entry-census.tsv').open() as census:
            exports = [r['function'] for r in csv.DictReader(census, delimiter='\t')
                       if r['function'] in requested_members and
                       (r['external_linkage'] == '1' or r['address_taken'] == '1'
                        or r['outside_callers'] or not r['inside_callers'])]
    if not exports or not set(exports) <= set(members):
        raise ValueError('component entries must be nonempty selected members')
    if args.component:
        opener = gzip.open if args.manifest.suffix == ".gz" else open
        with opener(args.manifest, "rt") as manifest_file:
            manifest = json.load(manifest_file)
        component = next(c for c in manifest["components"] if c["id"] == args.component)
        if not set(members) <= set(component["member_functions"]):
            raise ValueError("selected members outside M3 candidate")
        (args.out / "component-contract.json").write_text(json.dumps({
            "id": args.component, "ownership": component["ownership"],
            "candidate_members": len(component["member_functions"]),
            "selected_members": members,
            "complete_candidate": set(members) == set(component["member_functions"]),
            "exports": [e for e in component["exports"] if e["symbol"] in exports],
            "owned_type_version": component["owned_type_version"],
            "read_type_versions": component["read_type_versions"],
            "write_type_versions": component["write_type_versions"],
        }, indent=2) + "\n")
    signatures = json.loads((args.signatures or args.route / "cut-signatures-129.json").read_text())
    btf = parse_btf(subprocess.check_output([args.bpftool, "btf", "dump", "file",
                                           args.canonical / "vmlinux", "format", "raw"], text=True))
    contracts = {}
    for kind in ("output", "identity", "refinements", "field"):
        contracts[kind] = json.loads((args.route / "cut-contracts" / (kind + ".json")).read_text())
    shared = json.loads((args.shared_args or args.route / "cut-shared-129.json").read_text())
    native_addresses = args.native_addresses or args.canonical / "native-addresses.tsv"
    type_versions, function_types, _ = discovery.load_btf(args.bpftool, args.canonical / "vmlinux")
    with (gzip.open(args.manifest, "rt") if args.manifest.suffix == ".gz" else
          args.manifest.open()) as manifest_file:
        interface_manifest = json.load(manifest_file)

    def interface(symbol):
        records = function_types[symbol]
        if len(records) != 1:
            raise ValueError(f"{symbol}: ambiguous BTF function type")
        for typename, version in records[0]["type_versions"].items():
            expected = {v["version"] for v in interface_manifest["type_versions"].get(typename, [])}
            if not version or expected != {version}:
                raise ValueError(f"{symbol}: M3 interface type version mismatch: {typename}")
        return {"symbol": symbol, "btf": records}

    abi_contract = {"scope": "selected source interfaces; ownership remains diagnostic",
                    "exports": [interface(symbol) for symbol in exports],
                    "members": [interface(symbol) for symbol in members], "imports": []}
    import_options = []
    if args.component_imports:
        bindings = json.loads(args.component_imports.read_text())
        (work / "component-imports.tsv").write_text("".join(
            f"{record['symbol']}\t{record['bridge']}\n" for record in bindings))
        import_options = ["--component-imports", work / "component-imports.tsv"]
        (args.out / "component-imports.json").write_text(json.dumps(bindings, indent=2) + "\n")
        abi_contract["imports"] = [{**interface(record["symbol"]), "bridge": record["bridge"]}
                                   for record in bindings]
    (args.out / "interfaces.json").write_text(json.dumps(abi_contract, indent=2) + "\n")
    env = {**os.environ, "P_X86_TABLE": str((args.cut / "machine-table.tsv").resolve()),
           "U_SECTION_FEATURES": str((args.section_features or args.canonical / "feature-bits.tsv").resolve()),
           "EBPFOS_NATIVE_ADDRESSES": str(native_addresses.resolve())}
    for line in (args.kop_ids or args.canonical / "koperation-ids.tsv").read_text().splitlines():
        key, value = line.split()
        env[f"P_X86_KOP_{key.upper()}_BTF_ID"] = value

    def run(name, *argv):
        with (args.out / (name + ".log")).open("w") as log:
            subprocess.run(list(map(str, argv)), stdout=log, stderr=subprocess.STDOUT,
                           env=env, cwd=ROOT, check=True)

    def opt(name, source, plugin, passes):
        run(name, "opt", "-load-pass-plugin=" + str((args.cut / plugin).resolve()),
            "-passes=" + passes + ",verify", work / source, "-o", work / (name + ".bc"))

    run("extract", ROOT / ".build/lk-component-linker/link", "--input",
        args.source_ir or args.canonical / "linked-ir.bc", "--members", source_members.resolve(),
        "--native-addresses", native_addresses.resolve(),
        "--native-btf-functions", (args.cut / "native-btf-functions.txt").resolve(),
        *import_options,
        "--out", work / "source.bc", "--graph", args.out.resolve() / "source-calls.tsv")
    # Select the instruction variant patched at boot before machine imports
    # consume the alternative. This is the same ordering as R's entry pipeline.
    run("sections", "opt", "-load-pass-plugin=" + str((args.section_plugin or args.cut / "sections.so").resolve()),
        "-passes=u-section-conventions,verify", work / "source.bc", "-o", work / "sections.bc")
    run("machine", "opt", "-load-pass-plugin=" + str(args.route / "tooling/machine.so"),
        "-passes=u-machine-imports,verify", work / "sections.bc", "-o", work / "machine.bc")
    run("lower", "opt", "-load-pass-plugin=" + str((args.x86_plugin or args.cut / "p.so").resolve()),
        "-passes=p-x86-lower,p-x86-aggregate-imports,verify", work / "machine.bc", "-o", work / "lower.bc")
    address_arguments = {}
    if args.address_plugin:
        report = subprocess.check_output(
            ["opt", "-load-pass-plugin=" + str(args.address_plugin.resolve()),
             "-passes=ebpfos-route-address-arguments", "-disable-output", str(work / "lower.bc")],
            text=True, env=env)
        (args.out / "address-arguments.json").write_text(report)
        address_arguments = json.loads(report)
    ir = subprocess.check_output(["llvm-dis", work / "lower.bc", "-o", "-"], text=True)
    wrappers, helpers, entries = [], ['#include "vmlinux.h"'], []
    for symbol in exports:
        ret, params = signatures[symbol]
        output = contracts["output"].get(symbol)
        identity = contracts["identity"].get(symbol)
        refinements = contracts["refinements"].get(symbol, {})
        field = contracts["field"].get(symbol)
        tagged = tagged_pointer_args(btf, symbol)
        if ((output and output[0] in tagged) or (field and field[0] in tagged) or
                any(int(index) in tagged for index in refinements)):
            raise ValueError(f"{symbol}: tagged pointer cannot use a typed access contract")
        if field:
            if contract(ir, symbol, btf) != field:
                raise ValueError(f"{symbol}: field contract disagrees with source or BTF")
            ir = stage_member_store(ir, symbol, field)
        needed = set()
        wrapper = build_entry(ir, symbol, ret, params, needed, True, output, identity,
                              address_arguments.get(symbol, ()))
        helper = build_arg_helper(symbol, ret, params, needed, output, identity,
                                  refinements, field, shared) or ""
        # Namespacing generated helpers changes no kernel function body.
        replacements = set(re.findall(r"ebpfos_function_(?:arg_\w+|writeback_\w+|result_\w+|field_writeback)",
                                      wrapper + helper)) | {"ebpfos_function_entry"}
        for old in sorted(replacements, key=len, reverse=True):
            new = "lk_" + symbol + "_" + old.removeprefix("ebpfos_function_")
            wrapper = re.sub(r"\b" + old + r"\b", new, wrapper)
            helper = re.sub(r"\b" + old + r"\b", new, helper)
        entries.append("lk_" + symbol + "_entry")
        path = work / (symbol + "-entry.ll")
        path.write_text(wrapper)
        wrappers.append(path)
        helpers.append(helper.replace('#include "vmlinux.h"', ""))
    (work / "source.ll").write_text(ir)
    run("source", "llvm-as", work / "source.ll", "-o", work / "source.bc")
    (work / "vmlinux.h").write_text(subprocess.check_output(
        [args.bpftool, "btf", "dump", "file", args.canonical / "vmlinux", "format", "c"], text=True))
    if args.time_calls:
        target = next((r['bridge'] for r in bindings if r['symbol'] == args.time_calls),
                      args.time_calls) if args.component_imports else args.time_calls
        with (args.out / 'source-calls.tsv').open() as graph:
            timed_owners = sorted({row['caller'] for row in csv.DictReader(graph, delimiter='\t')
                                   if row['callee'] == target and row['caller'] in members})
        collector_code, timing_records = collectors(timed_owners, args.time_calls)
        helpers.append(collector_code)
        (work / "collectors.tsv").write_text(''.join(
            f"{r['owner']}\t{r['collector']}\n" for r in timing_records))
        (args.out / "timings.tsv").write_text('owner\ttarget\tcount_map\tsample_map\tcapacity\n' + ''.join(
            '\t'.join(str(r[key]) for key in ('owner','target','count_map','sample_map','capacity')) + '\n'
            for r in timing_records))
    (work / "helpers.c").write_text("\n".join(helpers) +
        '\nchar lk_license[] __attribute__((section("license"), used)) = "GPL";\n')
    for name, source in (("helpers", work / "helpers.c"),
                         ("output", ROOT / "tools/componentizer/function_route/output.c")):
        run(name, "clang", "-target", "bpf", "-O2", "-g", "-fshort-wchar", "-emit-llvm",
            "-c", source, "-o", work / (name + ".bc"))
    run("link", "llvm-link", work / "source.bc", *wrappers, work / "helpers.bc",
        work / "output.bc", "-o", work / "linked.bc")
    if args.time_calls:
        run("timing", ROOT / ".build/lk-component-linker/time-calls", "--input", work / "linked.bc",
            "--target", target, "--collectors", work / "collectors.tsv", "--out", work / "timed.bc")
        (work / "timed.bc").replace(work / "linked.bc")
    run("imports", "opt", "-load-pass-plugin=" + str((args.indirect_plugin or args.cut / "indirect.so").resolve()),
        "-passes=ebpfos-indirect-dispatch,verify", work / "linked.bc", "-o", work / "imports.bc")
    abi_passes = "ebpfos-pack-defined-return,ebpfos-pack-defined-abi,"
    if args.lower_wide_arithmetic:
        abi_passes += "ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,"
    abi_passes += "ebpfos-lower-const-tables,verify"
    run("abi", "opt", "-load-pass-plugin=" + str((args.abi_plugin or args.cut / "abi.so").resolve()),
        "-passes=" + abi_passes, work / "imports.bc", "-o", work / "abi.bc")
    final_ir = subprocess.check_output(["llvm-dis", work / "abi.bc", "-o", "-"], text=True)
    all_functions = set(re.findall(r"^define .*?@([\w.$]+)\(", final_ir, re.M)) - set(entries)
    (work / "all-members.txt").write_text("\n".join(sorted(all_functions)) + "\n")
    # Generated entry helpers are static; kernel members follow measured policy.
    (work / "static-members.txt").write_text("\n".join(sorted(
        static_members | (all_functions - set(members)))) + "\n")
    run("policy", ROOT / ".build/lk-component-linker/link", "--input", work / "abi.bc",
        "--members", work / "all-members.txt", "--static-members", work / "static-members.txt",
        *(["--scope-joins", args.out.resolve() / "scope-joins.tsv"] if args.join_scopes else []),
        *[arg for entry in entries for arg in ("--entry", entry)], "--entry-debug",
        "--out", work / "component.bc", "--graph", args.out.resolve() / "calls.tsv",
        "--layout", args.out.resolve() / "layout.tsv")
    if args.abi_debug_plugin:
        run("abi-debug", "opt", "-load-pass-plugin=" + str(args.abi_debug_plugin.resolve()),
            "-passes=ebpfos-abi-debug,verify", work / "component.bc", "-o", work / "described.bc")
        (work / "described.bc").replace(work / "component.bc")
    lowered_ir = subprocess.check_output(["llvm-dis", work / "component.bc", "-o", "-"], text=True)
    abi_contract["member_lowerings"] = lowered_members(lowered_ir, members, signatures)
    (args.out / "interfaces.json").write_text(json.dumps(abi_contract, indent=2) + "\n")
    if args.join_scopes:
        with (args.out / 'layout.tsv').open() as layout:
            layout_rows = list(csv.DictReader(layout, delimiter='\t'))
            static_members |= {r['function'] for r in layout_rows
                               if r['policy'] == 'static' and r['function'] in members}
        reachable = {r['function']: set(r['entry_users'].split(',')) for r in layout_rows}
        joined = [dict(pair, program=entry) for pair in planned_pairs
                  for entry in reachable.get(pair['entry'], set()) &
                  reachable.get(pair['open_function'], set()) & reachable.get(pair['close_function'], set())]
        (args.out / 'scope-placement.json').write_text(json.dumps({
            'planned_pairs': planned_pairs, 'joined_program_instances': joined,
            'limit': 'physical same-program placement; admission and balanced execution not established',
        }, indent=2) + '\n')
    try:
        run("codegen", "llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            work / "component.bc", "-o", args.out.resolve() / "component.o")
    except subprocess.CalledProcessError:
        if "Not supported instr: <MCInst 26>" not in (args.out / "codegen.log").read_text():
            raise
        run("assembly", "llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=asm",
            work / "component.bc", "-o", work / "component.s")
        canonicalize_bpf_assembly(work / "component.s")
        run("assemble", "llvm-mc", "-triple=bpf", "-mcpu=v3", "-filetype=obj",
            work / "component.s", "-o", args.out.resolve() / "component.o")
    run("btf-lines", "python3", ROOT / "tools/componentizer/whole_kernel/normalize_btf_ext.py",
        args.out.resolve() / "component.o", work / "normalized.o")
    (work / "normalized.o").replace(args.out / "component.o")
    (args.out / "entries.tsv").write_text("symbol\tentry\tpolicy\n" + "".join(
        f"{symbol}\t{entry}\t{'static' if symbol in static_members else 'global'}\n"
        for symbol, entry in zip(exports, entries)))
    (args.out / "members.tsv").write_text("symbol\tpolicy\n" + "".join(
        f"{symbol}\t{'static' if symbol in static_members else 'global'}\n" for symbol in members))
    # Keep only the current final module for diagnostics, not each stage.
    for path in work.glob("*.bc"):
        if path.name != "component.bc":
            path.unlink()
    for pattern in ("*.ll", "*.s"):
        for path in work.glob(pattern):
            path.unlink()
    print(json.dumps({"members": members, "entries": len(entries),
                      "global_members": len(members) - len(static_members),
                      "static_members": len(static_members), "object": str(args.out / "component.o")}))


if __name__ == "__main__":
    main()
