#!/usr/bin/env python3
"""Measure planner candidates with the existing source compiler and KVM fixtures."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
PREFIXES = ("drivers/char/", "drivers/block/", "drivers/net/")
EXTRA_MODULES = ("drivers/block/null_blk",)
FIELDS = ("kind", "candidate", "source", "shared_build", "tu_compile",
          "package_compile", "package_frontend", "load", "takeover",
          "first_failure", "evidence")
# Existing source-provider KVM fixtures; the batch adds no driver implementation.
FIXTURES = (
    {"name": "char", "targets": {
        "drivers/char/mem.c:null_fops": "M3_SOURCE_TAKEOVER_PASS name=null",
        "drivers/char/mem.c:zero_fops": "M3_SOURCE_TAKEOVER_PASS name=zero",
        "drivers/char/mem.c:full_fops": "M3_SOURCE_TAKEOVER_PASS name=full",
     }, "runner": "experiments/modules/char/run-native-kvm.sh",
     "env": {"M3_SOURCE_PROVIDER": "1", "M3_BUILD": "{build}",
             "M3_RUN": "{run}/char-kvm"}, "verifier": "M3_STOCK_VERIFIER_PASS",
     "object": "char-provider.bpf.o", "ops_type": "file_operations",
     "handle_base": "0xe4000001"},
    {"name": "dummy", "targets": {"drivers/net/dummy": "M2_ORACLE_PASS"},
     "runner": "experiments/modules/net/run-takeover-kvm.sh",
     "env": {"M2_SOURCE_PROVIDER": "1", "M2_BUILD": "{build}",
             "M2_VMLINUX": "{build}/vmlinux", "M2_RUN": "{run}/dummy-kvm"},
     "verifier": "M2_STOCK_VERIFIER_PASS", "object": "dummy-provider.bpf.o",
     "ops_type": "net_device_ops"},
    {"name": "veth", "targets": {"drivers/net/veth": "M2_ORACLE_PASS"},
     "runner": "experiments/modules/net/run-veth-takeover-kvm.sh",
     "env": {"M2_VETH_SOURCE": "1", "M2_BUILD": "{build}",
             "M2_VMLINUX": "{build}/vmlinux", "M2_RUN": "{run}/veth-kvm"},
     "verifier": "M2_STOCK_VERIFIER_PASS", "object": "veth-provider.bpf.o",
     "ops_type": "net_device_ops"},
    {"name": "null_blk", "targets": {
        "drivers/block/null_blk": "M3_NULL_SOURCE_TAKEOVER_PASS"},
     "runner": "experiments/modules/null_blk/run-native-kvm.sh",
     "env": {"M3_SOURCE_PROVIDER": "1", "M3_BUILD": "{build}",
             "M3_RUN": "{run}/null_blk-kvm"},
     "verifier": "M3_NULL_STOCK_VERIFIER_PASS", "object": "null-provider.bpf.o",
     "ops_type": "blk_mq_ops"},
)


def source_of(row):
    target = row["object"].split(":", 1)[0]
    if row["kind"] != "module":
        return target
    if (ROOT / "kernel" / (target + ".c")).exists():
        return target + ".c"
    makefile = ROOT / "kernel" / target / "Makefile"
    match = re.search(rf"^{re.escape(Path(target).name)}-objs\s*[:+]?=\s*(\S+)\.o",
                      makefile.read_text(), re.M)
    if not match:
        raise ValueError(f"cannot discover module source for {target}")
    return target + "/" + match.group(1) + ".c"


def module_kconfig(target):
    path = Path(target)
    for parent in (path, path.parent):
        makefile = ROOT / "kernel" / parent / "Makefile"
        if not makefile.exists():
            continue
        for line in makefile.read_text().splitlines():
            match = re.search(r"obj-\$\((CONFIG_[A-Z0-9_]+)\)\s*\+?=\s*([^#]+)", line)
            if match and path.name + ".o" in match.group(2).split():
                return match.group(1)
    raise ValueError(f"cannot discover Kconfig option for {target}")


def module_object_path(target):
    path = Path(target)
    return str(path / (path.name + ".o") if
               (ROOT / "kernel" / path).is_dir() else path.with_suffix(".o"))


def x86_build_for(source, builds):
    path = Path(source)
    command = path.parent / ("." + path.stem + ".o.cmd")
    return next((build for build in builds if (build / command).exists()), builds[-1])


def prepare_build(candidates, build, run):
    order_path = build / "modules.order"
    order = set(order_path.read_text().splitlines()) if order_path.exists() else set()
    release = kernel_release(build)
    missing = [row["object"] for row in candidates if row["kind"] == "module"
               and module_state(row["object"], build, release, order) != "m"]
    if not missing:
        return
    shutil.copyfile(build / ".config", run / "config-before")
    for target in missing:
        option = module_kconfig(target).removeprefix("CONFIG_")
        subprocess.run([str(ROOT / "kernel/scripts/config"), "--file",
                        str(build / ".config"), "-m", option], check=True)
    with (run / "shared-build.log").open("w") as log:
        for command in (["make", "-C", str(ROOT / "kernel"), f"O={build}",
                         "olddefconfig"],
                        ["nice", "-n", "10", "make", "-C", str(ROOT / "kernel"),
                         f"O={build}", "-j4", "bzImage", "modules"]):
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                           check=True)
    shutil.copyfile(build / ".config", run / "config-after")


def first_compile_error(log):
    if "missing Kbuild saved command" in log:
        return "missing_x86_kbuild_command"
    first = re.search(r"^.*(?:fatal )?error:.*$", log, re.M)
    if not first:
        return "compile_process"
    error = first.group(0)
    context = log[first.start():first.start() + 1800]
    missing = re.search(r"fatal error: ['<](asm/[^'>]+)[>'] file not found", error)
    if missing:
        return "arch_header:" + missing.group(1)
    if "KBUILD_MODNAME" in error or ("expected ')'" in error and
                                       "KBUILD_MODNAME" in context):
        return "kbuild_identity"
    if "CONFIG_" in error:
        return "kbuild_config"
    if any(name in error for name in ("readl_relaxed", "writel_relaxed",
                                     "ioread32", "iowrite32")):
        return "arch_io"
    if "GlobalAddress" in error or "Cannot select" in error or "LLVM ERROR" in error:
        return "bpf_codegen"
    if "A call to built-in function" in error or "only small returns supported" in error:
        return "bpf_codegen"
    return "c_frontend"


def table_guards(source, table, config):
    """Find enabled Kconfig guards on a direct reference to an ops table."""
    guards, stack = set(), []
    for line in (ROOT / "kernel" / source).read_text().splitlines():
        start = re.match(r"\s*#\s*ifdef\s+(CONFIG_[A-Z0-9_]+)", line)
        if start:
            stack.append(start.group(1))
        elif re.match(r"\s*#\s*(if|ifndef)\b", line):
            stack.append(None)
        elif re.match(r"\s*#\s*(else|elif)\b", line) and stack:
            stack[-1] = None
        elif re.match(r"\s*#\s*endif\b", line) and stack:
            stack.pop()
        if "&" + table in line:
            guards.update(name for name in stack if name and
                          re.search(rf"^{name}=[ym]$", config, re.M))
    return sorted(guards)


def open_boundary(source, table):
    text = (ROOT / "kernel" / source).read_text()
    item = re.search(r"struct file_operations\s+(?:__\w+\s+)*" +
                     re.escape(table) + r"\s*=\s*\{(.*?)\};", text, re.S)
    if not item:
        return ""
    opener = re.search(r"\.open\s*=\s*(\w+)", item.group(1))
    if not opener:
        return ""
    if (opener.group(1) == "nonseekable_open" and
            re.search(r"\.llseek\s*=", item.group(1))):
        return "open_disables_seek"
    function = re.search(r"\b" + opener.group(1) + r"\s*\([^;]*?\)\s*\{", text, re.S)
    if not function:
        return ""
    depth = 1
    end = function.end()
    while depth and end < len(text):
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    body = text[function.end():end]
    if re.search(r"\breplace_fops\s*\(|->f_op\s*=", body):
        return "open_rebinds_fops"
    if re.search(r"\.llseek\s*=", item.group(1)) and re.search(
            r"\bnonseekable_open\s*\(", body):
        return "open_disables_seek"
    return ""


def class_compile(row, source, base, build, plugin, config, run, x86_ir=False):
    table = row["object"].split(":", 1)[1]
    if x86_ir:
        present = bool(re.search(r"@" + re.escape(table) + r"\s*=",
                                 (base / "source.ll").read_text()))
    else:
        obj = base / "source.o"
        symbols = subprocess.check_output(["llvm-nm", str(obj)], text=True)
        present = table in {line.split()[-1] for line in symbols.splitlines()
                            if line.split()}
    if present:
        return True, open_boundary(source, table), base
    if x86_ir:
        return False, "table_elided", base
    guards = table_guards(source, table, config)
    if not guards:
        return False, "table_elided", base
    folder = run / "class" / row["object"].replace(":", "/")
    folder.mkdir(parents=True, exist_ok=True)
    command = [sys.executable,
               str(ROOT / "tools/componentizer/arch/ebpf/compile-source.py"),
               source, "--object", "--opt", "2", "--arena-abi", str(plugin),
               "--kbuild-build", str(build), "--out", str(folder)]
    for guard in guards:
        command += ["--config", guard.removeprefix("CONFIG_")]
    (folder / "batch-command.json").write_text(json.dumps(command, indent=2) + "\n")
    with (folder / "batch-runner.log").open("w") as log:
        code = subprocess.run(command, cwd=ROOT, stdout=log,
                              stderr=subprocess.STDOUT).returncode
    if code:
        return False, first_compile_error((folder / "compile.log").read_text()), folder
    symbols = subprocess.check_output(["llvm-nm", str(folder / "source.o")], text=True)
    if table not in {line.split()[-1] for line in symbols.splitlines() if line.split()}:
        return False, "table_elided", folder
    return True, open_boundary(source, table), folder


def probe_package(row, source, build, plugin, config, run):
    table = (row["object"].split(":", 1)[1] if row["kind"] == "file_class"
             else Path(row["object"]).name + "_fops")
    folder = run / "package-probe" / row["object"].replace(":", "/")
    command = [sys.executable,
               str(ROOT / "tools/componentizer/arch/ebpf/probe-ops-package.py"),
               "--source", source, "--table", table, "--build", str(build),
               "--arena-abi", str(plugin), "--out", str(folder)]
    for guard in table_guards(source, table, config):
        command += ["--config", guard.removeprefix("CONFIG_")]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "batch-command.json").write_text(json.dumps(command, indent=2) + "\n")
    with (folder / "batch-runner.log").open("w") as log:
        code = subprocess.run(command, cwd=ROOT, stdout=log,
                              stderr=subprocess.STDOUT).returncode
    report = folder / "report.json"
    reason = json.loads(report.read_text())["first_stop"] if code == 0 and report.exists() \
             else "package_probe_process"
    return reason, folder


def fixture_package(fixture, candidates, run, build, btf, frontend="arch",
                    source_ir=None, x86_plugin=None, import_plugin=None,
                    bound_pairs=None, abi_plugin=None):
    """Build from the table slots associated with a workload fixture."""
    by_object = {row["object"]: row for row in candidates}
    targets = [by_object[name] for name in fixture["targets"] if name in by_object]
    if not targets:
        raise ValueError(f"fixture {fixture['name']} has no planner candidate")
    sources = {source_of(row) for row in targets}
    if len(sources) != 1:
        raise ValueError(f"fixture {fixture['name']} spans multiple sources")
    source = sources.pop()
    ops_type = fixture["ops_type"]
    if any(row["kind"] == "file_class" for row in targets):
        tables = [row["object"].split(":", 1)[1] for row in targets]
    else:
        contract = ROOT / "experiments/p-planner/contract.yaml"
        import yaml
        objects = yaml.safe_load(contract.read_text())["objects"].values()
        tables = [item["table"] for item in objects
                  if item.get("source") == source and
                  any(entry["type"] == "struct." + ops_type
                      for entry in item.get("entry_slots", []))]
        if not tables:
            text = (ROOT / "kernel" / source).read_text()
            tables = re.findall(r"\bstruct\s+" + ops_type +
                                r"\s+(\w+)\s*=\s*\{", text)
        if len(tables) != 1:
            raise ValueError(f"expected one {ops_type} table in {source}: {tables}")
    route = {"file_operations": "fops", "net_device_ops": "netdev",
             "block_device_operations": "bops", "blk_mq_ops": "mqops"}[ops_type]
    folder = run / ("packages-x86" if frontend == "x86" else "packages") / fixture["name"]
    folder.mkdir(parents=True, exist_ok=True)
    command = [sys.executable,
               str(ROOT / "tools/componentizer/package/build.py"),
               "--btf", str(btf), "--contract",
               str(ROOT / "experiments/p-planner/contract.yaml"),
               "--source", source, "--route-header",
               str(ROOT / "kernel/kernel/ebpfos" /
                   (route + "-route-generated.h")),
               "--build", str(build), "--out", str(folder)]
    for table in tables:
        command += ["--table", table]
    if frontend == "arch":
        config = (build / ".config").read_text()
        for guard in sorted({guard for table in tables
                             for guard in table_guards(source, table, config)}):
            command += ["--config", guard.removeprefix("CONFIG_")]
    if "handle_base" in fixture:
        command += ["--handle-base", fixture["handle_base"]]
    if frontend == "x86":
        command += ["--frontend", "x86", "--source-ir", str(source_ir),
                    "--x86-plugin", str(x86_plugin), "--import-plugin",
                    str(import_plugin), "--bound-pairs", str(bound_pairs),
                    "--abi-plugin", str(abi_plugin)]
    (folder / "batch-command.json").write_text(json.dumps(command, indent=2) + "\n")
    with (folder / "batch-runner.log").open("w") as log:
        code = subprocess.run(command, cwd=ROOT, stdout=log,
                              stderr=subprocess.STDOUT, timeout=180).returncode
    return folder / "package" if code == 0 else None


def kernel_release(build):
    return re.search(r'UTS_RELEASE "([^"]+)"',
                     (build / "include/generated/utsrelease.h").read_text())[1]


def module_state(target, build, release, order):
    """Classify an actual .ko against the boot image; modules.order is optional."""
    object_path = module_object_path(target)
    module = build / (object_path[:-2] + ".ko")
    if module.exists():
        vermagic = subprocess.check_output(
            ["modinfo", "-F", "vermagic", str(module)], text=True).split()
        return "m" if vermagic and vermagic[0] == release else "stale_module"
    if not order:
        return "unknown"
    return "missing_module" if object_path in order else "excluded"


def candidate_package(row, source, run, build, btf, frontend="arch",
                      source_ir=None, x86_plugin=None, import_plugin=None,
                      bound_pairs=None, abi_plugin=None):
    """Probe a non-fixture candidate with the same generated package path."""
    if row["kind"] == "file_class":
        ops_type = "file_operations"
    else:
        import yaml
        objects = yaml.safe_load((ROOT / "experiments/p-planner/contract.yaml")
                                 .read_text())["objects"].values()
        types = {entry["type"].removeprefix("struct.") for item in objects
                 if item.get("source") == source
                 for entry in item.get("entry_slots", [])}
        if len(types) != 1:
            return None, None
        ops_type = types.pop()
    fixture = {"name": row["object"].replace("/", "_").replace(":", "_"),
               "targets": {row["object"]: ""}, "ops_type": ops_type}
    if ops_type == "file_operations":
        fixture["handle_base"] = "0xe4000001"
    package = fixture_package(fixture, [row], run, build, btf, frontend,
                              source_ir, x86_plugin, import_plugin,
                              bound_pairs, abi_plugin)
    return package, run / ("packages-x86" if frontend == "x86" else "packages") / fixture["name"]


def package_mask(package):
    return json.loads((package / "package-plan.json").read_text())["method_mask"]


def package_failure(folder):
    """Report the first observed package boundary from its raw build artifacts."""
    source = folder / "source"
    compile_log = source / "compile.log"
    if not (source / "source.ll").exists() and compile_log.exists():
        return first_compile_error(compile_log.read_text(errors="replace"))
    runner = (folder / "batch-runner.log").read_text(errors="replace")
    if "cannot find initializer" in runner:
        return "table_resolution"
    unsupported = folder / "unsupported-methods.tsv"
    if unsupported.exists() and "\tno_frame_adapter" in unsupported.read_text():
        return "no_frame_adapter"
    for path in sorted(folder.glob("methods/*/unsupported.txt")) + sorted(
            folder.glob("probes/*/unsupported.txt")):
        failure = path.read_text(errors="replace")
        if "source-compatible pointer adapter" in failure:
            return "pointer_frame_abi"
        if "unresolved non-effect imports" in failure:
            return "unmapped_method_imports"
        if "llc" in failure or "LLVM ERROR" in failure:
            return "bpf_codegen"
    if "no source-defined file route method" in runner:
        return "external_callback"
    return "generated_package_build"


def generated_package(fixture, targets, run, build, btf, x86_inputs):
    """Try P/U first; retain the larger generated route if P cannot cover it."""
    x86 = None
    if x86_inputs:
        x86 = fixture_package(fixture, targets, run, build, btf, "x86",
                              *x86_inputs)
    arch = fixture_package(fixture, targets, run, build, btf)
    if x86 and (not arch or package_mask(x86) | package_mask(arch) == package_mask(x86)):
        chosen, frontend = x86, "x86"
    else:
        chosen, frontend = arch, "arch" if arch else "none"
    choice = run / "package-choice" / (fixture["name"] + ".json")
    choice.parent.mkdir(parents=True, exist_ok=True)
    choice.write_text(json.dumps({
        "x86_mask": hex(package_mask(x86)) if x86 else None,
        "arch_mask": hex(package_mask(arch)) if arch else None,
        "chosen": frontend,
    }, indent=2) + "\n")
    return chosen, frontend


def run_fixture(fixture, run, build, package=None):
    folder = run / (fixture["name"] + "-kvm")
    folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({key: value.format(run=run, build=build)
                for key, value in fixture["env"].items()})
    if package:
        env[("M3" if fixture["name"] in ("char", "null_blk") else "M2") +
            "_GENERATED_PACKAGE_DIR"] = str(package)
    command = ["sh", str(ROOT / fixture["runner"])]
    (folder / "batch-command.json").write_text(json.dumps(
        {"argv": command, "env": fixture["env"]}, indent=2) + "\n")
    with (folder / "batch-runner.log").open("w") as log:
        try:
            result = subprocess.run(command, cwd=ROOT, env=env,
                                    stdout=log, stderr=subprocess.STDOUT,
                                    timeout=300)
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 124
    guest = (folder / "guest.log").read_text(errors="replace") if (
        folder / "guest.log").exists() else ""
    runner = (folder / "batch-runner.log").read_text(errors="replace")
    return code, guest, runner


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--scratch", type=Path,
                        help="store large intermediate artifacts outside the run volume")
    parser.add_argument("--build", type=Path,
                        default=ROOT / ".build/kernel-x86_64")
    parser.add_argument("--table", type=Path, required=True)
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--package-only", action="store_true",
                        help="build generated packages without KVM loading")
    parser.add_argument("--prepare-build", action="store_true",
                        help="enable missing listed modules in the shared build")
    parser.add_argument("--generated-packages", action="store_true",
                        help="build all workload packages with the generic ops generator")
    parser.add_argument("--admit-all", action="store_true",
                        help="load every built package in KVM after live fixtures")
    parser.add_argument("--x86-ir", action="store_true",
                        help="use P's x86 IR source front end and U's bound imports")
    parser.add_argument("--x86-build", type=Path,
                        default=ROOT / "results/p-planner-20261001/build")
    parser.add_argument("--x86-build-extra", type=Path,
                        help="additional Clang Kbuild commands, e.g. enabled modules")
    parser.add_argument("--bound-pairs", type=Path,
                        default=ROOT / "results/u-imports-final-20261001/pairs.tsv")
    args = parser.parse_args()
    if args.x86_ir and not args.generated_packages:
        parser.error("--x86-ir requires --generated-packages")
    if args.package_only and (not args.generated_packages or args.compile_only):
        parser.error("--package-only requires --generated-packages without --compile-only")
    if args.admit_all and (not args.generated_packages or args.compile_only):
        parser.error("--admit-all requires --generated-packages without --compile-only")
    run, build = args.run.resolve(), args.build.resolve()
    if run.exists() and any(run.iterdir()):
        parser.error(f"run directory is not empty: {run}")
    run.mkdir(parents=True, exist_ok=True)
    if args.scratch:
        scratch = args.scratch.resolve()
        if scratch.exists() and any(scratch.iterdir()):
            parser.error(f"scratch directory is not empty: {scratch}")
        scratch.mkdir(parents=True, exist_ok=True)
        for name in ("source", "packages", "class"):
            (scratch / name).mkdir()
            (run / name).symlink_to(scratch / name, target_is_directory=True)
    planner = ROOT / "experiments/p-planner/coverage.tsv"
    shutil.copyfile(planner, run / "planner-coverage.tsv")
    candidates = [row for row in csv.DictReader(planner.open(), delimiter="\t")
                  if row["object"].startswith(PREFIXES)]
    candidates += [{"kind": "module", "object": target} for target in EXTRA_MODULES
                   if not any(row["object"] == target for row in candidates)]
    if args.prepare_build:
        prepare_build(candidates, build, run)
    config = (build / ".config").read_text()
    order_path = build / "modules.order"
    module_order = set(order_path.read_text().splitlines()) if order_path.exists() else set()
    release = kernel_release(build)
    module_states = {row["object"]: module_state(row["object"], build, release,
                     module_order) for row in candidates if row["kind"] == "module"}
    vmlinux_symbols = {line.split()[-1] for line in subprocess.check_output(
        ["nm", "-a", str(build / "vmlinux")], text=True).splitlines()
        if line.split()}
    (run / "inputs.txt").write_text(
        f"planner_sha256={hashlib.sha256(planner.read_bytes()).hexdigest()}\n"
        f"build={build}\n" + subprocess.check_output(
            ["clang", "--version"], text=True).splitlines()[0] + "\n")
    plugin = run / "arena_abi_pass.so"
    with (run / "plugin-build.log").open("w") as log:
        subprocess.run(["sh", str(ROOT / "experiments/modules/net/build-abi-pass.sh"),
                        str(plugin)], cwd=ROOT, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    x86_plugin = import_plugin = bound_pairs = None
    if args.x86_ir:
        x86_plugin = run / "x86-ir-pass.so"
        import_plugin = run / "u-bound-imports.so"
        bound_pairs = args.bound_pairs.resolve()
        if not bound_pairs.exists():
            raise FileNotFoundError(f"U bound-pairs input missing: {bound_pairs}")
        with (run / "x86-plugin-build.log").open("w") as log:
            subprocess.run([sys.executable, str(ROOT /
                "tools/componentizer/package/x86_frontend.py"), "--source",
                "drivers/net/dummy.c", "--build", str(args.x86_build.resolve()),
                "--out", str(run / "x86-prime"), "--plugin", str(x86_plugin)],
                stdout=log, stderr=subprocess.STDOUT, check=True)
        with (run / "import-plugin-build.log").open("w") as log:
            subprocess.run(["sh", str(ROOT /
                "tools/componentizer/imports/build-lower.sh"), str(import_plugin)],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    compiled = {}
    for row in candidates:
        source = source_of(row)
        if source in compiled:
            continue
        folder = (run / "x86-sources" / "sources" / source.removesuffix(".c")
                  if args.x86_ir else run / "source" / source.removesuffix(".c"))
        folder.mkdir(parents=True, exist_ok=True)
        if args.x86_ir:
            x86_build = x86_build_for(source, [path.resolve() for path in
                (args.x86_build_extra, args.x86_build) if path])
            command = [sys.executable, str(ROOT /
                       "tools/componentizer/package/x86_frontend.py"),
                       "--source", source, "--build", str(x86_build),
                       "--out", str(run / "x86-sources"), "--plugin", str(x86_plugin)]
        else:
            command = [sys.executable,
                       str(ROOT / "tools/componentizer/arch/ebpf/compile-source.py"),
                       source, "--object", "--opt", "2", "--arena-abi", str(plugin),
                       "--kbuild-build", str(build), "--out", str(folder)]
        (folder / "batch-command.json").write_text(json.dumps(command, indent=2) + "\n")
        with (folder / "batch-runner.log").open("w") as log:
            try:
                result = subprocess.run(command, cwd=ROOT, stdout=log,
                                        stderr=subprocess.STDOUT, timeout=180)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
        obj = folder / ("source.ll" if args.x86_ir else "source.o")
        ok = code == 0 and obj.exists() and (obj.read_text().startswith("; ModuleID")
              if args.x86_ir else obj.read_bytes()[:4] == b"\x7fELF")
        logs = "\n".join(p.read_text(errors="replace") for p in (
            folder / "batch-runner.log", folder / "compile.log",
            folder / "scaffold.log", folder / "arch/rq-offsets.log") if p.exists())
        compiled[source] = (ok, "" if ok else first_compile_error(logs), folder)
        print(f"compile {source}: {'pass' if ok else compiled[source][1]}", flush=True)
    fixture_results = {}
    fixture_folders = {}
    fixture_skips = {}
    package_frontends = {}
    packages = {}
    if not args.compile_only:
        if args.generated_packages:
            btf = run / "btf.raw"
            with btf.open("w") as output:
                subprocess.run([str(ROOT / "kernel/tools/bpf/bpftool/bpftool"),
                                "btf", "dump", "file", str(build / "vmlinux"),
                                "format", "raw"], stdout=output, check=True)
        for fixture in FIXTURES:
            source = source_of(next(row for row in candidates
                                    if row["object"] in fixture["targets"]))
            x86_inputs = ((compiled[source][2] / "source.ll", x86_plugin,
                           import_plugin, bound_pairs, plugin)
                          if args.x86_ir and compiled[source][0] else None)
            if args.x86_ir:
                package, frontend = generated_package(
                    fixture, candidates, run, build, btf, x86_inputs)
            else:
                package = (fixture_package(fixture, candidates, run, build, btf)
                           if args.generated_packages else None)
                frontend = "arch" if package else "none"
            packages[fixture["name"]] = package
            package_frontends[fixture["name"]] = frontend
            if args.generated_packages and package is None:
                print(f"package {fixture['name']}: unsupported", flush=True)
                continue
            if args.package_only:
                print(f"package {fixture['name']}: ready", flush=True)
                continue
            module_targets = [target for target in fixture["targets"]
                              if target in module_states]
            blocked = [module_states[target] for target in module_targets
                       if module_states[target] != "m"]
            if blocked:
                fixture_skips[fixture["name"]] = blocked[0]
                print(f"kvm {fixture['name']}: skipped ({blocked[0]})", flush=True)
                continue
            kvm_run = run / frontend if args.x86_ir else run
            result = run_fixture(fixture, kvm_run, build, package)
            if args.x86_ir and frontend == "x86" and (
                result[0] or fixture["verifier"] not in result[1] or
                not all(marker in result[1] for marker in fixture["targets"].values())):
                fallback = run / "packages" / fixture["name"] / "package"
                if fallback.exists():
                    result = run_fixture(fixture, run / "arch", build, fallback)
                    packages[fixture["name"]] = fallback
                    package_frontends[fixture["name"]] = "arch"
                    kvm_run = run / "arch"
            fixture_results[fixture["name"]] = result
            fixture_folders[fixture["name"]] = kvm_run / (fixture["name"] + "-kvm")
            print(f"kvm {fixture['name']}: rc={fixture_results[fixture['name']][0]}",
                  flush=True)
    rows = []
    class_results = {}
    for row in candidates:
        source = source_of(row)
        ok, problem, folder = compiled[source]
        shared = (module_states[row["object"]] if row["kind"] == "module"
                  else "vmlinux" if row["object"].split(":", 1)[1] in vmlinux_symbols
                  else "absent_from_vmlinux")
        result = dict(kind=row["kind"], candidate=row["object"], source=source,
                      shared_build=shared, tu_compile="pass" if ok else "fail",
                      package_compile="not_run", package_frontend="none",
                      load="not_run", takeover="not_run", first_failure="",
                      evidence=str(folder.relative_to(ROOT)))
        if row["kind"] == "file_class":
            result["first_failure"] = open_boundary(
                source, row["object"].split(":", 1)[1])
        fixture = next((item for item in FIXTURES if row["object"] in item["targets"]), None)
        if not fixture and row["kind"] == "file_class" and ok:
            class_results[row["object"]] = class_compile(
                row, source, folder, build, plugin, config, run, args.x86_ir)
            class_ok, class_problem, class_folder = class_results[row["object"]]
            result["tu_compile"] = "pass" if class_ok else "fail"
            if class_folder != folder:
                result["evidence"] += ";" + str(class_folder.relative_to(ROOT))
            result["first_failure"] = class_problem
        if not fixture and (result["tu_compile"] == "pass" or
                            args.generated_packages and not args.compile_only):
            if args.generated_packages and not args.compile_only:
                x86_package = None
                if args.x86_ir:
                    x86_package, x86_folder = candidate_package(
                        row, source, run, build, btf, "x86", folder / "source.ll",
                        x86_plugin, import_plugin, bound_pairs, plugin)
                    if x86_folder:
                        result["evidence"] += ";" + str(x86_folder.relative_to(ROOT))
                arch_package, package_folder = candidate_package(
                    row, source, run, build, btf)
                if x86_package and (not arch_package or
                        package_mask(x86_package) | package_mask(arch_package) ==
                        package_mask(x86_package)):
                    package = x86_package
                    result["package_frontend"] = "x86"
                else:
                    package = arch_package
                    result["package_frontend"] = "arch" if package else "none"
                if package_folder:
                    result["evidence"] += ";" + str(package_folder.relative_to(ROOT))
                result["package_compile"] = "pass" if package else "fail"
                if package:
                    result["first_failure"] = result["first_failure"] or "no_live_oracle"
                elif not result["first_failure"]:
                    result["first_failure"] = (package_failure(package_folder)
                                               if package_folder else "table_resolution")
            elif not result["first_failure"]:
                reason, probe_folder = probe_package(row, source, build, plugin, config, run)
                result["first_failure"] = reason
                result["evidence"] += ";" + str(probe_folder.relative_to(ROOT))
        if fixture and fixture["name"] in fixture_results:
            code, guest, runner = fixture_results[fixture["name"]]
            fixture_folder = fixture_folders[fixture["name"]]
            result["evidence"] += ";" + str(fixture_folder.relative_to(ROOT))
            if args.generated_packages:
                result["evidence"] += ";" + str(packages[fixture["name"]]
                                                  .parent.relative_to(ROOT))
            result["package_frontend"] = package_frontends[fixture["name"]]
            package = (packages[fixture["name"]] / "provider.bpf.o"
                       if args.generated_packages else
                       fixture_folder / "source-provider" / fixture["object"])
            result["package_compile"] = ("pass" if package.exists() and
                package.read_bytes()[:4] == b"\x7fELF" else "fail")
            result["load"] = "pass" if fixture["verifier"] in guest else "fail"
            marker = fixture["targets"][row["object"]]
            result["takeover"] = "pass" if code == 0 and marker in guest else "fail"
            if result["package_compile"] == "fail":
                result["first_failure"] = "package_build"
            elif result["load"] == "fail":
                result["first_failure"] = ("verifier_reject" if "VERIFIER_FAIL" in guest
                    else "fixture_build_or_boot")
            elif result["takeover"] == "fail":
                result["first_failure"] = "kvm_oracle"
        elif fixture and (args.package_only or fixture["name"] in fixture_skips):
            package = packages[fixture["name"]]
            result["package_compile"] = "pass" if package else "fail"
            result["package_frontend"] = package_frontends[fixture["name"]]
            result["first_failure"] = (fixture_skips.get(fixture["name"]) or
                                       result["first_failure"] or "not_kvm_loaded"
                                       if package else package_failure(run / "packages" /
                                                                      fixture["name"]))
            result["evidence"] += ";" + str((run / "packages" /
                fixture["name"]).relative_to(ROOT))
        elif args.generated_packages and not args.compile_only and fixture and packages.get(fixture["name"]) is None:
            result["package_compile"] = "fail"
            result["first_failure"] = package_failure(run / "packages" /
                                                      fixture["name"])
            result["evidence"] += ";" + str((run / "packages" /
                fixture["name"]).relative_to(ROOT))
            if args.x86_ir:
                result["evidence"] += ";" + str((run / "packages-x86" /
                    fixture["name"]).relative_to(ROOT))
        elif not args.compile_only and not result["first_failure"]:
            result["first_failure"] = "no_component_package"
        if shared in ("excluded", "absent_from_vmlinux"):
            result["first_failure"] = "not_in_shared_build"
        elif not ok and result["package_compile"] != "pass" and not result["first_failure"]:
            result["first_failure"] = problem
        rows.append(result)
    args.table.parent.mkdir(parents=True, exist_ok=True)
    with args.table.open("w", newline="") as file:
        writer = csv.DictWriter(file, delimiter="\t", fieldnames=FIELDS,
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if args.admit_all:
        subprocess.run([sys.executable, str(ROOT / "experiments/modules/batch/admit.py"),
                        "--input", str(args.table), "--output", str(args.table),
                        "--run", str(run / "admission-kvm"), "--build", str(build)],
                       cwd=ROOT, check=True)
        with args.table.open() as file:
            rows = list(csv.DictReader(file, delimiter="\t"))
    print(f"candidates={len(rows)} packages={sum(row['package_compile'] == 'pass' for row in rows)} "
          f"loads={sum(row['load'] == 'pass' for row in rows)} "
          f"complete={sum(all(row[key] == 'pass' for key in ('package_compile','load','takeover')) for row in rows)}")


if __name__ == "__main__":
    main()
