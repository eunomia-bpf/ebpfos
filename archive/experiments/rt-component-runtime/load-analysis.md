# Compiled loading and release of allocator programs

Compiled C now loads independent verified programs containing the selected
Linux `pcpu_block_update` component and closes their owned descriptors. In
separate native/eBPF KVM guests, eight loads and 128 original source calls
produce identical allocator state. Eight bad BTF descriptors and eight bad
userspace log addresses refuse; fourteen checks retain the previous program's
identity after those failures. All eight retired descriptors become invalid.
This advances loading and reference release, with live BusyBox replacement
still zero.

## Runtime and preparation

The [component selection and previous layout test](pcpu-analysis.md) remain:
WK admitted the original allocator hint function with its complete closure,
and actual BusyBox allocation paths reach it. This loading test uses its
original 32-byte owned record; it does not repeat the 32→40-byte migration.

[Product C](../../runtime/link/compiled/load.c) constructs ordinary `BPF_PROG_LOAD`
attributes and invokes stock helper `bpf_sys_bpf` (166). Its close operation
uses stock `bpf_sys_close` (168). Both are compiled through the existing project
pipeline into the admitted syscall loader. No new KOperation, native-set
entry, kernel patch, verifier rule or instruction-budget change is introduced.
The owner supplies a complete prepared image, effective program flags, borrowed
instruction/function buffers and a live BTF descriptor. The stock loader
checks the actual image, verifies it and creates the program reference. Closing
a descriptor does not discover users or provide quiescence.

The C++ bootstrap loads only the compiled loader itself. For each component
candidate it opens the ELF and calls `bpf_object__prepare`, which prepares
relocations and BTF without loading its program. It supplies the resulting
buffers to the compiled loader, whose helper performs that program's actual
verification, JIT compilation and descriptor creation. There is one linked ELF
per component instance, with three admitted functions: the entry, typed C export
and original internal source body. The existing typed publication linker checks
the source import against its provider before ordinary direct BPF calls are
linked. Members are subprograms in the loaded closure.

Eight independent instances are loaded after the compiled loader starts. Each
new program has a different kernel program ID while its predecessor remains
open. Sixteen acknowledged BusyBox requests execute the current instance, then
the next candidate is prepared. Completed state passes through the private
syscall input record. The preceding descriptor is closed after its calls have
returned. This test does not switch a program with calls in flight; the earlier
[quiescence](switch-analysis.md) and [layout/rollback](pcpu-analysis.md) tests
cover resident graphs separately. It supplies neither independent cross-JIT
call patching nor their complete integration with this new loading primitive.

## KVM evidence

[Run 07](../../results/rt-compiled-load-20261012-07/) is the first successful
native/eBPF pair. [Run 08](../../results/rt-compiled-load-20261012-08/) adds
the invalid userspace-log regression and checks the final closed descriptor.
Both component objects and both loader objects are byte-identical between
these runs. Native execution calls the original Linux source body compiled
for x86; its native C loader calls the Linux BPF syscall as the loading baseline.
Only the compiled guest executes the independently loaded BPF source programs.
Native and compiled guests run separately, four CPUs / 1 GB each.

| Run 08, each guest | Result |
|---|---:|
| Loaded programs / source calls | 8 / 128 |
| Bad BTF / bad log addresses refused | 8 / 8 |
| Previous program identity preserved | 14 |
| Retired descriptors closed | 8 |
| Differential failures | 0 |

[Attempts](load-attempts.csv), [complete source states](load-cases.csv),
[actual program metadata](load-programs.csv) and [verifier results](load-verifier.csv)
retain the key measurements. Each component contains 211 translated instruction
slots and 863 JIT bytes across three functions. Each load processes 609
instructions, with stack depths 32+0+0 and the unchanged 1,000,000 work limit.
The compiled loader processes 88 instructions with stack depths 184+0. All
successful child loads retain their own actual verifier logs.

The fixture-free L1 image is read in place: Linux 7.1.8 / LLVM 18.1.3,
SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
It is the same older image and frozen compiler used for the allocator layout
test, rather than the latest native-set registration image. Only the selected
source/provider artifacts are restored; no canonical IR, BTF or image is copied.
Raw source, compiler records, emitted objects, guest output and selected build
work remain compressed under each cited results directory.

[Load timings](load-timings.csv) in run 08 have native/compiled medians
1.711/2.399 ms, ranges 0.910–10.387/0.903–3.778 ms. They include the actual
stock load and verification/JIT work; compiled timing also includes syscall
test invocation of the loader. These are eight samples per loaded guest, not
isolated ordinary-call overhead or a causal speed comparison. No zero-cost
ordinary-call claim follows.

[Filtered Linux caller traces](load-trace.csv) retain 6,813/7,132 actual native
allocator calls, including 4,402/4,652 BusyBox calls, with no recorded trace
loss. Those calls show the live Linux workload reaches the source function;
they are distinct from the 128 private compiled calls. They supply no live
replacement percentage.

## Failures and fixes

[Run 01](../../results/rt-compiled-load-20261012-01/) stops at a host C++ name
collision between the record and its global variable. Writing `struct` fixes
the observation controller; there is no guest execution in that attempt.
[Run 02](../../results/rt-compiled-load-20261012-02/) and
[run 03](../../results/rt-compiled-load-20261012-03/) reach native KVM but their
first loads return EINVAL: syscall programs must be sleepable. The public
explicit-flags accessor returns zero after preparation because libbpf adds
this section's flag in its later load callback. Supplying the syscall context's
effective `BPF_F_SLEEPABLE` preserves the stock requirement.

[Run 04](../../results/rt-compiled-load-20261012-04/) and
[run 05](../../results/rt-compiled-load-20261012-05/) complete native loads and
128 source calls but falsely count seven descriptor failures. The info-query
API reports EBADFD for these closed references, rather than the test's assumed
EBADF. [Run 06](../../results/rt-compiled-load-20261012-06/) retains that exact
diagnostic. The corrected test uses `fcntl(F_GETFD)`, whose EBADF result tests
descriptor lifetime directly. Failed observations are not relabeled as passes.

Run 06 also executes the compiled loader: it admits, but its first child load
returns EFAULT with no child verifier text or execution. `bpf_sys_bpf` uses
kernel addresses for the prepared instructions and function descriptions;
the stock verifier still writes `log_buf` through a userspace address. Passing
the fixture's kernel map address as that log pointer was incorrect. The product
description now explicitly carries an optional userspace log address as a
scalar. The invoking process retains that buffer until the syscall returns;
compiled C never dereferences it. The kernel keeps all its existing address
checks. Run 08 additionally supplies address 1 and verifies EFAULT in both
guests, with no candidate publication or loss of the previous reference.

## Remaining integration

ELF/BTF preparation and typed ELF linking remain bootstrap C++ work. A complete
compiled loader, direct calls between independently loaded replacement graphs,
publication coupled to execution/reference ownership, all-context quiescence,
source registration ledgers and general object migration remain open. Closing
these private descriptors establishes reference release, not observation of
physical JIT reclamation. Existing layout and effect tests use private owned
objects; this test carries private state between sequential completed calls.
Actual BusyBox syscall routing, live owned allocator objects and the requested
80% replaceable share remain unimplemented. No whole-image batch was run.
