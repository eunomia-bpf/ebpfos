# Scoped hub wording after full-run publication

The completed `wk-20261013T025513Z` publisher restored `hubs.json` into
STATUS, including the older scoped check's “caller prototype checks pending”
and “Full batch continues” wording. Caller results had meanwhile been
published by the full-run audit. Updating only the displayed page would
leave the next publication restoring those statements again.

Raw before/after source, board and page snapshots, assertion readback and
actual host test output are compressed under
`results/wk-20261013T081005Z/hub-scope-refresh/`.
[CSV extract](wk-hub-scope-refresh-20261013.csv).

The scoped publisher now describes native callers as separate verification
units and reports caller/full-run admission separately. The saved board and
current page use that scope. All six measurement rows, apart from their
display reasons, are identical. The page outside the board is byte-identical:
18,438 compiled / 3,202 own-body admitted / 2,876 closure-complete, with
BusyBox closure 53/1,012. The page remains 39 lines and 607 words.

The first host suite ran 28 tests with one failure: its quota test still
required the old unbounded pruner to reproduce deletion of full-run
manifests. That expectation is obsolete after the bounded collector landed.
The test now exercises scoped manifest retirement and the current collector,
retaining its assertions that both full runs and the newest two scoped
manifests survive while the older scoped manifest retires. All 28 controls
then pass. Both test outputs are retained; the cache collector is unchanged.

These are host reporting controls, including mocked orchestration, not a
new compilation or KVM measurement. At this repair's measurement time, the
sole watcher had started `wk-20261013T081005Z` on queued image `533673dfcfd0` after the preceding
completed audit and cleanup, with four CPUs/4,096 MiB and unchanged limits.

Publication initially stopped at the staged whitespace check: the new key
CSV used Python's default CRLF terminator. The earlier unstaged diff check
had omitted that untracked file. `publication-first-check.log.gz` and
`key-data.before-LF.csv.gz` retain the actual rejection and original bytes.
The extract now uses LF, with every parsed CSV cell unchanged. Independently,
the whole-image bindings pass later aborted before per-function compilation;
its incomplete batch analysis retains that failure, with no new admission.
