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
observer completed and detached OK. The final original-only diagnostic completed0 with all three services and
normal restoration (details below). No wrapper-branch hit,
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

## Completed original entry diagnostic1824

The one full libbpf build witness completed0. make PID/TGID15981 actually
entered the loaded verified original body; observer arm/remove/detach were OK.
Build/ELF, all three client/worker statuses, five named byte snapshots and final
pg_amcheck return codes are0. Original publication/restoration are1/1, with
verified1/trusted0 and publication/restoration/pipeline errors0. No nginx
connect/read/write/timeout/HTTP errors were reported.

The diagnostic service p99s are nginx816.17ms, Redis SET335.615ms and
GET44.927ms, PostgreSQL2675.071ms. Build wall time62.457911665s is debugger
instrumented and is not a performance result, paired baseline or kept gain.
These metrics and the raw receipts are in original-witness-1824/result.json.
The named after-withdraw byte snapshot precedes actual outer restoration;
normal loader restoration does not turn that snapshot into post-restoration
byte evidence. The5478 prefix hits include setup/controller activity and end
at first expected make; they are not complete build call counts.

This closes the original reach diagnostic, not a positive case2 result. The
changed body remains refused1828 and unexecuted, with no task-time delta,
service comparison or first kept gain. No repeated witness is needed.
