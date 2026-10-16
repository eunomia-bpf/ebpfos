# Completed memory-use NULL output retirement

After source, analysis and CSVs were pushed in `be29f432d`, removed only
`results/proto-sched-memory-use-null-checks-20261016-01/`: 7,351 regular files, 1,046,276,328 logical bytes and
1,069,051,904 allocated bytes. Descriptor, mapping, working-directory and
argument scans found zero active readers; 0 processes were inaccessible.
There were 0 external hardlinks and 1 symlinks (not followed).
This work created zero own `.build` trees. Canonical IR/BTF/images, the shared
compiler cache and every borrowed build remain in place.
[Exact extract](retirement.csv).

All827 original statuses,336 load attempts,15 host controls,36 operation
audits,72 writer diagnostics, instruction extracts, first failures and prior
scoped cost references remain committed. Completed compiler binaries, logs,
linked inputs, ELF objects and all failed/final KVM transports are retired. Replay needs the
recorded frozen WK inputs/cache. Retirement adds no compiler or execution
result.
