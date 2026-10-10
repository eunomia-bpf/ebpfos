# Whole-image cleanup lacked publication of its analysis and CSV

Retaining raw summaries and per-function tables does not satisfy the project's separate requirement to publish an analysis and small CSV before raw deletion. An automatic cleanup path can omit that publication even when manual diagnostic cleanup followed the rule.

## What happened

On 2026-10-10 [ca4f41fe](https://github.com/eunomia-bpf/ebpfos/commit/ca4f41fe), inspection of WK's active runner found `finish_run` publishing
only `STATUS.md` before `retention.prune` removed generated objects/units and
aged out full raw runs. Retaining a compressed per-function table did not
implement AGENTS.md's separate requirement to commit and push an analysis
and its adjacent small CSV before deleting raw output. The earlier interrupted
`033216` compaction had handled that ordering manually, recorded in
[the cache control analysis](../history/2026-10-10-wk-cache-controls.md).

The repair puts explicit-path analysis/CSV publication inside the shared
retention operation, before its first payload deletion. It covers live full
runs and external raw archives through retained compact metadata. A failed
commit or push leaves raw payloads intact. Interrupted runs get an explicitly
incomplete data record; completed single-plugin timing updates its record
after that timing is actually available.

The host regression refuses publication while three completed-run fixtures
still contain their actual fixture objects. All three raw directories and
object payloads survive; normal retention resumes only when the publisher
returns successfully. Extraction controls distinguish partial progress,
pre-report clocks and completed comparison clocks. All 84 WK host tests
passed; these include mocked orchestration and are not KVM execution.
Raw tests and the current progress snapshot are under
`results/wk-20261010T035509Z/`, cited in its
[analysis and CSV](../history/wk-runs/wk-20261010T035509Z.md).

The next host retention control used the active `035509` compiler checkpoint and host-test metadata with a fixture completed summary. Its compact archive dropped `progress.json.gz`, `compiler-checkpoint.json.gz` and `evidence-control.json.gz`; regenerating the publication then dropped the host-test CSV row. The existing metadata preservation list now carries those records, including retained interruption records. The repaired control preserves live and archived analysis/CSV exactly, and 85 WK host tests passed. Before/after observations, the compressed reproduction script and the new test log remain under `results/wk-20261010T035509Z/`, cited in its analysis/CSV. These are host diagnostics, not new stock measurements. The earlier 84-test log remains retained separately.

## Root cause

The successful run's status-publication path and the automatic raw-retention path did not implement the analysis/CSV ordering that the manual interrupted-trial cleanup used. Raw availability could therefore change without the required committed data record. The source repair and refused-publication host control support this diagnosis; this lesson does not claim that an unrecorded KVM run was replayed.

## Options and trade-offs

Manual publication is simple but easy to omit on automatic runs. Integrating
the existing repository publication work adds small metadata files and git
operations while preserving raw evidence on an external publication failure.
It adds no verifier policy, runtime provenance gate or execution claim.
The current rule lives in [AGENTS.md Execution evidence](../../AGENTS.md).

Leaving summaries uncommitted is less work but does not preserve the required reviewable result when raw expires. Refusing deletion on publication failure uses disk longer; integrating the existing publisher adds host git work and keeps evidence recoverable. These choices leave Linux semantics, stock checks and runtime performance unchanged and fit [Design P9/Measurement](../design.md). An interrupted progress extract still supplies no completed admission or timing.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns the publication-before-deletion rule. [WK retention](../../experiments/wk-whole-kernel/retention.py) invokes the existing analysis/CSV publisher before removing payloads. The repair adds no product admission policy.

## Notice it early

Refuse the publisher while fixture objects are still present, and verify every affected raw directory survives. Check partial, completed and timed records separately, including CSV size and explicit paths. Do not equate a STATUS commit with publication of the execution analysis and key data.

## Related lessons

[Interrupted replay](interrupted-replay-request.md), [damaged cache output](damaged-generated-cache-output.md), [register traces versus key data](verifier-register-traces-versus-key-data.md), [disk pressure](disk-pressure.md).
