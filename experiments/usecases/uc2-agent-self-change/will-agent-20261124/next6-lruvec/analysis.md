# Folio accounting wrapper proposal (RQ7, RQ5)

Question: can expanding the existing mod_lruvec_state wrapper inside a
build-reached lruvec_stat_mod_folio reduce task time through the existing
component path? The original function was sampled once in libbpf1449's mixed
BUILD window, and zero times in Linux1448; these are not task attribution.
Item6 service windows supply context (nginx4, Redis0, PostgreSQL2 samples).

Before writing this candidate C, original-only diagnostic1824 actually hit
the loaded JIT entry in make PID/TGID15981. The capture has5478 hits including
busybox308 and Python5169 before its first expected make hit; these include
setup/controller activity, not a per-build total or effect estimate. Its build
observer completed and detached OK. At this report's cut, final services and
restoration of that original diagnostic are pending. No wrapper-branch hit,
full isolation proof or debugger performance comparison is claimed.

Setup: frozen c642 kernel/Native image, existing source producer1827, one
mm/memcontrol.c root. The proposed C expands only the existing wrapper's node
update then memcg-disabled branch and memcg update, preserving RCU, untracked
folio handling, values and order. Compilation/binding completed0. Executable
section bytes changed from584 to2008; this is code generation only. Neither
image nor compiler/verifier/benchmark settings changed.

| Body | Ordinary verdict | Item19 report | Published | Task time |
|---|---|---|---|---|
| original | verified, load_error0 | accepted original baseline | original diagnostic only | diagnostic, not a gain |
| inline wrapper | rejected, -22 offset_bounds at74 | rejected; normal rejection retained | no | unmeasured |

The candidate diagnostic is: value -2147483648 makes trusted_ptr_ pointer be
out of bounds. Full log15, source/BTF report, unresolved premises and original
control remain in candidate-sites-1828. That report does not refute source
semantics or supply missing contracts. No guard, verifier relaxation, new
permission or trusted fallback is added to force admission.

Conclusion: refused before measurement. No candidate entry witness, task-time
cohort, service p99 or candidate integrity result exists. Time to first kept
gain remains null. The original observer's data does not substitute for these
missing candidate results. All raw data remains at the paths in the plans and
result receipts; neither this candidate nor a completed timing cohort is rerun.
