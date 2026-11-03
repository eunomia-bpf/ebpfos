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
