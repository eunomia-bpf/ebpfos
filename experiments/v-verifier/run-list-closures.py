#!/usr/bin/env python3
"""Orchestrate original-IR closure tests; this script produces no code."""
import argparse
import base64
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
HERE = Path(__file__).resolve().parent


def compare_runs(native, bpf, roots, cases, require_state=False, result_kind="boolean", case_groups=None,
                 root_case_groups=None):
    native_cases = [line for line in native if line.startswith("CASE ")]
    native_states = [line for line in native if line.startswith("STATE ")]
    if len(native_cases) != sum(cases) or bpf != native:
        raise RuntimeError("closure differential mismatch or missing cases")
    per_function = []
    expected_inputs = {(function, seed) for function, count in enumerate(cases)
                       for seed in range(count)}
    inputs = [(int(line.split()[1]), int(line.split()[2])) for line in native_cases]
    if len(set(inputs)) != len(inputs) or set(inputs) != expected_inputs:
        raise RuntimeError("missing or duplicate fixture input")
    if require_state:
        state_inputs = []
        for line in native_states:
            row = line.split()
            if len(row) != 43:
                raise RuntimeError("incomplete closure post-state")
            state_inputs.append((int(row[1]), int(row[2])))
            for word in row[3:]:
                if len(word) != 16 or not 0 <= int(word, 16) <= 0xffffffffffffffff:
                    raise RuntimeError("invalid full-width state word")
        if (len(set(state_inputs)) != len(state_inputs) or
                set(state_inputs) != expected_inputs):
            raise RuntimeError("missing or duplicate closure post-state")
    for index, name in enumerate(roots):
        rows = [line.split() for line in native_cases
                if (int(line.split()[1]) in root_case_groups[name]
                    if root_case_groups and name in root_case_groups else
                    case_groups is not None or int(line.split()[1]) == index)]
        outcome = {"function": name, "cases": len(rows), "differences": 0,
                   "admitted": True, "running": True}
        if require_state:
            outcome.update({"result_kind": "post_state", "state_rows": len(rows)})
        elif result_kind == "boolean":
            outcome["true_results"] = sum(int(row[3]) != 0 for row in rows)
        else:
            values = [int(row[3]) for row in rows]
            if any(not 0 <= value <= 0xffffffff for value in values):
                raise RuntimeError("invalid full-width unsigned result")
            outcome.update({"result_kind": result_kind,
                            "distinct_results": sorted(set(values))})
        per_function.append(outcome)
    summary = {"functions": roots, "compiled": len(roots), "admitted": len(roots),
        "running": len(roots), "cases": sum(cases), "differences": 0,
        "external_source_dependencies": 0, "classes_a_b_c": [0, 0, 0]}
    if case_groups is not None:
        summary["fixture_case_groups"] = case_groups
    if require_state:
        summary.update({"state_rows": len(native_states), "state_words_per_row": 40,
                        "state_differences": 0})
    return per_function, summary


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--canonical", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--build", type=Path, default=ROOT / ".build/v-type-closures")
    parser.add_argument("--guest-memory", default="3072")
    parser.add_argument("--fixture", choices=("lists", "flags", "containers", "bitfields", "bitfield-updates", "alps-updates", "alps-alias-updates", "kset-init", "dynptr-views", "dynptr-access", "events", "tagged", "record-validation", "record-iterator", "tree-first", "tree-next", "vma-notify", "page-address", "percpu-capacity", "percpu-update", "rcu-callback-lists", "rcu-ordered-count"), default="lists")
    parser.add_argument("--source-global", action="append", default=[],
                        help="Retain a source storage definition in LLVM extraction")
    parser.add_argument("--btf", type=Path,
                        help="Source BTF input; default is canonical/vmlinux")
    parser.add_argument("--retain-members", action="store_true",
                        help="Preserve named source members for BTF body accounting")
    parser.add_argument("--allow-root-inlining", action="store_true",
                        help="Diagnostic inlining pilot; inlined roots do not pass the coverage join")
    parser.add_argument("--pointer-low-bits", action="store_true",
                        help="Pilot the C++ alignment/offset tag recovery pass")
    parser.add_argument("--private-tag-facts", action="store_true",
                        help="Pilot scalar tag facts across proven private read-only calls")
    parser.add_argument("--private-encoded-slots", action="store_true",
                        help="Carry decoded bases through proven private encoded-word stores")
    parser.add_argument("--tree-expanded", action="store_true",
                        help="Exercise four postorder topology banks (1,024 inputs)")
    parser.add_argument("--private-argument-equalities", action="store_true",
                        help="Retain exact SSA pointer equality established by every private caller")
    parser.add_argument("--private-global-facts", action="store_true",
                        help="Recover initialized constant slots in closed leaves with disjoint effects")
    parser.add_argument("--private-scalar-ranges", action="store_true",
                        help="Recover LLVM-proven scalar zero bits across private loads")
    parser.add_argument("--memory-loops", action="store_true",
                        help="Expand dynamic nonvolatile memcpy with LLVM's scalar loop utility")
    parser.add_argument("--hardware-fences", action="store_true",
                        help="Lift full x86 barriers and lower system SC fences to BPF exchanges")
    parser.add_argument("--image", type=Path,
                        help="KVM test bed with CONFIG_NET and syscall test_run")
    args = parser.parse_args()
    if args.tree_expanded and args.fixture not in ("tree-first", "tree-next"):
        parser.error("--tree-expanded requires a tree fixture")
    canonical, run, build = (path.resolve() for path in
                            (args.canonical, args.results, args.build))
    run.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    commands = []
    image = args.image.resolve() if args.image else canonical / "image.bzImage"
    btf = args.btf.resolve() if args.btf else canonical / "vmlinux"
    # Historical reproductions can name retired build trees. Fail before
    # compiling when an execution input is absent; a successful host build
    # cannot stand in for either guest.
    for path in (image, btf):
        if not path.is_file():
            parser.error(f"required guest input does not exist: {path}")
    if args.fixture == "lists":
        roots = ["is_mergeable_anon_vma", "reusable_anon_vma"]
        driver, entry, cases = "list_closure_driver.c", "list_closure_driver", [256, 512]
    elif args.fixture == "flags":
        roots = ["can_vma_merge_left", "can_vma_merge_right"]
        driver, entry, cases = "flags_closure_driver.c", "flags_closure_driver", [1024, 1024]
    elif args.fixture == "containers":
        roots = ["free_vmap_area_rb_augment_cb_rotate", "__anon_vma_interval_tree_augment_rotate"]
        driver, entry, cases = "container_closure_driver.c", "container_closure_driver", [1024, 1024]
    elif args.fixture == "bitfields":
        roots = ["tracefs_d_revalidate"]
        driver, entry, cases = "bitfield_closure_driver.c", "bitfield_closure_driver", [1024, 0]
    elif args.fixture == "bitfield-updates":
        roots = ["kset_init", "alps_decode_buttons_v3"]
        driver, entry, cases = "bitfield_update_driver.c", "bitfield_update_driver", [1024, 4096]
    elif args.fixture in ("alps-updates", "alps-alias-updates", "kset-init"):
        roots = ["kset_init" if args.fixture == "kset-init" else "alps_decode_buttons_v3"]
        driver, entry, cases = "bitfield_update_driver.c", "bitfield_update_driver", [1024 if args.fixture == "kset-init" else 4352 if args.fixture == "alps-alias-updates" else 4096, 0]
    elif args.fixture in ("dynptr-views", "dynptr-access"):
        roots = ["bpf_dynptr_init", "bpf_dynptr_set_rdonly", "bpf_dynptr_adjust", "bpf_dynptr_data"]
        driver, entry, cases = "dynptr_view_driver.c", "dynptr_view_driver", [1024, 1024]
    elif args.fixture == "events":
        roots = ["rb_event_length", "ring_buffer_event_length"]
        driver, entry, cases = "event_bitfield_driver.c", "event_bitfield_driver", [8192, 8192]
    elif args.fixture == "record-validation":
        roots = ["rb_validate_buffer"]
        driver, entry, cases = "record_validation_driver.c", "record_validation_driver", [1024, 0]
    elif args.fixture == "record-iterator":
        roots = ["rb_iter_head_event"]
        driver, entry, cases = "record_iterator_driver.c", "record_iterator_driver", [1024, 0]
    elif args.fixture in ("tree-first", "tree-next"):
        roots = ["rb_next_postorder" if args.fixture == "tree-next" else "rb_first_postorder"]
        driver, entry, cases = "tree_closure_driver.c", "tree_closure_driver", [1024 if args.tree_expanded else 256, 0]
    elif args.fixture == "vma-notify":
        roots = ["vma_wants_writenotify", "vma_needs_dirty_tracking"]
        driver, entry, cases = "vma_notify_driver.c", "vma_notify_driver", [2048, 2048]
    elif args.fixture == "page-address":
        roots = ["page_address_in_vma"]
        driver, entry, cases = "page_address_driver.c", "page_address_driver", [2048, 0]
    elif args.fixture == "percpu-capacity":
        roots = ["arch_scale_cpu_capacity"]
        driver, entry, cases = "percpu_capacity_driver.c", "percpu_capacity_driver", [2048, 0]
    elif args.fixture == "percpu-update":
        roots = ["arch_set_cpu_capacity", "arch_scale_cpu_capacity"]
        driver, entry, cases = "percpu_update_driver.c", "percpu_update_driver", [1024, 1024]
    elif args.fixture == "rcu-callback-lists":
        roots = ["rcu_cblist_init", "rcu_cblist_enqueue", "rcu_cblist_flush_enqueue", "rcu_cblist_dequeue"]
        driver, entry, cases = "rcu_callback_list_driver.c", "rcu_callback_list_driver", [1024, 1024]
    elif args.fixture == "rcu-ordered-count":
        roots = ["rcu_segcblist_init", "rcu_segcblist_add_len"]
        driver, entry, cases = "rcu_ordered_count_driver.c", "rcu_ordered_count_driver", [1024, 1024]
    else:
        roots = ["folio_anon_vma", "folio_mapping"]
        driver, entry, cases = "tagged_closure_driver.c", "tagged_closure_driver", [32, 32]
    enums = []
    if args.fixture in ("dynptr-views", "dynptr-access"):
        types = ["bpf_dynptr_kern", "bpf_dynptr"]
        enums = ["bpf_dynptr_type"]
    elif args.fixture == "containers":
        types = ["vm_area_struct", "vmap_area", "anon_vma_chain"]
    elif args.fixture == "bitfields":
        types = ["eventfs_inode", "dentry"]
    elif args.fixture in ("bitfield-updates", "alps-updates", "alps-alias-updates", "kset-init"):
        types = ["kset", "alps_fields"]
    elif args.fixture == "events":
        types = ["ring_buffer_event"]
    elif args.fixture == "tagged":
        types = ["folio", "anon_vma", "address_space"]
    elif args.fixture == "page-address":
        types = ["folio", "anon_vma", "vm_area_struct"]
    elif args.fixture in ("percpu-capacity", "percpu-update"):
        types = ["static_key_false", "arch_hybrid_cpu_scale"]
    elif args.fixture == "rcu-callback-lists":
        types = ["rcu_cblist", "callback_head"]
    elif args.fixture == "rcu-ordered-count":
        types = ["rcu_segcblist"]
    elif args.fixture == "record-validation":
        types = ["buffer_data_page", "ring_buffer_event"]
    elif args.fixture == "record-iterator":
        types = ["buffer_data_page", "buffer_page", "ring_buffer_iter", "ring_buffer_event"]
    elif args.fixture in ("tree-first", "tree-next"):
        types = ["rb_root", "rb_node"]
    elif args.fixture == "vma-notify":
        types = ["vm_area_struct", "vm_operations_struct", "file", "address_space"]
    else:
        types = ["vm_area_struct", "vma_merge_struct", "anon_vma", "file"]

    def command(label, argv, success=0):
        argv = [str(value) for value in argv]
        commands.append({"label": label, "argv": argv})
        (run / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        with (run / (label + ".log")).open("w") as log:
            completed = subprocess.run(argv, cwd=ROOT, stdout=log,
                                       stderr=subprocess.STDOUT)
            if completed.returncode != success:
                raise subprocess.CalledProcessError(completed.returncode, argv)

    def llvm_flags(*flags):
        return subprocess.check_output(["llvm-config-18", *flags], text=True).split()

    library = canonical / "libbpf-current-cc0b.a"
    includes = ["-I", ROOT / "kernel/tools/lib", "-I", ROOT / "kernel/tools/include"]
    command("build-extractor", ["clang++-18", "-O2", *llvm_flags("--cxxflags"),
        "-std=c++17", *includes, HERE / "closure_tool.cpp",
        *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "irreader",
                    "bitwriter", "transformutils", "mc", "mcparser", "x86"), library, "-lelf", "-lz", "-lzstd",
        "-o", build / "closure-tool"])
    command("build-mc", ["clang++-18", "-O2", "-shared", "-fPIC",
        *llvm_flags("--cxxflags"), "-std=c++17", HERE / "closure_asm_pass.cpp",
        *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes",
                    "mc", "mcparser", "x86"), "-Wl,-z,defs",
        "-o", build / "closure_asm.so"])
    command("build-abi-debug", ["clang++-18", "-O2", "-shared", "-fPIC",
        *llvm_flags("--cxxflags"), "-std=c++17",
        ROOT / "tools/componentizer/abi/abi_debug_pass.cpp",
        *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes"),
        "-Wl,-z,defs", "-o", build / "abi_debug.so"])
    # LLVM's standard function extraction removes unrelated file assembly.
    # Source instructions, including the btsq inside the selected body, remain.
    command("select-source-dependencies", [build / "closure-tool", "--input",
        canonical / "linked-ir.bc", *(value for name in roots for value in ("--root", name)),
        *(value for name in args.source_global for value in ("--global", name)),
        "--selection", run / "source-selection.json", "--out", build / "unused-selection.bc",
        "--graph", run / "source-dependencies.tsv"])
    selected_source = json.loads((run / "source-selection.json").read_text())
    command("extract-source", ["llvm-extract-18", "--recursive",
        *("--func=" + name for name in selected_source["functions"]),
        *("--glob=" + name for name in selected_source["globals"]),
        canonical / "linked-ir.bc", "-o", build / "extracted.bc"])
    command("closure-and-types", [build / "closure-tool", "--input",
        build / "extracted.bc", *(value for name in roots for value in ("--root", name)),
        *( ["--retain-members"] if args.retain_members else [] ),
        *( ["--allow-root-inlining"] if args.allow_root_inlining else [] ),
        "--out", build / "closure.bc", "--graph",
        run / "source-closure.tsv", "--btf", btf, "--header",
        build / "types.h", *(value for name in types for value in ("--type", name)),
        *(value for name in enums for value in ("--enum", name))])
    mc_input = build / "closure.bc"
    if args.hardware_fences:
        command("build-hardware-fences", ["clang++-18", "-O2", "-shared", "-fPIC",
            *llvm_flags("--cxxflags"), "-std=c++17",
            ROOT / "tools/componentizer/idioms/hardware_fences.cpp",
            *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes", "mc", "mcparser", "x86"),
            "-Wl,-z,defs", "-o", build / "hardware_fences.so"])
        command("lift-hardware-fences", ["opt-18", "-load-pass-plugin", build / "hardware_fences.so",
            "-passes=ebpfos-hardware-fences,verify", mc_input, "-o", build / "fences.bc"])
        mc_input = build / "fences.bc"
    command("lower-mc", ["opt-18", "-load-pass-plugin", build / "closure_asm.so",
        "-passes=v-closure-asm,verify", mc_input, "-o",
        build / "closure-bpf.bc"])
    # -fno-delete-null-pointer-checks keeps pointer-typed bitwise arithmetic
    # visible to the verifier by carrying `nonnull` into the linked module.
    # The tree and RCU drivers require it (their documented passing runs use
    # it; without it the verifier rejects). Every other driver's documented
    # passing run omits it, and for `container_closure_driver.c` it is unsafe:
    # `nonnull` lets O2 SLP-vectorize a pointer select into a stack-returning
    # form the verifier rejects.
    null_pointer_checks = driver in ("tree_closure_driver.c",
                                     "rcu_callback_list_driver.c",
                                     "rcu_ordered_count_driver.c")
    command("build-driver", ["clang-18", "-target", "bpf", "-O2", "-g",
        "-fshort-wchar", *(["-fno-delete-null-pointer-checks"] if null_pointer_checks else []),
        "-emit-llvm", "-c", "-I", build,
        *(["-DTREE_NEXT"] if args.fixture == "tree-next" else []),
        *(["-DTREE_EXPANDED"] if args.tree_expanded else []),
        *(["-DALPS_ONLY"] if args.fixture in ("alps-updates", "alps-alias-updates") else []),
        *(["-DALPS_ALIASES"] if args.fixture == "alps-alias-updates" else []),
        *(["-DKSET_ONLY"] if args.fixture == "kset-init" else []),
        *(["-DDYNPTR_ACCESS"] if args.fixture == "dynptr-access" else []),
        HERE / driver, "-o", build / "driver.bc"])
    command("link-driver", ["llvm-link-18", build / "closure-bpf.bc",
        build / "driver.bc", "-o", build / "linked.bc"])
    if args.allow_root_inlining:
        command("inline-context", ["opt-18", "-load-pass-plugin", build / "closure_asm.so",
            "-passes=v-closure-inline-context,verify", build / "linked.bc", "-o",
            build / "inline-context.bc"])
        shutil.copy2(build / "inline-context.bc", build / "linked.bc")
    if args.pointer_low_bits or args.private_tag_facts or args.private_argument_equalities or args.private_encoded_slots:
        command("build-pointer-low-bits", ["clang++-18", "-O2", "-shared", "-fPIC",
            *llvm_flags("--cxxflags"), "-std=c++17",
            ROOT / "tools/componentizer/idioms/pointer_low_bits.cpp",
            *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes", "analysis", "transformutils"),
            "-Wl,-z,defs", "-o", build / "pointer_low_bits.so"])
    if args.private_argument_equalities:
        command("recover-private-argument-equalities", ["opt-18", "-load-pass-plugin",
            build / "pointer_low_bits.so",
            "-passes=internalize,ebpfos-private-argument-equalities,verify",
            "-internalize-public-api-list=" + entry + ",closure_license",
            build / "linked.bc", "-o", build / "equal-arguments.bc"])
        shutil.copy2(build / "equal-arguments.bc", build / "linked.bc")
    command("optimize", ["opt-18", "-passes=internalize,globaldce,default<O2>,verify",
        "-internalize-public-api-list=" + entry + ",closure_license",
        build / "linked.bc", "-o", build / "optimized.bc"])
    command("describe-final-abi", ["opt-18", "-load-pass-plugin", build / "abi_debug.so",
        "-passes=ebpfos-abi-debug,verify", build / "optimized.bc",
        "-o", build / "final.bc"])
    if args.private_global_facts:
        command("build-private-global-facts", ["clang++-18", "-O2", "-shared", "-fPIC",
            *llvm_flags("--cxxflags"), "-std=c++17",
            ROOT / "tools/componentizer/idioms/private_global_facts.cpp",
            *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes", "analysis", "transformutils"),
            "-Wl,-z,defs", "-o", build / "private_global_facts.so"])
        shutil.copy2(build / "final.bc", build / "before-private-global-facts.bc")
        command("recover-private-global-facts", ["opt-18", "-load-pass-plugin",
            build / "private_global_facts.so", "-passes=ebpfos-private-global-facts,instcombine,dce,verify",
            build / "before-private-global-facts.bc", "-o", build / "final.bc"])
    if args.private_encoded_slots:
        shutil.copy2(build / "final.bc", build / "before-private-encoded-slots.bc")
        command("recover-private-encoded-slots", ["opt-18", "-load-pass-plugin",
            build / "pointer_low_bits.so", "-passes=ebpfos-private-encoded-slots,instcombine,dce,verify",
            build / "before-private-encoded-slots.bc", "-o", build / "final.bc"])
    if args.private_tag_facts:
        shutil.copy2(build / "final.bc", build / "before-private-tag-facts.bc")
        command("transfer-private-tag-facts", ["opt-18", "-load-pass-plugin",
            build / "pointer_low_bits.so", "-passes=ebpfos-private-tag-facts,dce,verify",
            build / "before-private-tag-facts.bc", "-o", build / "final.bc"])
    if args.pointer_low_bits:
        shutil.copy2(build / "final.bc", build / "before-pointer-low-bits.bc")
        command("recover-pointer-low-bits", ["opt-18", "-load-pass-plugin",
            build / "pointer_low_bits.so", "-passes=ebpfos-pointer-low-bits,dce,verify",
            build / "before-pointer-low-bits.bc", "-o", build / "final.bc"])
    if args.memory_loops:
        command("build-memory-loops", ["clang++-18", "-O2", "-shared", "-fPIC",
            *llvm_flags("--cxxflags"), "-std=c++17", *includes,
            ROOT / "tools/componentizer/idioms/memory_loops.cpp",
            *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes", "analysis", "transformutils"),
            "-Wl,-z,defs", "-l:libbpf.so.1", "-o", build / "memory_loops.so"])
        shutil.copy2(build / "final.bc", build / "before-memory-loops.bc")
        command("lower-memory-loops", ["opt-18", "-load-pass-plugin",
            build / "memory_loops.so", "-passes=ebpfos-memory-loops,verify",
            build / "before-memory-loops.bc", "-o", build / "final.bc"])
    if args.private_scalar_ranges:
        command("build-private-scalar-ranges", ["clang++-18", "-O2", "-shared", "-fPIC",
            *llvm_flags("--cxxflags"), "-std=c++17",
            ROOT / "tools/componentizer/idioms/private_scalar_ranges.cpp",
            *llvm_flags("--ldflags", "--system-libs", "--libs", "core", "passes", "analysis", "transformutils"),
            "-Wl,-z,defs", "-o", build / "private_scalar_ranges.so"])
        shutil.copy2(build / "final.bc", build / "before-scalar-ranges.bc")
        command("recover-private-scalar-ranges", ["opt-18", "-load-pass-plugin",
            build / "private_scalar_ranges.so", "-passes=ebpfos-private-scalar-ranges,verify",
            build / "before-scalar-ranges.bc", "-o", build / "final.bc"])
    if args.hardware_fences:
        shutil.copy2(build / "final.bc", build / "before-bpf-fences.bc")
        command("lower-bpf-fences", ["opt-18", "-load-pass-plugin", build / "hardware_fences.so",
            "-passes=ebpfos-bpf-fences,verify", build / "before-bpf-fences.bc", "-o", build / "final.bc"])
        shutil.copy2(ROOT / "tools/componentizer/idioms/hardware_fences.cpp", run / "hardware_fences.cpp")
    command("audit-final-closure", [build / "closure-tool", "--input", build / "final.bc",
        "--root", entry, "--out", build / "audit.bc", "--graph",
        run / "final-closure.tsv"])
    command("emit-bpf", ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
        build / "final.bc", "-o", build / "closure.o"])
    command("disassemble", ["llvm-objdump-18", "-dr", build / "closure.o"])
    command("build-native-driver", ["clang-18", "-O2", "-g", "-fshort-wchar",
        "-fno-delete-null-pointer-checks", "-mno-red-zone",
        "-DNATIVE_ORACLE", "-I", build, "-c", HERE / driver,
        *(["-DTREE_NEXT"] if args.fixture == "tree-next" else []),
        *(["-DTREE_EXPANDED"] if args.tree_expanded else []),
        *(["-DALPS_ONLY"] if args.fixture in ("alps-updates", "alps-alias-updates") else []),
        *(["-DALPS_ALIASES"] if args.fixture == "alps-alias-updates" else []),
        *(["-DKSET_ONLY"] if args.fixture == "kset-init" else []),
        *(["-DDYNPTR_ACCESS"] if args.fixture == "dynptr-access" else []),
        "-o", build / "oracle-driver.o"])
    # This is the original x86 IR, with original inline assembly, not the BPF lowering.
    command("build-native-closure", ["clang-18", "-O2", "-c", build / "closure.bc",
        "-o", build / "oracle-closure.o"])
    command("link-native", ["clang-18", "-static", build / "oracle-driver.o",
        build / "oracle-closure.o", "-o", build / "oracle"])
    command("build-loader", ["cc", "-O2", "-static", *includes,
        HERE / "list_closure_runner.c", library, "-lelf", "-lz", "-lzstd",
        "-o", build / "runner"])
    for name in ("closure.bc", "closure-bpf.bc", "optimized.bc", "final.bc", "types.h", "closure.o",
                 "oracle", "runner", "closure-tool", "closure_asm.so", "abi_debug.so"):
        shutil.copy2(build / name, run / name)
    for source in (HERE / "closure_tool.cpp", HERE / "closure_asm_pass.cpp",
                   HERE / driver, HERE / "list_closure_runner.c",
                   Path(__file__), ROOT / "tools/componentizer/plan/asm_lifter.h",
                   ROOT / "tools/componentizer/idioms/assembly_dependencies.h"):
        shutil.copy2(source, run / source.name)
    shutil.copy2(ROOT / "tools/componentizer/plan/mc_bit_update.h", run / "mc_bit_update.h")
    for name in ("abi/abi_debug_pass.cpp", "debug_linkage.h"):
        shutil.copy2(ROOT / "tools/componentizer" / name, run / Path(name).name)
    if args.pointer_low_bits or args.private_tag_facts or args.private_argument_equalities or args.private_encoded_slots:
        for name in ("pointer_low_bits.so",):
            shutil.copy2(build / name, run / name)
        for name in ("pointer_low_bits.cpp", "private_tag_facts.h", "private_argument_equalities.h", "private_encoded_slots.h"):
            shutil.copy2(ROOT / "tools/componentizer/idioms" / name, run / name)
    if args.pointer_low_bits:
        shutil.copy2(build / "before-pointer-low-bits.bc", run / "before-pointer-low-bits.bc")
    if args.private_encoded_slots:
        shutil.copy2(build / "before-private-encoded-slots.bc", run / "before-private-encoded-slots.bc")
    if args.private_tag_facts:
        shutil.copy2(build / "before-private-tag-facts.bc", run / "before-private-tag-facts.bc")
    if args.private_argument_equalities:
        shutil.copy2(build / "equal-arguments.bc", run / "equal-arguments.bc")
    if args.private_global_facts:
        for name in ("private_global_facts.so", "before-private-global-facts.bc"):
            shutil.copy2(build / name, run / name)
        shutil.copy2(ROOT / "tools/componentizer/idioms/private_global_facts.cpp", run / "private_global_facts.cpp")
    if args.memory_loops:
        for name in ("before-memory-loops.bc", "memory_loops.so"):
            shutil.copy2(build / name, run / name)
        shutil.copy2(ROOT / "tools/componentizer/idioms/memory_loops.cpp", run / "memory_loops.cpp")
    if args.private_scalar_ranges:
        for name in ("before-scalar-ranges.bc", "private_scalar_ranges.so"):
            shutil.copy2(build / name, run / name)
        shutil.copy2(ROOT / "tools/componentizer/idioms/private_scalar_ranges.cpp", run / "private_scalar_ranges.cpp")
    command("compiler", ["clang-18", "--version"])
    command("source-revision", ["git", "rev-parse", "HEAD"])
    identities = {}
    for path in (canonical / "image.bzImage", canonical / "linked-ir.bc",
                 canonical / "vmlinux", canonical / "kernel.config", library,
                 ROOT / "kernel/kernel/bpf/verifier.c"):
        identities[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    identities[str(image)] = hashlib.sha256(image.read_bytes()).hexdigest()
    identities[str(btf)] = hashlib.sha256(btf.read_bytes()).hexdigest()
    (run / "input-identities.json").write_text(json.dumps(identities, indent=2) + "\n")

    def guest(mode):
        fs = build / "rootfs"
        if fs.exists():
            shutil.rmtree(fs)
        for directory in ("bin", "dev", "proc", "sys"):
            (fs / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2("/bin/busybox", fs / "bin/busybox")
        shutil.copy2(build / ("oracle" if mode == "native" else "runner"), fs / "run")
        if mode == "bpf":
            shutil.copy2(build / "closure.o", fs / "closure.o")
        init = fs / "init"
        invocation = "/run" if mode == "native" else "/run " + entry + " " + " ".join(map(str, cases))
        if mode == "bpf" and args.fixture in ("containers", "bitfield-updates", "alps-updates", "alps-alias-updates", "kset-init", "dynptr-views", "dynptr-access", "record-validation", "record-iterator", "tree-first", "tree-next", "vma-notify", "page-address", "percpu-capacity", "percpu-update", "rcu-callback-lists", "rcu-ordered-count"):
            invocation += " --state"
        init.write_text("""#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo V_CPUS=$(/bin/busybox nproc)
""" + invocation + """
status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_GZIP_BASE64_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_GZIP_BASE64_END
fi
echo V_CLOSURE_RC=$status
# Flush queued serial output before requesting power-off.
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
""")
        init.chmod(0o755)
        with (build / "initramfs.gz").open("wb") as archive:
            listing = subprocess.run(["find", ".", "-print0"], cwd=fs,
                                     stdout=subprocess.PIPE, check=True)
            cpio = subprocess.run(["cpio", "--null", "-o", "-H", "newc", "--quiet"],
                cwd=fs, input=listing.stdout, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, check=True)
            subprocess.run(["gzip", "-1"], input=cpio.stdout, stdout=archive, check=True)
        argv = ["qemu-system-x86_64", "-enable-kvm",
            "-cpu", "host", "-smp", "4", "-m", args.guest_memory,
            "-kernel", image, "-initrd", build / "initramfs.gz",
            "-append", "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init",
            "-nographic", "-no-reboot"]
        commands.append({"label": mode + "-kvm", "argv": [str(v) for v in argv]})
        (run / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        log_path = run / (mode + "-kvm.log")
        with log_path.open("w") as log:
            process = GuestProcess([str(v) for v in argv], timeout=180, cwd=ROOT,
                stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 180
            completed = False
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    if "V_CLOSURE_RC=" in log_path.read_text():
                        completed = True
                        break
                    time.sleep(0.2)
            finally:
                process.shutdown()
        output = log_path.read_text()
        completed = "V_CLOSURE_RC=" in output
        (run / (mode + "-guest-status.json")).write_text(json.dumps({
            "completed_marker": completed, "qemu_returncode": process.returncode,
            "host_stopped_after_marker": completed and process.host_reclaimed,
            "host_reclaimed": process.host_reclaimed}, indent=2) + "\n")
        if mode == "bpf" and "VERIFIER_GZIP_BASE64_BEGIN" in output:
            encoded = output.split("VERIFIER_GZIP_BASE64_BEGIN", 1)[1].split(
                "VERIFIER_GZIP_BASE64_END", 1)[0]
            (run / "stock-verifier.log").write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if "V_CPUS=4" not in output or "V_CLOSURE_RC=0" not in output:
            raise RuntimeError(f"{mode} guest did not complete successfully")
        return [line.strip() for line in output.splitlines()
                if line.startswith(("CASE ", "STATE "))]

    native = guest("native")
    bpf = guest("bpf")
    per_function, summary = compare_runs(native, bpf, roots, cases,
                                        args.fixture in ("containers", "bitfield-updates", "alps-updates", "alps-alias-updates", "kset-init", "dynptr-views", "dynptr-access", "record-validation", "record-iterator", "tree-first", "tree-next", "vma-notify", "page-address", "percpu-capacity", "percpu-update", "rcu-callback-lists", "rcu-ordered-count"),
                                        "unsigned32" if args.fixture in ("events", "tagged") else "boolean",
                                        ["capacity-low-half", "capacity-high-half"]
                                        if args.fixture == "percpu-update" else
                                        ["local-writable", "local-readonly"]
                                        if args.fixture in ("dynptr-views", "dynptr-access") else
                                        ["transfer-and-empty-source", "transfer-and-replace-source"]
                                        if args.fixture == "rcu-callback-lists" else
                                        ["increment-and-decrement", "decrement-and-increment"]
                                        if args.fixture == "rcu-ordered-count" else None,
                                        {"bpf_dynptr_set_rdonly": [1]}
                                        if args.fixture in ("dynptr-views", "dynptr-access") else None)
    (run / "per-function.json").write_text(json.dumps(per_function, indent=2) + "\n")
    (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)
    shutil.rmtree(build / "rootfs")
    (build / "initramfs.gz").unlink()


if __name__ == "__main__":
    main()
