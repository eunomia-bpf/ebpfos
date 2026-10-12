# Constant-table selection after nested suspension

`lookup_constant` was the next listed target after uprobe lookup. The completed
WK BusyBox table records eleven overlapping paths and a loop-bound rejection.
The current native-aware wave has compilation results but no completed
admission/ranking at selection. These paths are priority evidence, not claimed
new admissions. No whole-image batch was run.

## What ran

`results/proto-constant-lookup-20261012-preflight/` retains one recursive
extraction from canonical `20261006-2d3e88d9f/linked-ir.bc`, read in place. The
body already inlines `__lookup_constant` and calls real Linux `strcmp`.
`shape.cpp` inlines that helper for the observation clone and compiled form;
the original native body keeps the call. Helper renaming avoids interposing
on the controller's libc. It removes diagnostic debug/fentry bindings without
rewriting Linux's table/comparison instructions. There is no assembly to lower.

`results/proto-constant-lookup-20261012-02/` retains LLVM 18.1.3 builds, derived
bitcode, objects, frozen C++ sources, unchanged generic cut, transport and all
commands compressed. Separate KVM guests run original/observation-clone native
code and admitted compiled code. Both guests use four vCPUs, 1 GiB RAM and the
existing #63 image identified in the README and command records. This actual
dirty Linux image is neither pristine upstream nor the current WK L1 image.

Native checks 1,172 plans against independent first-key selection. The clone
records 159,359 reads. Compiled execution checks 2,344 requests at one/sixteen
calls per entry, comparing result bits, every ordered read and every pending
prefix, untouched source memory, result sentinel, done re-entry and invalid
phase. Both guest controllers return zero; verdict is 2,344 cases, two admitted
forms, zero errors. No native code supplies a compiled operation.

`results/proto-constant-lookup-20261012-03/` loads the exact byte-identical
accepted objects on the same image with complete 64-MiB named verifier logs.
Both `constant_lookup_step` forms verify independently; `parser_group_16`
also verifies independently. This guest does not execute the source.

## What the measurements show

The uncut private fixture rejects with `The sequence of 8193 jumps is too
complex.` after 73,747 processed instructions. This differs from the recorded
WK failure because its entry and reader contract differ. It is unexecuted.
The two cuts need 296/359 processed instructions, 21/29 total and peak states,
with the 1,000,000-instruction limit unchanged. Their code is 213/276 BPF slots,
1,141/1,426 JIT bytes; diagnostic map storage is 823,328 bytes. The saved record
is 232 bytes with 23 scalar/pointer spill cells; two source loops become zero
remaining loops. No representation was refined.

469 plans select a row; 703 reach the NULL sentinel. Empty names are compared,
not mistaken for a sentinel. The extractor walks each native trace: consecutive
row-name reads precede alternating query/key byte pairs; only an equal NUL pair
allows a single value read. A sentinel allows neither string nor value reads.
It checks first-match position and signed 32-bit result/fallback bits, including
negative values and differing duplicate values. Hidden entries beyond each
early sentinel remain unread.

Native traces independently recover 3,735 taken table edges and 71,850 taken
string edges, matching the single-step phases exactly. Both compiled forms
preserve 318,718 reads. The one/sixteen-entry forms make 75,585/4,413 pending
returns (maximum 8,240/515), retaining all work. Sixteen calls reduce entry
count; there is no execution-time or performance claim.

## Retained preparation failures and scope

`results/proto-constant-lookup-20261012-01/` retains a `-Wsign-compare`
controller build failure in its fixture offset assertion. No guest ran.
Casting the known nonnegative selected offset to its address width repairs the
assertion; neither Linux nor the generic cut changes. The unused borrowed
parser main's existing non-void-return warning remains retained and uninvoked.

The first report extraction counted the retained, uncalled comparison helper's
loop alongside the selected step's two loops. `-02/extract-scope-failure.log.gz`
and `source-loop-analysis.log.gz` retain the observation. Selecting the named
step's LoopInfo repairs only reporting. CSV extraction then passes; repeated
extraction is byte-identical. The execution evidence is unchanged.

The README gives U the exact two cuts, saved state and resumption. Private
memory checks isolate control flow and return bits; they do not establish live
Linux table/string lifetime, caller authority or compiled runtime entry. There
is no native-set registration, product change, new KOperation or WK gain.
Next distinct candidate is `rb_next_postorder`, pending WK re-ranking.

[Measurements](measurements.csv), [boundaries](boundaries.csv),
[native edges](native-edges.csv), [coverage](coverage.csv), [attempts](attempts.csv).
Publication extraction uses `--raw results/proto-constant-lookup-20261012-02
--retry results/proto-constant-lookup-20261012-03
--prior results/proto-constant-lookup-20261012-01`. Each committed CSV is at
most 1 MiB. Expanded work is removed; compressed evidence remains untracked.
