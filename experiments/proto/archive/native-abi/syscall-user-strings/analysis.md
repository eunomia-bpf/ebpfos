# Bounded user strings at syscall entry

Question: does a stock compiled user-string reader preserve native termination,
partial-copy and destination-tail behavior at a real system-call entry?

Setup: separate native and BPF Linux KVM guests, four vCPUs, controller pinned
to CPU 0. Each case arms one callback for its task and enters the actual
`gettid` syscall. The native tracepoint callback uses exported
`strncpy_from_user`, with the page-fault suppression and count/NUL adjustment
of `mm/maccess.c`'s unexported `strncpy_from_user_nofault` wrapper. The BPF raw
tracepoint component calls `bpf_probe_read_user_str`; a second component calls
fixed-length `bpf_probe_read_user` as a control. Each requests sixteen bytes
into a destination initialized to `0x55`.

Inputs: sixteen resident NUL positions, a resident unterminated buffer, NULL,
PROT_NONE, an unmapped page, every 1–15-byte readable prefix before an unmapped
page with and without a final NUL, and an untouched anonymous page reset with
MADV_DONTNEED. `mincore` samples that last page before and after the read.
The readable bytes are `0x61`, except for the controlled NUL. Object loading
finishes before creating the unmapped boundary, avoiding loader reuse of the
hole. No synthetic entry or direct invocation of JIT text.

Result: `results/px3-syscall-user-strings-20261010-01/` completes **153 cases**,
51 per reader, with zero unexpected failures.

| Input | Native / BPF string | BPF fixed-length |
|---|---|---|
| Resident NUL at index n, 0…15 | Return n+1; matching sixteen-byte buffers | Return 0; reads all sixteen source bytes |
| Sixteen resident non-NUL bytes | Return 16; replace destination byte 15 with NUL | Return 0; retains all sixteen non-NUL bytes |
| p readable bytes, last is NUL, p=1…15 | Return p; succeeds before the unmapped page | EFAULT; clear sixteen bytes |
| p readable non-NUL bytes, p=1…15 | EFAULT: native retains p bytes; BPF clears sixteen | EFAULT; clear sixteen bytes |
| NULL / PROT_NONE / unmapped | EFAULT: native destination unchanged; BPF clears sixteen | EFAULT; clear sixteen bytes |
| Untouched valid RW page | Same failure; remains nonresident | Same failure and residency |

The string readers have **32 successes / 19 failures** each; the fixed reader
has **17 / 34**. All successful native/BPF string buffers match. The fifteen
native crossing failures retain **120 copied bytes** in total; the string
helper removes those bytes, repeating the existing
[partial-prefix lesson](../../../../../archive/lessons/user-copy-partial-prefix.md).

Two observations answer the termination/tail question. A NUL at source index
15 and no source NUL within the requested sixteen bytes both return **16**
and produce the same string destination; the returned length alone cannot
distinguish them. Also, identical strings produce different full buffers at
**14 of 15** resident-versus-boundary comparisons. For `aaa\0`, the resident
reader zeroes bytes 4–7 and leaves bytes 8–15 at `0x55`; at a four-byte readable
prefix it leaves bytes 4–15 at `0x55`. Both native and compiled readers show
this difference. Word copying masks the rest of its NUL-containing word;
fault-driven byte copying stops at the NUL. Neither promises whole-buffer
zero padding. [Lesson](../../../../../archive/lessons/user-string-termination-and-tail.md).

Both components admit as **RAW_TRACEPOINT (17), 38 BPF instructions / 194
JIT bytes**, each processing 40 instructions with the unchanged 1,000,000
limit. Source user addresses remain scalars accepted by the helper contract;
the initialized destination is a sixteen-byte stack range. No type authority
is inferred from the address bits. No negative program or verifier change
is needed for this byte-effect comparison.

Scope: the native callback samples IRQs enabled, no interrupt context and
unchanged IRQ/preemption/RCU/page-fault state at all 51 boundaries. Compiled
context fields are placeholders, marked unmeasured and blank in the CSV.
Residency is sampled only for the three untouched-page observations. Logs
report 32 output bytes: the first sixteen characterize the copy; the BPF
compiler folds the remaining sentinel bytes to constants, so those extra
bytes are not an independent helper-overrun test. This is a native wrapper
oracle and stock-helper comparison, not compilation of Linux's string-copy
closure, a latency measurement, a concurrent-string snapshot, or a general
termination proof.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42,
build #63, 2026-10-03 23:25:12 UTC. Clang 18.1.3 O2/BPF v3 builds the
components and static C++ controller; GCC 13.3.0 builds the native module;
QEMU 8.2.2 uses KVM. This is the repository test image with stock verifier
semantics and budgets. No kernel/product edits, custom verifier/JIT,
canonical IR/BTF/image copies or whole-image batch.

Raw: the sole named run retains compressed console/kernel/verifier/build
logs, module, controller, objects, IR, disassembly and commands, about 2.4 MB.
This README analyzes that run. Neighboring [measurements.csv](measurements.csv)
commits **163 records / 28,732 bytes**, including every destination, status,
count, verdict, size, verifier work and measured context/residency field.
Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/syscall-user-strings/run.py --out results/<new-run>`.
