# Measured reservation lifetime across a return

The preceding [nested access](../migration-nested-access/README.md) retained
its outer invocation through the helper. The [exported-reference
measurement](../exported-object-write/README.md) retained an object but did
not carry a migration reservation to the later writer. Here the concrete
question is whether access already admitted for a two-step operation must
remain reserved after its first entry has actually returned.

## Source and ordering

The shared ARRAY value is 24 bytes: `word0`, `word1`, `version`. A second
32-byte ARRAY value records `offset`, `delta`, `token`, `completed`; a third
64-byte ARRAY value records eight observations. Each map has one element.
[Maps](maps.csv) and [BTF layouts](layouts.csv) come from all 64 loaded copies.
The token is a fixture scalar indicating one transferred reservation. It is
not a verifier reference, stored kernel pointer or new KOperation.

The low two version bits mean original=0, closed=1 and ready=2. Each active
reservation adds 4 and releases only its own 4. Closing admission sets bit 0
while keeping the reservation count. Copying requires exactly closed=1,
swaps the two field locations and publishes ready=2. No layout metadata is
changed; the fixture changes the scalar fields' meaning. The source checks
map bounds and only uses the recorded offsets 0 or 8.

The parent reserves original 0→4, selects offset 0, increments the counter
and saves the continuation increment. It either leaves the reservation for
the continuation or releases 4→0. The controller records `parent_done=1`
only after the native call or BPF test syscall has actually returned. Every
later action observes that return. The continuation is a distinct invocation,
not a helper still inside the parent's stack frame. A transferred continuation
uses its reserved selection; a continuation without a token first attempts
ordinary admission. Independent late writers always attempt ordinary admission.

The four policies each cover sixteen initial counters/markers and increments:

| Policy | After parent returns | Closure and continuation | Result per guest |
|---|---|---|---|
| No migration | Reservation stays at 4 | Continuation updates, releases to 0 | 16 correct |
| Release then acquire | Reservation becomes 0 | Close 0→1; continuation rejects 16 | 16 missing second updates |
| Transfer reservation | Reservation stays at 4 | Close 4→5; early copy rejects; continuation updates, releases 5→1 | 16 correct |
| Continue before close | Parent releases to 0 | Continuation reserves/updates/releases before close | 16 correct |

All 48 independent writers after closure reject with 16. Every successful
continuation clears the token and marks completion. In the release-after-return
policy, the continuation never obtains access and leaves completion at zero;
its second update is deliberately recorded as lost, rather than retried or
hidden. Copying follows that rejection. A fresh read, fresh increment and final
read then use the published layout correctly under every migration policy.

For trial zero, the initial counter is 100, marker 1,000, parent increment 1,
continuation increment 3, following increment 5 and read bias 14. Correct
parent/continuation returns are 101/104, final counter 109 and final read 123.
Release/reacquire returns 101/16, final counter 106 and final read 120.
The marker remains 1,000 in every policy. The failure is missing work, not a
verifier rejection, pointer corruption or compiler/native disagreement.

## Execution and admission

Final raw is `results/proto-migration-access-handoff-20261011-02/`.
The C body is compiled by Ubuntu Clang 18.1.3 at O2, with BPF `-mcpu=v3`;
the same body is compiled natively and run in a separate Linux KVM guest.
The C++ controller links the existing canonical static libbpf archive in place.
The runner reuses the committed
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), archives its exact source and reads the
existing `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place.
Image SHA256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, build #63 PREEMPT_DYNAMIC,
GCC 13.3.0 and GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
1,024 MiB RAM. All source entries execute on guest CPU 1 and record that CPU.
The image contains project services; these fixtures use ordinary TC/map/atomic
verifier and JIT paths. This is not a claim of a pristine image or eBPF kernel boot.

Each final guest completes 64 trials, 768 stage rows, 480 source entries,
144 successful reservations/releases, 64 parent returns, 48 completed
continuations, 16 expected continuation rejections, 48 expected late-writer
rejections, 16 expected early-copy rejections and 48 migrations. Recursion
misses and unexpected errors are zero. There are no spinning holds or diagnostic
timeouts. Every executed action records the source return separately from the
TC return (zero) and test syscall success. Skipped phases have `executed=0`.
All 12 phases per trial retain the complete state and continuation record.

[Cases](cases.csv), [stages](stages.csv) and [summary](summary.csv) compare both
boots. The Python extractor independently reconstructs every operation,
reservation, return and snapshot, rather than trusting the controller verdict.
It also checks every queried map layout, BTF member, translated/JIT byte length
and function length. All 64 [admissions](admission.csv) contain 193 BPF
instructions / 995 JIT bytes / one function. Verification processes 348
instructions with 23 total and peak states at the unchanged 1,000,000 work limit.
Full level-two logs are 78,617 bytes each, below the inherited 16 MiB buffer.
Native/BPF object bytes, source, LLVM IR, disassemblies, actual translated/JIT
bytes, complete verifier logs, maps, stage rows, kernel and serial logs remain
compressed in raw. No timing claim is made. Neither guest records WARNING,
BUG, Oops or unstable-clock notices.

## First attempt and limits

`results/proto-migration-access-handoff-20261011-01/` contains the first builds
and native guest. It finishes all 64 trials / 768 rows / 480 entries, then
returns 10 because my count check expects 9/10 migration-policy entries where
the actual totals are 8/9. Forty-eight cases fail that bookkeeping check.
The runner stops before a compiled boot. Correcting only those two expected
counts in the controller leaves the native history exactly unchanged; both
attempts' BPF objects are byte-identical. The extractor independently validates
the entire first native history and checks equality with final native history,
excluding only the erroneous `errors` field. [Attempts](attempts.csv) includes
all three actual boots. Final extraction passes on its first invocation.
All attempts retain compressed evidence; no raw failure is removed.

This smallest ordered fixture isolates a return/continuation boundary. It
executes no workqueue, timer, scheduler restart, object deletion, key reuse,
replayed or cancelled continuation, count overflow, failed competing CAS or
arbitrary interleaving. The explicit atomic reservation is a diagnostic, not a
proposed per-call charge for the product's quiescent-state design. Selecting the
saved offset is safe here because the transferred reservation prevents copying
until completion. Completion before closure is the other measured control.
General compiled continuations, source ownership, lock/RCU discipline, recovery
of abandoned reservations, whole-call draining and code retirement remain open.
