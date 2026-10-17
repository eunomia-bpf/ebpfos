# Returning steps for mount lookup

**Question.** Can a generic loop cut admit Linux's actual `__lookup_mnt`
while preserving its two pointer comparisons, address-derived bucket selection
and first matching mount, with verifier limits unchanged?

**Setup.** Extract this one leaf from durable canonical Linux IR. Reuse the
parser prototype's C++ transformation to spill live values and return at the
backedge. Compare one or sixteen finite calls per entry with the extracted
original running in a separate native KVM guest. Private fixtures cover 380
bucket chains of 0–1,024 nodes, misses, first/middle/last hits, duplicates and
each combination of mismatched parent and mountpoint. No whole-image run.

**Result.** Unsplit rejects: `infinite loop detected at insn 83`. Both returning
forms admit and complete all 760 comparisons with zero errors. Each form
preserves 53,144 ordered reads and unchanged input bytes. A 104-byte record
retains the result sentinel through all 23,098 pending returns combined.

| Calls per entry | BPF slots | JIT bytes | Processed instructions | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 186 | 910 | 268 | 21,802 |
| 16 | 249 | 1,195 | 400 | 1,296 |

Both logs independently verify the step; the sixteen-call group also verifies
independently. The processed-instruction limit remains 1,000,000.

**What it teaches.** Returning at the existing backedge handles a two-key
linked walk without inventing a chain bound. The source still skips the
mountpoint read when the parent differs and stops at the first match.
Pointer hashing requires a separate bucket check for each actual allocation:
native and BPF choose different buckets in 280 cases per form. Node identities
and subsequent reads still match. Encoded pointers and nofault reads leave
typed mount authority, lifetime, RCU ordering and compiled re-entry open.
This measures a leaf transformation, not live mount operations or a kernel
boot. There is no cycle measurement or predicted whole-image admission gain.

See [analysis](analysis.md), [measurements](measurements.csv),
[case comparisons](cases.csv), [native results](native.csv),
[source layout](layout.csv) and [attempts](attempts.csv).
Compressed raw: `results/proto-mount-lookup-verified-steps-20261012-01/` and
`results/proto-mount-lookup-verified-steps-20261012-02/`. The first controller
build omitted a fixture header; no guest ran in that attempt.

```sh
python3 experiments/proto/archive/loops/mount-lookup-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/mount-lookup-verified-steps/extract.py \
  --raw results/proto-mount-lookup-verified-steps-20261012-02 \
  --failed-build results/proto-mount-lookup-verified-steps-20261012-01
```

## Exact compiler shape for U

The sole cut is source block `28` → `.preheader` in `__lookup_mnt`. The current
node failed its parent comparison or its conditional mountpoint comparison;
the source has already read `mnt_hash.next` and established that it is
non-NULL. Save that **next** node as the header's incoming cursor, then return.
Resumption performs the next node's parent comparison. It neither repeats
the previous node's comparisons nor rereads its next link. A NULL next link
and the first matching mount remain normal completion exits.

The address-derived bucket computation and initial bucket-head load precede
the loop and are performed once. The 13-cell/104-byte unchanged record has
fixture-global base in 0, the two search pointer identities in 1/2, phase in
4 and result in 5 (3 unused). Seven demoted cells retain the two search keys,
current/incoming node and exit/join values. Phase 0 captures and selects the
bucket, 1 resumes `.preheader`, and 2 is complete. The edge stores precede
phase 1 and pending return 0; completion stores the pointer result and phase 2
and returns 1. NULL/invalid phase returns 2. Sixteen ordinary finite calls
group steps without a chain cap. The
[shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
applies unchanged. Source labels here precede wrapping, which can rename
blocks. Typed pointer identity, RCU ordering and lifetime remain open.
