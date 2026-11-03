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
