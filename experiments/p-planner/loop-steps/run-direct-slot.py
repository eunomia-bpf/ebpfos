#!/usr/bin/env python3
"""Build fixed C fixtures through p-loop-steps and test L1 re-entry in KVM."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def run(*args, **kwargs):
    subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def boot_guest(work, out, build, marker):
    stage = work / "root"
    shutil.copy("/usr/bin/busybox", stage / "bin/busybox")
    for line in subprocess.check_output(["ldd", stage / "bin/runner"], text=True).splitlines():
        libraries = [part for part in line.split() if part.startswith("/")]
        if libraries:
            library = Path(libraries[0])
            destination = stage / library.relative_to("/")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(library, destination)
    (stage / "init").write_text(
        "#!/bin/busybox sh\n/bin/busybox mount -t devtmpfs devtmpfs /dev\n"
        "/bin/busybox mount -t sysfs sysfs /sys\n/bin/busybox mount -t proc proc /proc\n"
        "/bin/runner\necho P_DIRECT_STEP_GUEST_EXIT status=$?\n/bin/busybox poweroff -f\n")
    (stage / "init").chmod(0o755)
    with (work / "initramfs.cpio").open("wb") as archive:
        names = subprocess.check_output(["find", ".", "-print0"], cwd=stage)
        subprocess.run(["cpio", "--null", "-o", "--format=newc", "--quiet"],
                       input=names, cwd=stage, stdout=archive, check=True)
    image = build / "arch/x86/boot/bzImage"
    shutil.copy(build / ".config", out / "kernel.config")
    (out / "image.sha256").write_text(subprocess.check_output(["sha256sum", image], text=True))
    (out / "compiler.txt").write_text(subprocess.check_output(["clang", "--version"], text=True))
    (out / "kernel-head.txt").write_text(subprocess.check_output(
        ["git", "-C", ROOT / "kernel", "rev-parse", "HEAD"], text=True))
    (out / "kernel-working.diff").write_bytes(subprocess.check_output(
        ["git", "-C", ROOT / "kernel", "diff"]))
    with (out / "console.log").open("w") as log:
        guest = subprocess.Popen([
            "qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "4", "-m", "2048M",
            "-kernel", str(image), "-initrd", str(work / "initramfs.cpio"),
            "-append", "console=ttyS0 panic=-1 kunit.enable=0", "-nographic", "-no-reboot"],
            stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 120
        try:
            while guest.poll() is None and time.monotonic() < deadline:
                text = (out / "console.log").read_text(errors="replace")
                if "P_DIRECT_STEP_GUEST_EXIT" in text:
                    break
                time.sleep(1)
        finally:
            if guest.poll() is None:
                guest.terminate()
            guest.wait(timeout=10)
        (out / "qemu-exit.txt").write_text(str(guest.returncode) + "\n")
    text = (out / "console.log").read_text(errors="replace")
    if marker not in text or "P_DIRECT_STEP_GUEST_EXIT status=0" not in text:
        raise RuntimeError(f"direct-slot KVM failed: {out}/console.log")
    print(next(line for line in text.splitlines() if line.startswith(marker)))


def main():
    build, out = (Path(arg).resolve() for arg in sys.argv[1:3])
    reuse_image = "--reuse-image" in sys.argv[3:]
    iterators = "--iterators" in sys.argv[3:]
    snapshots = "--snapshots" in sys.argv[3:]
    multiple = "--multiple-iterators" in sys.argv[3:]
    early = "--early-exits" in sys.argv[3:]
    pointers = "--pointers" in sys.argv[3:]
    derived = "--derived-bounds" in sys.argv[3:]
    if iterators and snapshots:
        raise ValueError("snapshot fixture exercises resumable steps, not iterators")
    if multiple and not iterators:
        raise ValueError("multiple iterator fixture requires --iterators")
    if early and (not iterators or multiple):
        raise ValueError("early-exit fixture requires --iterators and one source loop")
    if pointers and (iterators or snapshots):
        raise ValueError("pointer fixture uses resumable offsets")
    if derived and (iterators or snapshots or pointers):
        raise ValueError("derived bound fixture uses resumable steps")
    options = ["-DP_BOUNDED_ITERATOR"] if iterators else []
    if multiple:
        options.append("-DP_MULTIPLE_ITERATORS")
    if early:
        options.append("-DP_EARLY_ITERATOR")
    if snapshots:
        options.append("-DP_LOOP_SNAPSHOT")
    if pointers:
        options.append("-DP_POINTER_STEP")
    if derived:
        options.append("-DP_DERIVED_BOUND")
    out.mkdir(parents=True, exist_ok=True)
    work = ROOT / ".build/p-loop-direct-slot"
    stage = work / "root"
    for name in ("bin", "dev", "proc", "sys"):
        (stage / name).mkdir(parents=True, exist_ok=True)
    # One reused kernel build, no image copied into results or another variant.
    shutil.copy(HERE / "direct-slot-kernel.c", work / "direct-slot-kernel.c")
    (work / "Makefile").write_text(
        "obj-y := direct-slot-kernel.o\n" + f"ccflags-y := -I{HERE}\n")
    if not reuse_image:
        with (out / "fixture-build.log").open("w") as log:
            run("make", "-C", ROOT / "kernel", f"O={build}", "LLVM=1",
                f"M={work}", "direct-slot-kernel.o", stdout=log, stderr=subprocess.STDOUT)
        with (out / "image-build.log").open("w") as log:
            run("make", "-C", ROOT / "kernel", f"O={build}", "LLVM=1", "-j3",
                f"KBUILD_VMLINUX_OBJS=built-in.a lib/lib.a arch/x86/lib/lib.a {work}/direct-slot-kernel.o",
                "bzImage", stdout=log, stderr=subprocess.STDOUT)
    flags = subprocess.check_output(
        ["llvm-config", "--cxxflags", "--ldflags", "--libs", "core", "passes", "analysis"],
        text=True).split()
    run("clang++", "-fPIC", "-shared", ROOT / "tools/componentizer/plan/loop_steps.cpp",
        "-o", work / "loops.so", *flags, "-Wl,-z,defs")
    for name, extra in (("parent", []), ("child", ["-DP_STEP_CHILD_BODY"])):
        run("clang", "-target", "bpf", "-I/usr/include/x86_64-linux-gnu",
            "-O1", "-g", "-emit-llvm", "-c", *extra, *options,
            HERE / "direct-slot.bpf.c", "-o", work / f"{name}.bc")
        # The derived-count control uses exactly the parent source loop;
        # other fixtures retain the original memory-driven child control.
        if name == ("parent" if derived else "child"):
            run("opt", "-passes=forceattrs,always-inline,internalize,globaldce,verify",
                "-force-remove-attribute=retry:noinline", "-force-attribute=retry:alwaysinline",
                "-internalize-public-api-list=step_entry,step_license,counts",
                work / f"{name}.bc", "-o", work / "original.bc")
            run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
                work / "original.bc", "-o", stage / "original.o")
        run("opt", f"-load-pass-plugin={work}/loops.so",
            "-passes=function(loop-simplify,lcssa),p-loop-iterators,p-loop-steps,verify" if iterators else "-passes=p-loop-steps,verify",
            work / f"{name}.bc", "-o", work / f"{name}-stepped.bc",
            env=dict(os.environ, P_LOOP_ROOT="retry"))
        run("opt", "-passes=forceattrs,always-inline,internalize,globaldce,verify",
            "-force-remove-attribute=retry:noinline", "-force-attribute=retry:alwaysinline",
            "-internalize-public-api-list=step_entry,step_license,counts",
            work / f"{name}-stepped.bc", "-o", work / f"{name}-final.bc")
        run("llc", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
            work / f"{name}-final.bc", "-o", stage / f"{name}.o")
        for command, filename in (("llvm-dis", f"{name}-stepped.ll"),
                                  ("llvm-objdump", f"{name}.disassembly.txt")):
            if command == "llvm-dis":
                run(command, work / f"{name}-stepped.bc", "-o", out / filename)
            else:
                with (out / filename).open("w") as log:
                    run(command, "-dr", stage / f"{name}.o", stdout=log)
        shutil.copy(stage / f"{name}.o", out / f"{name}.o")
    run("cc", "-O2", "-Wall", "-Wextra", "-Werror", "-D__EXPORTED_HEADERS__",
        f"-I{ROOT}/kernel/tools/lib", f"-I{ROOT}/kernel/include/uapi",
        *options, HERE / "direct-slot-runner.c", "-o", stage / "bin/runner",
        "/workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a", "-lelf", "-lz", "-lzstd")
    boot_guest(work, out, build, "P_LOOP_ITERATORS_PASS" if iterators else "P_DIRECT_STEP_PASS")


if __name__ == "__main__":
    main()
