# Whole-image cleanup lacked publication of its analysis and CSV

On October 10, inspection of WK's active runner found `finish_run` publishing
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
[analysis and CSV](../wk-runs/wk-20261010T035509Z.md).

Manual publication is simple but easy to omit on automatic runs. Integrating
the existing repository publication work adds small metadata files and git
operations while preserving raw evidence on an external publication failure.
It adds no verifier policy, runtime provenance gate or execution claim.
The current rule lives in [AGENTS.md Execution evidence](../../AGENTS.md).
