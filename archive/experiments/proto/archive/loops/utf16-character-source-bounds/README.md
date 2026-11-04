# Complete a bounded character conversion before returning

## Question

Can source bounds make `utf32_to_utf8` a complete separately verified call
inside `utf16s_to_utf8s`, leaving only its two input loops to suspend?

WK STATUS's BusyBox blockers/next layer, the BusyBox loop/complexity worklist
and existing prototype READMEs were checked first. WK `184705Z` records
`utf16s_to_utf8s` as `verifier_limit` on 841 overlapping BusyBox paths.
The [earlier conversion prototype](../../../../../../experiments/proto/archive/loops/utf16-conversion-verified-steps/README.md)
already measured four back-edge cuts, including width selection and individual
continuation-byte stores. Those cuts are controls here. The new question is
recovering a maximum through selected immutable table fields and keeping the
resulting output-writing helper as one ordinary returning call.

## Setup and source bounds

C++ consumes the complete canonical Linux caller, its actual helper and the
original seven-row `utf8_table`. The configured layout has 32-byte rows:
`cmask` at 0, `cval` at 4, `shift` at 8, `lmask` at 16, `lval` at 24.
The runner extracts only those bodies/global in place, or reuses their small
compressed extraction. Python only builds, orchestrates and reports.

The helper's width-loop stop index is `umin(capacity - 1, 5)`; LLVM scalar
evolution derives **maximum trip count 6**, not an exact trip count. Its
source codepoint guard rejects values above `0x10ffff` and surrogate values.
After expansion and constant folding, selected table shifts are bounded by
18. Scalar evolution then derives **maximum trip count 3** for the loop
subtracting six before each continuation-byte store. Earlier capacity exits
remain; neither count is an invented input/output cap.

Separate four-vCPU KVM boots execute original native Linux bodies and the BPF
forms. Native retains the actual helper call and source table; an observed
clone matches its results/output and records the source accesses. Compiled
forms use private input/output objects and checked access helpers. The
four-cut control reads an equivalent private table. Expanded forms fold
immutable table reads; their remaining input reads and output stores must
match the original subsequence exactly. Table bounds come from the source
initializer, not the private copy.

The reused WK image is Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the already approved generic checker extensions, with verifier
analyses and limits unchanged. It differs from historical full WK and latest
scoped WK images. This is source execution on private buffers, not a live
kernel conversion or BusyBox closure run.

## Exact transformation for U

1. Work on the actual complete character helper before inlining it. Prepare
   each selected loop with LoopSimplify and loop-closed SSA. Obtain LLVM's
   constant **maximum**, preserve loop-closed SSA during full expansion, and
   retain every original early exit. Refuse this recipe without the proven
   maximum; the prototype selects only maxima at most eight.
2. Expand width selection by its derived maximum six. Fold immutable loads
   after expansion. A selected field may load through a PHI of constant row
   pointers: build a value PHI with each original predecessor's own constant
   field. Check initialized allocation bounds; refuse volatile/atomic,
   mutable, unsupported, cyclic or undefined cases. The source initializer
   and codepoint guard now expose the shift bound across the row join.
3. Scalar evolution derives maximum three for continuation emission. Expand
   that loop with its original store order and exits. The helper now has no
   loop. It still checks NULL output, invalid codepoints and capacity, returns
   the original zero/error/width result, and stores no prefix of a character
   when its width does not fit. No handwritten UTF converter replaces it.
4. Keep the actual body in global, default-visible, `noinline`
   `character_complete(i32 codepoint, i64 output_address, i32 capacity) -> i32`.
   Give it matching scalar BTF and restore visibility after cloning. The
   scalar output address belongs only to this checked private fixture. In
   the body it maps to the original output pointer; each source byte store
   calls the checked writer. This adds no live pointer or write authority.
5. Replace the caller's actual helper call with this ordinary returning call.
   Preserve its negative-result branches, original width-based pointer/count
   updates and original ASCII path. Cut only the two remaining input loops
   using the unchanged conservative cross-block SSA/PHI spill rule. The
   helper owns **no continuation or saved cursor**. All bytes of one character
   are written before it returns; they remain separate ordered stores, with
   no new atomicity claim.

Variants: 0 uncut control; 1 all four cuts; 2 expand both inner loops and
inline the finite helper before two cuts; 3 keep the finite helper separate
before two cuts. Variant IDs are not budgets. Comparing 2 and 3 holds source
bounds and access histories fixed while changing the call boundary.

**Variant 3 cuts and resumption:**

| Phase | Cut, after original predecessor work | Saved copies before pending | Resume |
| --- | --- | --- | --- |
| 1 | `utf16s_to_utf8s.bb.15 -> bb.2`, only when remaining input and output counts are positive | 45→25 next output, 44→26 capacity, 43→27 next input, 42→28 count, 45→46 exit output | Enter `bb.2`; reload the new outer state and initialize the next input scan. Do not emit the completed character again. |
| 2 | `utf16s_to_utf8s.bb.7 -> bb.3`, after ignoring a surrogate/error result and testing positive input count | 32→29 next input, 31→30 count, 48→46 current exit output | Enter `bb.3` directly; retain outer output/capacity reloads 48/47. Read this input unit. A malformed high surrogate leaves its peeked successor unconsumed, so read it again. |

The same source edges are retained in variant 2 with different spill numbers;
[boundaries.csv](boundaries.csv) gives its exact copies and all four control
cuts. Width selection and continuation emission have no cut in variants 2/3.
Phase 0 captures arguments once. Pending returns 0 with result sentinel intact.
Completion publishes the original i32 length bits in word 5, writes phase 3
and returns 1. Done re-entry is unchanged complete; NULL/unknown phase returns
unchanged invalid (2). Variant 1 completes at phase 5. No total input, output
or invocation limit is introduced; the controller's guard is diagnostic.

**Variant 3 saved record: 53 eight-byte words / 424 bytes, 47 spills.** Source
integers are zero-extended as bits and truncated back on use. The fixed map
still reserves 128 frame words; it does not shrink with this record.

| Words | Meaning |
| --- | --- |
| 0–3 | Initial input pointer, input-count i32 bits, endian, output pointer |
| 4–5 | Phase and result/sentinel |
| 6–10 | Captured input, count, endian, output and capacity bits |
| 11 | Endian-swap predicate |
| 12–13 | Current converted UTF16 unit, narrow/wide copies |
| 14–15 | Input after one unit and remaining count |
| 16 | Peeked, endian-converted successor unit |
| 17–19 | Paired codepoint, input after two units, remaining count |
| 20 | Character helper's i32 result bits |
| 21–22 | Multibyte next output and remaining capacity |
| 23–24 | ASCII next output and remaining capacity |
| 25–28 | Outer PHIs: output, capacity, input, count |
| 29–30 | Inner input-scan PHIs: input and count |
| 31–32 | Ignored-input PHIs: count and input |
| 33–35 | Helper-entry PHIs: count, input, codepoint |
| 36–38 | Helper-success exit PHIs: count, input, width |
| 39–41 | ASCII exit PHIs: unit, input, count |
| 42–45 | Completed-character latch PHIs: count, input, capacity, output |
| 46 | Final output-pointer PHI |
| 47–52 | Cross-block PHI reloads: capacity, output, scan count/input, consumed input/count |

The fifth initial argument comes from staged `control[2]`, captured once into
word 10. It is not a source read. Demotion can write conservative exit-PHI
cells in a predecessor before its conditional branch, including on paths
that do not take that exit. The full record audit checks those writes too.
[saved-state.csv](saved-state.csv) maps every word in all three transformed
forms to the actual IR definitions and reloads.

## Result

| Form | Work, limit 1,000,000 | BPF slots | JIT bytes | Record | Pending returns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Uncut | Rejects at 8,193 jumps; 49,197 work | — | — | — | — |
| Four cuts | 804 | 549 | 3,064 | 544 B | 80,160 |
| Expand, inline, two cuts | 888 | 582 | 3,286 | 528 B | 32,012 |
| Expand, separate call, two cuts | 793 | 516 | 2,867 | 424 B | 32,012 |

The separate form saves 120 record bytes and 48,148 pending returns relative
to four cuts. Its finite helper uses 16 backend stack bytes; the step uses
zero. The caller, helper and accessors receive named independent checks.
Work includes all loaded functions. The backing map remains 200,800 bytes.
No timing comparison or speed ranking is claimed.

All **1,976 original cases / 5,928 compiled comparisons match**, zero errors.
The independent report reconstructs 188,712 control events and 101,096 retained
events in each expanded form, every full 3,144-byte final input/output image,
and every captured word/input byte at **32,012 separate-form pending returns**.
Control/inlined forms additionally check every ordered prefix and output prefix
in KVM; their full spill records are not independently modeled. Coverage
includes four endian selections, 448 guarded cases, 288 short-capacity stops,
152 incomplete-pair cases, low/malformed/valid surrogates, NUL, inputs through
257 units and INT_MAX input/output counts. The helper's invalid-codepoint
`-EILSEQ` route remains verified but is not dynamically reached by valid
UTF16 construction. These finite tests are not a proof for every live buffer.

## What it teaches

An immutable selected field can expose the next loop's maximum: six width
visits become a shift bound, then at most three continuation stores. Keeping
that finite output-writing body as a returning function avoids spilling its
internal values into the caller's continuation. Here it improves record,
code and proof work; expanding and then inlining loses much of that benefit.
U can derive these bounds and preserve the original error/capacity exits
before choosing the two input cuts.

Live buffer authority/lifetime, aliasing, concurrency and runtime resumption
remain open. There is zero original WK admission or BusyBox closure gain.
No product change, native entry, KOperation, checker/budget change or
whole-image batch is included.

[Analysis](analysis.md), [measurements](measurements.csv), [bounds](bounds.csv),
[audit](audit.csv), [coverage](coverage.csv), [cases](cases.csv).
Compressed raw: `results/proto-utf16-character-20261014-preflight/`,
`-preflight-02/`, `-01/`, `-02/`. Canonical IR/BTF/images are reused in place.

```sh
python3 experiments/proto/archive/loops/utf16-character-source-bounds/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/utf16-character-source-bounds/extract.py --raw results/<fresh>
# Include the publication's SSA-name-only comparison:
python3 experiments/proto/archive/loops/utf16-character-source-bounds/extract.py --raw results/proto-utf16-character-20261014-02 --before results/proto-utf16-character-20261014-01
```
