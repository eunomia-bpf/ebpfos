# Sparse scans beginning above bit zero

The existing sparse-bitmap rule now accepts a proved constant initial cursor
above zero. Filtering clears every bit below the cursor; a nonzero word's
least set bit is at or above it, and adding one strictly advances it. With a
source backedge requiring the next cursor below bound B, a start C permits
at most B-C visits. The independent scalar predicate is therefore redundant.
Original exits and effects remain, with no memory, pointer or phase fact.
[Key data](bitmap-start-20261012.csv).

The actual `xfeature_get_offset` begins at bit2. The old rule required zero
and missed its 64-bit scan; the repaired generic rule exposes **62** visits.
This targets WK's **190-function loop-bound cluster**. The scoped review
first extracted eight named original units only. The timer scan has coupled
scan/mask state and separate array bounds; retry/tree/string failures do not
justify a cap. No new KOperation or native-set entry is built.

| Check | Result |
|---|---|
| Original xstate body, same-image KVM pair at log level1 | Before rejects an infinite loop at187 processed; after **loads and its named global admits**,848,652 processed,66,760 states,unchanged1,000,000 limit |
| Final actual loaded program |354 translated instructions,2 global records from the kernel program information |
| Host source controls |**21 pass**, including nonzero/high starts and refusals at/outside the limit, negative or unproved starts, wrap, wrong scan, signed exit and missing zero proof |
| Separate native/KVM source comparison |**2,048 ordered traces and five packet guards match**;256 low masks times8 high-word patterns,starting at2 and preserving the narrowed cursor |

This is **one focused original own-body gain**, pending WK's next measurement.
It is not a full-image count, closure gain, kernel xstate execution or BusyBox
result. The original is load-only; the differential executes the scalar
source family. Native Linux boots separately. Existing operations remain;
annotations added **0**, U total **1**, no field read promotions.

The first level2 diagnostic pair retains a real complication: the new body
reports its named success and848,652 processed instructions, but each8/16/32/64
MiB attempt returns **ENOSPC** with a full buffer. None is counted as a load.
A diagnostic loader differing only in verbosity repeats the identical ELF
and authority in level1: the final load returns0, the actual program information
is read, and its complete215-byte log names the original's success. The before
arm also repeats in level1 and still rejects. Verifier budgets, image, bytecode
and authority do not change between verbosity levels. Level1 can discard
earlier successful globals; this original is named in the retained final log.
The successful JSON retains a stale errno22 alongside rc0; rc0 and actual
kernel program information establish the successful load. This is disclosed
measurement metadata, not an error verdict. The product loader is unchanged
in this compiler step; diagnostic capacity handling remains a separate repair.

Raw: `results/u-bitmap-start-20261012/`, compressed command/return-code logs,
all failed verbose attempts, final quiet pair, serial output, guest commands,
source/object inputs and the separate execution records. `compiler-inputs.tar.gz`
retains scoped original preparation, both exact objects/authorities, controls
and scalar inputs; no canonical IR, BTF or image is copied. The changed plugin
uses a complete source snapshot at `9f51c5a40`, with only the bitmap header
overlaid. Other compiler products and the orchestration are the frozen prior
CPU comparison consumers; both arms use those same products. No whole-image
compilation/admission batch runs.

LLVM18, fixture-free L1 image `537ff7025036`,4 CPUs/1GiB; separate native Linux
`b068d04e3e74`. Exact image, plugin and object hashes are in the CSV. Zone/ring
still require allocation, source NULL checks or checked publication facts;
this scalar termination proof supplies none of them.
