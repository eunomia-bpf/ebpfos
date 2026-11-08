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

The complete September 21 BTF sequence supplies two additional coordinate distinctions. [9883924a](https://github.com/eunomia-bpf/ebpfos/commit/9883924af44d34898278cb9f3a367ac2e9f931a9) replaces `entry_offsets` with `body_offsets` when assigning global-function records, and only describes starts actually targeted as loaded subprograms; its host fixture pins a final start of 48. [e23b4341](https://github.com/eunomia-bpf/ebpfos/commit/e23b43415fbaf51c261d7ecc9ee1322f6328763e) registers the top-level BTF index list and visits the root metadata dictionary so both list and individual records remap. Its first fixture expected `[2,4]`; the subsequent [79d23185 repair](https://github.com/eunomia-bpf/ebpfos/commit/79d2318526d10fa4afce332a8d2d22a236c4575a) correctly kept the whole-program record at zero. A passing self-consistent remap fixture can therefore still encode the wrong BTF entry contract.

[99a99cf2](https://github.com/eunomia-bpf/ebpfos/commit/99a99cf214012717be21b8e00a6dde1024b25cc9) then returns both an instruction-position array and a landing array. The five-instruction host fixture pins `old_to_new=[2,3,4,6,7]` and `landing=[0,3,4,5,7]`: a branch/call to the fourth source instruction must first execute its inserted cast at five, although the original operation itself moved to six. The packer converts BTF global starts onto those landing positions and rederives its subprogram starts from the final pseudo-call targets, excluding relocated kfunc sites. The complete patch and whole [BTF fixture](https://github.com/eunomia-bpf/ebpfos/blob/99a99cf214012717be21b8e00a6dde1024b25cc9/tests/target-upstream-jit-request/test_btf_global_functions.py) were inspected; they supply host encoding/source-order assertions, not a named raw admission or new KVM run. This preserves the current metadata obligation without reviving the retired arena binder.

The bounded-byte-scan matcher encountered the same transformation-phase problem that morning. The initial [68a66001 implementation](https://github.com/eunomia-bpf/ebpfos/commit/68a6600191c9b6323ebb21c3eeb5f87d87c2caa6) matched a fifteen-instruction body ending in EXIT. [ab3a2c00](https://github.com/eunomia-bpf/ebpfos/commit/ab3a2c004662e49e18061f852af0caa32520fc2d) shortened the owner extent by one instruction in its fixture and read the EXIT from the surrounding program; [cbe8f7f2](https://github.com/eunomia-bpf/ebpfos/commit/cbe8f7f23372c7dcd5bb142adf98b9597762e80c) then removed that EXIT test. [1905398a](https://github.com/eunomia-bpf/ebpfos/commit/1905398a88a62c6f26aab5ccb6682d00e792b150) moved binding after component exit/void-return packing, and [0608fc54](https://github.com/eunomia-bpf/ebpfos/commit/0608fc549999dda748bf7f48705d8cccd37abcfb) moved it again after arena-pointer lowering, rebuilding owner extents and starts from final component layout. All five complete patches were read. The record shows successive source repairs to phase/extent assumptions; their terse bodies name no dedicated raw failing or passing execution. The initial fixture directly calls the matcher and tests constructed bytes, so it cannot establish the production ordering by itself. [Fixture/production-path lesson](fixture-bypassed-production-pass-order.md).

## Root cause

The 2026-10-10 [record-array control/CSV](../../experiments/v-verifier/RECORD-ARRAY-BOUNDS-20261010.md)
first used prepared WK IDs 2189/2190 against canonical unprepared IR, extracting
two unrelated bodies. Reading the original inventory by function name supplied
the correct canonical IDs 2185/2186 before compilation or loading. Both
extractions and the name mapping remain in `results/v-record-array-20261010.tar.gz`;
the mistaken extraction supplies no compiler or execution verdict for the
IO-APIC readers. Function names, source IDs and prepared IDs belong together.

The [2026-10-10 pointer-table check](../../experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md)
repeated this with two WK snapshots: old ID 20930 selected `read_current_timer`
in the newer prepared module; `inat_get_xop_attribute` was now 20936. The name
join corrected extraction before compilation or loading. Both derived units
remain in `results/v-pointer-table-storage-20261010.tar.gz`; the wrong unit
was never executed or counted as an XOP result.

Insertion and rewriting changed coordinate systems, while the metadata omitted which module the index described. A proposed defensive calculation was separately withdrawn as an unobserved bug in efa15cbb.

Inference from these [BTF repairs](https://github.com/eunomia-bpf/ebpfos/commit/99a99cf214012717be21b8e00a6dde1024b25cc9): one displacement array is insufficient when annotations name both the original operation and the prerequisite sequence a callee must enter. Phase-local owner lengths also cease to describe a body after exit packing or cast insertion. Correct positions can repair metadata/recognition without proving source semantics; in particular the scan matcher still removes a backedge, as the [subject-divergence lesson](verified-executed-program-divergence.md) records.

## Options and trade-offs

Renumbering every record simplifies appearance but breaks original-identity joins. Keeping both source identity and emitted position costs metadata effort and catches this observed binding defect. Compiler-owned mappings preserve actual Linux operations and stock verifier subject; no extra kernel identity gate or performance claim is needed.

Matching a small canonical byte fixture is cheap and isolates recognition, but repeating it at an earlier compiler phase can miss the final operation or its prerequisites. Deriving BTF and recognition coordinates from the final compiler layout costs mapping/integration work and preserves the actual entry contract; distinct operation and landing mappings avoid jumping past inserted work. Removing the EXIT assumption broadens recognition but is not a control-flow/effect proof. These changes offer no measured performance or full stock-admission result. Today the [C++ LLVM compilation path](../../docs/design.md) owns final code and metadata together, while [AGENTS.md](../../AGENTS.md) excludes the old Python bytecode projection. [Actual source sequence](https://github.com/eunomia-bpf/ebpfos/commit/0608fc549999dda748bf7f48705d8cccd37abcfb).

## Decision and rule location

[AGENTS.md honest identities/check hygiene](../../AGENTS.md) and [design Compilation/Measurement](../../docs/design.md) own emitted source attribution. The historical coordinate defect was repaired.

The September 30 compiler-barrier list correction belongs to the successor packer deleted by the [October 1 removal](https://github.com/eunomia-bpf/ebpfos/commit/6c54c86127220040998dd9c4a6e83c1cac71313b). Its repaired static coordinates are inherited history, not current stock admission. The [September 30 bridge report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1f484f5857d094eb166edfbf06f835a1fd/results/successor-gate-ab7bbbc2b-bridge-20260930/README.txt) explicitly ends before the intended KVM verifier run. Today [Design Compilation](../../docs/design.md) assigns final instruction and metadata positions to the C++ compiler; fixing an old index list does not authorize the retired arena projection or bytecode bridge.

## Notice it early

Rederive each reported position from the finished artifact and name the index axis. Trace call targets after every insertion rather than applying an unexplained constant shift.

For every index, distinguish the operation it describes from the entry sequence execution must reach. Inspect final pseudo-call targets and BTF starts after insertion, retaining main at zero. Exercise recognition through the real sequence of passes and compare final owner extents; direct matcher fixtures establish only their constructed shape. These are proposed controls derived from the [landing repair](https://github.com/eunomia-bpf/ebpfos/commit/99a99cf214012717be21b8e00a6dde1024b25cc9) and [late scan binding](https://github.com/eunomia-bpf/ebpfos/commit/0608fc549999dda748bf7f48705d8cccd37abcfb), not new tests or admission.

The [user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
reproduces sorted BTF-ID positions in executable registration: CLOSE's ID
sorts before OPEN, while source-position descriptor arrays do not reorder.
Singleton service/descriptor sets bind each window operation unambiguously.
The initial image's BTF and source records remain under
`results/p-user-window-20261011/`; other multirow registrations were not repaired.

The [compiled multi-entry runtime differential](../archive/experiments/rt-component-runtime/entry-set-analysis.md)
reproduces another artifact mismatch in an execution diagnostic. Its third
native run completes 26 loads and eight replacement schedules, but exact
submitted/final instruction-count equality reports 26 false failures. The
stock verifier expands each existing `bpf_loop` hold call by 18 slots: the
unpadded inputs are 93/96 slots and loaded programs 111/114. With diagnostic
pacing, inputs are 349/352 and loaded programs 367/370; function counts stay
three. Record submitted and kernel-reported code separately, and keep genuine
load errors and body checks as admission evidence. The final separate KVM pair
matches 288 original Linux calls and all component state. No instructions are
rewritten to hide structure and no verifier check or budget changes.
