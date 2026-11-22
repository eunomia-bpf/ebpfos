# Census 1802: entries outside the classified refusal table

Question: what did the census record for the2,547 entries beside its8,165 classified refusals in the10,712 nonverified entries?

Setup: read only the retained `diagnostics.json` and `progress.json` of `/workspaces/store/trees/edit-loop-native/raw/verified-census-04-isolation-20261120T215758Z` (job1802/trial1795211933879769715, kernelc6426300d8). Reader job1954/trial1795343143056222942 runs the existing `tools.eval tiers --trusted-remainder` reader, using the command in [config.json](config.json). No guest, syscall load, compiler or image build runs. The completed reader returns0; worker CC/LD/AR=0/0/0.

The original recorded statuses are20,980 verified,8,165 rejected,354 budget_exceeded and2,193 incomplete, over31,692 distinct function entries. Thus10,712=8,165+2,547 and2,547=354+2,193. The classified refusal table is unchanged.

The following categories are mutually exclusive, based on the retained status, worker diagnostic, truncation flag and errno, in that precedence order. The [small table](1802/results.csv), [errno breakdown](1802/errors.csv), [summary](1802/summary.json) and [per-entry evidence](1802/entries.csv) retain the recorded fields.

| Recorded outcome | Entries | Evidence |
|---|---:|---|
| Load error without a classified refusal |133| Untruncated log, nonzero return, no terminating verifier diagnostic:74 EACCES(-13),55 EFAULT(-14),3 EINVAL(-22),1 -524. |
| Budget or timeout |354| All explicitly say `load CPU budget exceeded: 60 seconds`; status budget_exceeded, recorded load_error -62. |
| Incomplete batch/worker load |2,039| Status incomplete; all say `load worker ended during this load (signal 9)`, recorded load_error -62. The cause of signal9 is not established by this record. |
| Missing or truncated diagnostic |21| All have ENOSPC(-28) and log_truncated=true; the original status is incomplete. |
| Other |0| No remaining records after these groups. |
| Total |2,547|133+354+2,039+21. |

Diagnostic absence overlaps errno observations, so the table's133 returned errors also lack a terminating diagnostic. The21 truncated logs are counted separately:16 have no terminating diagnostic and5 retain refusal fragments. Those5 fragments are not promoted into the8,165 classified refusals. Across both groups,154 loads have returned errors with incomplete diagnostic evidence;149 have no terminating diagnostic and5 have fragments in a truncated log. Their recorded status remains incomplete.

All19 planned batches were collected, `progress.complete=true`; there are no entirely missing batches. The2,039 worker-ended entries are incomplete loads within collected batches. Both `load_infrastructure.json` and `transport-failures.json` contain zero rows. These zero counts do not mean every load completed: the table records where completion or diagnostic evidence is missing.

Limits: this is a classification of saved observations, not a new verifier run or a root-cause claim. In particular, do not merge the2,039 signal9 rows into the354 explicit budget records. The133 load-error rows are not new classified verifier refusals. Their -524 row is `bpf_ebpfos_x86_wbnoinvd`; the six-number image table still has10,711 trusted placements and1 native placement beside20,980 verified, whereas the10,712 here is the census complement of accepted entries. All six definitions and the paper remain unchanged.

Conclusion: the entire2,547-entry gap is accounted for by354 explicit budget records and2,193 incomplete records, with the latter split into2,039 terminated workers,133 returned errors without a terminating diagnostic, and21 truncated logs. No additional normal-load acceptance or classified refusal is inferred.
