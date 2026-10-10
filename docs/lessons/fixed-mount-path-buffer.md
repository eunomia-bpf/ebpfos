# A long retained mount path overflowed an old filesystem buffer

An artifact directory can be a valid Linux path while exceeding a third-party program’s fixed internal buffer. Moving the run to a shorter directory diagnoses that limit but does not repair the implementation.

## What happened

The 2026-06-30 [TableFS reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records a long result-directory FUSE mount aborting with a buffer overflow: tablefs_main.cpp copied the mount directory into char[100]. A short /tmp/tfs-repro mount then worked. Raw `results/reproduction/2026-06-30-fs-workload-repro/tablefs-fuse-shortpath-smoke.log`; the report retains the initial failure and limits the reproduction to compatible flags and short paths.

## Root cause

The source used a fixed-size mount-name buffer without accommodating the supplied path. This is directly reported, not attributed to Linux path limits.

## Options and trade-offs

A short path is a small diagnostic workaround but restricts the supported input and leaves the bug. Porting to correctly sized storage with explicit failure handling costs source and validation effort. Truncating the path can name another object and is not a faithful repair. The current compiler must preserve unmodified Linux behavior and report actual unsafe source/entry obligations rather than silently shorten values for stock admission. This userspace failure supplied no product performance measurement.

## Decision and rule location

The external smoke used a short path; the original long-path defect remained unrepaired in this report. [AGENTS.md raw failures and real identities](../../AGENTS.md), [design P4 and Measurement](../design.md) own scope. This historical TableFS defect is not an active compiler dependency.

## Notice it early

Test the full retained directory name before a long run. Compare application buffer extent with the exact input bytes and keep the failed long-path case alongside the bounded successful workaround.
