#!/usr/bin/env python3
"""Orchestrate a BTF migration prerequisite; generate no product code here."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def compare(native, bpf, round_trip=False, reorder=False, nonzero_default=False,widen=False,remove=False):
    """Match every return and full post-state, including the independent check."""
    def rows(output):
        return [line.strip() for line in output.splitlines()
                if line.startswith(("CASE ", "STATE "))]
    expected = rows(native)
    if expected != rows(bpf):
        raise ValueError("native/BPF return or post-state differs")
    cases, states = {}, {}
    for line in expected:
        row = line.split()
        kind, function, seed = row[:3]
        if function != "0" or not 0 <= int(seed) < 768:
            raise ValueError("unexpected fixture input")
        table = cases if kind == "CASE" else states
        if int(seed) in table:
            raise ValueError("duplicate fixture input")
        if kind == "CASE":
            if len(row) != 4:
                raise ValueError("incomplete return")
            table[int(seed)] = int(row[3])
        else:
            if len(row) != 43 or any(len(word) != 16 for word in row[3:]):
                raise ValueError("incomplete post-state")
            table[int(seed)] = [int(word, 16) for word in row[3:]]
    if set(cases) != set(range(768)) or set(states) != set(cases):
        raise ValueError("missing fixture input")
    for seed, state in states.items():
        mode = seed % 12
        result = 0xffffffea if 1 <= mode <= 7 and (not reorder or seed>=384) else 0
        if widen:
            result=0xffffffea if seed>=384 and (1<=mode<=7 or (seed//12)%4>=2) else 0
        if remove:result=0xffffffea if seed>=384 and 1<=mode<=7 else 0
        mode_word, result_word, differences_word = (30, 35, 36) if round_trip else (24, 29, 30)
        if (state[mode_word] != mode or state[result_word] != result or state[differences_word] or
                (round_trip and (state[37] or state[38])) or
                cases[seed] != result):
            raise ValueError("independent retained-field/default/guard check failed")
        if remove:
            def original(byte):return ((seed*37+byte*13)^(seed>>3))&255
            phase=seed//384
            target={5:96,6:97,7:95,8:100,9:88,10:101,11:87}.get(mode,16)
            data=bytearray(original(byte) for byte in range(240))
            retained=bytes(original(16+i)^(((0x5a+seed+i*3)&255) if phase else 0) for i in range(4))
            data[96:100]=retained
            positions=[16,96,8,4]
            if phase:
                positions=[96,target,3 if mode==1 else 4,7 if mode==2 else 8]
                if not result:data[target:target+8]=retained+(0xa1b2c3d4).to_bytes(4,'little')
            actual=b''.join(word.to_bytes(8,'little') for word in state[:30])
            if actual!=data or state[31:35]!=positions or state[39]!=phase:
                raise ValueError('independent removed-field/current-state/recreated-default/guard check failed')
        elif widen:
            def original(byte):return ((seed*37+byte*13)^(seed>>3))&255
            phase=seed//384
            target={5:96,6:97,7:95,8:112,9:88,10:113,11:87}.get(mode,16)
            expected_bytes=bytearray(original(byte) for byte in range(240))
            t=int.from_bytes(expected_bytes[16:20],'little')
            v=int.from_bytes(expected_bytes[20:24],'little')
            if phase:
                t^=(0x5a000000+seed*17)&0xffffffff
                v^=(0xa7000000+seed*31)&0xffffffff
                kind=(seed//12)%4
                if kind==1:t,v=0,0xffffffff
                if kind==2:t|=1<<40
                if kind==3:v|=1<<40
            expected_bytes[96:112]=t.to_bytes(8,'little')+v.to_bytes(8,'little')
            positions=[16,96,8,16]
            if phase:
                positions=[96,target,15 if mode==1 else 16,7 if mode==2 else 8]
                if not result:
                    expected_bytes[target:target+8]=t.to_bytes(4,'little')+v.to_bytes(4,'little')
            actual_bytes=b''.join(word.to_bytes(8,'little') for word in state[:30])
            if actual_bytes!=expected_bytes or state[31:35]!=positions or state[39]!=phase:
                raise ValueError('independent integer-widen/current-range/guard check failed')
        elif reorder:
            def original(byte): return ((seed*37+byte*13)^(seed>>3)) & 255
            def current(byte): return original(16+(byte^4))^((0x5a+seed+byte*3)&255)
            phase=seed//384
            target = {5:96,6:97,7:95,8:104,9:88,10:105,11:87}.get(mode,16)
            expected_bytes = bytearray(original(byte) for byte in range(240))
            if not phase:
                expected_bytes[96:104]=bytes(original(16+(byte^4)) for byte in range(8))
                positions=[16,96,8,8]
            else:
                expected_bytes[96:104] = bytes(current(byte) for byte in range(8))
                if not result:
                    expected_bytes[target:target+8] = bytes(current(byte^4) for byte in range(8))
                positions=[96,target,7 if mode==1 else 8,7 if mode==2 else 8]
            actual_bytes = b''.join(word.to_bytes(8,'little') for word in state[:30])
            if actual_bytes != expected_bytes or state[31:35]!=positions or state[39]!=phase:
                raise ValueError("independent reordered retained-field/guard check failed")
        else:
            def original(byte): return ((seed*37+byte*13)^(seed>>3)) & 255
            count=240 if round_trip else 192
            expected_bytes=bytearray(original(byte) for byte in range(count))
            if round_trip:
                current=lambda byte: original(16+byte)^((0x5a+seed+byte*3)&255)
                target={5:96,6:104,7:88,8:168,9:32,10:169,11:31}.get(mode,16)
                expected_bytes[96:160]=bytes(current(byte) for byte in range(64))
                expected_bytes[160:168]=bytes((0xa7+seed+byte*7)&255 for byte in range(160,168))
                if not result: expected_bytes[target:target+64]=bytes(current(byte) for byte in range(64))
                positions=[96,target,71 if mode==1 else 72,63 if mode==2 else 64]
            else:
                target={5:16,6:24,7:8,8:80,9:16,10:81,11:16}.get(mode,96)
                source={9:88,11:89}.get(mode,16)
                if not result:
                    expected_bytes[target:target+64]=bytes(original(source+byte) for byte in range(64))
                    value=0xfedcba9876543210 if nonzero_default else 0
                    expected_bytes[target+64:target+72]=value.to_bytes(8,'little')
                positions=[source,target,63 if mode==1 else 64,71 if mode==2 else 72]
            data_words=count//8
            actual_bytes=b''.join(word.to_bytes(8,'little') for word in state[:data_words])
            metadata=31 if round_trip else 25
            if actual_bytes!=expected_bytes or state[metadata:metadata+4]!=positions:
                raise ValueError("independent retained-field/default/guard byte check failed")
    summary = {"paired_cases": 768, "post_state_words": 40, "differences": 0,
        "successful_projections" if round_trip else "successful_migrations": 320,
        "invalid_input_cases": 448}
    if round_trip: summary["forward_migrations_then_retained_state_changes"] = 768
    if round_trip and not reorder: summary["forward_full_allocation_checks_before_mutation"] = 768
    if nonzero_default: summary["declared_integer_default"]="18364758544493064720"
    if reorder:
        summary.update(pure_reorder_full_forward_checks=384,
            forward_migrations_then_retained_state_changes=384,
            successful_projections=160,invalid_input_cases=224)
    if widen:
        summary.update(full_forward_widen_checks=384,
            forward_migrations_then_retained_state_changes=384,
            successful_projections=80,invalid_input_cases=304,
            invalid_extent_null_overlap_cases=224,
            nonrepresentable_current_value_cases_without_target_writes=80,
            declared_field_widens={'t':'unsigned32->unsigned64','v':'unsigned32->unsigned64'})
        summary.pop('forward_full_allocation_checks_before_mutation',None)
    if remove:
        summary.update(full_forward_remove_checks=384,
            forward_migrations_then_retained_state_changes=384,
            successful_projections=160,invalid_input_cases=224,
            declared_removal_fields=['v'],declared_reverse_field_defaults={'v':'2712847316'})
        summary.pop('forward_full_allocation_checks_before_mutation',None)
    return summary


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--canonical", type=Path, required=True)
    parser.add_argument("--test-image", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--build", type=Path, default=ROOT / ".build/m2-migration-closure")
    parser.add_argument("--guest-memory", default="3072")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--round-trip", action="store_true",
        help="Test retained-field reverse projection after current-state changes; no switching")
    mode.add_argument("--reorder", action="store_true",
        help="Test a pure retained-field reorder of canonical minmax_sample, forward and back")
    mode.add_argument("--rename", action="store_true",
        help="Test explicitly renamed and reordered canonical minmax_sample fields, forward and back")
    mode.add_argument('--widen',action='store_true',
        help='Test declared unsigned integer widening and representability-checked current-state reverse')
    mode.add_argument('--remove',action='store_true',
        help='Test declared integer removal and reverse recreation with a declared default')
    parser.add_argument("--nonzero-default",action="store_true",
        help="Declare an added unsigned 64-bit default with distinct nonzero bytes")
    args = parser.parse_args()
    if args.rename: args.reorder = True
    if args.reorder or args.widen or args.remove: args.round_trip = True
    if (args.reorder or args.widen or args.remove) and args.nonzero_default: parser.error("fixture has no added field")
    canonical, image, run, build = (value.resolve() for value in
        (args.canonical, args.test_image, args.out, args.build))
    run.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    library = canonical / "libbpf-current-cc0b.a"
    commands = []

    def command(label, argv):
        argv = [str(value) for value in argv]
        commands.append({"label": label, "argv": argv})
        (run / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        with (run / (label + ".log")).open("w") as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)

    def flags(*values):
        return subprocess.check_output(["llvm-config-18", *values], text=True).split()

    includes = ["-I", ROOT / "kernel/tools/lib", "-I", ROOT / "kernel/tools/include"]
    migration = ROOT / "tools/componentizer/migrate"
    command("build-generator", ["clang++-18", "-O2", *flags("--cxxflags"), "-std=c++17",
        *includes, ROOT / "tools/ownership/btf_model.cpp", migration / "version_pass.cpp",
        *flags("--ldflags", "--system-libs", "--libs", "core", "passes", "bitwriter", "support"),
        library, "-lelf", "-lz", "-lzstd", "-o", build / "version-pass"])
    scalar=args.reorder or args.widen or args.remove
    schema = HERE / 'remove_btf_field.cpp' if args.remove else HERE / 'widen_btf_fields.cpp' if args.widen else HERE / "reorder_btf_fields.cpp" if args.reorder else migration / "add_btf_field.c"
    command("build-btf-addition", ["clang++-18" if scalar else "cc", "-O2", *includes, schema,
        library, "-lelf", "-lz", "-lzstd", "-o", build / "add-btf-field"])
    command("build-graph-reader", ["clang++-18", "-O2", *flags("--cxxflags"), "-std=c++17",
        ROOT / "tools/componentizer/idioms/inlined_bodies.cpp",
        *flags("--ldflags", "--system-libs", "--libs", "core", "irreader"),
        "-o", build / "closure-graph"])
    source_type = "minmax_sample" if scalar else "chacha_state"
    target_type = source_type + "_migration_pilot"
    command("new-layout", [build / "add-btf-field", canonical / "vmlinux.btf",
        source_type, target_type, *(['v'] if args.remove else []), *([] if scalar else ["migration_epoch", "8"]), build / "new.btf",
        *(["t=ticks", "v=value"] if args.rename else [])])
    # Read pointer ABI from the native generator ELF, not the replaced source ELF.
    # Field identities/layouts come exclusively from saved canonical raw BTF.
    command("generate-migration", [build / "version-pass", "--old-btf", canonical / "vmlinux.btf",
        "--new-btf", build / "new.btf", "--old-type", source_type, "--new-type",
        target_type, "--elf", build / "version-pass", "--out",
        build / "layout.h", "--llvm-out", build / "migration.bc",
        *(["--reverse-llvm-out", build / "reverse.bc"] if args.round_trip else []),
        *(["--observe-field", "t"] if scalar else []),
        *(['--field-widen','t','--field-widen','v'] if args.widen else []),
        *(['--field-remove','v','--reverse-field-default','v=2712847316'] if args.remove else []),
        *(["--field-rename", "t=ticks", "--field-rename", "v=value"] if args.rename else []),
        *(["--field-default", "migration_epoch=18364758544493064720"] if args.nonzero_default else [])])
    command("generated-closure-graph", [build / "closure-graph", "--graph", build / "migration.bc"])
    if args.round_trip:
        command("generated-reverse-graph", [build / "closure-graph", "--graph", build / "reverse.bc"])
    fixture = HERE / ('migration_remove_driver.c' if args.remove else 'migration_widen_driver.c' if args.widen else "migration_reorder_driver.c" if args.reorder else
                      "migration_round_trip_driver.c" if args.round_trip else "migration_closure_driver.c")
    command("compile-driver", ["clang-18", "-target", "bpf", "-O2", "-g", "-emit-llvm",
        "-c", "-I", build, *(["-DNONZERO_DEFAULT"] if args.nonzero_default else []),
        fixture, "-o", build / "driver.bc"])
    command("link-driver", ["llvm-link-18", build / "driver.bc", build / "migration.bc",
        *([build / "reverse.bc"] if args.round_trip else []),
        "-o", build / "linked.bc"])
    command("optimize", ["opt-18", "-passes=internalize,globaldce,default<O2>,verify",
        "-internalize-public-api-list=migration_closure_driver,closure_license",
        build / "linked.bc", "-o", build / "final.bc"])
    command("closure-graph", [build / "closure-graph", "--graph", build / "final.bc"])
    # This prerequisite has one fully inlined test entry. A missing/foreign
    # callee would invalidate its closed-program admission claim.
    graphs = [("generated-closure-graph", "gm_migrate_generated"),
              ("closure-graph", "migration_closure_driver")]
    if args.round_trip: graphs.append(("generated-reverse-graph", "gm_migrate_reverse_generated"))
    for label, entry in graphs:
        graph = (run / (label + ".log")).read_text().splitlines()
        if graph != ["caller\tcallee\tkind", entry + "\t\tdefinition"]:
            raise RuntimeError("migration prerequisite has an unexpected callee")
    command("emit-bpf", ["llc-18", "-mtriple=bpf", "-mcpu=v3", "-filetype=obj",
        build / "final.bc", "-o", build / "closure.o"])
    command("disassembly", ["llvm-objdump-18", "-dr", build / "closure.o"])
    command("native-migration", ["clang-18", "-O2", "-c", build / "migration.bc",
        "-o", build / "native-migration.o"])
    if args.round_trip:
        command("native-reverse", ["clang-18", "-O2", "-c", build / "reverse.bc",
            "-o", build / "native-reverse.o"])
    command("native-fixture", ["clang-18", "-O2", "-static", "-DNATIVE_ORACLE", "-I", build,
        *(["-DNONZERO_DEFAULT"] if args.nonzero_default else []),
        fixture, build / "native-migration.o", *([build / "native-reverse.o"] if args.round_trip else []),
        "-o", build / "oracle"])
    command("build-runner", ["cc", "-O2", "-static", *includes,
        ROOT / "experiments/v-verifier/list_closure_runner.c", library,
        "-lelf", "-lz", "-lzstd", "-o", build / "runner"])
    command("build-loader", ["cc", "-O2", "-static", *includes, HERE / "closure-load.c",
        library, "-lelf", "-lz", "-lzstd", "-o", build / "loader"])
    command("compiler", ["clang-18", "--version"])
    command("revision", ["git", "rev-parse", "HEAD"])
    identities = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in
        (canonical / "vmlinux.btf", canonical / "kernel.config", canonical / "image.bzImage",
         image, library, build / "version-pass", ROOT / "kernel/kernel/bpf/verifier.c")}
    (run / "inputs.json").write_text(json.dumps(identities, indent=2) + "\n")
    for path in (fixture, Path(__file__), migration / "version_pass.cpp", schema,
                 ROOT / "tools/ownership/btf_model.cpp", ROOT / "tools/ownership/btf_model.h",
                 ROOT / "tools/componentizer/idioms/inlined_bodies.cpp",
                 ROOT / "experiments/v-verifier/list_closure_runner.c", HERE / "closure-load.c"):
        shutil.copy2(path, run / path.name)
    artifacts = ["layout.h", "migration.bc", "driver.bc", "final.bc", "closure.o", "oracle", "runner", "loader", "new.btf"]
    if args.round_trip: artifacts.append("reverse.bc")
    for name in artifacts:
        shutil.copy2(build / name, run / name)
    (run / "layout-plan.json").write_text((run / "generate-migration.log").read_text())

    def guest(mode):
        fs = build / "rootfs"
        if fs.exists(): shutil.rmtree(fs)
        for name in ("bin", "dev", "proc", "sys"): (fs / name).mkdir(parents=True, exist_ok=True)
        shutil.copy2("/bin/busybox", fs / "bin/busybox")
        executable = {"native": "oracle", "bpf": "runner", "canonical": "loader"}[mode]
        shutil.copy2(build / executable, fs / "run")
        if mode != "native": shutil.copy2(build / "closure.o", fs / "closure.o")
        invocation = {"native": "/run", "bpf": "/run migration_closure_driver 768 0 --state",
                      "canonical": "/run /closure.o"}[mode]
        init = fs / "init"
        init.write_text("""#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo M2_CPUS=$(/bin/busybox nproc)
""" + invocation + """
status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_END
fi
echo M2_MIGRATION_RC=$status
while true; do /bin/busybox sleep 60; done
""")
        init.chmod(0o755)
        listing = subprocess.check_output(["find", ".", "-print0"], cwd=fs)
        cpio = subprocess.run(["cpio", "--null", "-o", "-H", "newc", "--quiet"], cwd=fs,
            input=listing, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout
        with (build / "initramfs.gz").open("wb") as archive:
            subprocess.run(["gzip", "-1"], input=cpio, stdout=archive, check=True)
        argv = ["qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "4", "-m",
            args.guest_memory, "-kernel", canonical / "image.bzImage" if mode == "canonical" else image,
            "-initrd", build / "initramfs.gz", "-append",
            "console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init", "-nographic", "-no-reboot"]
        commands.append({"label": mode + "-kvm", "argv": [str(value) for value in argv]})
        (run / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
        log_path = run / (mode + "-kvm.log")
        with log_path.open("w") as log:
            process = subprocess.Popen([str(value) for value in argv], stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 180
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    if "M2_MIGRATION_RC=" in log_path.read_text(): break
                    time.sleep(.2)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=10)
                    except subprocess.TimeoutExpired: process.kill(); process.wait()
        output = log_path.read_text()
        if "VERIFIER_BEGIN" in output and "VERIFIER_END" in output:
            encoded = output.split("VERIFIER_BEGIN", 1)[1].split("VERIFIER_END", 1)[0]
            (run / (mode + "-stock-verifier.log")).write_bytes(gzip.decompress(base64.b64decode(encoded)))
        successful = "M2_CPUS=4" in output and "M2_MIGRATION_RC=0" in output
        (run / (mode + "-status.json")).write_text(json.dumps({"successful": successful,
            "qemu_returncode": process.returncode, "marker_seen": "M2_MIGRATION_RC=" in output}, indent=2) + "\n")
        shutil.rmtree(fs)
        (build / "initramfs.gz").unlink()
        return output, successful

    native, native_ok = guest("native")
    canonical_output, canonical_ok = guest("canonical")
    bpf, bpf_ok = guest("bpf")
    summary = {"kind": "private-allocation BTF " + ('declared removal/current-state/recreated default' if args.remove else 'integer widening/current-state/partial reverse' if args.widen else "pure reorder/current-state/reverse" if args.reorder else "forward/current-state/reverse projection" if args.round_trip else "migration")
        + " prerequisite, not a component switch",
        "canonical_admission": canonical_ok and "LOAD_COMPLETE" in canonical_output,
        "testbed_admission_and_execution": bpf_ok and "CLOSURE_EXECUTED" in bpf,
        "kernel_headline_gain": 0, "switching_proofs": 0}
    if native_ok and canonical_ok and bpf_ok:
        summary.update(compare(native, bpf, args.round_trip, args.reorder,args.nonzero_default,args.widen,args.remove))
        if args.rename: summary["declared_field_renames"] = {"t": "ticks", "v": "value"}
    (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)
    if not native_ok or not summary["canonical_admission"] or not summary["testbed_admission_and_execution"]:
        raise SystemExit("migration prerequisite did not complete; raw failures retained")


if __name__ == "__main__": main()
