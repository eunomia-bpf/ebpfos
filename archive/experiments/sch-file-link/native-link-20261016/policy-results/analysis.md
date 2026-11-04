# Fair, RT and deadline entry replay

**fair.c21/87 (+5), rt.c5/42, deadline.c16/76 (+1).** Core88/331;
scheduler222/827;264 bindings together. [Every file](files.csv),
[all827 originals](functions.csv).

Raw: `results/sch-native-link-20261016-01/{fair,rt,deadline,policy-kvm}/`.
Replay69,34 and58 unresolved compiled originals, in that order. Fifty emit
checked entry candidates;44 fail guest loading. Six link:
__update_idle_core, choose_idle_cpu, need_active_balance, print_cfs_stats,
update_curr_fair and dl_task_needs_bw_move. [Arrivals](arrivals.csv) also
includes the preceding three core additions for a cumulative nine additions.

Two owned four-vCPU/2GB KVM boots admit/link264 and restore264 with zero
cold-link/controller errors. The positive workload passes; the forced-failure
workload fails and still restores264. Both arms agree on every link and
preserve258 residents. [Arms](arms.csv). Every recorded entry-byte observation
matches. [Entry bytes](entry-bytes.csv). The separate native oracle and image
are the preceding baseline's. No new code transformation, verifier change,
budget change or whole-image batch is used. Individual hits, return/state
equivalence and per-call costs remain unmeasured.

P/RT: pointer-return entry selectors still fail the actual replacement result
contract. U/V: loaded-object trust, negative container offsets, cpumask bounds,
write permission and the source memset's padding write remain real obligations.
SC: typed/static callback requirements remain. Four loader rc-2 refusals have
empty verifier text; no verifier cause is inferred. The retained
`policy-ready.json.gz` has264 stable artifact triples for the combined image.
No scheduler file is complete.
