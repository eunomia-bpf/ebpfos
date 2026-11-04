# Allocator fit scan: request and alignment ranges

**Question.** Does `pcpu_next_fit_region` need request-size and alignment
facts in addition to array/index bounds to verify its original loop? How
does the unchanged loop cut compare?

**Setup.** One actual Linux leaf from WK's prepared `163930Z` LLVM module;
the hint-selection helper is already inlined in this body. Compare unrestricted
values, array/index bounds through 512 blocks, and the positive ranges checked
by Linux's allocator caller: request 1–8,192 allocation bits and alignment
1–1,024 bits. Smaller full-range controls use 8 and 32 blocks. Returning
one/sixteen-call forms reuse the existing cut unchanged. Separate native and
eBPF KVM guests test 2,628 private requests, with a bitmap-derived model of
the returned search window and both output integers.

**Result.** Unrestricted code stops at 8,193 jumps after 153,034 processed
instructions. Array/index bounds alone admit the original loop at 512 blocks:

| Form | Processed instructions / states | BPF slots / JIT bytes |
|---|---:|---:|
| Array/index bounds, 512 blocks | 195,480 / 5,661 | 315 / 1,518 |
| Also request range | 160,624 / 5,189 | 317 / 1,531 |
| Also alignment range | 160,760 / 5,202 | 325 / 1,567 |
| Both argument ranges, 32 blocks | 12,440 / 306 | 325 / 1,561 |
| Both argument ranges, 8 blocks | 2,930 / 110 | 325 / 1,561 |
| Returning step, unrestricted source values | 592 / 40 | 423 / 2,226 |
| Sixteen-call group | 660 / 47 | 486 / 2,511 |

All seven forms verify independently with the one-million limit unchanged.
All **16,316 comparisons** preserve both outputs, complete source memory
images and **3,871,429 ordered accesses**, including 1,465,907 writes,
zero errors. All 71,003 pending prefixes and result markers match; completed
re-entry and invalid control positions leave memory unchanged. The generic
cut uses 440 bytes/49 spills, without encoding refinement; loop-preserving
interfaces cover 48 bytes. The common 216,096-byte map mostly holds traces.

**What it teaches.** The array/index facts suffice here; request bounds
reduce proof work but are not needed for admission. Adding the alignment
range does not reduce it further. A fit hint is a **search window**, not an
allocated region: 138 native windows start unaligned, 291 exceed the request,
and 22 discard an insufficient aggregate before choosing an interior hint.
Another 95 failed searches retain a nonzero insufficient size while setting
the offset to the chunk end. All these behaviors are preserved.

Numeric minima are redundant on the tested valid inputs. The array capacities
are private setup facts, not a Linux-wide maximum. The request/alignment ranges
come from source validation, but this prototype does not recover them across
all real callers or encode the caller's power-of-two check in the verifier.
Tests use valid powers of two. Checked private read/write adapters leave live
typed metadata, locks, ownership and compiled re-entry open. No timing claim.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [native controls](native.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-percpu-fit-source-bound-20261012-01/` and
`-02/`. Run one executes both guests with compact verifier statistics. Run
two loads only the exact seven admitted objects with full logs; it executes
no source entry. Named scan/group successes, work/states, loaded sizes and
image match. No verifier limit or program is changed for logging.

LLVM 18.1.3/BPF v3; existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0/binutils 2.42. Four vCPUs/1 GiB per guest. This is not pristine
upstream Linux or WK's current L1 image. No new KOperation, native registration,
product edit or whole-image batch. The [native-set plan](../../../../../docs/native-set.md)
is followed; completed WK native-set ranking remains pending at selection.
Canonical IR/BTF/image stay in place; only the selected derived unit is retained.
LLVM transformation and libbpf control are C++; Python orchestrates/reports.

```sh
python3 experiments/proto/archive/loops/percpu-fit-source-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/percpu-fit-source-bound/retry.py \
  --raw results/<fresh-run> --out results/<fresh-named-loads>
python3 experiments/proto/archive/loops/percpu-fit-source-bound/extract.py \
  --raw results/<fresh-run> --retry results/<fresh-named-loads>
```

If WK retires the prepared module, decompress the retained small `source.bc.gz`
and pass `--selected <derived-unit-path>`. Expanded work is removed after
compressed evidence is retained.

Next distinct candidate: `pcpu_find_block_fit`'s populated-page check and
search restart, subject to WK's completed native-set ranking.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
