# Completed current hub feedback supersedes failed historical retry work

Raw: `results/wk-20261012T115821Z/hub-retry-controls/`. [CSV extract](wk-20261012T115821Z-hub-retry-controls.csv).

The watcher repeatedly retries frozen compiler `5edbfcd28` after newer revisions complete. Its committed source omits a consumed header, established by the [actual Clang readback](wk-20261012T115821Z-hub-build-header-readback.md); retrying that unchanged snapshot cannot acquire the later committed file. The current extract finds 8 published incomplete analyses for that one revision. They remain recorded failures with no inferred verdict.

A completed current check now clears older retry work. New failures still queue and retry under the existing bound; a guest transition still triggers a real refresh. The last completed revision and published failure analyses remain distinct. Captured subprocess stdout/stderr now appear in the failure analysis/extract and compressed failure trace, rather than only the command and exit status. Compiler bodies, verifier keys, protocol and budgets are unchanged.

All 31 host watcher/source/board controls pass. The new workflow control completes a newer revision, preserves the prior failed analysis, and observes one scoped subprocess rather than a retry of the superseded revision. The failure-publication control preserves captured stderr in both the published error and raw trace. These are orchestration diagnostics with no compiler codegen or KVM execution. Source snapshots and actual test output remain compressed here. The live watcher still needs a controlled restart to adopt its changed loop; the sole full KVM controller remains untouched.
