# U / V / P / RT handoff

U: run `shape <published.bc> fused <out.bc>` to share pure arithmetic, then
`shape <published.bc> inline <out.bc>` for sharing plus inlining. The matcher
uses expression identity, dominance and a proved i32 range, without source
names. It preserves all load/check/loop blocks. The measured harness expects
three matches in this frozen cohort; that count is not a product rule.
Sharing is the first recommendation: it removes all three loops' eight-byte
spills and saves 11–15 ns on four-CPU sums. Inlining adds 2–5 ns savings while
expanding text and verifier work. Preserve both forms for compiler policy.

V: normal independent verification succeeds for all original bodies in both
forms, including the non-sleepable entry context. No new pointer, nonnull,
write-authority or trust assertion is introduced. Range evidence applies
only to sharing the scalar index. Per-CPU pointer lookup and NULL failure
remain; no timing argument permits deleting either. A cleanup-only control
is instruction-identical in every original root.

P: native loops use a bit scan and direct indexed per-CPU address calculation;
compiled loops retain software bit scanning and a per-CPU pointer helper.
After both changes the four-CPU sums still cost 30–31 ns versus 9.4 ns native.
The next compiler question is preserving a checked CPU-index/address relation
through real per-CPU storage lowering. Any direct address form needs the real
allocation bounds and NULL contract; this prototype does not establish them.
The leaf's 3.1 ns excess is combined code/helper/check cost, not an isolated
helper benchmark.

RT: same `context-component` 106-original input as the preceding record-read
study, same image-03 BTF and real global/per-CPU bindings, same 55 declarations.
The two derived complete objects load normally and in the non-sleepable entry
context. The exact object hashes, compiler shapes and code are retained here;
no second switch framework is added. Diagnostic binding updates four fixed
call sites outside timed windows and pins resident programs. It supplies no
new live Linux entries, BusyBox workload evidence, all-task quiescence or
rollback journal. RT retains ownership of those operations and its last
published 110-active group remains a separate result.

[Analysis](analysis.md), [paired gains](paired-gains.csv),
[full 106-root census](ir.csv), [remaining timing coverage](coverage.csv).
