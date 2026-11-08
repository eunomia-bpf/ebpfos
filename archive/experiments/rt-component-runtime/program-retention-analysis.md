# Retain the single-program registration before releasing migration

The single-program wrapper still copied its registration journal after core
abort/publication released the writer. The same error had already been repaired
for complete entry sets in [component journal retention](retention-analysis.md).
This step repairs the remaining product path on the chosen Linux
`pcpu_block_update` component. It uses the existing single-entry loader: one
independently loaded BPF object per version, the original allocator group as
subprograms, and one actual program reference per object. Each entry calls the
original Linux function twice. This is the same selected allocator algorithm,
with one private object rather than the four CPU objects of the entry-set test.

## Failure and change

[Old-wrapper KVM](../../results/rt-program-retention-unsafe-20261013-04/) reproduces
old token 15 interfering with new token 17 in both separate guests. Abort
finishes its core journal work and releases the writer, then holds before
storing the registration journal/state. A competing abort returns `-ESTALE` but
still retains that terminal result, marking the candidate prepared. A fresh
journal and drain let a new migration begin. Releasing the old invocation copies
the newer journal and marks its actively migrating reference prepared. The new
copy refuses with `-ESTALE`; the cursor remains copying and the writer stays
odd. Both complete object layouts and the newer transaction remain unchanged.
The problem is the registration disposition, not loss of source data. Both
controllers return the expected diagnostic status 12, and the stopped BusyBox
workloads return 143. Each has already completed two original source calls.
[Five complete records](program-retention-counterexample.csv) retain the sequence.

Product [program_migration.c](../../runtime/link/compiled/program_migration.c) now uses
the existing prepare/complete interface. A successful prepare retains the
aborting or publishing command and the inventory writer through the actual
registration-journal and reference-state stores. Complete then publishes the
binding, opens admission for successful publication, and releases the writer.
A refused prepare cannot retain another command's result. The winning invocation
alone completes once, and no registration or domain stores follow completion.
Runtime records, BTF layouts and the ordinary Linux source calls are unchanged.
The generated object accesses in this older test fixture now use the existing
copy claim/finish interface as well, so the competing-copy test excludes stores
while another command owns the transaction.

A diagnostic hook holds after journal work and before registration stores.
Production builds omit the hook and its separate hold map. The historical
`program_migration_legacy.c` is selected only by the negative test and supplies
no product fallback. Concurrent diagnostic commands return through their own
syscall input context, copied back by `BPF_PROG_TEST_RUN`; they do not share a
result word. C++ prepares ELF/BTF/maps and observes results, while product
loading, migration, journals and publication remain C compiled through the
project pipeline into admitted eBPF. Native syscall adapters and the original
x86 allocator supply the separate native oracle; the new-layout oracle copies
named fields around that original algorithm.

## Separate KVM results

[Fixed pair](../../results/rt-program-retention-20261013-01/) holds every one of
eight aborts and eight publications. While held, competing abort, publication
and copy each return `-EBUSY`; restart returns `-EINVAL` because the actual
reference is still migrating. Every refusal preserves the complete transaction,
registration, binding, inventory generation and both layouts. After release,
the retained ledger matches the transaction, the writer becomes even, and the
reference/binding reflect the completed result. Actual worker return is joined
before subsequent owner work or descriptor retirement.

| Check, per guest | Native / compiled |
| --- | --- |
| Held aborts / held publications | 8 / 8 each |
| Competing-command refusals | 64 / 64 |
| Original Linux calls | 272 / 272 |
| Successful loads / publications / closes | 9 / 8 / 9 each |
| Publication rollbacks / inverse refusals | 8 / 1 each |
| Copy cancellations / unsupported reverse-layout refusals | 8 / 4 each |
| Stale migration commands | 32 / 32 |
| Failed BTF loads preserving ownership | 9 / 9 |
| Failures | 0 / 0 |

[Layout-and-arrival regression](../../results/rt-program-retention-regression-20261013-01/)
uses production wrappers without the diagnostic retention hook. It completes
304 original calls and 144 accepted/completed operations in each guest, with
432 occupied-input refusals, 142 stale entry refusals, 284 stale completion
refusals, eight deferred offers and 16 parked entries. Its eight switches,
rollback, reverse-layout refusal and final removal all pass. All
[20 differential streams](program-retention-differential.csv) agree byte for
byte without projection. [Results](program-retention-results.csv),
[96 held-command records](program-retention-commands.csv),
[migration storage](program-retention-migrations.csv),
[effect storage](program-retention-effects.csv),
[execution policy](program-retention-policy.csv),
[in-flight entries](program-retention-inflight.csv),
[source states](program-retention-cases.csv) and
[regression arrivals](program-retention-regression-arrivals.csv) preserve the
small key data. Full padding/reserved records are included in storage dumps;
numeric descriptors and program IDs are separately observed in
[program metadata](program-retention-programs.csv).

Three [host attempts](program-retention-attempts.csv) ran no guest:
[01](../../results/rt-program-retention-unsafe-20261013-01/) missed the historical
wrapper's local header path;
[02](../../results/rt-program-retention-unsafe-20261013-02/) used a C++ struct
name hidden by the same-named diagnostic variable;
[03](../../results/rt-program-retention-unsafe-20261013-03/) left a timing variable
unused in the negative branch. The fixes affect test preparation. The first
post-KVM extraction tried an outer run archive instead of the existing direct
work archive when reading providers. The repaired reader streams the two
selected objects from that archive; neither completed guest was repeated.
The diagnostic is retained under the fixed raw root.

## Admission, measurements and scope

The L1 image is read in place from
`.build/p-native-source-prototypes-20261013/image`: Linux 7.1.8 #6 SMP PREEMPT,
clang/LLD 18.1.3, four CPUs and 1 GiB; image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The compiler is restored from the frozen runtime record, and libbpf is the
existing `.build/sc-fixed-memory/source/tools/lib/bpf/libbpf.a`.
[Context](program-retention-context.csv) and
[admission](program-retention-verifier.csv) retain actual identities and results.
The fixed manager processes 10,721 verifier instructions, the old-wrapper
manager 10,417, and the hook-free arrival regression 7,763. The unchanged
1,000,000 work limit applies throughout. Old/new source components process
645/757 instructions, with four functions and stack depths `24+0+0+0`.
[Provider comparison](program-retention-providers.csv) checks both actual
selected object bytes against the earlier allocator run; all remain identical.
No kernel, native-set declaration, compiler pass or verifier budget changes.

[Timings](program-retention-timings.csv), native/compiled medians: loading
6.315/4.564 ms; successful publication 399.030/387.794 us; full closed-entry
window 1,048.304/1,219.594 us; old retirement 66.787/70.477 us. Publication
includes the deliberately held command, peer refusals and observation transport.
The closed-entry window also includes cancellation, unsupported-inverse controls,
rollback and source-call release/join. Held abort medians are 419.143/433.700 us;
held publication medians are 397.935/383.279 us. These are complete controller
intervals, not isolated product instruction costs.
[Ordinary entry intervals](program-retention-ordinary.csv), 128 per guest, have
medians 2.646/12.086 us and include manager invocation and transport around two
original source calls. The source body and direct call contain no switching
lookup or journal operation. This does not establish zero total overhead or
attribute shared-host scheduling differences to the policy change.

Both guests also run acknowledged BusyBox mount/copy/comparison workloads.
[Filtered Linux traces](program-retention-trace.csv) describe those separate
native kernel execution paths; they are not evidence that these private source
entries replace live Linux callers. This step adds no BusyBox-path admission
or live replaceable share: live binding remains zero. General caller/context
closure, object/alias discovery, registration producers, physical reclamation
and live BusyBox entry integration remain open. The test measures ordered
finite interleavings, not a whole-kernel switching proof. No whole-image batch
or new KOperation ran. Raw outputs remain compressed under the six cited roots;
no canonical IR, BTF or image was copied.
