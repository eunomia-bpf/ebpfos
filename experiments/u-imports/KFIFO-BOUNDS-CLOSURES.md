# Original FIFO closure with tighter constructor bounds — 2026-10-07

**Same 32-byte caller: 4 compiled/0 admitted/0 running → 4/4/4.**
Original `__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek` remain
one complete closure. Separate four-vCPU native/BPF KVM guests match 1,024
pairs; fresh stock load of the exact object in the canonical image passes.
Distinct U bodies remain **65/65/65 (+0)** because the four bodies already
passed with 64-byte backing. Logical source capacity remains 8 or 16 bytes.

## Generic compiler rule

The C++ private scalar analysis now exhaustively transfers a small domain of
source-bounded integer leaves through arithmetic, comparisons, casts and
selects. Repeated SSA values retain their correlation. LLVM constant folding
evaluates every assignment; source LLVM ranges/known bits overapproximate the
leaves, and every private caller contributes. Unsupported/oversized domains
are declined rather than sampled. Only a proven constant identity is emitted.
[Design and limits](../../docs/idioms/kernel-writes.md#retaining-a-constructors-finite-scalar-correlation).

The source constructor's mask becomes bounded by 15, rather than the previous
broad mask fact. Five observations, each with two selector assignments, cover
the consumers' two/one/two caller contexts. The source copies, fields, pointer
cells, barriers, signatures and complete bodies stay. Field declarations are
unchanged: six scalar fields, one pointer-argument store, two borrowed byte
paths and four byte-output stores. No kernel or verifier change is needed.

Controls exposed an earlier undef operand being simplified during ordinary
inlining, before the load observer saw it. C++ now conservatively excludes
the connected defined call context with any executable undef/poison origin,
before inlining; debug-only locations are ignored. This also covers an origin
in a called producer. Uninitialized observations retain the existing later
check. Nine controls cover correlated/independent selectors, signed/wide
domains, undef/poison operands, producer-return/store origins and multiple
callers. All 1,028 defined host cases match, and rerunning the pass adds no
identity. Existing 8,192 scalar cases and 10,144 minimum-distance pairs pass.
The current 318 M2 host tests pass.

## Actual admission and execution

| Caller and compiler | Compiled | Stock admitted | Running | Raw result |
| --- | ---: | ---: | ---: | --- |
| 32-byte backing, recorded `0888ed23` scalar plugin | 4 | 0 | 0 | `before-32/`: map access off112/size112; 1,968 analyzed instructions |
| 32-byte backing, finite transfer | 4 | 4 | 4 | `final-32/`: fresh canonical admission and separate native/BPF execution |
| 16-byte backing, first finite prototype | 4 | 0 | 0 | `finite-16/`: map access off96/size96; 1,835 analyzed instructions |

The final rule also regenerates the prototype's exact rejected 16-byte object;
its retained KVM failure therefore remains applicable after the undef fix.

The before/after source closures and fixture are the same. The baseline uses
the retained previous C++ plugin; no deleted Python producer is restored or
called. The native oracle keeps the original assembly/copies and runs
separately. Each guest reports four CPUs. Independent review checks 51,200
values per guest: every return, cursor, buffer byte and guard. It includes
338 wrapped puts, 680 wrapped reads/peeks, 594 clamped puts and 1,904 clamped
reads. The complete 32-byte allocation tail and complete input stay unchanged.

Fresh canonical admission analyzes 25,093 instructions at the unchanged
1,000,000 limit, states7/943/189. Five JIT functions/2,547 bytes include the
fixture functions. The constructor retains 51 inlined source instruction scopes.
The source/declared/oracle bitcode is byte-identical to `0888ed23`; before/after
extraction, lowering, placement and codegen commands agree, apart from report
paths. The first/final accepted artifacts are identical and all 31 final
recorded artifact/producer hashes match the retained files.

Limits: the stock checker still loses the first split copy's offset/length
relation in the 16-byte caller. It checks actual map allocations, not each C
subobject independently. Heap allocation/free, ownership transfer, shared
publication, concurrency, arbitrary element sizes/extents and general lock or
lifetime-reference protocols remain unproved. Complete subsystem, switching,
two-view execution and all-eBPF boot/BusyBox tests remain zero.

## Reproduction and evidence

```sh
python3 experiments/u-imports/run-write-closures.py --pilot kfifo \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-tight-closures --private-scalar-ranges \
  --kfifo-backing-bytes 32 --results results/u-kfifo-tight-20261007/repeat
python3 experiments/u-imports/kfifo_source_review.py --backing-bytes 32 \
  results/u-kfifo-tight-20261007/repeat/native-kvm.log \
  results/u-kfifo-tight-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-tight-20261007.tar.gz`, including the before-32 and
prototype-16 failed objects/logs and failed host controls. Cited source,
closure/oracle/final IR and final object remain under
`.build/u-kfifo-tight-closures/`; large unused intermediates are pruned.
Canonical saved IR/BTF/config/image remain the same `2d3e88d9f` inputs as the
[initial round](KFIFO-SOURCE-CLOSURES.md). The persistent `vmlinux` mismatch
prevents a fresh ELF denominator; the saved source inputs are reused.

Object SHA-256:
`a4b99b8b8be254ec70eaf5ffc1b913ebfcc42a4afdc06cad70857f2483548060`.
Final IR SHA-256:
`9fad20417ff368ceb613777f844e448f5d742c3967dcd17f4240c892f033b01b`.
Latest independently published M2 headline: **91/21,462** (`d0a17b51`), adding
four roots from its independent replay of the initial FIFO proof. This tighter
repeat earns no additional distinct or BusyBox-traced body credit.

Archive: 322 files /18,026,872 payload bytes /5,915,254 compressed bytes;
SHA-256 `7c59d5cbf80dcfc64c767386f7aaa7c264ba0ce4935a830d14492cecd1a06aef`.
Every member was byte-compared before removing the expanded results directory.
Seventeen unused intermediate/diagnostic build files were pruned, reclaiming
144,602,068 bytes. One existing kernel variant is reused; no images are copied
into results.
