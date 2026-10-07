# Original FIFO constructor and borrowed-buffer consumers — 2026-10-07

**4 compiled / 4 stock admitted / 4 running**, one complete private closure:
`__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek`.
Separate four-vCPU native/BPF KVM guests match **1,024 input/post-state pairs**;
a fresh load of the exact object in the canonical image also passes.
This is borrowed storage and source writes, not allocation/ownership transfer.

Follow-up: [finite constructor bounds](KFIFO-BOUNDS-CLOSURES.md) preserve the
same four-body result with 32-byte backing; the 16-byte case still rejects.
The 64-byte round and its evidence below remain the original result.

## Compiler change and source closure

All four bodies are extracted unchanged from the saved `2d3e88d9f` LLVM18.1.3
whole-program IR. Their direct graph contains no external implementation.
The existing MC lifter lowers the constructor's BSR and expands the six
nonvolatile dynamic copies into visible LLVM byte loops. Empty memory-clobber
barriers and original cursor writes stay. No native import, registration,
argument helper, bytecode patch or verifier change is used.

C++ write analysis now declares byte stores through a simple loaded pointer
field of the formal's exact BTF record. Only void/byte pointees and byte GEPs
are supported; no payload extent or ownership is inferred. The 13 records are
six scalar field writes, one typed pointer-argument store, two stores through
the borrowed `data` field and four raw byte-output stores.

Ordinary LLVM inlining places a private constructor's complete body into its
actual caller stack frame when its declared destination and borrowed source
are different arguments. Standard function-attribute inference supplies
nonrecursion; original field/debug declarations remain on cloned writes.
Loaded BTF contains all three consumers plus the fixture driver/observer;
51 surviving source instruction scopes establish the inlined constructor.
Five JIT functions /2,559 bytes include the fixture functions, not a separate
JIT constructor.

The private scalar analysis now also observes `a-umin(a,b)` and unsigned
saturating subtraction in its disposable analysis copy. Their unsigned result
is nonwrapping and at most `a`. Combining LLVM known bits with interval facts
and both minimum operands recovers a maximum of 31 across every private caller
for each source split-copy distance. The existing constant identity mask
carries that bound to the stock checker. It neither clips the actual length
nor introduces a runtime admission check. Explicit undefined intrinsic
operands are excluded before optimizations can erase them.
The [design and limits](../../docs/idioms/kernel-writes.md#borrowed-buffer-cells-and-minimum-distances)
explain the access declarations and identities.

## Execution and independent review

The driver owns distinct input/output buffers and a 64-byte backing allocation.
The source constructor establishes a logical capacity of 16 elements for a
16-byte request, or rounds 15 down to eight; element size is one. The original
exports fill, partially drain, refill, peek without advancing and drain again.
Each selection runs 512 seeds with varying request lengths. Inputs pass through
the original constructor; no native object is taken over.

Forty-eight reported words include both cursor values and byte states after
three stages, all five consumer returns, constructor status/mask/element size,
borrow identity, the complete input, complete final backing storage, guards
and request lengths. The independent Python report computes the ring operations
from integer counts and byte arrays, checking **51,200 reported values per
guest**. It finds 1,922 nonempty puts, 1,898 nonempty gets and 910 nonempty peeks;
338 puts and 680 gets/peeks wrap; clamping occurs on 594 puts and 1,904 reads.
Guards, input and backing tail remain unchanged. Native oracle IR retains the
original BSR and memcpy intrinsics.

Both stock loads analyze **25,368 instructions** at the unchanged 1M limit:
maximum states per instruction8, total949, peak191. First and final successful
objects are byte-identical; the final run drops a redundant orchestration-only
memory-loop requirement and corrects the summary's scalar classification.
All 31 recorded final input/producer identities still match.

Historical rejected controls are retained: unbounded mask/size reloads in the
16-byte backing caller; its bounded range still crosses the map boundary;
a wider backing caller exposes wrapped subtraction; a variable-divisor
identity fails to communicate a stock range and is discarded; the first
analysis-copy extension misses the bound until known-bit facts are combined.
These are failed loads, not extra admitted functions. The 16-byte allocation,
arbitrary element sizes/extents, shared authority, allocation/free, ownership
transfer and concurrent producer/consumer schedules remain unproved. Physical
map bounds do not establish isolated C-subobject bounds.

Host controls pass: 12 typed-cell byte cases, ten constructor placement cases,
seven minimum-distance cases with 10,144 pairs in three forms and idempotence,
the existing scalar-range suite (8,192 inputs), the existing write-contract
suite, and 311 current M2 tests. Host tests alone claim no stock admission.

## Measurement and reproduction

Measured trial moves **4/0/0 → 4/4/4 compiled/admitted/running**. U's distinct
confirmed scoped bodies move **61→65 (+4 each)**; private write/consumer coverage
56→60. Locking, allocation/ownership and true lifetime reference counts remain
zero. M2's latest independently published headline is **86/21,462** after the
independent module-store replay; this new closure awaits its join. None of these four
functions is in the 1,012-function BusyBox trace. Complete subsystem/switching
admission and all-eBPF boot/BusyBox remain zero.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot kfifo \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-source-closures --private-scalar-ranges \
  --results results/u-kfifo-source-closures-20261007/repeat
python3 experiments/u-imports/kfifo_source_review.py \
  results/u-kfifo-source-closures-20261007/repeat/native-kvm.log \
  results/u-kfifo-source-closures-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-source-closures-20261007.tar.gz`, with byte-verified
contents. Cited source/closure/oracle/final IR and object remain in
`.build/u-kfifo-source-closures/`; images are reused and unused intermediate
IR/build outputs are pruned. Archive counts/hash and reclaimed bytes are below.

Final object SHA-256:
`b4942c0b173ca9c70d7dfde0eada17b7d86cf7f8cd8374af1256884384d980dd`.
Final IR SHA-256:
`1c8b73687e62e0dd75f8d2f81ff80089e6f05ce3d8c7be888f851c9e15845287`.

Archive: 376 files /47,518,996 payload bytes /16,014,359 compressed bytes;
SHA-256 `cf6b1147e00c2a1dd475bb5da3a06c0a7b81fc337e1cca377edd5193a398138a`.
It retains the six control/first-success objects cited above. After verification,
283,988,878 bytes of unused intermediate/diagnostic IR and build outputs were
pruned, including the temporary textual inspection copy.

Final 311-test M2 host rerun: `results/u-kfifo-final-host-tests-20261007.tar.gz`.
The main archive retains the preceding 308-test run; all tests pass in both.
