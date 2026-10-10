# Instruction numbers belonged to different transformed artifacts

A verifier log index, packed instruction number and LLVM ordinal need not identify the same instruction. Joining them without naming their artifact can misdiagnose a loop or bind metadata to the wrong operation.

## What happened

On 2026-09-19 [commit 07f42fef](https://github.com/eunomia-bpf/ebpfos/commit/07f42fef) corrected the memset boundary from log 133043 to packed 133047 and identified the actual 32-byte body. [commit efa15cbb](https://github.com/eunomia-bpf/ebpfos/commit/efa15cbb) found original LLVM call ordinals 3/4 at emitted positions 11/18. Existing consumers used original ordinals as join keys, so wholesale renumbering would have broken real joins; the fix named the ordinal’s module and supplied transformed guard/call coordinates. Its 92 emitted guard coordinates rederived without mismatches. These were attribution checks on retained artifacts, not new application execution.

On 2026-09-21 [79d23185](https://github.com/eunomia-bpf/ebpfos/commit/79d2318526d10fa4afce332a8d2d22a236c4575a) repaired another remapping error: prepending an arena binder shifted the first BTF `func_info` record away from instruction zero. That record describes the whole new program, whereas later records describe displaced subprogram starts. The committed host fixture changed the expected pair from `[2, 4]` to `[0, 4]`; the patch alone supplies no new KVM admission. Applying a uniform displacement is cheap but misstates the loaded entry. Retaining zero for the actual whole-program entry and remapping real subprogram offsets costs a specific compiler metadata rule; it preserves the executed code and the stock BTF contract. The retired binder is not revived by this lesson, and a correct entry record grants no pointer authority or performance result.

Another September 21 coordinate repair was kernel-side. Parent [436da0de](https://github.com/eunomia-bpf/ebpfos/commit/436da0de8039a23fa38f5715d6722a50ecba46e2) pinned kernel [8eb43909](https://github.com/eunomia-bpf/ebpfos-linux/commit/8eb43909e7d14aa4de54e76e1af2386bf94bba0f): the historical proof-region lowering checked original `func_info` count and offsets against discovered subprograms before transforming instructions, then synchronized offsets to the transformed layout before normal BTF checking. Its parent fixture asserted this source order, without a new guest result. Inference: simply overwriting the old offsets after transformation could make originally malformed metadata appear consistent, so preserving the original validation matters as well as remapping. This records a modified-kernel mechanism, not admission under an unchanged stock verifier or permission for a project-specific verifier analysis. Today faithful compiler metadata and the stock BTF contract own the obligation. [AGENTS.md safety invariant](../../AGENTS.md).

The [complete 2026-10-06 native-result report](../history/2026-10-10-v-verifier-rounds.md#koperation-result-types) records a related identity error after `resolve_btfids` sorted ID/flag pairs. The audit read the old fatal-function label position, now occupied by a different FUNC with flags zero, and falsely called `__get_user_pages`' terminal invalid. Matching the actual FUNC ID within the sorted set found `KF_NORETURN` (131072); the prior image reproduced the same mismatch. [9e4d7076](https://github.com/eunomia-bpf/ebpfos/commit/9e4d7076) corrected the read-only audit without changing compiler, verifier, admission or execution. Raw: `results/v-koperation-types-20261006.tar.gz`, retaining initial failures and both actual-image diagnostics. Here the relevant coordinate is the final sorted registration record, not a pre-sort source label.

On 2026-09-30 [e40a3a1](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1) found another actual coordinate defect: the new top-level compiler-barrier index list was omitted from the packed-index remapping registry. Arena pointer lowering inserted instructions, leaving index 180353 on an LDDW continuation instead of its emitted operation; the correct post-lowering position was 186168. Registering that list repaired the static diagnostic in `results/successor-gate-ab7bbbc2b-bridge-20260930/`. The host subsequently stopped with EPERM, so this correction supplied no KVM admission credit. The arena/bytecode bridge is retired; the need for compiler-owned coordinate mappings remains.

The [September 8 v56 evidence](https://github.com/eunomia-bpf/ebpfos/blob/9ee28726/results/upstream-jit-busybox-compiler-20260908-runtime-pointer-loads-v56/repair-evidence.md) already recorded verifier-fixup coordinates: trace target 142451 differed from request target 142455, with the request coordinate identifying pcpu_setup_first_chunk. The actual offset-56 scalar rejection stayed unchanged. This is a documented mapping fact, not a reported mistaken v56 diagnosis or new admission result; it explains why comparing raw indices without their artifact axis is unsafe.

The full [September 19 copy correction](https://github.com/eunomia-bpf/ebpfos/commit/07f42fefcef27094a4fd57c208c5e4892fb609e0) is narrower than its headline: it replaces a log-derived start 133043 with the manifest's packed start 133047, 40 packed versus 38 canonical instructions, identifies the cast at 133059 and the wide-loop backedge at 133068. Its stated R1/R3 shared-argument inference remains incorrect for the retained provider's separate destination and length parameters; the [trace/unit lesson](verifier-trace-count-versus-total-work.md) keeps that independent correction. These attributed positions describe the reported artifact; this lane did not independently recover its full raw trace or reconstruct the large packed image.

The whole [September 30 bridge README](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1f484f5857d094eb166edfbf06f835a1fd/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt) separates aggregate and selected-unit positions: seven aggregate entries shift through pointer lowering, while the 67,391-instruction unit has seven operation indices, including a retained shared leaf and six fills. The full [source/fixture repair](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1f484f5857d094eb166edfbf06f835a1fd) registers the top-level list in the remapper, projects each aggregate index through the one-to-many source_to_units map, and serializes the selected axis into the expanded request header. Its new host fixture checks list inclusion, omission, duplicates and out-of-range coordinates; it does not execute the real source or verify a full compiled closure. The C consumer checks actual sidecar/call bytes before reaching the retained arena-map failure. Those checks address the observed misbinding; their host success grants no KVM or performance credit.

## Root cause

The 2026-10-10 [record-array control/CSV](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md)
first used prepared WK IDs 2189/2190 against canonical unprepared IR, extracting
two unrelated bodies. Reading the original inventory by function name supplied
the correct canonical IDs 2185/2186 before compilation or loading. Both
extractions and the name mapping remain in `results/v-record-array-20261010.tar.gz`;
the mistaken extraction supplies no compiler or execution verdict for the
IO-APIC readers. Function names, source IDs and prepared IDs belong together.

Insertion and rewriting changed coordinate systems, while the metadata omitted which module the index described. A proposed defensive calculation was separately withdrawn as an unobserved bug in efa15cbb.

## Options and trade-offs

Renumbering every record simplifies appearance but breaks original-identity joins. Keeping both source identity and emitted position costs metadata effort and catches this observed binding defect. Compiler-owned mappings preserve actual Linux operations and stock verifier subject; no extra kernel identity gate or performance claim is needed.

## Decision and rule location

[AGENTS.md honest identities/check hygiene](../../AGENTS.md) and [design Compilation/Measurement](../design.md) own emitted source attribution. The historical coordinate defect was repaired.

## Notice it early

Rederive each reported position from the finished artifact and name the index axis. Trace call targets after every insertion rather than applying an unexplained constant shift.
