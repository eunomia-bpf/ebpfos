# Scoped full-source rung configuration

Question: can the existing full-source rung rebuild reuse LIVE's sole Kbuild
tree and add only the mechanisms required for per-scope selection?

The existing `tools.aot.rung.rebuild` accepts optional `work` and appended
`fragments` arguments. Defaults stay unchanged; native capture, compiler,
verifier/JIT export and AOT link still use the same configured source cohort.
The later rung adds its ordinary network fragment before the scope fragment.
No alternate build or selected-body image is introduced.

The existing source-rebuild host control passes (one test), including an
external Kbuild argument and ordered extra fragment. Actual Linux Kconfig
runs in `/workspaces/LIVEAOT-inputs/build` resolve the fragment in
`../scoped.config` to CGROUPS, PTVIEW and AUTOBIND, with the base rung's ORC
and stacktrace options retained. Raw logs are named in `results.csv`.

An initial fragment with only CGROUPS and PTVIEW left AUTOBIND disabled.
`configure` intentionally uses `allnoconfig` after merging the requested
fragments, so the optional Kconfig `default y` is not sufficient. The explicit
AUTOBIND line requests the existing automatic cgroup-selection mechanism;
Kconfig and global defaults are unchanged.

Limits: these are configuration and producer-interface checks. No new complete
source build, export, AOT boot or live transaction is claimed here. Historical
captured inputs remain intact. The full rebuild waits for at least 12 GB
available before a job likely to use more than 8 GB.

Next: call the existing rebuild with `config.json` values, qualify the full
AOT image against its native workloads, and run the complete entry and scope
transactions. The whole-image live-replaceable numbers remain unknown.

During the subsequent active scoped build, a diagnostic incorrectly loaded the 3,089,285,538-byte Native2 catalog with Python before inspecting its size. That bypassed the required memory pre-read for a likely >8 GiB parser. The exact diagnostic returned exit 0; its PID and peak allocation were not captured. Source process 1296910 and its workers remained alive with no recorded compiler errors. The namespace cgroup counter was oom_kill=4, already recorded before this diagnostic by TREE commit 0097fbb609 at 12:16:45 UTC following its 12:11 link loss; no new counter increment was observed. This does not erase the earlier OOM or establish an unmeasured parser peak. Follow-up metadata inspection streamed with jq using approximately 3.2 MiB RSS and completed normally; no service restart or foreign-job interruption occurred. Raw observation: results/live-scope/scoped-rung1/diagnostic-memory.json.

Operator cleanup-first inventory found no abandoned owned output left to remove: reclaimed PVC bytes 0, node bytes 0. Active Native7, compiler/cache, captured inputs, and ongoing membership test artifacts remained protected; other agents' trial outputs and patches were not touched.

The original scoped Source attempt later terminated nonzero at 17:43 UTC: a queued worker copied extractor scratch `0/4145.bc` after that scratch had disappeared. All 21,631 units had actually been extracted and cached, and 4,145 completed outcomes were retained. The existing shared producer's durable-before-queue repair passed its two focused controls (7.31 s); this workstream used that fix without staging its foreign hunk. Failure journal, metrics and logs remain under `results/live-scope/scoped-rung1/source-scratch-failure` and the archived compile attempt.

Exact cache assessment found all three extraction manifests reusable but zero current terminal-recipe matches for those 4,145 outcomes. The running process had imported the pre-12:07 REPRO environment and used canonical feature/static-call inputs. The existing matching-image capture stage was added after that process started. Actual Native7 feature capture passed in KVM (142.47 s); bit 122 differs from the canonical feature table. The corrected owning compile invocation resumed on the same Native7/IR/frozen compiler at 18:15 UTC after a fresh 20 GiB-available observation, using the cached extraction and only genuinely matching compilation cache records. The old outer parent remains held and cannot advance its stale preparation. This is a pending full compilation, not an AOT/transaction result.

A bounded actual lowered-output check found the old frozen Source7 scalar helper in `0_34/start_kernel`: its later type pass retained a valid formal, but its original source-owner metadata is absent. A newly built census cannot reconstruct that lost identity. The all-copy witness therefore retains this limitation; no frozen binary was overwritten or old result promoted. The recorded network Source compiler will use the qualified current creator.


2026-11-04 retirement status: this is a historical Source7 replay recipe, with
no queued continuation. Its derived outputs have been retired while original
inputs and the recorded witness remain. See the dated retirement and rebuild
record in [current-rungs analysis](../current-rungs/analysis.md); historical
receipts do not establish that deleted outputs are available for resume.
