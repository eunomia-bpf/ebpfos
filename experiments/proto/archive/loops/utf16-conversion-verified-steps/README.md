# Resume UTF16 conversion through ignored input and partial output

**Question.** Can the unchanged generic loop cut admit Linux
`utf16s_to_utf8s` with its actual `utf32_to_utf8` callee, preserving surrogate
handling, capacity stops and every output prefix? WK `140427Z` records this
verifier-limit failure on **841 overlapping BusyBox paths**. No existing
prototype README measures this containing function. [Selection](priority.csv).

**Setup.** Extract both original canonical LLVM 18.1.3 bodies and the original
read-only UTF8 table. Native retains the call; observed/split forms inline the
actual callee. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests execute 1,976 plans:
ASCII and two/three/four-byte output, valid and malformed surrogate pairs,
NUL, incomplete pairs, four endian selections, short/negative/maximum signed
counts, capacity boundaries, and inputs through 257 units. Guarded NULL
arguments exercise nonpositive-count exits. Original and observed native results
and full output buffers match an independent converter model. Fresh source
bytes are restored before the observed call.

**Result.** Unsplit rejects its 8,193-jump sequence after 49,197 processed
instructions. Step and grouped form admit independently with the instruction
limit unchanged at 1,000,000. All **3,952 compiled comparisons** preserve results,
**255,416 ordered reads**, **122,008 byte writes** and complete output buffers,
zero errors. Each pending prefix matches native, including partially written
multibyte characters, while the final result remains unpublished. Input/table
bytes and output guards remain unchanged. Done and invalid phases leave all
storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 549 / 3,088 | 804 / 46 | 80,160 |
| 16 | 612 / 3,373 | 867 / 54 | 4,580 |

Both retain 62 conservative full-width spills in a 544-byte record. Its encoding
is unchanged; the private map holds the record, original table, input/output
bytes and history. This measures acceptance and behavior, not runtime cost.

**What it teaches.** Ignoring input and completing output are separate progress
paths. A malformed high surrogate peeks at its successor but does not consume
it; the resumed input loop reads that unit again. Width selection consumes no
output bytes, and failure to fit a character stops before its first store.
Continuation-byte cuts occur after a store, so resumption must retain the shift
and advanced output pointer without repeating a byte. The outer input/output
state must survive both nested searches, including the original output base
used to calculate the final length.

## Exact compiler shape for U

The retained `PRE_CUT` listing names four conditional backedges:

| Phase | Taken edge | Saved source state and resumption |
|---:|---|---|
| 1 | `utf16s_to_utf8s.bb.15` → `utf16s_to_utf8s.bb.2` | Store remaining input `%118`, next input `%119`, remaining output capacity `%120` and next output `%121` into header PHIs `%22`, `%21`, `%20`, `%19`. Both counts passed their positive checks. Resume the next completed-character iteration; do not repeat its predecessor's stores. |
| 2 | `utf16s_to_utf8s.bb.7` → `utf16s_to_utf8s.bb.3` | Store advanced input `%40` and remaining input `%39` into PHIs `%23`/`%24`. Keep current outer output `%19`, capacity `%20` and endian choice `%18`. Resume by reading this input unit. A low surrogate consumed one unit; a malformed high consumed only itself, so its peeked successor is read again. |
| 3 | `utf32_to_utf8.bb.7.i` → `utf32_to_utf8.bb.4.i` | Store next table entry `%105` and incremented width `%73` into PHIs `%71`/`%72`. Retain codepoint `%63`, table-stop index `%70`, outer output `%19`/capacity `%20`, consumed-input pointer `%59`/count `%58`, endian choice and original output base `%12`. Resume with the next table mask read. No byte of this character has been written. |
| 4 | `utf32_to_utf8.bb.6.i` → `utf32_to_utf8.bb.6.i` | After the current continuation store, put decremented shift `%96` and advanced output `%97` into PHIs `%94`/`%95`. Retain codepoint `%63`, chosen width `%73`, original output base and the same outer input/output state. Resume by decrementing shift again, advancing once, then writing the next continuation byte. Do not repeat the leading or previous continuation store. |

Each cut stores predecessor PHI values before pending. The shared transformation
spills every cross-block value and PHI, including conservative exit values and
cross-block copies of demoted outer PHIs. Thus a nested header can resume
without traversing the outer headers that originally defined its output,
capacity or consumed-input values. The raw pre-cut and final IR retain all
62 cells; the source value groups above specify the state required at each
edge. No cell shrinking, packing or relative-pointer encoding is introduced.

Entry checks signed input/output counts. Nonpositive counts return zero without
any source read/store. Endian value 2 swaps 16-bit reads; other selections use
the native little-endian representation in this guest. The ignored-input loop
stops at NUL. It consumes lone low surrogates, drops malformed highs without
consuming their peeked successors, and consumes both units of valid pairs.
An incomplete high at the input-count end stops before peeking. The helper's
width loop reads successive masks; exhaustion of available capacity returns
`-EOVERFLOW`, causing the outer function to stop without a partial character.
Once a width fits, it reads shift/value fields, stores the leading byte, then
stores continuation bytes. Only completion updates outer output pointer and
capacity. The source's `-EILSEQ` retry route also remains in the IR; valid UTF16
units/pairs do not exercise that helper error. This is measured coverage, not
an unexecuted error-path claim.

Words 0–3 capture input pointer, signed input count, endian and output pointer.
The fifth initial argument, maximum output count, is staged in the private
map's `control[2]` and loaded once in `capture`; it is then spilled by the same
cut. It is not an extra source read or a new carried-state encoding. Native
receives all five original C arguments directly. Word 4 selects entry (0),
a saved header (1–4), or complete (5); word 5 publishes length only at
`utf16s_to_utf8s.bb.16`. Status is pending 0, complete 1, invalid phase/null
record 2. The wrapper calls at most sixteen finite steps and stops on
completion; it adds no input/output cap. The native-history parser recovers
**27,144 completed-character, 4,868 ignored-input, 33,160 width-search and
14,988 continuation-byte backedges** and reproduces both forms' phase counts,
including groups crossing several phases. [Boundaries](boundaries.csv).

The 32-byte table record has `cmask` 0, `cval` 4, `shift` 8, `lmask` 16 and
`lval` 24; the original seven-entry initializer occupies 224 bytes. Native
keeps that initializer in `probe_utf8_table_native`; observed native reads its
actual bytes and normalizes their offsets. The eBPF private table is copied
from those original compiled bytes and its global-address operand relocated
to that table. The private writer admits only output-byte offsets. Its store
is outlined behind a relative-index argument so the checked index is the one
used in the map address. This fixes a diagnostic adapter, not the Linux
conversion or its saved-state representation.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-utf16-conversion-20261013-05/`; host inspection and attempts
`-01/` through `-04/` retain the build, private-writer and missing-function-info
failures. The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Live buffer authority/lifetime, aliasing/concurrency and same-context
compiled re-entry remain open. No product edit, original WK gain, native-set
entry, KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/utf16-conversion-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/utf16-conversion-verified-steps/extract.py --raw results/<fresh-run>
```

Canonical IR, BTF, libbpf and image are read in place. C++ transforms LLVM and
controls libbpf; Python orchestrates and reports.
