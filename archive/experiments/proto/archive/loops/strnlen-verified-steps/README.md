# Returning bounded string length

## Question

Can the unchanged loop cut admit Linux's `strnlen` while preserving its NUL
and count-exhaustion exits, full-width count and scalar length result?

The newly completed WK `wk-20261013T025513Z` records an own-body rejection:
`verifier_limit: The sequence of # jumps is too complex.` Its table has the
direct `copy_string_kernel -> strnlen` edge; BusyBox's canonical trace records
seven calls to `copy_string_kernel`. The 843 overlapping blocked paths are
graph reach, not a measured count of calls to this callee or a predicted
admission gain. Existing prototype READMEs contained no measurement of
`strnlen`. See [priority.csv](priority.csv).

## Small setup

Extract only the canonical function, with its original byte pointer and
unsigned 64-bit count. Its result remains unsigned 64-bit length. The C++
LLVM program retains the source control flow and uses the existing
[integer-parser cut](../integer-parser-verified-steps/shape.cpp) unchanged.
Compare the uncut function, one returning step, and sixteen ordinary calls
to that step. There is no source count clamp, further state encoding work,
native registration, new KOperation or product compiler change.

Native Linux runs separately in a four-CPU, 1 GiB KVM guest. The original
canonical body and a clone recording its byte reads must both match a small
length model on identical inputs. The BPF guest uses `BPF_PROG_TEST_RUN` to
execute its admitted entries, with no native Linux call providing the length.
Checked private arrays provide source bytes. Their scalar addresses and
bounds establish only the fixture's memory contract.

The 753 cases cover counts 0 through 8,192 around byte, word and entry-group
boundaries; two starting offsets; no NUL, first/last/middle NUL, repeated NUL,
and a NUL only beyond the requested count. Other cases cover every nonzero
byte value and counts around `2^32`, `2^63`, and `UINT64_MAX`, with early NULs
at offsets 0, 1, 17, 129 or 511. Forty cases have counts above `UINT32_MAX`.
Those counts remain full-width, but terminate within the allocated array.
Every compiled entry's read prefix must match native. All source bytes must
remain unchanged, and pending returns must leave the result untouched.

## Exact transformation for U

Source block `2` (`bb.0`) checks the initial count. Zero completes with zero
without reading a byte. Otherwise block `4` (`bb.1`) computes the original
end pointer and initializes the loop's remaining-count and current-pointer
PHIs. Block `6` (`bb.2`) reads the current byte. NUL exits immediately using
that current pointer to calculate the length.

There is one cut: source block `11` (`bb.3`) to `6` (`bb.2`). It is taken only
after the byte was nonzero, the source decremented the remaining count and
advanced its byte pointer, and the decremented count remained nonzero. Save
that positive remaining count and advanced pointer into their incoming PHI
cells before returning pending. Preserve the original pointer and original
end pointer for the source's result calculation.

Resume directly at block `6` and read the saved next byte. Do not repeat the
initial count test or restart at the original pointer. If the last allowed
byte was nonzero, the latch takes the original count-exhaustion exit within
the same entry, using the original end pointer. No pending return or extra
byte read follows that final counted byte. Thus both exits publish the
original pointer difference: the current pointer on NUL, or the original
end on count exhaustion. For very large counts with early NUL, the computed
end is never dereferenced or selected as the return pointer.

The existing cut demotes cross-block values and PHIs, repeats cross-block
demotion after PHI demotion, and redirects only that taken back edge.
Predecessor updates execute before the pending return. Its unchanged record
has 16 full-width cells / 128 bytes, including ten spills. One source loop
becomes zero loops inside the returning step.

| Cells | Exact contents |
|---|---|
| 0–1 | Original byte pointer and unsigned 64-bit count |
| 2–3 | Reserved argument cells, unused |
| 4 | Phase: 0 first entry, 1 next byte, 2 complete |
| 5 | Final unsigned 64-bit length, written only on completion |
| 6–7 | Captured original pointer and count |
| 8 | Original end pointer computed before the loop |
| 9–10 | Decremented count and advanced pointer from the latch |
| 11–12 | Remaining-count and current-pointer PHI incoming values |
| 13 | Exit pointer PHI: original pointer, original end, or NUL pointer |
| 14–15 | Current-pointer and remaining-count PHI reloads saved for cross-block uses |

Status is 0 pending, 1 complete, 2 null record or invalid phase. Completed and
invalid-phase entries perform no further read or mutation. The sixteen-call
group stops on completion or invalid status, and another entry continues a
pending source call. It imposes no maximum source iteration count. The driver
ceiling of 32,768 entries and observer capacity of 8,192 events are diagnostic
failure limits. The largest measured scan completes in 8,192 source steps
with exactly 8,192 reads.

## Result and what it teaches

| Form | Load | Processed instructions, limit 1,000,000 | Executed comparisons |
|---|---|---:|---:|
| Uncut | Jump sequence reaches 8,193 | 106,504 | 0 |
| Returning step | Accepted; named global step independently checked | 138 | 753 |
| Sixteen-call group | Accepted; named step and group independently checked | 180 | 753 |

All 1,506 comparisons match original Linux and its observation clone,
including 649,064 ordered reads and 343,842 pending returns. Each form covers
553 NUL exits and 200 count exits, including 14 zero-count cases with no
reads. Every nonzero byte value is tested. Result, access, read-prefix,
input-byte, pending-result, completed-phase and invalid-phase errors are zero.
The one-step form has up to 8,191 pending returns; the group has up to 511.

The useful compiler shape is to save the advanced pointer and positive
remaining count after the latch's test, then resume the existing load header.
The count-exhaustion branch stays inside that step and the original exit PHI
still determines the length. The measurements establish those semantics on
the fixture; live buffer authority, legal caller context, record placement
and compiled runtime re-entry remain compiler/runtime obligations. No
whole-image admission or closure gain is measured.

Clang/LLVM 18.1.3 targets BPF v3. Both guests reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3 / binutils 2.42.
[context.csv](context.csv) records the unchanged image hash. Its verifier
analyses, JIT and budgets are unchanged. This is the existing dirty diagnostic
image, distinct from the L1 image used in the completed WK selection.

## Evidence and reproduction

The native guest completed before host orchestration stopped during the
initial compiled-guest transition. That first compiled attempt exported no
verdict. [resume.py](resume.py) executed the saved controller, BPF objects and
native oracle on the same image, without rebuilding or changing the source.
The resumed compiled guest supplies all reported compiled comparisons.
Partial serial output is retained; no failed attempt is counted as success.

See [analysis.md](analysis.md), [measurements.csv](measurements.csv),
[native.csv](native.csv), [cases.csv](cases.csv), [exits.csv](exits.csv),
[wide-counts.csv](wide-counts.csv), [boundaries.csv](boundaries.csv) and
[attempts.csv](attempts.csv). Compressed raw source, commands, objects,
verifier logs and KVM outputs remain untracked under
`results/proto-strnlen-20261013-preflight/` and
`results/proto-strnlen-20261013-01/`. Canonical IR, BTF and images were reused
in place.

```sh
python3 experiments/proto/archive/loops/strnlen-verified-steps/run.py \
  --out results/proto-strnlen-rerun
python3 experiments/proto/archive/loops/strnlen-verified-steps/extract.py \
  --raw results/proto-strnlen-rerun \
  --preflight results/proto-strnlen-20261013-preflight
```
