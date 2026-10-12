# Completed compilation across a guest-context change

Raw: `results/wk-20261011T235356Z/compiler-context-delta/`, with the parent `compilation-only.jsonl.gz` and `compiler-checkpoint.json.gz`. [CSV extract](wk-20261011T235356Z-compiler-context-delta.csv). Prior originals: `results/wk-20261011T210138Z/per-function.jsonl.gz`.

Independent compilation completed for all 20,965 originals and 560 auxiliaries. 17,650 originals and 484 auxiliaries emit. Compared with the prior completed full run, original emissions change +7: 7 gained and 0 lost. The seven gained names are four event-filter scheduling/wakeup probes, the ftrace PID scheduling probe, and both `ignore_task_cpu` originals. The actual selected before/after stage rows and every gained name are retained in `result.json.gz` and the adjacent CSV.

Canonical source IR remains identical, while compiler artifacts and guest/image/BTF context change. This is a joint context comparison, not an isolated compiler-rule or kernel-rule gain. The ordinary exact-context checkpoint correctly has no matching previous guest baseline; this separate comparison labels that boundary explicitly. Source dependency-only blockers remain 12,522 compiled originals; the checkpoint ranks `_copy_from_user` first at 12,304 overlapping compiled roots. Those compiler/source-reach facts do not predict named admission or closure completion.

KVM preparation continues. No new whole-image own-body admission, closure-complete result, entry execution or completed incremental time is claimed. STATUS keeps the last audited full verdicts while showing this completed compilation phase. The existing primary analysis/CSV retains normalized compiler causes, source blocker ranks and actual cache operations.

`compare.py.gz` reproduces the source-name join from the two cited tables; `compare.log.gz` retains its executed output. This observer performs zero compiler and KVM calls. No canonical IR/BTF/images are copied. Completed full and scoped watchers continue with unchanged guest configuration/limits.
