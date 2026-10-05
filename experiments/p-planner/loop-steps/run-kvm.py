#!/usr/bin/env python3
"""Check stock admission and same-call L1 re-entry in a real KVM route."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools/componentizer/whole_kernel"))
from run import canonicalize_bpf_assembly  # noqa: E402
sys.path.insert(0, str(ROOT / "tools/componentizer/function_route"))
from entry import build_entry, checkpoint_entry  # noqa: E402


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    image, out = (Path(arg).resolve() for arg in sys.argv[1:3])
    source = (Path(sys.argv[3]).resolve()
              if len(sys.argv) > 3 and sys.argv[3] != "-" else None)
    control = "control" in sys.argv[4:]
    generated_entry = "entry" in sys.argv[4:]
    scalar_result = "returns" in sys.argv[4:]
    scope_root = "scope" in sys.argv[4:]
    root_name = "down_read_trylock" if scope_root else "set_dumpable" if source else "retry"
    if scalar_result and (source or generated_entry):
        raise ValueError("scalar-result fixture uses its own direct L1 entry")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p-loop-kvm-") as temporary:
        work = Path(temporary)
        ir = work / "stepped.ll"
        flags = subprocess.check_output(
            ["llvm-config", "--cxxflags", "--ldflags", "--libs",
             "core", "passes", "analysis"], text=True).split()
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/loop_steps.cpp",
            "-o", work / "pass.so", *flags, "-Wl,-z,defs")
        run("clang++", "-fPIC", "-shared",
            ROOT / "tools/componentizer/plan/entry_inline/pass.cpp",
            "-o", work / "inline.so", *flags, "-Wl,-z,defs")
        probe = (HERE / "probe.c").read_text()
        if scalar_result:
            probe = probe.replace("void retry(void)", "u64 retry(void)")
            probe = probe.replace("stats.progress = n;",
                "if (n & 1) stats.progress = n;\n"
                "\t\telse __sync_fetch_and_add(&stats.progress, 1);")
            probe = probe.replace("} while (n < limit);",
                                  "} while (n < limit);\n\treturn n;")
            probe = probe.replace('SEC("raw_tracepoint") int step_entry',
                'u64 completions;\nSEC("raw_tracepoint") int step_entry')
            probe = probe.replace("retry();",
                "u64 result = retry();\n\t__sync_fetch_and_add(&completions, 1);\n"
                "\tif (result != limit) stats.progress = ~0ULL;")
        if source:
            begin = probe.index("__attribute__((noinline)) void retry(void)")
            end = probe.index("static __attribute__((always_inline))", begin)
            probe = probe[:begin] + (
                "u64 private_mm[512];\n"
                "extern void set_dumpable(void *, u32);\n\n") + probe[end:]
            probe = probe.replace("retry();", "set_dumpable(private_mm, 1);")
            if scope_root:
                probe = probe.replace("extern void set_dumpable(void *, u32);",
                                      "extern int down_read_trylock(void *);")
                probe = probe.replace("set_dumpable(private_mm, 1);",
                                      "down_read_trylock(private_mm);")
        if generated_entry:
            # Exercise the production entry's argument binding and root call.
            # Its typed accessor is backed by private fixture memory, not a
            # writable native mm_struct claim.
            declaration = "extern int ebpfos_function_entry(u64 *);\n"
            probe = probe.replace("extern void set_dumpable(void *, u32);",
                declaration +
                "__attribute__((always_inline)) void *ebpfos_function_arg_0(u64 token) "
                "{ return private_mm; }\n"
                "__attribute__((always_inline)) void ebpfos_function_output(u64 token, u64 value) {}")
            if not source:
                probe = probe.replace(
                    "SEC(\"raw_tracepoint\") int step_entry", declaration +
                    "SEC(\"raw_tracepoint\") int step_entry")
            probe = probe.replace("set_dumpable(private_mm, 1);" if source else "retry();",
                "u64 source_args[12];\n"
                "\tsource_args[1] = 1; source_args[11] = 0;\n"
                "\tebpfos_function_entry(source_args);")
        (work / "probe.c").write_text(probe)
        run("clang", "-target", "bpf", "-O1", "-g", "-fshort-wchar", "-emit-llvm", "-c",
            work / "probe.c", "-o", work / "probe.bc")
        if source or generated_entry:
            inputs = [work / "probe.bc"] + ([source] if source else [])
            if generated_entry:
                source_ir = subprocess.check_output(
                    ["llvm-dis", "-o", "-", str(source or work / "probe.bc")], text=True)
                entry = build_entry(source_ir, "set_dumpable" if source else "retry", "void",
                                    ["struct mm_struct *", "u32"] if source else [])
                # This helper entry is inlined into the existing route fixture
                # after checkpointing; it is not a second attachable provider.
                entry = entry.replace('section "raw_tracepoint/ebpfos_function"',
                    'alwaysinline section "raw_tracepoint/ebpfos_function"')
                (work / "entry.ll").write_text(entry)
                inputs.append(work / "entry.ll")
            run("llvm-link", *inputs, "-o", work / "linked.bc")
            if generated_entry:
                # Put argument binding in the actual provider entry. A yield
                # must skip that entry's entire completion postlude.
                run("opt", "-passes=internalize,always-inline,verify",
                    "-internalize-public-api-list=step_entry,step_license,stats,private_mm,completions," + root_name,
                    work / "linked.bc",
                    "-o", work / "bound.bc")
                shutil.copy(work / "bound.bc", work / "linked.bc")
            shutil.copy(work / "linked.bc", work / "probe.bc")
        if control:
            run("llvm-dis", work / "probe.bc", "-o", ir)
        else:
            checkpoint_entry(work / "probe.bc", work / "pass.so",
                             root_name,
                             work / "stepped.bc")
            run("llvm-dis", work / "stepped.bc", "-o", ir)
        if not control and "step.yield:" not in ir.read_text():
            raise RuntimeError("fixture was not checkpointed")
        # Match the cut cohort's source-root inlining: call-site map pointer
        # facts must reach the body rather than a nullable global-function ABI.
        run("opt", "-load-pass-plugin=" + str(work / "inline.so"),
            "-passes=p-entry-inline,always-inline,verify", ir,
            "-o", work / "inlined.bc", env=dict(os.environ,
            P_ROOT_TARGET=root_name))
        run("opt", "-passes=internalize,globaldce,verify",
            "-internalize-public-api-list=step_entry,step_license,stats,private_mm,completions",
            work / "inlined.bc", "-o", work / "local.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=asm",
            work / "local.bc", "-o", work / "probe.s")
        # Use the census's existing LLVM 18 ALU32 move spelling repair.
        canonicalize_bpf_assembly(work / "probe.s")
        run("llvm-mc", "-triple=bpf", "-mcpu=v3", "-filetype=obj",
            work / "probe.s", "-o", out / "probe.o")
        if ir.stat().st_size < 1024 * 1024:
            shutil.copy(ir, out / "stepped.ll")
        stage = work / "root"
        (stage / "bin").mkdir(parents=True)
        (stage / "opt").mkdir()
        (stage / "dev").mkdir()
        (stage / "sys").mkdir()
        (stage / "proc").mkdir()
        runner = (ROOT / "tests/component-function-route/runner.c").read_text()
        check = r'''
        {
                uint64_t state[2];
                uint32_t key = 0;
                struct bpf_map *bss = bpf_object__find_map_by_name(obj, "function.data");
                if (!bss || bpf_map_lookup_elem(bpf_map__fd(bss), &key, state))
                        return fail("step counters");
                printf("LOOP_STEP_COUNTS entries=%llu calls=%llu progress=%llu\n",
                       (unsigned long long)state[0],
                       (unsigned long long)route.component_calls,
                       (unsigned long long)state[1]);
                if (state[0] != 3 * route.component_calls || state[1] != 128)
                        return fail("three same-call bounded steps");
        }
'''
        if control:
            check = check.replace("3 * route.component_calls", "route.component_calls")
        if source:
            check = check.replace("state[0] != 3 * route.component_calls || state[1] != 128",
                                  "state[0] < route.component_calls")
            check += r'''
        {
                uint64_t mm[512];
                uint32_t key = 0;
                struct bpf_map *memory = bpf_object__find_map_by_name(obj, "function.bss");
                /* mm.flags is at byte 1136 in this canonical source layout. */
                if (!memory || bpf_map__value_size(memory) != sizeof(mm) ||
                    bpf_map_lookup_elem(bpf_map__fd(memory), &key, mm))
                        return fail("source memory result");
                for (unsigned i = 0; i < 512; ++i)
                        if (mm[i] != (i == 142 ? 1U : 0U))
                                return fail("source set_dumpable result");
                puts("LOOP_STEP_SOURCE_PASS root=set_dumpable flags=1");
        }
'''
        if scalar_result:
            check += r'''
        {
                uint64_t completed;
                uint32_t key = 0;
                struct bpf_map *memory = bpf_object__find_map_by_name(obj, "function.bss");
                if (!memory || bpf_map__value_size(memory) != sizeof(completed) ||
                    bpf_map_lookup_elem(bpf_map__fd(memory), &key, &completed) ||
                    completed != route.component_calls)
                        return fail("yield ran the completion postlude");
                printf("LOOP_STEP_RESULT_PASS completed=%llu\n",
                       (unsigned long long)completed);
        }
'''
        anchor = '\tprintf("FUNCTION_ROUTE_PASS compiled='
        if runner.count(anchor) != 1:
            raise RuntimeError("route runner result anchor changed")
        runner = runner.replace("#include <bpf/libbpf.h>",
                                "#include <bpf/libbpf.h>\n#include <bpf/bpf.h>")
        # Fixture data is read with lookup_elem, so no writable userspace
        # mapping should survive when the component acquires its map lease.
        runner = runner.replace("bpf_object__for_each_map(map, obj) {",
            "bpf_object__for_each_map(map, obj) {\n"
            "\t\tif (bpf_map__set_map_flags(map,\n"
            "\t\t\t\tbpf_map__map_flags(map) & ~BPF_F_MMAPABLE)) {\n"
            "\t\t\treturn fail(\"private fixture map\");\n\t\t}")
        runner = runner.replace(anchor, check + anchor)
        runner = runner.replace("uint64_t fallback_before;",
                                "uint64_t fallback_before;\n\tint map_fds[16];")
        runner = runner.replace("seal.prog_fd = bpf_program__fd(prog);",
            "seal.prog_fd = bpf_program__fd(prog);\n"
            "\tbpf_object__for_each_map(map, obj) {\n"
            "\t\tif (seal.map_count == 16) return fail(\"fixture maps\");\n"
            "\t\tmap_fds[seal.map_count++] = bpf_map__fd(map);\n\t}\n"
            "\tseal.map_fds = (uintptr_t)map_fds;")
        (work / "runner.c").write_text(runner)
        run("cc", "-O2", "-Wall", "-Wextra", "-Werror", "-D__EXPORTED_HEADERS__",
            "-I" + str(ROOT / "kernel/tools/lib"),
            "-I" + str(ROOT / "kernel/include/uapi"), work / "runner.c",
            "-o", stage / "bin/runner",
            "/workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a",
            "-lelf", "-lz", "-lzstd")
        run("cc", "-O2", "-static",
            ROOT / "tests/component-call-execution/guest-debug-exit.c",
            "-o", stage / "bin/guest-debug-exit")
        shutil.copy("/usr/bin/busybox", stage / "bin/busybox")
        (stage / "bin/sh").symlink_to("busybox")
        shutil.copy(out / "probe.o", stage / "opt/function.o")
        (stage / "hello").write_text("hello from the initramfs\n")
        for line in subprocess.check_output(["ldd", stage / "bin/runner"], text=True).splitlines():
            tokens = line.split()
            paths = [token for token in tokens if token.startswith("/")]
            if paths:
                library = Path(paths[0])
                destination = stage / library.relative_to("/")
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(library, destination)
        (stage / "init").write_text(
            "#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n"
            "/bin/busybox mount -t sysfs sysfs /sys\n"
            "/bin/busybox mount -t proc proc /proc\n"
            "/bin/runner\nstatus=$?\n/bin/guest-debug-exit $status\n"
            "/bin/busybox poweroff -f\n")
        (stage / "init").chmod(0o755)
        with (work / "initramfs.cpio").open("wb") as archive:
            names = subprocess.check_output(["find", ".", "-print0"], cwd=stage)
            subprocess.run(["cpio", "--null", "-o", "--format=newc", "--quiet"],
                           input=names, cwd=stage, stdout=archive, check=True)
        (out / "kernel-image.sha256").write_text(subprocess.check_output(
            ["sha256sum", image], text=True))
        with (out / "console.log").open("w") as log:
            guest = subprocess.Popen([
                "qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "4",
                "-m", "2048M", "-device", "isa-debug-exit,iobase=0xf4,iosize=0x01",
                "-kernel", str(image), "-initrd", str(work / "initramfs.cpio"),
                "-append", "console=ttyS0 panic=-1 init=/init", "-nographic", "-no-reboot"],
                stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 180
                while guest.poll() is None and time.monotonic() < deadline:
                    text = (out / "console.log").read_text(errors="replace")
                    if "FUNCTION_ROUTE_PASS" in text or "FUNCTION_ROUTE_FAIL" in text:
                        break
                    time.sleep(0.2)
            finally:
                if guest.poll() is None:
                    guest.terminate()
                guest.wait(timeout=10)
        (out / "qemu-exit-code.txt").write_text(str(guest.returncode) + "\n")
        text = (out / "console.log").read_text(errors="replace")
        scope_error = ("BPF_EXIT instruction in main prog cannot be used "
                       "inside bpf_preempt_disable-ed region")
        if scope_root and not control and scope_error in text:
            print("LOOP_STEPS_SCOPE_REJECTED", out)
        elif control and "infinite loop detected" in text:
            print("LOOP_STEPS_CONTROL_REJECTED", out)
        elif "FUNCTION_ROUTE_PASS" not in text:
            raise RuntimeError("KVM route failed; see " + str(out / "console.log"))
        else:
            print("LOOP_STEPS_KVM_PASS", out)


if __name__ == "__main__":
    main()
