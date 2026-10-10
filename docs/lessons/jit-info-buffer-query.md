# Reusing an info result requested unowned output buffers

A BPF program-info query returns descriptive counts, but a later query interprets nonzero length/count fields as requests to copy into caller-supplied buffers. Reusing the first result without clearing unrequested arrays can therefore request a copy to NULL and fail with EFAULT. [September compiler repair](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b).

## What happened

An earlier instance occurred on 2026-09-08 in [0c0023ee](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b). The compiler service reused the size-query result for BPF_OBJ_GET_INFO_BY_FD while supplying translated/JIT bytes, symbol addresses and function lengths. The result also held map-ID and program-tag counts whose output buffers were NULL, causing EFAULT at artifact export. The repair builds a zeroed query with a count and pointer only for each allocated buffer, then copies the returned query into the result on success. Counts describing the program are not capacities for arrays the caller owns. [Actual C syscall wrapper](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/cmd/ebpfos-upstream-jit-compiler.c).

The [contemporary record](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md) attributes EFAULT to v51, then v52's repaired four-vCPU KVM export to `results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/`. Its [serial log](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/stdout.log) records a 1,263-byte artifact containing 592 translated bytes, 335 JIT bytes and two symbols. The [identity](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/identity.txt) identifies dirty parent `49587defe`, clean kernel `b9f21ad1` and donor assistance; the boot log identifies modified Linux 7.1.8+. The registration prologue skipped the synthetic forest and the runtime did not consume the artifact, so successful export did not establish full Linux compilation, stock closure admission or BusyBox execution. This lesson attributes the retained run and makes no new execution claim.

On 2026-10-10 the prototype/archive lane recorded the following evidence. These are its reported observations; this lessons lane did not rerun the experiment.

A first `bpf_obj_get_info_by_fd` query returns translated and JIT lengths. If
that same struct is reused with only a JIT buffer supplied, its nonzero
translated length still requests a copy to the absent translated buffer. The
bootstrap exporter failed that query. A fresh struct with only JIT length and
buffer succeeded and exported the exact 27 bytes. No extra validation rule is
needed; this is API usage in the isolated prototype.

Evidence: failed setup in `results/px3-bootstrap-20261010-01/`; successful
query and KVM execution in `-02/`,
`experiments/proto/bootstrap-precompiled/export.cpp`. Prototype scope remains
in `AGENTS.md`.

The same API error occurred on 2026-10-05: [f5ed34d4](https://github.com/eunomia-bpf/ebpfos/commit/f5ed34d4) repaired the diagnostic program-map query by constructing a fresh `bpf_prog_info` requesting only map IDs, rather than retaining JIT output lengths from the first query. Its committed `bridge-run.c` preserves the exact separate structs. The associated four-vCPU KVM suite exercised two diagnostic providers in 8,000 ordinary compiled calls with no ordinary fallback or load/bind failure; it claimed zero BusyBox gain. Raw: `results/s-generated-bridge-20261005.tar.gz`. This earlier recurrence concerns stale in/out fields regardless of which optional buffer the caller wants; the native bridge itself is retired today.

The separate October 5 [PELT slot control](../history/data/i-entry-bridge-20261005.tar.gz.md), recorded by [17b59dd14](https://github.com/eunomia-bpf/ebpfos/commit/17b59dd14d20b5d58dd24b11f7876d17ea5d7ad4), retains `I_SLOT_ADMITTED id=4 jit_bytes=1091` followed by `I_SLOT_FAIL program maps errno=14` and guest exit 1. The [final C loader](https://github.com/eunomia-bpf/ebpfos/blob/17b59dd14d20b5d58dd24b11f7876d17ea5d7ad4/experiments/i-indirect/slot/run.c) initializes a fresh map-only `bpf_prog_info` with count and ID-buffer pointer instead of reusing the first result containing JIT/translated lengths. The recovered analysis attributes the EFAULT to that reused request. This is an additional reported API occurrence, not a reinspection of the failed syscall's kernel path. [Failed and completed guest records](../history/data/i-entry-bridge-20261005.tar.gz.guest-verdicts.csv); raw: `results/i-entry-bridge-20261005/slot-kvm/failed-map-info-console.log`. The preceding `seal errno=18` had a different cause: [unused ELF maps in the resource list](unused-elf-maps-versus-program-resources.md).

## Root cause

The size result was reused as a data request without separating observed sizes from owned buffer capacities. Depending on the consumer, translated-byte lengths or map/tag array counts remained active while their pointers were absent. [September wrapper](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b), [October map-only recurrence](https://github.com/eunomia-bpf/ebpfos/commit/f5ed34d4).

## Options and trade-offs

Reusing structs saves a small amount of code but preserves unwanted in/out fields. A fresh query costs negligible effort and requests only available buffers, keeping exported JIT bytes unchanged. This is API repair, not a verifier change or product speed claim.

## Decision and rule location

The existing rule remains in [AGENTS.md](../../AGENTS.md) (honest evidence and prototype scope) and [design.md](../design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inspect every length/pointer pair before a second info syscall. Include optional array counts as well as byte lengths; separate size discovery from a fresh request for exactly the allocated arrays. A successful first query or program load does not guarantee that the export query is well formed. [Observed map/tag failure](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b).

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [guest output attribution](guest-output-attribution.md).
