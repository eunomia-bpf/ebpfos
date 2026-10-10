# Available dependencies were incompatible with the historical workload

A package name or successful configure step does not establish that old workload code, generated bindings and runtime libraries use compatible APIs and ABIs.

## What happened

The complete 2026-06-30 [filesystem reproduction report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records original IndexFS failing after missing thrift and header repairs: its boost::shared_ptr API disagreed with modern Thrift std::shared_ptr constructors. A newer reimplementation built only indexfs-common, not the original standalone workload. TableFS required -no-pie plus _GLIBCXX_USE_CXX11_ABI=0 for bundled LevelDB. DeltaFS needed MPI compiler wrappers and then a matching runtime library path after mixing /usr/local libmpi with system libmpi_cxx caused symbol lookup failure. Raw build/runtime logs are under `results/reproduction/2026-06-30-fs-workload-repro/`. IndexFS remained blocked and multi-rank DeltaFS was incomplete.

## Root cause

The selected packages changed interface generations or mixed independently installed library sets. The report distinguishes the systemic Thrift port from a missing-header fix.

## Options and trade-offs

A compatible historical toolchain reduces source changes but costs maintenance and reproducible setup effort. A declared port can restore functionality at substantial effort and needs new oracle results. Substituting another implementation is easier but changes the measured system. Isolating the actual matching library set repairs loader selection without inventing an ABI. These userspace failures are not stock verifier rejections; current Linux-source compilation and its native oracle must preserve their own configured source/toolchain identities. No benchmark performance claim survived these build failures.

## Decision and rule location

The report retained compatibility flags and limited each reproduction claim; original IndexFS was not credited. [Design P4/Measurement](../design.md) and [AGENTS.md real identities and raw failures](../../AGENTS.md) own this scope. These retired workload dependencies are not blockers for the current compiler.

## Notice it early

Read the first actual compiler/linker error and inspect the libraries the executable resolves. Check generated pointer types and runtime library families before treating another missing-header shim as a completed port.
