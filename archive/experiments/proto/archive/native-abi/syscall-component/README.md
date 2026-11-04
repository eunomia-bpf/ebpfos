# A compiled component in a system-call path

Question: what does entry into a compiled component cost, and what context
must the verifier know?

Setup: a test-only module implements a device `ioctl`. Its native carrier
calls either native arithmetic or a Clang 18 BPF component loaded by libbpf and
admitted by the test image's Linux verifier. The BPF program computes
`((length * 33) ^ 7) & 0x7fffffff`. A real `sk_buff` carries the request scalar
in `len`, matching the socket-filter verifier's context-access conversion.
Four-vCPU KVM, caller pinned to guest CPU 0, 11 batches of 20,000 calls.
The module is built with GCC 13.3 to match the existing image.

Result: five BPF instructions, 40 JIT bytes, zero mismatches over 4,096 inputs.
Out-of-context access and dereferencing a context scalar both fail admission
with `EACCES`. Kernel-local median invocation cost was 2.449 ns for the native
function and 12.239 ns for `bpf_prog_run` plus the JIT function: **9.790 ns
additional**, including the native test dispatcher's accounting and indirect
call. End-to-end medians were 625.725 ns native and 324.689 ns compiled; their
negative difference is dominated by shared-host scheduling, not a speedup.
Raw minimum/maximum values and all batches are retained.

What it teaches: entry must supply the *actual object representation* the
verifier expects. Passing a layout-compatible-looking request struct would
be wrong after context loads are converted to `sk_buff` offsets. This small
scalar interface works; task registers, user-memory authority and sleepable
syscalls remain separate questions. Only this device operation is compiled;
Linux's hardware entry, generic ioctl path and test carrier remain native.
This is an isolated prototype, not a product coexistence mechanism.

The first probe used small literal ioctl numbers: command 2 collided with
`FIGETBSZ`, and generic VFS handling tried to write through the integer
argument (`EFAULT`). Private `_IO(0xf5, ...)` commands fix the experiment.

Raw: `results/px3-syscall-20261010-07/` (`linux-console.log.gz`,
`guest-logs.tar.gz` with full verifier logs, `build.log.gz`, `summary.json`).
Failed setups are compressed under `results/px3-syscall-20261010-01/` through
`-06/`; `-06` executed successfully but its report missed info-level console
messages. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
It is the existing development image, not the canonical image.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/syscall-component/run.py --out
results/px3-syscall-<unique-run>`; optional `--kernel` requires matching module
build files and an image with modules, networking and BPF enabled.
