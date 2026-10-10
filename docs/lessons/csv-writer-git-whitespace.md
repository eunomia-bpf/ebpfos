# Default CSV line endings failed the Git whitespace check

While publishing the [POSIX timer prototype](../../experiments/proto/posix-timer-pending/analysis.md),
Python's `csv.DictWriter` used its default CRLF record terminator even though
the file was opened with `newline=''`. `git diff --cached --check` flagged
all 37 lines as trailing whitespace. The failed check is retained in
`results/px1-posix-timer-pending-20261010a/csv-crlf-check.log.gz`; the
committed analysis cites that run and its adjacent CSV.

Setting `lineterminator='\n'` explicitly produced LF records, reduced the
extract from 3,261 to 3,224 bytes and preserved every parsed field value.
Opening with `newline=''` controls stream translation; it does not select
the CSV writer's record terminator. CRLF was valid CSV, so this was a
publishing-format issue, not an experiment failure.

The prototype's extractor owns the formatting choice. Existing Git and
execution-evidence rules remain in [AGENTS.md](../../AGENTS.md); no new
repository rule or check is introduced.
