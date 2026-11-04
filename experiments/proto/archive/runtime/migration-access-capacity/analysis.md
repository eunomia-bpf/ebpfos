# Zero after the sixty-fourth pending reservation

The [shared-count release measurement](../migration-access-count/README.md)
subtracted one writer's reservation without clearing another's. This prototype
measures a separate remaining question: whether the count representation can
wrap to zero while real transferred reservations are still pending.

## Small setup

The source deliberately assigns eight low bits of a 64-bit atomic word to
phase and count. Original=0, closed=1 and ready=2 occupy two bits; adding 4
reserves access and subtracting 4 releases it, both masked to 255. This gives
63 representable reservations. It is an explicit fixture representation, not
LLVM accidentally truncating a count or a claim about the product's width.
A small capacity lets actual executions reach the boundary without initializing
a fictitious population of billions of references.

The shared ARRAY value is 24 bytes (counter, marker, version). An ARRAY of 64
24-byte continuation records holds each selected offset, increment and active
flag. A 64-byte report records each operation and its actual execution CPU.
[Maps](maps.csv) and [BTF layouts](layouts.csv) cover all sixteen loaded copies.
Every trial starts with count zero and all continuation records inactive.

On CPU 1, each parent checks the layout, reserves access, increments the counter,
records its second increment and offset 0, then actually returns. Sixty-four
separate source calls attempt this, using a distinct map key each. Reservations
are retained after return. Each continuation later increments its saved field,
clears its own active flag and subtracts its one reservation. All calls are
serialized; no competing count writer or claim retry is tested. Copying requires
exactly closed=1, swaps counter/marker locations and publishes ready=2. BTF
metadata remains fixed while the fixture changes the scalar fields' meaning.

Four policies each have four trials:

| Policy | After parent attempts | Copy ordering | Result per guest |
|---|---|---|---|
| No copy | 64 pending records, packed count wraps 252→0 | None | All four histories finish correctly |
| Copy at wrapped zero | 64 pending records, packed count 0 | Close 0→1 and copy before continuations | All 256 continuation writes update marker |
| Reject at capacity | 63 pending records, packed word 252; attempt 64 returns 75 | Close 252→253; early copy rejects 16; finish 63, then copy | All admitted updates preserved |
| Drain before copy | 64 pending records, packed count 0 | Finish all 64, then close/copy | All updates preserved |

After an early copy, later continuation releases still balance modulo 256;
the final word is ready=2 and all active flags clear. Neither balanced releases
nor the final counter proves that intermediate copying was safe. In the no-copy
control, decrements wrap 0→252 and eventually return to zero, yet every field
address keeps its original meaning and all writes remain correct.

Trial zero starts at counter 100, marker 1,000. Parent increments are 1–4 by key;
their second increments are 3–6. All 64 parents add 160, all continuations add
288, and the read bias is 14. No-copy/drain-first finish at counter 548, marker
1,000 and read 562. Copy-at-zero finishes at counter 260, marker 1,288 and read
274. Reject-at-capacity omits only key 63's parent +4 and continuation +6,
finishing at counter 538, marker 1,000 and read 552. That difference is the
recorded capacity rejection, not silent truncation or lost admitted work.

## Real execution and admission

Only attempt: `results/proto-migration-access-capacity-20261011-01/`.
Ubuntu Clang 18.1.3 compiles the same C body at O2 for native x86 and BPF
`-mcpu=v3`. Native Linux runs it in a separate KVM guest. The C++ controller
links the canonical static libbpf archive in place. The runner reuses committed
[transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), archives its exact source and reads
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place. Image SHA256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
1,024 MiB RAM. The image contains project services; these fixtures use ordinary
TC/map/atomic verifier/JIT paths. No pristine-image or product-boot claim is
made. Neither guest records WARNING, BUG, Oops or an unstable-clock notice.
No timing claim is made.

Each guest completes sixteen trials and 2,088 source entries: 1,024 parent
attempts, 1,020 admitted parents and continuations, four capacity rejections,
twelve closure calls, sixteen copy attempts (four rejects, twelve migrations)
and sixteen reads. All 1,020 reservations release. Recursion misses and
unexpected errors are zero. There are no diagnostic holds, timeouts or bounded
work loops in the source body. Controller loops enumerate actual calls; no
production loop is shortened.

[Events](events.csv) records all 4,176 actual source entries, including their
keys, increments, saved-record readbacks, state, count changes and source
returns. TC return zero and syscall success are distinct from those returns.
The extractor independently reconstructs every operation and all 64 record
states, checks the active-record boundary and final releases, and compares
exact native/JIT history. [Cases](cases.csv), [summary](summary.csv) and
[attempts](attempts.csv) retain each verdict and both actual boots. First builds,
both guests and first extraction succeed; exact executed sources and the first
extraction log remain compressed.

All sixteen [admissions](admission.csv) load 194 BPF instructions, 1,008 JIT
bytes and one function. Verification processes 248 instructions with nineteen
total and peak states, at the unchanged 1,000,000 work limit. Complete level-two
logs are 52,894 bytes each, below the inherited 16 MiB buffer. Actual translated
and JIT byte lengths, function lengths, map extents and BTF fields are checked.
Sources, LLVM IR, objects, disassemblies, machine bytes and all guest/verifier
logs remain compressed. No canonical image, IR, BTF or library is copied.

## What it teaches and what remains open

Using a count to permit layout changes requires a representation that cannot
silently wrap for admitted work. Here a capacity check protects the observed
boundary by returning an explicit error before reserving or writing; it does
not implement retry or promise that admission always succeeds. Draining first
is the other measured control. The fixture's eight-bit packing is chosen only
to measure the boundary with real records. No 32/64-bit production overflow or
maximum pending-work bound is claimed. Arbitrary concurrent updates, abandoned
reservations, replay/reuse, allocation failure, source lock/RCU discipline,
generated continuations, real workqueue semantics, general quiescence and code
retirement remain open. The reservation is a diagnostic, not a proposed per-call
charge for the product's quiescent-state design. No compiler or verifier rule
changes, and no counter bound is promoted to a proof.
