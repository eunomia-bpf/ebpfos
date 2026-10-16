# Completed scheduler comparison output retirement

After source, analysis and CSVs were pushed in `462b082fa`, removed only
`results/proto-sched-loaded-word-checks-20261016-01/`: 4,131 regular files, 246,451,428 logical bytes and
259,305,472 allocated bytes. Descriptor, mapping, working-directory and
argument scans found zero active readers; 0 processes were inaccessible.
There were 0 external hardlinks and 1 symlinks (not followed).
This work created zero own `.build` trees. Canonical IR/BTF/images, the shared
compiler cache and every borrowed build remain in place.
[Exact extract](retirement.csv).

All original-function verdicts, source controls, load results, first diagnostics
and cost references remain committed. Completed compiler binaries, logs,
linked inputs, ELF objects and KVM transports are retired. Replay needs the
recorded frozen WK inputs/cache. Retirement adds no compiler or execution
result.
