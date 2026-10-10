# Available dependencies were incompatible with the historical workload

A package name or successful configure step does not establish that old workload code, generated bindings and runtime libraries use compatible APIs and ABIs.

## What happened

The complete 2026-06-30 [filesystem reproduction report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records original IndexFS failing after missing thrift and header repairs: its boost::shared_ptr API disagreed with modern Thrift std::shared_ptr constructors. A newer reimplementation built only indexfs-common, not the original standalone workload. TableFS required -no-pie plus _GLIBCXX_USE_CXX11_ABI=0 for bundled LevelDB. DeltaFS needed MPI compiler wrappers and then a matching runtime library path after mixing /usr/local libmpi with system libmpi_cxx caused symbol lookup failure. Raw build/runtime logs are under `results/reproduction/2026-06-30-fs-workload-repro/`. IndexFS remained blocked and multi-rank DeltaFS was incomplete.

The [July 1 IndexFS extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-indexfs-workload-extension.md) additionally found a modern compiler rejecting `std::getline(...) == NULL`, while a subdirectory server build lacked its IPC library dependency. Nine already built non-RPC tests passed, and direct POSIX mdtest file/directory runs passed; none closed the original RPC/server workload. Raw: `results/reproduction/2026-07-01-official-workloads/indexfs-partial-unit-tests.log` and `indexfs-workload-extension/summary.json`. The [July 2 AgentCgroup rerun](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-agentcgroup-workload-reproduction.md) supplies a plotting API example: the latest Matplotlib rejected `Axes.boxplot(labels=...)`; an explicit `<3.10` pin selected 3.9.4 and let characterization complete. Raw: `results/reproduction/2026-07-02-official-workloads/agentcgroup/characterization-fast.log`. Dependency compatibility repairs must keep independently passing and still blocked stages visible.

The [July 2 Python replay](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-multi-docker-eval-python-manual-replay.md) first lacked pytest (both pre/post patch exit 127), then failed collection because current Flask removed Markup (both exit 2). Pinning Flask 2.1.3, Werkzeug 2.1.0 and WTForms 3.0.1 made the intended before-fail/after-pass oracle meaningful: 13 tests passed after the public gold patch. Raw: `results/reproduction/2026-07-02-official-workloads/multi-docker-eval-python-manual-res/`. The manually constructed environment remained an explicit adaptation. The [July 1 YoloFS build](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-public-artifact-reproduction-update.md) supplies a kernel-API example: main compilation against host 6.15 headers failed because no_llseek was absent; compat module compilation succeeded. That branch/version success does not repair or credit the original main-branch build.

On 2026-10-05 the [V field-recovery census](https://github.com/eunomia-bpf/ebpfos/blob/3faf4674/experiments/v-verifier/TYPE-FIELD-RECOVERY.md) encountered six pre-boot link failures after another lane changed the shared loader to call an API absent from its frozen libbpf. Replaying those batches with the original harness/loader source snapshot completed all 892 loads and reproduced 222 admissions. The failed link attempts are retained separately under `full-load/preboot-failures/` in `results/v-type-flow-20261005.tar.gz`; none is a verifier rejection. Inference: freezing the library without its consumer left the dependency interface unfrozen. Snapshot the small consumer source and compatible library together, retaining canonical images in place; compatibility isolation is orchestration effort, with no Linux semantic or runtime performance change.

## Root cause

The selected packages changed interface generations or mixed independently installed library sets. The report distinguishes the systemic Thrift port from a missing-header fix.

## Options and trade-offs

A compatible historical toolchain reduces source changes but costs maintenance and reproducible setup effort. A declared port can restore functionality at substantial effort and needs new oracle results. Substituting another implementation is easier but changes the measured system. Isolating the actual matching library set repairs loader selection without inventing an ABI. These userspace failures are not stock verifier rejections; current Linux-source compilation and its native oracle must preserve their own configured source/toolchain identities. No benchmark performance claim survived these build failures.

## Decision and rule location

The report retained compatibility flags and limited each reproduction claim; the original full IndexFS RPC workload was not credited. [Design P4/Measurement](../design.md) and [AGENTS.md real identities and raw failures](../../AGENTS.md) own this scope. These retired workload dependencies are not blockers for the current compiler.

## Notice it early

Read the first actual compiler/linker error and inspect the libraries the executable resolves. Check generated pointer types and runtime library families before treating another missing-header shim as a completed port.
