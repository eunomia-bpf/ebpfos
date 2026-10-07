# Private source increment/decrement closure — 2026-10-07

**Two compiled / two stock-admitted / two running**, **1,024 paired cases,
zero differences** in separate four-vCPU native/BPF KVM guests. The exact
object also passes a fresh load in the saved canonical stock image.

| Original configured-image body | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_inc.3570` | 1 | 1 | 1 |
| `refcount_dec_if_one` (repeated body, new composed caller) | 1 | 1 | 1 |

This extends the numeric reference-counter protocol subset. Ownership
acquisition, alias invalidation, last-put destruction and shared concurrency
remain unproved. There is no general get/put proof or new L1 service.

## Original source and verifier form

Both full source bodies come from matching Linux `2d3e88d9f` linked IR. They
have no external source implementation or unresolved indirect target. Existing
C++ section lowering drops only `.smp_locks` metadata; existing LLVM MC lifting
emits the original locked 32-bit fetch-add and compare-and-exchange. Preserve
the increment's zero/negative/overflow branches, volatile saturation store
and the decrement's release ordering. `CONFIG_BUG=n` has already eliminated
warning output; this pilot does not delete a warning path from the source.

The increment's LTO symbol lacks its own source-image FUNC BTF record. The
existing C++ direct-debug-origin recovery supplies its nominal `refcount_t`
parameter declaration from complete saved BTF layout agreement. It grants
neither bounds nor reference ownership. Source write analysis records exactly
three four-byte `refcount_struct.refs.counter` footprints: atomic increment,
volatile saturation and atomic decrement. It changes metadata/ABI preparation,
not the source protocol. `llvm-diff-18` finds no source instruction differences
between extraction and the prepared native oracle.

A compiled caller owns a 24-byte private allocation for the entire sequence:
two 8-byte guards, the 4-byte counter and explicit 4-byte padding. Both unchanged
source bodies verify as static subprograms with that actual pointer extent and
alignment. Neither counter operation constructs an owned object. Deliberately
invalid numeric inputs exercise the source error/saturation behavior, rather
than pretending every input is a valid acquired reference.

The canonical stock verifier processes **166 instructions**, under its unchanged
1,000,000 limit, with **13 total/13 peak states**. Actual loaded BTF records contain
the driver and both source bodies; **3 JIT subprograms /460 bytes**. Native/BPF
execution uses the post-removal `e5604910b` stock test bed with NET/test-run;
canonical admission uses the saved matching image. Neither is an all-eBPF boot
or native-function substitution.

## LTO symbol/BTF name observation

The first complete object was admitted and executed, but the runner's final
membership check refused `refcount_inc.3570` because LLVM emits its source debug
name, `refcount_inc`, into FUNC BTF. The failure and both complete guest logs
remain in `name-control/`; no successful summary was fabricated for that run.

The C++ read-only body reporter now emits `--names`: exact defined LLVM symbols
paired with their debug names in the final module. Missing, empty or duplicate
debug names are refused, not resolved by removing suffixes. The runner compares
the complete table with actual loaded FUNC records before joining those symbols
and surviving inline scopes to source roots. This is an evidence correction;
it does not alter IR, bytecode, BTF, verifier rules or callable permission.
First and final objects have the same SHA-256. Components with ambiguous debug
names still need unambiguous emission/offset attribution before this reporter
can credit them; no arbitrary whole-image name matching is inferred.

Five controls pass: renamed symbol, explicit linkage name, ambiguous name,
missing scope and empty name. Thirteen existing parameter/global declaration
controls and 302 current M2 host tests pass. Retired product generators remain
absent, 0/82. Transitional removal stays delivered at `a2df0567`; kernel is clean.

## Cases and independent review

Each selection runs 512 cases. One increments then decrements; the other
decrements then increments. Initial values cover zero/one, nearby positive
counts, signed overflow, saturation/dead bit patterns and unsigned wraparound,
with neighboring offsets. There are 171 distinct initial 32-bit counts and
2,048 source calls. The source increment keeps its atomic operation even on the
zero/saturation cases. The one-to-zero decrement succeeds four times; 526 final
counts are saturated. Guards and padding remain unchanged in all cases.

`refcount_inc_review.py` independently computes 32-bit source bit-pattern
semantics and checks all 6,144 reported values in each guest: return,
untouched indicator, final/intermediate/initial counts and guard value.
This finite sequential fixture establishes neither contention schedules,
termination of get-unless-zero retry loops nor general ownership/lifetime.

The earlier proposed bitmap reservation exports are absent from this pin;
none was synthesized or substituted. This result credits only the two source
counter bodies above, with one distinct new image body.

## Count change and reproduction

U scoped compiled/admitted/running bodies **60→61 (+1 each)**. The numeric counter
subset moves 4→5; private write/consumer bodies stay 56, including two queue
inlining diagnostics. M2's latest published headline is **84/21,462** after its
key-erasure replay; the new LTO-named counter body awaits independent join.
It is absent from the 1,012-function BusyBox trace. General locks, allocation/
ownership, complete subsystem switching and all-eBPF boot/BusyBox remain open.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot refinc \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-refcount-inc-closures \
  --results results/u-refcount-inc-closures-20261007/repeat
python3 experiments/u-imports/refcount_inc_review.py \
  results/u-refcount-inc-closures-20261007/repeat/native-kvm.log \
  results/u-refcount-inc-closures-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-refcount-inc-closures-20261007.tar.gz` (byte-verified archive).
It contains 87 files /300,239 payload bytes, SHA-256
`33e625bed9f9f55b2806720b4984016322195b269432e2de7a4875663379a16e`.
Cited source, prepared closure/oracle/final IR and object remain in
`.build/u-refcount-inc-closures/`; 113,272,220 bytes of duplicate/unused
intermediate builds are pruned after their needed evidence is retained.
Images are reused and large IR stays out of results.

Final object SHA-256:
`99322c009cb39f0d007f42d73d83eab5d4140b25a26866eb95327621b2f699f1`.
Final IR SHA-256:
`9d6f6cad0d47a10923406cbdea190a19a118b69c69241eea03d63570f85e71b5`.
All 29 recorded artifact/producer identities still match after the run; full
IR/BTF/config/image/libbpf/compiler and unchanged verifier identities stay in
the raw report. No changed canonical ELF is used for these declarations.
