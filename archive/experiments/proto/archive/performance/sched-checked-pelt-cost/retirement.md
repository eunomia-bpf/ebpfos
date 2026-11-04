# Completed checked PELT output retirement

After source, analysis and CSVs were pushed in `a9578bc99`, removed only
`results/proto-sched-checked-pelt-cost-20261016-01/`: 1,500 regular files, 108,736,395 logical bytes and
112,484,352 allocated bytes. Descriptor, mapping, working-directory and
argument scans found zero active readers; 0 processes were inaccessible.
There were 0 external hardlinks and 1 symlinks (not followed).
This work created zero own `.build` trees. Canonical IR/BTF/images, the shared
compiler cache and every borrowed build remain in place.
[Exact extract](retirement.csv).

All timing windows, paired costs, exact results, loaded instruction extracts,
failures and the retained census reference remain committed. Completed compiler binaries, logs,
linked inputs, ELF objects and KVM transports are retired. Replay needs the
recorded frozen WK inputs/cache. Retirement adds no compiler or execution
result.
