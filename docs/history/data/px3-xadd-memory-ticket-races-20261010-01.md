# Failed XADD ticket probe build: removed no_llseek API

Recorded from `results/px3-xadd-memory-ticket-races-20261010-01/`. The native probe stops at host module compilation because a file-operations initializer refers to unavailable `no_llseek`. The [build diagnostics](px3-xadd-memory-ticket-races-20261010-01.build-attempt.csv) preserve the actual undeclared-symbol failure and its surrounding initializer. Original module/client/build orchestration source remains compressed.

Current assessment: host fixture API failure only, with no KVM execution, ticket uniqueness, atomicity or timing observation. The existing [removed-llseek lesson](../../lessons/removed-no-llseek-fixture.md) covers this same selected-kernel API trap. A future repaired attempt must be recorded separately; this run supplies no BPF admission, product change or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
