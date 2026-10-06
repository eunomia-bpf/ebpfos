#!/usr/bin/env python3
"""Exercise a direct-call cut, its BTF fallback, and counted native binding."""
from pathlib import Path
import csv
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[3]


def run(*args, env=None):
    try:
        return subprocess.run([str(arg) for arg in args], check=True, text=True,
                              capture_output=True, env=env)
    except subprocess.CalledProcessError as error:
        print(error.stderr)
        raise


def main():
    with tempfile.TemporaryDirectory(prefix="whole-cut-") as scratch:
        out = Path(scratch)
        flags = run("llvm-config", "--cxxflags", "--ldflags", "--libs",
                    "core", "irreader", "bitwriter", "transformutils", "ipo").stdout.split()
        split = out / "split"
        run("clang++", ROOT / "tools/componentizer/whole_kernel/split.cpp",
            "-o", split, *flags, "-Wl,-z,defs")
        flags = run("llvm-config", "--cxxflags", "--ldflags", "--libs",
                    "core", "passes").stdout.split()
        indirect = out / "indirect.so"
        run("clang++", "-fPIC", "-shared", ROOT / "tools/componentizer/indirect/pass.cpp",
            "-o", indirect, *flags, "-Wl,-z,defs")
        source = out / "fixture.c"
        source.write_text('''
static __attribute__((noinline)) int native(int x) { return x + 1; }
static __attribute__((noinline)) int local(int x) { return x * 2; }
int root(int x) { return native(x) + native(x + 1) + local(x); }
''')
        ir = out / "fixture.bc"
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses = out / "addresses.txt"
        addresses.write_text("native ffffffff81001000\n")
        btf = out / "btf.txt"
        btf.write_text("native\n")

        def extract(label, cut, btf_file=btf, provider_coverage=None,
                    provider_targets=None, denied_imports=None,
                    denied_targets=None, authority_report=None,
                    wide_fallback=None, start=0):
            folder = out / label
            args = [split, "--input", ir, "--out", folder,
                    "--start=" + str(start), "--count=1"]
            if cut:
                args += ["--cut-native-callees", "--native-addresses", addresses,
                         "--native-btf-functions", btf_file]
            if provider_coverage:
                args += ["--provider-coverage", provider_coverage]
            if provider_targets:
                args += ["--provider-targets", provider_targets]
            if denied_imports:
                args += ["--denied-native-imports", denied_imports]
            if denied_targets:
                args += ["--denied-native-targets", denied_targets]
            if authority_report:
                args += ["--native-authority-report", authority_report]
            if wide_fallback is not None:
                args += ["--wide-abi-fallback=" + str(wide_fallback).lower()]
            run(*args)
            rows = list(csv.DictReader((folder / "functions.tsv").open(), delimiter="\t"))
            text = run("llvm-dis", folder / ("units/" + str(start) + ".bc"),
                       "-o", "-").stdout
            return rows[start], text, folder

        closure, whole, _ = extract("closure", False)
        assert closure["closure_defs"] == "3" and "define internal i32 @native" in whole
        cut, imported, folder = extract("cut", True)
        assert (cut["closure_defs"], cut["native_imports"],
                cut["missing_btf_fallbacks"], cut["internal_callees"]) == ("2", "1", "0", "2")
        assert "declare" in imported and "@native" in imported
        assert "!ebpfos.indirect.targets" in imported
        assert "native\tnative_candidate" in (folder / "bindings.tsv").read_text()
        lowered = run("opt", "-load-pass-plugin=" + str(indirect),
                      "-passes=ebpfos-indirect-dispatch,verify", "-S",
                      folder / "units/0.bc", "-o", "-",
                      env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses)})
        assert "indirect_target\troot\tnative\tnative_import" in lowered.stderr
        assert lowered.stderr.count("indirect_target\troot\tnative\tnative_import") == 2
        assert "@__ebpfos_indirect_native_calls" in lowered.stdout

        provider = out / "provider.c"
        provider.write_text("int provider(int x) { return x + 1; }\n")
        provider_ir = out / "provider.bc"
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            provider, "-o", provider_ir)
        linked = out / "linked.bc"
        run("llvm-link", folder / "units/0.bc", provider_ir, "-o", linked)
        exports = out / "exports.txt"
        exports.write_text("native provider\n")
        composed = run("opt", "-load-pass-plugin=" + str(indirect),
                       "-passes=ebpfos-indirect-dispatch,verify", "-S",
                       linked, "-o", "-",
                       env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses),
                            "EBPFOS_COMPONENT_EXPORTS": str(exports)})
        assert "indirect_target\troot\tprovider\tcomponent_export" in composed.stderr
        assert "@__ebpfos_indirect_native_calls" not in composed.stdout

        empty_btf = out / "empty-btf.txt"
        empty_btf.write_text("")
        fallback, compiled, _ = extract("fallback", True, empty_btf)
        assert (fallback["closure_defs"], fallback["native_imports"],
                fallback["missing_btf_fallbacks"]) == ("3", "0", "1")
        assert "define internal i32 @native" in compiled

        denied = out / "denied.txt"
        denied.write_text("native\n")
        denied_row, denied_body, denied_folder = extract(
            "denied", True, denied_imports=denied)
        assert (denied_row["closure_defs"], denied_row["native_imports"],
                denied_row["missing_btf_fallbacks"]) == ("3", "0", "0")
        assert "define internal i32 @native" in denied_body
        assert "!ebpfos.indirect.targets" not in denied_body
        assert "native\tcompiled_denied_kfunc" in (
            denied_folder / "bindings.tsv").read_text()
        authority = out / "authority.tsv"
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "native\t1\t1\tdeferred_capacity\t0\t0\t0\n")
        authority_row, authority_body, _ = extract(
            "authority", True, authority_report=authority)
        assert authority_row["native_imports"] == "0"
        assert "define internal i32 @native" in authority_body
        source.write_text('''
extern int denied(int);
int root(int x) { return denied(x); }
int healthy(int x) { return x + 1; }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("denied ffffffff81001000\n")
        btf.write_text("denied\n")
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "denied\t1\t1\tdeferred_capacity\t0\t0\t0\n")
        unavailable_folder = out / "unavailable"
        run(split, "--input", ir, "--out", unavailable_folder, "--count=2",
            "--cut-native-callees", "--native-addresses", addresses,
            "--native-btf-functions", btf,
            "--native-authority-report", authority)
        unavailable_rows = list(csv.DictReader(
            (unavailable_folder / "functions.tsv").open(), delimiter="\t"))
        assert unavailable_rows[0]["unit"] == ""
        assert unavailable_rows[0]["unavailable_native_imports"] == "1"
        assert unavailable_rows[1]["unit"] and Path(unavailable_rows[1]["unit"]).exists()
        assert "denied\tunavailable_native_import" in (
            unavailable_folder / "bindings.tsv").read_text()
        btf.write_text("")
        missing_folder = out / "missing-declaration-btf"
        run(split, "--input", ir, "--out", missing_folder, "--count=2",
            "--cut-native-callees", "--native-addresses", addresses,
            "--native-btf-functions", btf)
        missing_rows = list(csv.DictReader(
            (missing_folder / "functions.tsv").open(), delimiter="\t"))
        assert missing_rows[0]["unit"] == ""
        assert missing_rows[1]["unit"] and Path(missing_rows[1]["unit"]).exists()
        source.write_text('''
static __attribute__((noinline)) int blocked(int);
static __attribute__((noinline)) int deeper(int);
int root(int x) { return blocked(x); }
static __attribute__((noinline)) int blocked(int x) { return deeper(x) + 1; }
static __attribute__((noinline)) int deeper(int x) { return x * 2; }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("blocked ffffffff81001000\n"
                             "deeper ffffffff81002000\n")
        btf.write_text("blocked\ndeeper\n")
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "blocked\t1\t1\tdeferred_capacity\t0\t0\t0\n")
        nested, nested_body, nested_folder = extract(
            "nested-authority", True, authority_report=authority)
        assert nested["native_imports"] == "0"
        assert "define internal i32 @blocked" in nested_body
        assert "define internal i32 @deeper" in nested_body
        assert "deeper\tcompiled_denied_kfunc" in (
            nested_folder / "bindings.tsv").read_text()
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "blocked\t1\t1\tdeferred_capacity\t0\t0\t0\n"
                             "deeper\t1\t2\teligible\t0\t0\t0\n")
        permitted, permitted_body, _ = extract(
            "nested-authority-permitted", True, authority_report=authority)
        assert permitted["native_imports"] == "1"
        assert "define internal i32 @blocked" in permitted_body
        assert "define internal i32 @deeper" not in permitted_body
        source.write_text('''
static __attribute__((noinline)) int native(int x) { return x + 1; }
static __attribute__((noinline)) int local(int x) { return x * 2; }
int root(int x) { return native(x) + native(x + 1) + local(x); }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("native ffffffff81001000\n")
        btf.write_text("native\n")
        denied_targets = out / "denied-targets.tsv"
        denied_targets.write_text("id\tcallee\n")
        unbound, _, _ = extract("untargeted-denied", True,
                                denied_targets=denied_targets)
        assert unbound["native_imports"] == "1"
        denied_targets.write_text("id\tcallee\n0\tnative\n")
        targeted, body, _ = extract("targeted-denied", True,
                                    denied_targets=denied_targets)
        assert targeted["native_imports"] == "0"
        assert "define internal i32 @native" in body

        coverage = out / "provider-coverage.tsv"
        coverage.write_text("function\tbpf_codegen\tverified\n"
                            "native\tpass\tpass\n")
        provider, bound, provider_folder = extract("provider", True, empty_btf,
                                                   coverage)
        assert (provider["closure_defs"], provider["native_imports"],
                provider["missing_btf_fallbacks"],
                provider["compiled_exports"]) == ("3", "0", "0", "1")
        assert "define internal i32 @native" in bound
        assert "!ebpfos.indirect.targets" not in bound
        assert "native\tcompiled_export" in (provider_folder / "bindings.tsv").read_text()
        targets = out / "provider-targets.tsv"
        targets.write_text("id\tcallee\n")
        unbound, body, _ = extract("untargeted-provider", True,
                                   provider_coverage=coverage,
                                   provider_targets=targets)
        assert unbound["native_imports"] == "1" and "@native" in body
        prior_bindings = out / "prior-bindings.tsv"
        prior_bindings.write_text("id\tcallee\tbinding\tnative_address\n"
                                  "0\tnative\tnative_candidate\tffffffff81001000\n"
                                  "0\tnative\tnative_candidate\tffffffff81001000\n"
                                  "1\tnative\tunavailable_native_import\tffffffff81001000\n"
                                  "2\tnative\tcompiled_denied_kfunc\tffffffff81001000\n")
        prior_functions = out / "prior-functions.tsv"
        prior_functions.write_text("id\tunit\n0\troot.bc\n1\t\n2\t\n")
        authority = out / "cut-authority"
        run("sh", ROOT / "tools/componentizer/imports/build-cut-register.sh", authority)
        run(authority, "--provider-targets", coverage, prior_bindings,
            prior_functions, targets)
        assert targets.read_text() == "id\tcallee\n0\tnative\n"
        targeted, body, _ = extract("targeted-provider", True,
                                    provider_coverage=coverage,
                                    provider_targets=targets)
        assert targeted["compiled_exports"] == "1" and "define internal i32 @native" in body
        guest_coverage = out / "guest-coverage.tsv"
        guest_coverage.write_text("id\tfunction\tverified\n"
                                  "7\tnative\tpass\n"
                                  "8\tlocal\tfail\n")
        run(authority, "--provider-targets", guest_coverage, prior_bindings,
            prior_functions, targets)
        assert targets.read_text() == "id\tcallee\n0\tnative\n"
        guest_targeted, body, _ = extract("guest-targeted-provider", True,
                                           provider_coverage=guest_coverage,
                                           provider_targets=targets)
        assert guest_targeted["compiled_exports"] == "1" and "define internal i32 @native" in body
        # The provisional cut hides dependencies of an imported provider.
        # Select only its first edge, then bind admitted dependencies reached
        # through a local helper. Visit the helper and a native sibling first
        # to check that binding does not depend on call traversal order.
        source.write_text('''
static __attribute__((noinline)) int deeper(int x) { return x * 2; }
static __attribute__((noinline)) int local(int x) { return deeper(x); }
static __attribute__((noinline)) int native(int x) { return local(x) + 1; }
int root(int x) { return deeper(x) + local(x) + native(x); }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        # Definitions preceding root change the selection ID in this fixture.
        inventory = out / "provider-inventory"
        run(split, "--input", ir, "--out", inventory)
        inventory_rows = list(csv.DictReader(
            (inventory / "functions.tsv").open(), delimiter="\t"))
        root_id = next(row["id"] for row in inventory_rows if row["function"] == "root")
        addresses.write_text("native ffffffff81001000\n"
                             "deeper ffffffff81002000\n")
        btf.write_text("native\ndeeper\n")
        coverage.write_text("function\taccepted\n"
                            "native\t1\ndeeper\t1\nlocal\t0\n")
        targets.write_text("id\tcallee\n" + root_id + "\tnative\n")
        transitive_folder = out / "transitive-provider"
        run(split, "--input", ir, "--out", transitive_folder,
            "--start=" + root_id, "--count=1", "--cut-native-callees",
            "--native-addresses", addresses, "--native-btf-functions", btf,
            "--provider-coverage", coverage, "--provider-targets", targets)
        bindings = (transitive_folder / "bindings.tsv").read_text()
        assert "deeper\tcompiled_export" in bindings
        assert "native_candidate" not in bindings
        body = run("llvm-dis", transitive_folder / ("units/" + root_id + ".bc"),
                   "-o", "-").stdout
        assert "define internal i32 @deeper" in body
        # A failed provider verdict retains its counted native binding.
        coverage.write_text("function\taccepted\n"
                            "native\t1\ndeeper\t0\nlocal\t0\n")
        rejected_folder = out / "rejected-provider-dependency"
        run(split, "--input", ir, "--out", rejected_folder,
            "--start=" + root_id, "--count=1", "--cut-native-callees",
            "--native-addresses", addresses, "--native-btf-functions", btf,
            "--provider-coverage", coverage, "--provider-targets", targets)
        assert "deeper\tnative_candidate" in (rejected_folder / "bindings.tsv").read_text()
        # A call through a strong alias is still a direct import. Resolve its
        # body before cloning, including when selecting an admitted provider.
        source.write_text('''
int root(int);
int native(int);
int native_alias(int) __attribute__((alias("native_second")));
int native_second(int) __attribute__((alias("native")));
int root(int x) { return native_alias(x); }
__attribute__((noinline)) int native(int x) { return x + 1; }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("native ffffffff81001000\n")
        btf.write_text("native\n")
        alias_inventory = out / "alias-inventory"
        run(split, "--input", ir, "--out", alias_inventory, "--count=0")
        alias_root = next(int(row["id"]) for row in csv.DictReader(
            (alias_inventory / "functions.tsv").open(), delimiter="\t")
            if row["function"] == "root")
        aliased, body, folder = extract("aliased-native", True, start=alias_root)
        assert aliased["native_imports"] == "1"
        assert aliased["indirect_calls"] == "0"
        assert "native\tnative_candidate" in (folder / "bindings.tsv").read_text()
        coverage.write_text("function\taccepted\nnative\t1\n")
        aliased_provider, body, folder = extract(
            "aliased-provider", True, provider_coverage=coverage, start=alias_root)
        assert aliased_provider["compiled_exports"] == "1"
        assert any(line.startswith("define ") and "@native(" in line
                   for line in body.splitlines())
        local_alias, body, _ = extract("aliased-local", False, start=alias_root)
        assert int(local_alias["closure_defs"]) >= 2
        assert any(line.startswith("define ") and "@native(" in line
                   for line in body.splitlines())
        # Restore the first fixture for the remaining ABI/metadata checks.
        source.write_text('''
static __attribute__((noinline)) int native(int x) { return x + 1; }
static __attribute__((noinline)) int local(int x) { return x * 2; }
int root(int x) { return native(x) + native(x + 1) + local(x); }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("native ffffffff81001000\n")
        btf.write_text("native\n")
        stock_loads = out / "stock-loads.tsv"
        stock_loads.write_text("function\taccepted\tfailure\n"
                               "native\t1\t\nlocal\t0\tverifier\n")
        run(authority, "--provider-targets", stock_loads, prior_bindings,
            prior_functions, targets)
        assert targets.read_text() == "id\tcallee\n0\tnative\n"
        stock_targeted, body, _ = extract("stock-targeted-provider", True,
                                           provider_coverage=stock_loads,
                                           provider_targets=targets)
        assert stock_targeted["compiled_exports"] == "1" and "define internal i32 @native" in body

        source.write_text("int root(int x) { return x ? root(x - 1) : 0; }\n")
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("root ffffffff81001000\n")
        btf.write_text("root\n")
        recursive, body, _ = extract("recursive", True)
        assert recursive["native_imports"] == "0" and "call i32 @root" in body
        source.write_text('''
static __attribute__((noinline)) int native6(int, int, int, int, int, int);
int root(int x) { return native6(x, 1, 2, 3, 4, 5); }
static __attribute__((noinline)) int native6(int a, int b, int c,
                                             int d, int e, int f) {
    return a + b + c + d + e + f;
}
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("native6 ffffffff81001000\n")
        btf.write_text("native6\n")
        wide_import, body, _ = extract("wide-import", True, wide_fallback=False)
        assert wide_import["native_imports"] == "1" and "@native6" in body
        wide, body, wide_folder = extract("wide", True)
        assert wide["native_imports"] == "0"
        assert "define internal i32 @native6" in body
        assert "native6\tcompiled_abi_fallback" in (
            wide_folder / "bindings.tsv").read_text()
        # The callback store is outside root's closure. Discover its typed
        # target in whole LTO before cutting, so root never reaches callx.
        source.write_text('''
typedef int (*callback_type)(int);
static __attribute__((noinline)) int native(int);
callback_type callback;
int root(int x) { return callback(x); }
void install(void) { callback = native; }
static __attribute__((noinline)) int native(int x) { return x + 7; }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        annotated = out / "candidates.bc"
        run("opt", "-load-pass-plugin=" + str(indirect),
            "-passes=ebpfos-indirect-candidates,verify", ir, "-o", annotated)
        ir = annotated
        addresses.write_text("native ffffffff81001000\n")
        btf.write_text("native\n")
        callback_row, callback_ir, callback_folder = extract("callback-cut", True)
        assert "!ebpfos.indirect.targets" in callback_ir
        assert "@install(" not in callback_ir
        dispatched = run("opt", "-load-pass-plugin=" + str(indirect),
                         "-passes=ebpfos-indirect-dispatch,verify", "-S",
                         callback_folder / "units/0.bc", "-o", "-",
                         env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses)})
        assert "indirect_target\troot\tnative\tnative_import" in dispatched.stderr
        assert "call i32 %" not in dispatched.stdout
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "native\t1\t1\tdeferred_capacity\t0\t0\t0\n")
        callback_fallback, callback_body, callback_folder = extract(
            "callback-authority", True, authority_report=authority)
        assert callback_fallback["native_imports"] == "0"
        assert "define internal i32 @native" in callback_body
        assert "native\tcompiled_denied_kfunc" in (
            callback_folder / "bindings.tsv").read_text()
        retained = callback_folder / "before-dispatch.bc"
        run("opt", "-passes=globaldce,verify", callback_folder / "units/0.bc",
            "-o", retained)
        assert "define internal i32 @native" in run("llvm-dis", retained, "-o", "-").stdout
        lowered_fallback = run("opt", "-load-pass-plugin=" + str(indirect),
                               "-passes=ebpfos-indirect-dispatch,verify", "-S",
                               retained, "-o", "-",
                               env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses)})
        assert "indirect_target\troot\tnative\tcompiled_subprogram" in lowered_fallback.stderr
        assert "@__ebpfos_indirect_native_calls" not in lowered_fallback.stdout
        callback_provider, provider_body, provider_folder = extract(
            "callback-provider", True, provider_coverage=coverage)
        assert callback_provider["compiled_exports"] == "1"
        assert "define internal i32 @native" in provider_body
        assert "native\tcompiled_export" in (
            provider_folder / "bindings.tsv").read_text()
        # An indirect inventory can name a declaration with no source body.
        # It must enter the import manifest, then obey the generated authority.
        source.write_text('''
typedef int (*callback_type)(int);
extern int imported(int);
callback_type callback = imported;
int root(int x) { return callback(x); }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        run("opt", "-load-pass-plugin=" + str(indirect),
            "-passes=ebpfos-indirect-candidates,verify", ir, "-o", annotated)
        ir = annotated
        addresses.write_text("imported ffffffff81001000\n")
        btf.write_text("imported\n")
        allowed_folder = out / "indirect-declaration-allowed"
        run(split, "--input", ir, "--out", allowed_folder, "--count=1",
            "--cut-native-callees", "--native-addresses", addresses,
            "--native-btf-functions", btf)
        allowed_rows = list(csv.DictReader(
            (allowed_folder / "functions.tsv").open(), delimiter="\t"))
        assert allowed_rows[0]["native_imports"] == "1"
        assert "imported\tnative_candidate" in (
            allowed_folder / "bindings.tsv").read_text()
        authority.write_text("symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n"
                             "imported\t1\t1\tdeferred_capacity\t0\t0\t0\n")
        denied_folder = out / "indirect-declaration-denied"
        run(split, "--input", ir, "--out", denied_folder, "--count=1",
            "--cut-native-callees", "--native-addresses", addresses,
            "--native-btf-functions", btf,
            "--native-authority-report", authority)
        denied_rows = list(csv.DictReader(
            (denied_folder / "functions.tsv").open(), delimiter="\t"))
        assert denied_rows[0]["unit"] == ""
        assert "imported\tunavailable_native_import" in (
            denied_folder / "bindings.tsv").read_text()
        source.write_text('''
volatile int state;
extern int unknown(int);
int sleep_candidate(int x) { return x + 1; }
__attribute__((noinline)) int calls_unknown(int x) { return unknown(x); }
int reads_volatile(void) { return state; }
__attribute__((noinline)) int writes_global(int x) { state = x; return x; }
int counts_bits(unsigned *x) { return __builtin_popcount(*x); }
int counts_zeros(unsigned x) { return __builtin_clz(x); }
unsigned swaps_bytes(unsigned x) { return __builtin_bswap32(x); }
void traps(void) { __builtin_trap(); }
unsigned long reads_clock(void) { return __builtin_readcyclecounter(); }
int reads_atomic(void) { return __atomic_load_n(&state, __ATOMIC_RELAXED); }
static __attribute__((noinline)) int pure_local(int x) { return x * 7; }
__attribute__((noinline)) int pure_parent(int x) { return pure_local(x) + pure_local(x + 1); }
int pure_grandparent(int x) { return pure_parent(x) + sleep_candidate(x); }
int effect_parent(int x) { return writes_global(x); }
int unknown_parent(int x) { return calls_unknown(x); }
int indirect_parent(int (*callback)(int), int x) { return callback(x); }
int recursive(int x) { return x ? recursive(x - 1) + recursive(x - 2) : 0; }
__attribute__((noinline, optnone)) int cycle_b(int);
__attribute__((noinline, optnone)) int cycle_a(int x) { return cycle_b(x); }
__attribute__((noinline, optnone)) int cycle_b(int x) { return cycle_a(x); }
''')
        run("clang", "-O1", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        names = ("sleep_candidate", "calls_unknown", "reads_volatile", "writes_global",
                 "counts_bits", "counts_zeros", "swaps_bytes", "traps", "reads_clock",
                 "reads_atomic", "pure_parent", "pure_grandparent", "effect_parent",
                 "unknown_parent", "indirect_parent", "recursive", "cycle_a", "cycle_b")
        addresses.write_text(''.join(name + " ffffffff81001000\n" for name in names))
        btf.write_text(''.join(name + "\n" for name in names))
        proof = out / "non-sleeping.txt"
        run(split, "--input", ir, "--out", out / "non-sleeping-cut",
            "--count=0", "--cut-native-callees", "--native-addresses", addresses,
            "--native-btf-functions", btf, "--non-sleeping-functions", proof)
        assert proof.read_text().splitlines() == [
            "sleep_candidate", "counts_bits", "counts_zeros", "swaps_bytes",
            "pure_parent", "pure_grandparent"]
        source.write_text('''
static __attribute__((noinline)) int callback(int x) __asm__("callback.1");
static __attribute__((noinline)) int callback(int x) { return x + 1; }
unsigned long root(void) { return callback(1) + (unsigned long)&callback; }
''')
        run("clang", "-O0", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            source, "-o", ir)
        addresses.write_text("callback.1 ffffffff81001000\n")
        btf.write_text("")
        selection = out / "address-selection.txt"
        selection.write_text("0\n")
        address_cut = out / "missing-btf-address"
        run(split, "--input", ir, "--out", address_cut,
            "--selection-file", selection, "--cut-native-callees",
            "--native-addresses", addresses, "--native-btf-functions", btf)
        unit = address_cut / "units/0.bc"
        body = run("llvm-dis", unit, "-o", "-").stdout
        assert "define internal i32 @callback.1" in body
        assert 'DISubprogram(name: "callback.1"' in body
        assert "-2130702336" in body
        assert "ptrtoint (ptr @callback.1" not in body
        assert "@llvm.compiler.used" in body
        kept = run("opt", "-passes=globaldce,verify", "-S", unit, "-o", "-").stdout
        assert "define internal i32 @callback.1" in kept
        released = run("opt", "-load-pass-plugin=" + str(indirect),
                       "-passes=ebpfos-indirect-dispatch,verify", "-S", unit, "-o", "-",
                       env={**os.environ, "EBPFOS_NATIVE_ADDRESSES": str(addresses)}).stdout
        assert "@llvm.compiler.used" not in released
        obj = out / "missing-btf-address.o"
        run("llc", "-mtriple=bpf", "-filetype=obj", unit, "-o", obj)
        assert "U callback.1" not in run("llvm-nm", obj).stdout
        print("closure, native cut, denied/BTF fallback, targeted export dispatch, recursion: pass")


if __name__ == "__main__":
    main()
