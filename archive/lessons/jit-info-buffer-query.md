# Reusing an info result requested unowned output buffers

A BPF program-info query returns descriptive counts, but a later query interprets nonzero length/count fields as requests to copy into caller-supplied buffers. Reusing the first result without clearing unrequested arrays can therefore request a copy to NULL and fail with EFAULT. [September compiler repair](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b).

## What happened

An earlier instance occurred on 2026-09-08 in [0c0023ee](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b). The compiler service reused the size-query result for BPF_OBJ_GET_INFO_BY_FD while supplying translated/JIT bytes, symbol addresses and function lengths. The result also held map-ID and program-tag counts whose output buffers were NULL, causing EFAULT at artifact export. The repair builds a zeroed query with a count and pointer only for each allocated buffer, then copies the returned query into the result on success. Counts describing the program are not capacities for arrays the caller owns. [Actual C syscall wrapper](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/cmd/ebpfos-upstream-jit-compiler.c).

The [contemporary record](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md) attributes EFAULT to v51, then v52's repaired four-vCPU KVM export to `results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/`. Its [serial log](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/stdout.log) records a 1,263-byte artifact containing 592 translated bytes, 335 JIT bytes and two symbols. The [identity](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/identity.txt) identifies dirty parent `49587defe`, clean kernel `b9f21ad1` and donor assistance; the boot log identifies modified Linux 7.1.8+. The registration prologue skipped the synthetic forest and the runtime did not consume the artifact, so successful export did not establish full Linux compilation, stock closure admission or BusyBox execution. This lesson attributes the retained run and makes no new execution claim.

A source check at the matching [b9f21ad1 pin](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/kernel/bpf/syscall.c) read the complete `bpf_prog_get_info_by_fd` function. For map IDs it first saves the caller's `nr_map_ids` as the capacity, replaces the result count with `used_map_cnt`, then copies the minimum of those counts to `map_ids`. The program-tag path likewise returns the actual function count while copying only when the caller's original count is nonzero. Translated/JIT lengths and symbol/function-length counts follow the same input-capacity/output-description distinction. A zeroed first request can therefore succeed and return nonzero map/tag counts without any array buffers. Replaying that returned object makes those counts active copy requests. The `put_user`/`copy_to_user` failure paths explain the reported NULL-buffer EFAULT; this source trace is not a new reproduction of v51.

The [complete repaired `program_info` wrapper](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/cmd/ebpfos-upstream-jit-compiler.c) initializes only the four requested byte/array outputs in a fresh local query. Each length or count is nonzero only when its matching buffer pointer is supplied; unrelated map/tag/line records remain zero on input. It copies the query back into `*info` only when the syscall succeeds. The scoped consumer first discovers sizes with all four buffers absent, allocates translated and JIT buffers plus optional symbol/length arrays, and then calls the same wrapper to retrieve them. The returned result can again contain descriptive counts for arrays not requested. **Inference:** every later call needs the same fresh-request discipline; one successful data query does not make its returned struct safe to replay unmodified. This is ordinary API use, not an additional admission check or policy.

The [whole September 8 task record at 206f9faf](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md) distinguishes the preceding v51 EFAULT, repaired v52 export and subsequent v53 layout-table/reader work. The [retained host summary](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/section-call-repair-20260908T0215/summary.json) and [test log](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/section-call-repair-20260908T0215/focused-tests.log) record 41 focused tests after the separate section-call repair; they are not 41 executions of the info-query failure. The v52 [status](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/status.txt) and whole serial retain an export pass, its artifact length/hash and donor assistance. This follow-up did not recover a v51 failing syscall log or execute a mock, host driver or guest. The [function-layout lesson](concatenated-jit-export-lost-function-layout.md) owns the separate export-description problem; repairing query buffers did not repair source closure or make concatenated native bytes publishable.

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

A first `bpf_obj_get_info_by_fd` query returns translated and JIT lengths. If
that same struct is reused with only a JIT buffer supplied, its nonzero
translated length still requests a copy to the absent translated buffer. The
bootstrap exporter failed that query. A fresh struct with only JIT length and
buffer succeeded and exported the exact 27 bytes. No extra validation rule is
needed; this is API usage in the isolated prototype.

Evidence: failed setup in `results/px3-bootstrap-20261010-01/`; successful
query and KVM execution in `-02/`,
`experiments/proto/archive/native-abi/bootstrap-precompiled/export.cpp`. Prototype scope remains
in `CONTRIBUTING.md`.

The same API error occurred on 2026-10-05: [f5ed34d4](https://github.com/eunomia-bpf/ebpfos/commit/f5ed34d4) repaired the diagnostic program-map query by constructing a fresh `bpf_prog_info` requesting only map IDs, rather than retaining JIT output lengths from the first query. Its committed `bridge-run.c` preserves the exact separate structs. The associated four-vCPU KVM suite exercised two diagnostic providers in 8,000 ordinary compiled calls with no ordinary fallback or load/bind failure; it claimed zero BusyBox gain. Raw: `results/s-generated-bridge-20261005.tar.gz`. This earlier recurrence concerns stale in/out fields regardless of which optional buffer the caller wants; the native bridge itself is retired today.

The separate October 5 [PELT slot control](../history/data/i-entry-bridge-20261005.tar.gz.md), recorded by [17b59dd14](https://github.com/eunomia-bpf/ebpfos/commit/17b59dd14d20b5d58dd24b11f7876d17ea5d7ad4), retains `I_SLOT_ADMITTED id=4 jit_bytes=1091` followed by `I_SLOT_FAIL program maps errno=14` and guest exit 1. The [final C loader](https://github.com/eunomia-bpf/ebpfos/blob/17b59dd14d20b5d58dd24b11f7876d17ea5d7ad4/experiments/i-indirect/slot/run.c) initializes a fresh map-only `bpf_prog_info` with count and ID-buffer pointer instead of reusing the first result containing JIT/translated lengths. The recovered analysis attributes the EFAULT to that reused request. This is an additional reported API occurrence, not a reinspection of the failed syscall's kernel path. [Failed and completed guest records](../history/data/i-entry-bridge-20261005.tar.gz.guest-verdicts.csv); raw: `results/i-entry-bridge-20261005/slot-kvm/failed-map-info-console.log`. The preceding `seal errno=18` had a different cause: [unused ELF maps in the resource list](unused-elf-maps-versus-program-resources.md).

## Root cause

The [October15 stock timed-loop family/CSVs](../../experiments/p-asm-files/timed-entry-context-20261015.md)
repeats this mistake when requesting translated instructions after JIT
readback. The first program admits, but the reused info response makes the
next query fail before any family case runs. A fresh translated-only request
fixes the diagnostic; preserve that failed attempt separately from the
subsequent complete return/store comparisons. Raw:
`results/p-timed-entry-context-20261015/`.

The size result was reused as a data request without separating observed sizes from owned buffer capacities. Depending on the consumer, translated-byte lengths or map/tag array counts remained active while their pointers were absent. [September wrapper](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b), [October map-only recurrence](https://github.com/eunomia-bpf/ebpfos/commit/f5ed34d4).

## Options and trade-offs

Reusing structs saves a small amount of code but preserves unwanted in/out fields. A fresh query costs negligible effort and requests only available buffers, keeping exported JIT bytes unchanged. Clearing just the two observed map/tag counts is a smaller patch but leaves other returned fields active as callers request different outputs; constructing a fresh request makes the supplied buffers explicit. Allocating every optional array would also meet those copy requests but adds memory and collection work unrelated to the needed export. These trade-offs follow from the [kernel query and repaired wrapper](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b), not measured performance alternatives. The [historical design](https://github.com/eunomia-bpf/ebpfos/blob/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b/docs/design.md) still retained native migration adapters; today’s [C++ compilation and compiled runtime](../../docs/design.md) must preserve the same actual API contract without restoring the private exporter/placement route. This is API repair, not a verifier change or product speed claim.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy. The September wrapper adopted fresh requests for owned buffers and the old exporter was retired; complete source-faithful compiled loading remains open. A successful query establishes the requested metadata/bytes, not verifier admission of omitted Linux code or live execution of the exported bytes. [Historical task scope](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md).

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Inspect every length/pointer pair before a second info syscall. Include optional array counts as well as byte lengths; separate size discovery from a fresh request for exactly the allocated arrays on every call, including a third or map-only query. Track byte lengths separately from element counts and keep output descriptions separate from allocated capacity. A successful first query or program load does not guarantee that the export query is well formed. [Observed map/tag failure](https://github.com/eunomia-bpf/ebpfos/commit/0c0023ee66b1dd1cbc03cc3fe8bc87339a7b8f3b).

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [guest output attribution](interleaved-serial-records.md).

The October15 [direct native-call cost run/CSVs](../../experiments/p-asm-files/native-direct-cost-20261015.md) repeats this exact request error: all three admitted marked programs execute their timings, but JIT readback returns -14 when the first info response is reused. Clearing the request and supplying only JIT bytes, symbol addresses and function-length buffers gives three successful KVM readbacks; LLVM MC then resolves each original native target from a five-byte direct CALL. Both guests remain under results/p-native-direct-cost-20261015/. The shared runtime uses the corrected generic post-load reader, outside ordinary calls; in-place replay of that hook remains pending.

The October16 [wide-division prototype/attempts](../experiments/proto/archive/performance/sched-wide-digit-division/analysis.md) recurs after an879-instruction syscall admission: reusing returned counts for the byte query stops at controller code6 before any arithmetic case runs. A fresh zeroed info request with only owned JIT/translated lengths and pointers repairs export; the next guest executes all65,536 cases. The admitted-but-unexecuted receipt remains separate under results/proto-sched-wide-digit-division-20261016-01/arithmetic-compiled-04/.


The [register-boundary PoC/CSVs](../experiments/p-asm-files/native-register-direct-20261016/analysis.md) repeats the in/out-count mistake: native membership executes correctly,but the first guest exits8 while requesting JIT data using the preceding info result. Construct a fresh zeroed request containing only the allocated JIT byte buffer and one allocated symbol slot. Both final boundary calls then execute and export their exact direct-E8 code. The failed query receives no final JIT-export credit;its unlogged errno is not inferred as a measured value.


The [October17 native reference family/diagnostics](../experiments/p-asm-files/native-reference-contracts-20261017/analysis.md) repeats reused info counts while adding direct-call dumps. Both initial export attempts stop after4096 successful comparisons;their errno is unlogged and receives no inferred numeric value. A fresh zeroed query containing only the allocated JIT buffer and one symbol slot repairs export. Final native/stock105-byte JITs differ at one resolved direct-call target;the stock wrapper contributes ENDBR64,a NOP and a tail jump,3 instructions/14bytes bypassed by the native boundary.


The [October17 native context integration/attempts](../experiments/p-asm-files/native-context-registration-20261017/analysis.md) recurs in a diagnostic JIT reader:replaying the sizing result with only two allocated outputs stops both context controls at driver rc2. Its errno was not logged,so no numeric errno is claimed. Independent copy/lifetime/scheduler checks pass. A fresh zeroed request containing only the owned JIT buffer and one symbol slot repairs both29/59-byte exports;the completed context rerun and derived-image run pass. Keep returned descriptive counts separate from the next request’s owned capacities.

The [October20 WK no-op call readback/CSV](../experiments/eval/witnessed-void-20261020/analysis.md) repeats the query failure: a size result carried unrequested counts into the next call, which returns EFAULT. A fresh zeroed request names only allocated instruction, symbol, function-length and function-info arrays. The corrected KVM readback returns155 caller bytes and22 source bytes, with the ordinary source call retained. Earlier failed reader boots remain separate from four priced native/BPF boots under `results/wk-witnessed-void-20261020-01/jit*/`; matching constant outputs alone are not call-engagement evidence.

The V static side-field pin recovery repeats this in
`results/v-l5-pinned/guest`: replaying the sizing result while requesting only
map IDs returns EFAULT. A fresh `bpf_prog_info` with only `nr_map_ids` and
`map_ids` retrieves the maps without requesting absent instruction, tag or
line buffers. `results/v-l5-pinned/guest02` then passes the pinned-version
state recovery; later runs also exercise publication refusal for fresh state.
The epoch callback counter query repeats the same error in
`results/v-l5-bpf-epoch/guest03`: the second request inherits unallocated JIT
and instruction lengths and returns EFAULT. The controller now clears the
request before supplying its map-ID buffer; the native and verified callback
runs in `results/v-l5-bpf-epoch/guest05` pass complete population comparisons.
