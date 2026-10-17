# NUL and count exits in a returning length calculation

Selection uses the newly completed WK `wk-20261013T025513Z`, with the actual
own-body rejection for `strnlen` at the jump limit. BusyBox's traced
`copy_string_kernel` directly calls it in the retained graph. Seven caller
events and 843 overlapping blocked paths select this compiler question;
they are not measured callee invocations or projected admission gains.

`results/proto-strnlen-20261013-preflight/` retains one canonical leaf
extraction and its configured IR, without execution claims.
`results/proto-strnlen-20261013-01/` retains frozen C++ sources and controller,
the unchanged generic cut, compressed IR/objects, build commands, native
results and the resumed compiled KVM results. Native executes the original
canonical body and its observation clone on all 753 fixtures. Both agree
with an independent length model and preserve all input bytes.

Host orchestration stopped after native completion, during the initial
compiled-guest transition. The initial compiled attempt has 415 bytes of
partial serial output and no exported verdict. Its execution outcome is
unknown. Recovery uses exactly the saved controller and three BPF objects,
completed native oracle and same image; it changes no compiler code, source
or instructions. The resumed guest completes with return code zero. Its
outputs are also available under `compiled-resume/`; `compiled/` is the
report copy of that same completed stream. Recovery compresses surviving
serials before removing expanded work. The extra native serial whose name
contains `interrupted` is a duplicate of the completed native stream, not a
second native attempt or failure.

The uncut form rejects at 8,193 jumps after 106,504 processed instructions.
The one-step and sixteen-call forms admit at 138 / 180 processed, with the
1,000,000 budget unchanged. The named global step is independently checked,
and the group has its own named check. The record keeps the previous
full-width representation: 16 cells / 128 bytes, ten spills, one cut and
zero loops in the step. No count clamp or encoding refinement is used.

All 1,506 actual compiled comparisons match the separate native run, with
649,064 ordered reads and 343,842 pending returns. Per form, 553 NUL exits
and 200 count exits match; the latter include 14 zero-count cases with zero
reads. Forty native fixtures have counts above `UINT32_MAX`, ending at an
early NUL within the buffer. All 255 nonzero byte values are tested. Source
data is unchanged, and result, access, prefix, pending-result, completed-phase
and invalid-phase errors are zero. Count exhaustion completes in the entry
that consumed the final counted byte, without another byte read.

The first extract assumed the compact WK archive retained the live table's
`verifier_class` field. It retains `failure_cause` and `own_body_verdict`;
the report now checks the recorded normalized cause and rejected verdict.
This report-schema repair changes no measurement. The recovery helper's
committed cleanup now archives only the partial compiled serial; its first
version also retained the harmless duplicate completed native serial.

The README gives U the exact latch/header, predecessor updates and all
saved cells. These measurements establish control flow on private data.
Live memory authority, lifetime, caller context and compiled re-entry remain
open. [context.csv](context.csv) records the existing dirty diagnostic
image; the completed WK selection used a different L1 image. Whole-image
admission and closure gains remain unmeasured.
