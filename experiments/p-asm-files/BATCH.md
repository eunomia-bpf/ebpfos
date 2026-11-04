# Assembly batch

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| [P: MC unsigned MUL8/16/32/64, register and memory](unsigned-multiply-20261011.md) | Admission pending; containing WK `210138` now emits `__const_udelay` at 20 instructions. The earlier focused load stopped at missing dispatcher BTF | 1,024/1,024 separate-native/eBPF KVM pairs; five host flag controls pass |
| [V: share late register outputs with memory-input addresses](../v-verifier/LATE-OUTPUT-ABI-20261011.md) | Admission pending; containing WK `210138` newly emits `copy_from_kernel_nofault` at 91 instructions (paired focused check: 89 slots) | 8,192/8,192 separate-native/eBPF KVM pairs across four bounded load widths; arbitrary-address faults untested |
| [V: retain source prototypes for MC-named calls](../v-verifier/LINKED-CALL-PROTOTYPES-20261011.md) | **1: `alt_reloc_selftest`**, in WK’s selected `210138` KVM checkpoint; full-run verdict pending | 8,192 separate-native/eBPF KVM pairs; original checkpoint entries were not executed |

[Selected MC-call admission CSV](wk-ready-mc-call-210138-20261011.csv)
checks WK’s saved `ready-kvm-checkpoint/kvm/0.tar.gz` triplets under
`results/wk-20261011T210138Z/`: the named global `alt_reloc_selftest`
passes (four processed instructions, unchanged million-instruction limit);
`init_scattered_cpuid_features` retains admission. V’s source-prototype rule
is included; seven compiler artifacts changed, so this is no isolated-rule
delta. Parent rows remain pending. P ran no compiler, preparation or guest.

[68-body compiler CSV](wk-core-210138-compiler-20261011.csv) joins WK `210138`
compressed rows to both completed `175901` original and auxiliary tables;
each row cites its actual raw paths. Compilation rises **59 to 61**, with
two gains and zero losses. The existing 41 MC definitions retain 39 emissions.
Core results: nofault 91 instructions, `_prb_read_valid` 205,
`sized_strscpy` 132 (previously 99), and `_copy_from_user` still fails at STAC.
Prepared inputs change for `_copy_from_user` and `shmem_get_folio_gfp`;
seven compiler artifacts changed, so there is no isolated total attribution.
Host compiler feedback only; admission/closure and current P admission
regressions remain pending WK. No new compiler or guest ran in this readback.

Matching all-120 coverage remains **35 lifted / 47 aliases / 38 unavailable**.
Completed WK `175901` emitted `sized_strscpy` at 99 slots and rejected
nullable-pointer arithmetic; the active 132-instruction body is not yet checked.
`_prb_read_valid` compiles to 205 slots, but linked preparation stops at a
GS-relative `MOV32rm` (U owns per-CPU semantics). `_copy_from_user` still needs
the STAC/user-fault execution context. Frozen WK `175901` predates both table
repairs; its old failures cannot measure their effect.

[Completed matching-library WK results/CSV](wk-readback-175901-20261011.md):
**17,638 compiled / 3,012 admitted / 2,784 closure-complete**, zero original
losses. P's existing 67-name cohort has zero compile/admission gains or losses;
all 11 MC admissions remain. All 58 saved triplets agree with the completed
rows. `sized_strscpy` rejects nullable-pointer arithmetic; the other core
barriers remain. This frozen snapshot predates the queued MUL/nofault repairs.

[Completed repaired-image WK results/CSV](wk-readback-145603-20261011.md):
**17,625 compiled / 2,978 admitted / 2,753 closure-complete**. The existing
67-function cohort retains all 11 MC admissions, with zero gains/losses.
All 18 compiled exchange/XOR bodies still stop at missing callee BTF;
core context, register and pointer barriers remain. The frozen loader lacks
field-authority transport; matching-library results remain pending.

[Previous C6 WK results/CSV](wk-core-load-115921-20261011.md): **17,248 compiled /
2,975 own-body admitted / 2,753 closure-complete**, zero losses versus `081925`.
P's 41 MC definitions retain 11 admissions (39 compile, previously 37).
All 18 compiled exchange/XOR bodies stop at missing callee BTF before checks;
the other four retain the stack limit. P gains no admissions in these cohorts.
Image/compiler contexts changed; known qualified-global safety failures remain.

[Build retirement CSV](build-retirement-20261011.csv): four superseded P build
directories removed, reclaiming 306,233,344 allocated bytes (292 MiB).
Host filesystem housekeeping only; no compiler or KVM run. Published extracts,
the three still-present raw archives and canonical assembly-source objects remain.
Build paths in older handoff notes below are historical; WK uses its published
L1 images and `/workspaces/canonical/20261006-2d3e88d9f/assembly-source-objects.tar.gz`.

[Core WK compiler readback/CSV](wk-core-compiler-115921-20261011.md): both
spin-lock slowpaths and 16/20 prior LOCK-XOR stops now compile in WK
`115921Z`. Four retain the BPF stack limit; all selected verifier verdicts
remain pending. Prepared inputs differ, so no single-rule attribution.
The completed compiler checkpoint is **17,248/20,965**, 31 gains and zero
compilation losses versus `081925Z`; admission and closure remain pending.

[Current WK integration/CSVs](wk-integration-115921-20261011.md): WK `115921`
processed all 120 extents with 159 matching operation bindings, retaining
35 lifted / 47 aliases / 38 unavailable and five caller variants. Both REP
helpers have scalar returns and compile through its frozen pipeline at
160/169 instructions. Whole-image admission remains pending WK.

[WK `111520` readback/CSV](wk-readback-111520-20261011.md): **17,217 compiled /
2,962 own-body admitted / 2,734 closure-complete**. Only the loop-count plugin
changes; P's exchange, XOR and register-result rules are absent from this
snapshot and remain pending WK. The lost `tk_xtime_add` is U's loop-summary
case. The earlier `081925` record is corrected to four U-owned losses.

[Asm-goto successor results](goto-results-20261011.md): the general MC path
omits results proved unused on a successor; 1,024 separate native/eBPF KVM
pairs match and the representative passes canonical stock admission.
The core nofault-copy recovery stores keep their unbound-register barrier.
All 120 extents remain 35 lifted / 47 aliases / 38 unavailable; WK gain pending.

Current all-120 [handoff and key CSV](batch-handoff-20261011.md): 35 lifted
bodies / 47 aliases / 38 unavailable, plus five caller variants; no changed
body statuses or new admission claim. Remaining core assembly requires
execution/user-access contexts. WK alone supplies whole-image verification.

[IRQ context screen/CSV](irq-context-screen-20261011.md): the 133 first
CLI/STI failures retain source context or scope-proof requirements. No
lowering ships; saved flags passed through callees/data fields remain P7.

Current step: [narrow exchange contracts and CSVs](narrow-exchange-contract-20261011.md).
The two core spin-lock slowpaths now compile; unresolved callees keep both
unadmitted. All 1,024 native/eBPF KVM family pairs match; two safety controls reject.

[Narrow-XCHG binding CSV](narrow-xchg-binding-20261011.csv) cites
`results/p-narrow-xchg-20261011/` (compressed as
`results/p-narrow-xchg-20261011.tar.gz`). LLVM 18.1.3 host controls only;
two original WK `052645` inputs queried without changing their IR.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC XCHG8/16rm binds tied register results and identical typed memory operands to exact-width operation descriptors | **0; pending U.** Both spin-lock slowpaths identify missing `locked_xchg16`; the current image supplies neither width | KVM unrun until real descriptors exist. Nineteen host methods pass; three BTF controls accept exact unsigned ABIs and reject incorrect pointer/value types; four existing wide exchanges emit identical BPF bytes |

U handoff: `locked_xchg8: u32(u8*,u32)` and
`locked_xchg16: u32(u16*,u32)`, payload equal to the descriptor ID. Each
must exchange exactly its source bytes atomically, return the zero-extended
old value and preserve flags/DF. P emits one call with the exact write
footprint and truncates its result; no descriptor retains the original asm.
Placeholder IDs were used only for host binding controls, never loaded.
The raw retains an initial stale wide-control assertion and its correction.
The previous all-120 handoff remains the file-body result; this change is
inline constraint binding. Whole-image acceptance remains WK's next run.

Latest completed WK `045218`: **15,578/20,965 compiled; 2,548 own-body admitted;
2,398 closure-complete** ([analysis and key CSV](../../archive/history/wk-runs/wk-20261011T045218Z.md)).
Its loop-plugin replay gains three admissions and loses none; it supplies no
selector-read rule attribution. Assembly auxiliaries below are outside that
original IR-body denominator; full-run changes have no per-rule attribution.
Execution rows compare native/BPF separately in KVM. Retired CPU arrays violate design;
U owns routing.

[WK's complete compilation checkpoint](../../archive/history/wk-runs/wk-20261011T052645Z-compiler-checkpoint.md)
is **16,029/20,965**, 451 gained and zero lost; admission/closure remain pending.
[Narrow-exchange CSV](narrow-exchange-readback-20261011.csv) reads two terminal
rows from that run. No new compiler/KVM call or P-rule gain is claimed.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Exact-width, implicitly locked XCHG16rm: atomic-effect contract needed (U); MC width binding implemented above (P) | Unmeasured. `queued_spin_lock_slowpath` and `resilient_queued_spin_lock_slowpath` now reach this first failure after CPU-storage lowering | Unrun; current subword contracts implement AND/OR, not exchange |

Exchange must return the old halfword, preserve flags and update exactly two
bytes atomically. The existing 32-bit exchange cannot supply that footprint.

[Current WK scoped CSV](wk-052645-scoped-20261011.csv) cites
`results/p-wk-scope-20261011/` (compressed as `results/p-wk-scope-20261011.tar.gz`).
Saved compilation rows only; no new compilation or KVM call, and no admission verdict.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing MC batch in running WK `052645`; match rows through its prepared inventory | Pending. All-120 remains 35 lifted / 47 aliases / 38 unavailable. `_prb_read_valid` now compiles; user-copy STAC, nofault incoming state and eight CALL failures remain | No new execution; thirteen named rows retained, eleven completed and two pending at capture |

The initial lookup used original-inventory IDs: `genregs_set` 1428 read
`ptrace_get_debugreg`. Prepared ID 1432 retains its CALL refusal. The correction
preceded any admission claim or compiler edit; the existing identity lesson records it.

[Core output readback CSV](callbr-output-readback-20261011.csv) cites
[`results/p-callbr-outputs-20261011.tar.gz`](../../results/p-callbr-outputs-20261011.tar.gz)
(expanded `results/p-callbr-outputs-20261011/`). One original compilation
attempt uses frozen WK `020934` stages and the selector-read image/BTF; LLVM
18.1.3. No new rule, KVM execution or full-image batch.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain observed output-only register values on fault recovery | 0. `copy_from_kernel_nofault` still stops at unbound incoming state: its 64/32/16-bit recovery paths store that value | No new execution; six direct/PHI fault-store controls pass. Earlier unused-output family cannot repair these observed stores |

This repeats the withdrawn goto-output candidate below; no candidate was
applied. Completed WK `045218` replay has **15,578 compiled / 2,548 admitted /
2,398 closure-complete**; its three gains and zero losses belong to its
loop-plugin comparison, with no P-rule attribution. The source's fault
register state remains an execution-context obligation; zero, a copied word
or the destination's initializer would change its observable stores.

[Selector-read CSV](selector-read-20261011.csv) cites
[`results/p-segment-read-20261011.tar.gz`](../../results/p-segment-read-20261011.tar.gz)
(expanded `results/p-segment-read-20261011/`). LLVM 18.1.3; final product
kernel `7b676bf60` includes U's independent locked-bit commit, with canonical
configuration and unchanged verifier limits. WK `020934` stages are frozen;
only seven affected original bodies are compiled and one loaded here.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC MOV32rs reads visible CS/SS/DS/ES/FS/GS selectors through fixed-operand instruction recipes; clear the destination's high half and preserve flags | **One focused original:** `get_segment_selector`, 43 BPF instructions, named global-body success. 1/7 newly compiled; six advance to PUSH64r/frame-context requirements. Full-image credit pending WK | **1,024/1,024 separate native/eBPF KVM matches** on the final product image: all six selectors, full destinations and CF/ZF/SF/OF/PF. Family admits at 230 processed instructions; seven host methods pass |

The all-120 MC pass retains **35 lifted / 47 aliases / 38 unavailable**, five
caller variants and zero named changes. WK handoff: assembly overlay in the
archive and matching `.build/p-segment-read-20261011/{assembly.so,kop-bindings.so,image/}`.
WK has [built and queued its matching `7b676bf60` descriptor image](../../archive/history/wk-runs/wk-typed-store-image-7b676bf60.md)
for the sole controller's next audited boundary; whole-image acceptance is pending.
The separate native image contains only the private family oracle in addition
to its frozen `9aa2fda47` base and selector descriptors; the product excludes
that oracle. The original body is loaded, never executed. Selector values are
scalars: reads grant no base/address authority and do not cover segment
writes or interrupt returns. The width rule follows
[Intel's MOV instruction reference](https://cdrdv2-public.intel.com/835752/253667-sdm-vol-2b.pdf).
The preceding descriptor image also matched 1,024 pairs; those preparation
results remain separate in the CSV. Raw retains initial host failures and a
post-load aggregate-reporting KeyError, recovered from the complete saved KVM
triplet without repeating the original load. Existing lessons record the
reporting and stale-count recurrences. No separate whole-image batch ran.

[WK readback CSV](wk-020934-readback-20261011.csv) cites
[`results/p-wk-readback-20261011.tar.gz`](../../results/p-wk-readback-20261011.tar.gz)
(expanded `results/p-wk-readback-20261011/`), reading completed WK `002309`
and `020934` tables and their assembly reports. No new compilation or KVM run.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing all-120 MC lifting, read back in WK's completed run | 0 assembly-body changes: 32/35 compile, 10 admitted; 47 aliases, 38 unavailable and five caller variants remain separate | Existing family evidence below; no new execution or per-rule attribution |

WK loses 414 original admissions: its cause/owner classifier assigns 393 to
U (map ownership), 21 to V, **none to P**. The sole gain is `has_managed_zone`;
concurrent changes prevent attribution. Among the 35 lifted assembly bodies,
five reject on nullable pointers, fifteen are unchecked at prototypes,
two are unchecked at extern bindings and three fail code generation (stack
or aggregate return). Their previous/current verdicts agree. Core:
`sized_strscpy` compiles but rejects nullable pointer arithmetic (V);
nofault copy retains an unbound incoming register (V); `_prb_read_valid`
retains CPU storage (U). `_copy_from_user` blocks 10,629 overlapping compiled
closures at STAC: its user-memory kind, access-state transitions and fault
results need the [user-copy contract](../../docs/idioms/user-copies.md).
Deleting STAC or substituting a whole-copy helper would change that contract.
The raw retains the streaming reader, WK classifier source and initial
diagnostic failures; no canonical assets were copied.

[Vector-access screen CSV](vector-access-screen-20261011.csv) cites
[`results/p-vector-access-20261011.tar.gz`](../../results/p-vector-access-20261011.tar.gz)
(expanded `results/p-vector-access-20261011/`). Frozen compiler
`fc18c99971aa`, LLVM 18.1.3; candidate withdrawn, no KVM or full batch.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Withheld propagation of volatile memory accesses into SIMD emission | 0; WK `020934` has no first failure in the eight queried vector forms or vector clobbers | Not run: all nine baseline and candidate controls refuse the vector clobber before instruction emission. Three host methods fail in each arm; no unsafe admission demonstrated |

The initial host invocation also failed because the baseline plugin was still
building; both subsequent arms use completed plugins. Raw retains those logs,
frozen source, tools and the withdrawn patch. No assembly inventory changed.
Current WK hub rows: `sized_strscpy` compiles; nofault copy needs incoming
register binding (U), `_prb_read_valid` needs CPU storage (U, queued repair),
and `_copy_from_user` needs the STAC/user-access context (P7/P8). The latter
is the one CORE member among 140 STAC first failures. Full admission remains
WK's measurement.

[Batch-refusal CSV](batch-refusals-20261011.csv) cites
[`results/p-batch-refusals-20261011.tar.gz`](../../results/p-batch-refusals-20261011.tar.gz)
(expanded `results/p-batch-refusals-20261011/`). LLVM 18.1.3; paired MC-only
runs over all 120 extents, with canonical inputs referenced in place.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| File batch retains the actual decoder/emitter refusal opcode and prefixes; share contiguous LOCK attribution with inline lifting | 0; 20 instruction refusals now identified, 18 ABI/frame/entry-state failures retain no opcode | Diagnostics only: both complete overlays are byte-identical; 29 host methods pass. No new semantics or KVM execution |

Both arms retain **35 lifted / 47 aliases / 38 unavailable**, five caller
variants and zero named changes. The archive retains frozen compiler sources,
tools, both reports and the initial LOCK control failure. STAC/user-access,
cross-call IRQ state and exception frames remain P7/P8 requirements; this
report field supplies no operation binding. WK owns full admission measurement.

[Trap-context CSV](trap-context-20261011.csv) cites
[`results/p-trap-context-20261011.tar.gz`](../../results/p-trap-context-20261011.tar.gz)
(expanded `results/p-trap-context-20261011/`). LLVM 18.1.3; diagnostic change
only. No KVM, new instruction semantics or whole-image compilation/load run.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC UD2/TRAP: report the typed invalid-opcode exception context and compiled Linux handler requirement in both inline and file lifting | 0; active WK `020934` has 274 first-failure bodies, including 22 frozen CORE members | No execution change. Paired LLVM structural comparison preserves executable IR in all 22 CORE units (31 trap sites); three new host methods and nine existing refusal methods pass |

Canonical `CONFIG_BUG` is disabled; its ELF has no `__bug_table`. A record
reader would remove none of these barriers. Trap lifting still needs P7/P8's
typed exception register frame (including PC/RFLAGS), the compiled
`exc_invalid_op`/Linux recovery policy, and code-location binding. Missing
records establish neither continuation nor termination. The all-120 MC pass
retains **35 lifted / 47 aliases / 38 unavailable**, five caller variants and
zero changed named outcomes. The archive retains the failed baseline controls,
frozen compiler source, selected units, commands and both reports. WK owns the
next full admission measurement.
After analysis and CSV were pushed in `8054f3285`, this step's build and
expanded raw were retired; compressed source/tools/evidence remain. The CSV
records the removed paths and retained archive size.

[FS-base CSV](fsbase-read-20261011.csv) cites
[`results/p-fsbase-20261011.tar.gz`](../../results/p-fsbase-20261011.tar.gz)
(expanded `results/p-fsbase-20261011/`). LLVM 18.1.3; matching canonical
configuration, kernel `600dcfda3`, stock verifier limits unchanged.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC RDFSBASE/RDFSBASE64 → separate read-only instruction operations; preserve flags and 32-bit zero-extension | 0 originals; `x86_fsbase_read_task` advances to RDMSR exception type 9 | Separate native/BPF KVM: 512 inputs per width, 1,024 matches; preserved CF/ZF/SF/OF/PF and RDX. Fixture admits at 294 verifier instructions / 447 JIT bytes. |

The paired check uses only that original source unit through WK `020934`'s
frozen stages. Neither arm emits an object: type 9 needs Linux's warning and
stack-trace path and its exception context. No original load, closure gain or
whole-image acceptance follows. The all-120 MC run retains the same **35
lifted / 47 aliases / 38 unavailable**, plus five caller variants, with zero
changed named outcomes. WK can consume the archive's `assembly.bc` overlay;
`.build/p-fsbase-20261011/{assembly.so,kop-bindings.so,image/}` retains the
matching plugins and image/BTF. WK owns the next full run.

The archive also retains failed preparation attempts (native `syscall`
section collision, nonzero test-run repeat, interrupted serial encoding,
missing snapshot patch, libbpf linking, and a foreign unfinished kernel
file), the successful GCC diagnostic, and the final LLVM-image logs.
The adjacent CSV separates those attempts from the published differential.
Existing lessons record each recurrence; two final host methods pass. After analysis and CSV
were pushed in `46e6b9996`, 2,274,154,478 bytes of build/source scratch and
273,700,800 bytes of expanded raw were retired; the matching 77,913,450-byte
handoff and 32,730,512-byte compressed archive remain.

[Goto-output CSV](goto-output-20261011.csv) cites
[`results/p-goto-output-20261011.tar.gz`](../../results/p-goto-output-20261011.tar.gz)
(expanded `results/p-goto-output-20261011/`). The candidate is **withdrawn**:
the U-prepared canonical `copy_from_kernel_nofault` unit stores each remaining
16/32/64-bit output on its fault edge. Both scoped WK `002309` pipelines stop
at `unbound.register.8`; no original load or execution follows. The caller's
constraints supply no incoming fault-result value. The all-120 MC pass retains
the same 35 lifted/47 alias/38 unavailable names and five caller variants.
LLVM 18.1.3; the family uses the preceding cache-control L1 image/BTF and a
separate canonical native guest, with unchanged stock limits. The archive
retains the candidate patch, source objects, source IR, commands, first failed
PHI-use accounting and final KVM logs. No whole-image compilation/load run.
After that analysis and CSV were pushed, the unused 48,107,520-byte build
and 42,237,952-byte expanded raw were retired; the compressed archive remains.

[Cache-control CSV](cache-control-20261011.csv) cites
[`results/p-cache-control-20261011.tar.gz`](../../results/p-cache-control-20261011.tar.gz)
(expanded `results/p-cache-control-20261011/`). LLVM 18.1.3; WK `002309` stages,
only three named canonical originals, no whole-image batch. The old lifter
refuses all three opcodes. Two original global roots pass stock checking;
the third stops in libbpf before checking its body. No original body executes.
Matching product BTF/image for WK: `.build/p-cache-control-20261011/image/`,
kernel `094d11884` plus the two cache descriptors; image SHA-256
`1c95974881b69fe2389fea86999cff4221d8141ef55d0f936f85e828c21e1554`.
The privileged family oracle is built only into its separate native image;
the product image excludes that test entry. Verifier budgets are unchanged.
Failed host assertions and snapshot restoration attempts remain raw. Completed
WK has no P-owned regression; the core user-access context remains open.
After publication, 2,430,164,992 allocated bytes of this build’s intermediates
were retired; the matching image, BTF, configuration and two plugins remain.

Build cleanup, 2026-10-10: [path/size CSV](build-retirement-20261010.csv)
records fifteen completed intermediate builds removed, releasing 1,106,710,528
allocated bytes. Older retention statements below are historical; only the
77-descriptor WK handoff and assembled-source object build remain. No canonical
input, raw result, compiler rule or admission count changed.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Withheld rule for asm-goto outputs unused on the goto edge; preserve observed fault-edge stores | **0.** Core nofault copy still refuses all three output-only fault results. Four host methods pass, including six direct/PHI store negatives; no product lowering ships | **1,024/1,024 separate native/eBPF KVM pairs** for a caller that discards the goto output: 512 mapped MOV16/32/64 loads, 512 explicit goto exits. Stock admits family (2,011 processed instructions). Actual faults and the original copy are unexecuted |
| MC WBINVD/WBNOINVD: distinct single-instruction operations, source registers/flags retained; WBNOINVD requires its CPU feature | **Two focused original admissions:** `__wbinvd`, `__wbnoinvd` (three instructions each). **3/3 newly compiled**; `__cpa_flush_all` (12 instructions) next stops at unresolved `__flush_tlb_all`. Full-image gain pending WK | **1,024/1,024 separate native/eBPF KVM pairs**, 512 per opcode, full scalar/memory results and CF/ZF/SF/OF/PF. Stock admits family (209 processed instructions) and both original global functions; three host methods pass. Cache writeback/residency is not independently measured |
| Completed WK `002309`: configured MC bindings over all 120 selected extents | **0 gains, 0 losses** versus `222602`. All 120 retain **35 lifted/47 aliases/38 unavailable; 32 compiled, 10 admitted, 5 rejected, 17 not checked, 3 not compiled**, plus five caller variants | Reused WK admission logs; no new KVM execution. Existing safe-MSR differential evidence remains unchanged; recent CMOV/access and register-width repairs await a containing snapshot |
| Preserve the unconditional memory source of CMOV16/32/64 through LLVM optimization | **No image gain claimed; WK pending.** The old compiler deleted a false-predicate source read, allowing the resulting control to admit; the corrected control rejects its scalar address | **1,024/1,024 separate native/BPF KVM pairs**, all sixteen conditions, register/memory sources and full destination results; three CMOV host methods pass. Invalid source is load-only, never executed |
| Respect incoming constraint widths in the register fast path; only decoded 32-bit definitions clear high halves | **No image gain claimed; WK pending.** Six controls previously invented zero high bits. Unknown inputs now retain their MC refusal; native-proved inputs still lift | **1,024/1,024 separate native/BPF KVM pairs**, MOV32/64, ADD32, masked-zero SHR32 and full NOT64 results. Four host methods pass; valid family objects identical in both compiler arms |
| Diagnose the configured opcode and actual exception-lifting refusal | **0.** `_copy_from_user`'s selected CALL was reported as the original MOVSB; executable IR is unchanged | Nine host refusal controls, three REP controls and one legacy diagnostic control pass; no new KVM or differential execution |
| Select focused source units by function name in the C++ reader | **0.** Fixes observed wrong-body extraction from prepared-module IDs; three named IRQ units match corrected numeric units byte for byte | Two host selection controls pass across changed ordering and text/bitcode; no new KVM or differential execution |
| Accept consecutive assembly verdict CSVs as the comparison baseline | **0.** Reporting repair: all 120 retained WK rows round-trip, preserving 10 admissions and zero losses; legacy comparison retains the two safe-MSR gains | One host regression control checks named gains/losses under both CSV formats; no new KVM or differential execution |
| Completed WK `222602`: configured MC bindings over all 120 selected extents | **Two additional independently admitted assembly bodies**, `rdmsr_safe_regs` and `wrmsr_safe_regs`; no losses versus the earlier eight. **35 definitions/47 aliases/38 unavailable; 32 compiled, 10 admitted, 5 rejected, 17 not checked, 3 not compiled** | Existing RDMSR/WRMSR families each retain **1,024/1,024** separate native/BPF KVM matches, including fault recovery. No new differential execution |
| Withheld private-frame columns: forward local loads, separate the constant tail, partition strided word storage | **0 gains.** SHA RORX private storage falls 536→256 bytes; spills 66→68. Both compiler arms still exceed the 512-byte BPF stack limit | Host compiler diagnostics only; no retained rule, stock load or differential execution |
| Rebind existing MC rules against WK's clean typed-store image `094d11884` | **0 new, 0 lost scoped admissions.** All 120 retain **35 definitions/47 aliases/38 unavailable**, five caller variants; ten affected definitions retain eight compiled and two independently admitted safe-MSR bodies | Fresh two-vCPU KVM load only. Existing RDMSR/WRMSR families each retain 1,024 separate native/BPF matches; no new differential execution |
| Completed WK `162136` checks of all selected assembly bodies | **0 new admissions, 0 losses** versus the eight named admissions in the retained WK `132432` extract. 120 selected: 29 lifted/47 aliases/44 unavailable; **28/29 compile, 8 admitted, 5 rejected, 15 not checked, 1 not compiled**. SHA-RORX retains the 512-byte stack failure | Existing family evidence below; no new execution or compiler rule |
| Preserve the source C direction-flag ABI on extracted fastcc declarations | **0 scoped gains.** Four of eight queried bodies recover a clear-DF fact at one assembly site; their four prepared units still need linked register-ABI targets and CPU storage. Next containing WK run pending | CALL/LEA/RET family: **1,024/1,024** separate native/BPF KVM matches; eight extraction and 43 existing DF host controls pass |
| Scoped WK checks of the ten additional configured MC definitions | **Two independently admitted file bodies:** `rdmsr_safe_regs` (213 instructions), `wrmsr_safe_regs` (188). Eight compile; six are unmeasured at pointer sizing, two fail aggregate-return code generation. Full-run delta pending | Existing RDMSR and WRMSR families each retain **1,024/1,024** separate native/BPF KVM matches, including faults and register/flag outputs; no new execution |
| Bind the existing MC rules to the current image's 77 KOperation descriptors; select the loader archive explicitly | **0 scoped admissions; four originals now compile**, including `sized_strscpy`. All 120: **35 definitions/47 aliases/38 unavailable**, plus five caller variants; six more ordinary definitions and four more caller variants than canonical, none lost. WK full-run delta pending | Protected MOV8/16/32/64/shared recovery paths: **1,024/1,024** separate native/BPF KVM matches on the final configured L1 image; actual faults untested |
| Withheld SHA-NI trials: inline local MC computation helpers; scalarize indexed private-frame bytes into bounded i64 cells | **0 gains.** Same caller-qualified body still exceeds 512 bytes; baseline 59 spills, inlining 150, frame cells 428 | Host compiler diagnostics only; neither trial ships or reaches a stock load/differential execution |
| Direct C argument ranges, exact SUB/CMP predicates and correlated phase PHIs in private-frame bounds | **0 new image admissions.** All 120: 29 definitions/47 aliases/44 unavailable, plus one new SHA-NI caller-qualified definition; no lost definitions. SHA-NI reaches the 512-byte stack limit; its C caller reaches unsupported stack arguments | 47 host methods pass, including overrun, unknown entry, changed-phase and stale-iteration refusals. Eight literal-length contexts: **1,024/1,024** separate native/BPF KVM matches; canonical stock admission. Variable-length representative retains stack-subtraction rejection |
| Require assembled-source input for normal preparation; linked-only recovery is explicit | **0 new admissions.** Prevents the observed loss of ten definitions: all-120 restored input retains 29 definitions/47 aliases/44 unavailable and 66 source matches | Three host controls pass; normal old/new catalogs identical. Existing restored-object family: 1,024 native/BPF KVM matches; no new execution |
| Earlier WK `132432` named checks of MC file bodies | **19/19 lifted bodies compiled; 8 admitted, five more than WK `110731`:** `__fentry__`, `__sw_hweight32/64`, `ftrace_stub`, `ftrace_stub_graph`. Eleven bodies are unmeasured at prototypes/imports | Existing representative tests retained below; no new execution or per-rule attribution |
| Withheld VPSHUFB trials: shared IR helper; constant-mask byte selection/BSWAP | **0 gains.** SHA RORX still exceeds 512 bytes; spills 66 → 106/97/95. All-120 MC counts unchanged: 29 definitions/47 aliases/44 unavailable | No execution or retained rule; scoped scheduling checks also fail (65–67 spills) |
| Withheld SIMD representation trials: packed XOR/OR; paired memory words | **0 compiled or admitted gains.** SHA RORX still exceeds the 512-byte stack limit; spill slots 66 → 78 and 66 → 72. Both all-120 MC runs retain 29 definitions/47 aliases/44 unavailable, no lost definitions | No execution: neither trial is published as a product rule |
| Residual diagnostics retain the object decoder's refusal when assembler byte directives produce no recording-parser instructions | **0.** Two original failures now name `TPAUSE` and `XSHA256`; their instruction effects still need lowerings. The TPAUSE hub blocks 8,565 compiled closures in WK `110731` (overlapping count) | Diagnostic-only: seven host methods pass, including encoded opcodes, truncated bytes and unknown entry state. Both originals' intermediate IR is byte-identical; no new instruction semantics or KVM execution |

[WK `002309` CSV](wk-assembly-002309.csv) extracts the same 120 selected
names from `results/wk-20261011T002309Z/{assembly-report.json,auxiliary-functions.jsonl}.gz`
and compares each admission with `wk-assembly-222602.csv`. All named verdicts
are unchanged. This is analysis of WK's retained run, without another build,
load or execution; the source snapshot predates the two latest P repairs.
The [source-selection CSV](source-selection-review-20261011.csv) and
`results/p-wk-assembly-review-20261011.tar.gz` retain a repeated wrong numeric
selection and its named correction. Only `disable_trace_on_warning` was
requested; its source LEA reads RIP and needs a code-address binding. These
are host extraction diagnostics, not a new lowering or admission.

[CMOV-access CSV](cmov-access-20261011.csv), raw
`results/p-cmov-access-20261011.tar.gz`: LLVM 18.1.3; frozen compiler
snapshots differ only in `asm_function_lifter.h`. Non-sideeffect CMOV's
ordinary source load disappeared after a false predicate folded at O2.
The shared MC emitter now marks every memory CMOV source load volatile,
preserving that read independently of destination selection. Five baseline
controls fail; three candidate CMOV methods and four register-width methods
pass. The existing CMOV family runs without `asm volatile`: 1,024 separate
native Linux #10/BPF Linux #1 pairs match, including independent value/flag
checks. WK's configured L1 image `094d11884` admits the valid family
(49,529 processed instructions, limits unchanged). The scalar-source control
admits after the old compiler removes its load (5 processed instructions),
and rejects with the candidate's retained load (4 processed instructions).
Both controls are load-only; no fault recovery or original-body admission
is claimed. Raw also retains the initial CSV CRLF publication refusal and
equal-record LF repair. WK alone supplies image deltas; core context failures
stay open.

[Register-width CSV](register-widths-20261011.csv), raw
`results/p-register-width-20261011.tar.gz`: LLVM 18.1.3; two frozen compiler
snapshots differ only in `asm_lifter.h`. The old fast path turned an i32
constraint read through `${1:q}` into an unjustified zero extension. The
repair defers unknown high bits to the common MC state; decoded definitions
still establish them. Six baseline controls fail, all four candidate host
methods pass. Raw retains the initial test's incorrect SSA-name assertion
and its correction. The valid family remains byte-identical, passes its
independent value checks and admits with 57 processed instructions on WK's
configured L1 image `094d11884`, limits unchanged. Native Linux #10 and BPF
Linux #1 ran separately. Unbound-high controls are compiler refusals, not
executed differential cases. No original body or whole-image batch ran;
WK alone supplies any image delta. The core context failures remain open.

[Configured refusal CSV](configured-refusal-20261011.csv), raw
`results/p-configured-refusal-20261011.tar.gz`: LLVM 18.1.3; only the named
canonical `_copy_from_user` unit is extracted and lowered, with WK `002309`
bindings and the same configured features/BTF. FSRM bit 580 is false, so
the NOT-feature alternative selects `CALL64pcrel32` at the type-3 exception
site. The decoder keeps its refusal; the residual report now names that CALL
rather than the original MOVSB and an invented register-binding gap.
The two original IR files differ only in one refusal metadata string.
STAC/CLAC and the CALL's exception/stack context remain unresolved; no body
code generation, admission or execution ran. Raw retains both failing
baseline controls, the corrected candidate controls, source dependencies
and the initial mistakes (target-named gzip logs used as plugins; a test
incorrectly rejecting the existing BPF proof assembly). WK alone measures
image gains; latest completed WK still has no P admission losses.

[Named extraction CSV](named-extraction-20261011.csv), raw
`results/p-named-units-20261011.tar.gz`: LLVM 18.1.3; only three requested
canonical bodies extracted, with the initial three wrong selections retained.
Use the C++ reader's `--select-function pit_timer_init,tsc_cs_tick_stable,___ratelimit`.
Both timer bodies force IF on without saving its incoming value; the rate
limiter passes merged saved flags to a scalar callee. These require entry or
interprocedural IRQ contracts, not the existing local save/restore rule.
The raw retains the initial missing-include build failure and corrected build;
no BPF code generation, load or execution ran. WK alone measures the image.

[Verdict comparison CSV](verdict-comparison-20261011.csv): the previous reader
raised `KeyError: 'kind'` on its own current-format output. Run
`python3 experiments/p-asm-files/test_wk_verdicts.py`; re-extraction of retained
WK `222602` with `--previous-csv experiments/p-asm-files/wk-assembly-222602.csv`
now retains every other column and compares each named body's actual verdict.
The legacy mixed-row format still excludes non-body records. No compiler,
guest, or admission change; the source is the same compressed WK records below.

[WK assembly CSV](wk-assembly-222602.csv) joins the completed
`results/wk-20261010T222602Z/{assembly-report.json,auxiliary-functions.jsonl}.gz`
with the earlier eight named admissions in `wk-assembly-132432.csv`, using
[wk-verdicts.py](wk-verdicts.py). All 120 names remain selected. SHA-RORX still
exceeds the backend stack limit; two REP tuples need a physical return ABI.
Five crypto bodies reject nullable-pointer arithmetic (V); fifteen bodies
lack sized reference prototypes (V), two lack compiled callees (SC).
The two safe-MSR register-array bodies are now admitted by WK's actual L1
`094d11884` image (SHA256 prefix `2c01257669ea`), which includes the approved
generic typed-pointer-store checks; limits unchanged. Existing differential
[RDMSR](../../archive/history/data/p-rdmsr-20261009.tar.gz.md) and
[WRMSR](../../archive/history/data/p-wrmsr-20261009.tar.gz.md) tests cover the
instruction family, not execution of these original bodies. No separate
compiler/guest run or new raw directory. Latest completed WK has no admission
losses; four newly uncompiled P bodies stop at TRAP, without a P rule change.
Core `sized_strscpy` now compiles (99 instructions) and rejects nullable-pointer
arithmetic (V); `_copy_from_user` still requires STAC's user-access context,
while nofault/read-valid retain U's segmented-memory binding requirement.

[Private-frame CSV](private-frame-columns-20261010.csv), raw
`results/p-private-frame-columns-20261010/` (compressed as
`results/p-private-frame-columns-20261010.tar.gz`): LLVM 18.1.3 and frozen
WK `162136` stages compile only the retained partial SHA-RORX MC unit in two
arms. A temporary C++ transformation partitions bounded strided word accesses
and separates the constant tail; LLVM forwarding removes unused columns.
Private storage falls 536→256 bytes, but spill storage remains 516 bytes
(66→68 slots). Total **pre-layout** storage falls 1,148→868 bytes; this is
not a final allocated frame. Both arms retain the 512-byte backend rejection.
Sources, intermediate IR, pre-frame MIR, frozen plugins and the failed pass
syntax attempt are retained. Candidate withheld: no new product rule,
all-120 rerun, stock load, KVM differential or whole-image batch. Canonical
inputs were not copied; WK alone measures full-run changes.

[Typed-store image CSV](typed-store-asm-20261010.csv), raw
`results/p-typed-store-asm-20261010/` (compressed as
`results/p-typed-store-asm-20261010.tar.gz`): LLVM 18.1.3, frozen WK `162136`
stages and the prior scoped run's coherent MC plugins; unchanged compiler rules.
The clean committed `094d11884` image includes U's generic typed-store checks;
canonical configuration and verifier limits are unchanged. All 120 named MC
statuses match the prior 77-descriptor handoff. Fresh compilation/load covers
only its ten additional definitions: six copy bodies remain unmeasured at
unsized pointer prototypes, two REP bodies fail aggregate-return code generation,
and `rdmsr_safe_regs`/`wrmsr_safe_regs` retain independent global-body admission.
No source body was executed. Raw includes the corrected orchestration argument
error, exact compiler binaries, objects and guest logs. Canonical inputs are read
in place; WK alone supplies the full-image delta. No private execution fixture
or new pointer-store semantics is tested by this assembly check.

[WK assembly CSV](wk-assembly-162136.csv) extracts all 120 selected names from
`results/wk-20261010T162136Z/{assembly-report.json,auxiliary-functions.jsonl}.gz`;
reproduce with [wk-verdicts.py](wk-verdicts.py), `--run results/wk-20261010T162136Z
--previous-csv experiments/p-asm-files/wk-assembly-132432.csv
--out experiments/p-asm-files/wk-assembly-162136.csv`.
These are auxiliary bodies outside the original 20,965-function denominator.
Five checked rejections are nullable-pointer arithmetic (V); thirteen unmeasured
bodies have unsized reference prototypes (V), two unresolved callee bindings (SC).
The current WK `181917` preparation also retains 29/47/44 against canonical
descriptors; its final admission counts remain pending. The matching 77-descriptor
handoff and its two separately admitted safe-MSR bodies below have not entered
these stock-image counts. No separate whole-image run or new raw directory.

[Source DF CSV](source-df-20261010.csv), raw
`results/p-source-df-20261010.tar.gz` (expanded run
`results/p-source-df-20261010/`): LLVM 18.1.3, matched source-unit readers,
eight original units queried and only four affected prepared units compiled
with frozen WK `162136` stages plus coherent current MC plugins. No original
body reached a stock load or execution; no whole-image run. The representative
has canonical stock admission; native execution uses canonical Linux separately
from BPF execution on retained L1 `070ca0e24`. Its outputs test the CALL family,
not the original user-access functions. Extraction preserves a source ABI fact
before debug scopes disappear; it supplies no unknown/set DF or memory permission.
WK's newly completed run has no losses and does not contain this repair.
Its leading P hub is `_copy_from_user` (9,174 overlapping blocked roots),
whose STAC still needs the user-access execution-context semantics.

[File admission CSV](file-admission-20261010.csv), raw
`results/p-file-admission-20261010.tar.gz` (expanded run
`results/p-file-admission-20261010/`): only the ten definitions added by the
configured all-120 run were compiled with frozen WK `162136` stages and
the same coherent MC plugins. Stock KVM uses the retained canonical-config
L1 `070ca0e24` image/BTF/library above; limits unchanged. No original IR
body or whole-image batch was run. The four caller-qualified copy bodies,
`copy_to_nontemporal` and `csum_partial_copy_generic` stop at an unsized
reference prototype before body verification (V). `rep_movs_alternative`
and `rep_stos_alternative` need a physical return ABI for their tuples of
register outputs (V); the decoder and lifter have completed those bodies.
No P-owned admission regression appears in the latest completed WK replay.
Existing MSR family evidence:
[RDMSR](../../archive/history/data/p-rdmsr-20261009.tar.gz.md),
[WRMSR](../../archive/history/data/p-wrmsr-20261009.tar.gz.md),
[default recovery](../../archive/history/data/p-msr-default-20261009.tar.gz.md).
These representative tests do not execute the two original register-array
functions or establish whole-image admission gains.

[Configured-input CSV](configured-inputs-20261010.csv), raw
`results/p-configured-handoff-20261010.tar.gz` (expanded run
`results/p-configured-handoff-20261010/`): LLVM 18.1.3, frozen WK `162136`
backend stages, current coherent MC plugins, canonical inputs read in place.
Only four affected originals received backend/load checks. `sized_strscpy`
now stops at nullable-pointer arithmetic; both unaligned siphash bodies stop
at reference-type sizing; `full_name_hash` stops at its MOV64 KOperation call
without a terminating diagnostic. No original body execution or full-run gain.
Latest completed replay has no P-owned admission loss.

WK handoff inputs are retained at `.build/p-canonical-kops-20261010/`:
`vmlinux`, `arch/x86/boot/bzImage` and `host-libbpf/libbpf.a`. Kernel
`070ca0e24`, canonical configuration (zero semantic option differences),
unchanged verifier and limits. Standard upstream pahole 1.31 generation is
used: the optional `global_var` attempt produced six overlapping DATASEC
records and failed before source verification. Both stopped library attempts
and the direct probe are retained. Standard generation omits those optional
global VAR records; this does not repair their producer or establish every
source layout. The final family passes stock load and execution; its native
oracle runs separately on canonical Linux.

For **WK's next run**, not run by P:

```sh
EBPFOS_LIBBPF_ARCHIVE="$PWD/.build/p-canonical-kops-20261010/host-libbpf/libbpf.a" \
  python3 tools/eval/whole_image/run.py \
  --kernel-build "$PWD/.build/p-canonical-kops-20261010"
```

The archive selection also enters WK's build dependencies, source watcher
and cache context. Canonical defaults remain available. The six additional
file definitions include copy, checksum, REP and safe MSR register bodies;
their stock verdicts belong to WK's next batch. U's GS storage remains the
compile blocker for `copy_from_kernel_nofault` and `_prb_read_valid`.

[SHA-NI pressure CSV](sha-inline-pressure-20261010.csv), raw
`results/p-sha-inline-20261010.tar.gz` (expanded `results/p-sha-inline-20261010/`):
only the actual newly lifted caller-qualified body was compiled, using LLVM
18.1.3 and frozen WK `132432` stages. The cells trial removes the 128-byte
allocation after existing bounds/initialization proofs but increases spills;
inlining removes the 40-byte helper packet but also increases spills. Candidate
headers, binaries, derived partial inputs, MIR and failed logs are retained.
No whole-image backend run, new KVM execution or product rule. WK `162136`
still stops `sized_strscpy` at missing MOV64 exception recovery binding;
`copy_from_kernel_nofault`/`_prb_read_valid` need U's typed CPU storage. Existing
matching-L1 MOV64 lowering and its scoped pointer rejection remain below.
Latest completed replay has no P-owned admission loss; current WK admission
and closure counts remain pending.

[WK assembly CSV](wk-assembly-132432.csv) joins all 120 selected names to
completed `results/wk-20261010T132432Z/{assembly-report.json,auxiliary-functions.jsonl,per-function.jsonl}.gz`
and compares named verdicts with `results/wk-20261010T110731Z/`.
These assembly admissions are auxiliary globals, outside the 20,965 original
IR-body denominator; the whole-image delta is not attributed to this lane.

[Correlated-frame raw](../../results/p-sparse-frame-20261010.tar.gz)/[CSV](correlated-frames-20261010.csv):
`results/p-sparse-frame-20261010/` retains all-120 lifting, scoped WK `132432`
stages for only the new definition and its actual C caller, host controls,
failed diagnostic overlays and separate native/BPF KVM runs. LLVM 18.1.3;
canonical IR/ELF/BTF read in place. Argument 3 `[64,65537)` comes from the
actual guarded `sha256_finup_2x` call; its native caller separately establishes
the upper register bits. Unknown calls retain the independent declaration.
No whole-image backend/load run here; WK's next fresh preparation consumes
the rule and supplies the headline. Latest completed replay `155611` has
13,932 compiled/2,909 admitted/2,695 closed, no P-owned admission loss.
Canonical `2d3e88d9f` admits the representative but lacks syscall test-run
support; execution uses existing L1 `070ca0e24`, unchanged stock limits.
The rejected variable-length and merged-call tests and the standalone
jump-threading proxy crash are retained separately. The reported differential
covers eight literal lengths, not general variable-stack admission.
Canonical stock KVM/LLVM 18.1.3, unchanged limits; no original body executed.
The later `results/wk-20261010T152947Z/assembly-report.json.gz` picked up
restored source objects: **29 definitions/47 aliases/44 unavailable**.
WK stopped that replay before KVM because its generated input changed;
[repair and evidence](../../archive/history/wk-runs/wk-20261010T152947Z-prepared-input-repair.md).
Those partial results establish no full-run gain.
The retained SHA RORX MIR has a **536-byte native allocation before spills**,
plus three 32-byte shuffle arrays. Further spill-only trials cannot repair
that representation; SHA-NI's separate frame-range proof remains open.

[Required-object CSV](required-objects-20261010.csv) cites
[`results/p-required-objects-20261010.tar.gz`](../../results/p-required-objects-20261010.tar.gz)
(expanded run `results/p-required-objects-20261010/`). LLVM 18.1.3,
retained MC compiler snapshot, canonical IR/BTF/features read in place.
The old missing-archive behavior reproduces the explicit linked-only catalog
and its 19 definitions; normal preparation restores 29 objects and ten more
definitions, with none lost. Missing/empty archives now fail before replacing
the catalog. Both MC overlays pass LLVM verification; no backend batch,
stock load, KVM execution or new instruction rule. WK alone measures admission.

[Shuffle-pressure CSV](shuffle-pressure-20261010.csv) cites
[`results/p-shuffle-pressure-20261010.tar.gz`](../../results/p-shuffle-pressure-20261010.tar.gz)
(expanded `results/p-shuffle-pressure-20261010/`). LLVM 18.1.3, frozen WK
`110731` backend; only SHA RORX receives backend checks. Four retained all-120
MC reports preserve image definitions; the outlined trial adds one private
IR helper. No stock load, differential execution or whole-image compile run.
Constant propagation queries masks with arguments and architectural unknowns
overdefined; it does not rewrite native branches. Raw retains failed builds,
the erased-builder-anchor crash and corrected candidates. Latest WK `132432`
has no admission losses. Raw also retains the CSV whitespace failure and
LF repair (515 parsed records unchanged). Its core hubs still fail at protected MOV64/type 20
(`sized_strscpy`, missing configured instruction binding), GS MOV64
(`copy_from_kernel_nofault`, U), and GS MOV32 (`_prb_read_valid`, U).

[Vector-pressure CSV](vector-pressure-20261010.csv) cites
[`results/p-vector-pressure-20261010.tar.gz`](../../results/p-vector-pressure-20261010.tar.gz)
(expanded `results/p-vector-pressure-20261010/`). LLVM 18.1.3, frozen WK
`110731` stages; only `sha256_transform_rorx` receives scoped backend checks.
Raw retains both rejected headers, binaries, overlays, pre-frame MIR and
failed setup attempts. The eight first-failure CALL owners were inspected
from the actual canonical input's named inventory; their register-ABI
user-copy bodies remain unavailable. No product semantics changed, no stock
load or KVM execution, and no separate whole-image compile/load batch.
Completed WK has no P-owned admission loss; U/V obligations at the core hubs
remain open. WK alone supplies the full-image effect of published rules.

[Encoded-refusal CSV](encoded-refusals-20261010.csv) cites
[`results/p-encoded-refusals-20261010.tar.gz`](../../results/p-encoded-refusals-20261010.tar.gz)
(expanded `results/p-encoded-refusals-20261010/`). LLVM 18.1.3, frozen WK
`110731` stages; only `delay_halt_tpause` and `sha256_blocks_phe` are checked.
The initial scope reused a prepared-module ID and selected the wrong SHA
body; raw preserves it. Selection from the actual input's named inventory
corrects that mistake. Neither original reaches codegen or stock checking.
Existing all-120 MC lifting is unchanged; no new all-image run or admission
credit. Completed WK has no P-owned admission losses; `132432` remains pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| SIMD register state stores adjacent dwords in one i64 SSA slot; MC computations remain dword operations | **0 scoped admissions; 1 newly compiled:** `blake2s_compress_avx512`, 2,236 instructions, 456-byte frame; next: nullable-pointer arithmetic (V). Other four compiled vector bodies retained; SHA RORX still exceeds stack | **1,024 matching KVM pairs**, loop-carried AVX2 shuffles, branch joins, aliases, upper-lane clearing, flags and guards; canonical stock family admission (197,450 processed instructions). Three host vector controls pass |

[Packed-state CSV](vector-phis-20261010.csv) cites
[`results/p-vector-phis-20261010.tar.gz`](../../results/p-vector-phis-20261010.tar.gz)
(expanded `results/p-vector-phis-20261010/`). LLVM 18.1.3; same-input all-120
MC comparison remains **29 definitions / 47 aliases / 44 unavailable**, 79
inline bindings, none lost. Only the six lifted vector originals use scoped
WK `110731` stages and canonical stock KVM; no original execution.
BLAKE AVX512 spill slots fall 78→57; RORX rises 64→66 and remains blocked.
Four previously compiled bodies grow by 4–70 instructions; their load failures
are unchanged. Native family runs on canonical `2d3e88d9f`, BPF separately on
retained `070ca0e24`; limits unchanged. No completed WK admission loss;
WK's next full run supplies image-level admission/closure attribution.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Restore retained assembled objects for the MC batch; C++ compares their instruction extents against the original ELF, streamed from its archive | **0 scoped admissions; 10 newly lifted, 8 newly compiled.** All-120 **19/47/54 → 29/47/44**, none lost. Next: two stack overflows, three nullable-pointer rejects, one unknown pointer prototype, four missing bindings | **1,024 matching KVM pairs** for scalar/vector table loads after deleting the original `.o`; canonical stock family admission (117 processed instructions); original-image/mismatched-byte/missing-archive host control passes |

[Assembly-input CSV](assembly-inputs-20261010.csv) cites
[`results/p-assembly-inputs-20261010.tar.gz`](../../results/p-assembly-inputs-20261010.tar.gz)
(expanded `results/p-assembly-inputs-20261010/`). Both all-120 arms use the
same frozen LLVM 18.1.3 MC compiler and canonical 25-descriptor BTF/features;
only input preparation changes. The existing
[`p-string-ports` archive](../../results/p-string-ports-20261010.tar.gz) now
supplies WK's **29 source objects / 66 matched functions** and is an active
compiler input. No canonical IR/BTF/image is copied. Six BLAKE/SHA bodies and
`__memmove`, `__memset`, `__pi_memcpy`, `__pi_memset` regain definitions.
Only these ten use scoped WK `110731` stages and canonical stock KVM;
no original is executed. Family native execution uses canonical Linux,
BPF separately uses retained `070ca0e24`. The family orchestrator redirects
the real lifter to the restored catalog; it substitutes no execution result.
WK's watcher includes the preparation code and source archive; the next
full run supplies admission/closure attribution. No completed WK admission
losses. STAC/context, descriptors and frame bounds remain unresolved.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| ELF literals require file-backed contents and the complete read span; stores require typed writable data. Zero-byte LEA retains one-past addresses and section sharing | **0 image gains.** All-120 unchanged **19/47/54** (definitions/aliases/unavailable), overlay byte-identical; three invalid host cases now refused | **1,024 matching KVM pairs**, vector/scalar literals, displaced/indexed table addresses and all four words; canonical stock family admission (117 processed instructions); 16 host methods pass |

[Constant-section CSV](constant-sections-20261010.csv) cites
[`results/p-linked-constants-20261010.tar.gz`](../../results/p-linked-constants-20261010.tar.gz)
(expanded `results/p-linked-constants-20261010/`). LLVM 18.1.3, same frozen
compiler in both arms, canonical inputs read in place; original ELF streamed
from its existing archive. The linked RIP decoder candidate is withheld:
the original `.rodata` has flags `0x33`, including `SHF_WRITE`, so it cannot
establish immutable tables for seven BLAKE/SHA bodies. No name-based inference.
Controls reproduce stores to constants, NOBITS literals and crossing reads
accepted by the old rule. The first indexed-frame family rejected pointer OR;
the next stopped at unsupported XMM-to-EAX extraction. Neither executed BPF.
The final family uses supported vector stores/fixed stack loads: native runs
on canonical Linux, BPF separately on retained `070ca0e24`; stock limits unchanged.
No original execution or separate whole-image compile/load. Completed WK has
no admission losses; `132432` is pending. Core descriptor/context/prototype
requirements remain open; WK supplies full-run attribution.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Stripped linked ELF: exact executable linker-map entries; C prototypes through unchanged entry jumps | **0 scoped admitted; 8 newly compiled.** All-120 **11/47/62 → 19/47/54** (definitions/aliases/unavailable), none lost | **1,024 matching KVM pairs**, separate native/BPF guests; canonical stock family load; 15 host methods pass |

[Linked-entry CSV](linked-entries-20261010.csv) cites
[`results/p-linked-entries-20261010.tar.gz`](../../results/p-linked-entries-20261010.tar.gz)
(expanded run `results/p-linked-entries-20261010/`): LLVM 18.1.3, frozen compiler,
canonical IR/features/25-descriptor BTF and original ELF streamed in memory.
The eight bodies are `__memcpy`, `memcpy`, `memcpy_orig`, `memset`, `memset_orig`,
`copy_page_regs` and the two `preempt_schedule*_thunk` bodies. Scoped WK `073245`
stages compile all eight; three loads stop at pointer prototypes (V), five at
unlinked real callees. None reaches its own-body verdict. External conditional and indirect
transfers, interior entries, data, oversized extents and ambiguous map aliases
remain refused. `__switch_to_asm` now reaches its unbound incoming-register
requirement (P7); no execution context is invented. Family execution uses
canonical native Linux / retained `070ca0e24` L1 BPF separately. No P-owned loss
in completed WK and no separate whole-image compilation/load; WK's next full
run supplies admission/closure attribution.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Missing census `.o`: decode its exact linked-image extent with the existing MC section/CFG rules | **5 scoped image bodies admitted; 8 newly compiled.** All-120 changes **3/47/70 → 11/47/62** (definitions/aliases/unavailable), none lost | **1,024 matching KVM pairs** for configured branches/flags with retired object paths; canonical stock admission; 14 host methods pass |

[Live-input CSV](live-assembly-20261010.csv) cites
[`results/p-live-assembly-20261010.tar.gz`](../../results/p-live-assembly-20261010.tar.gz)
(expanded run `results/p-live-assembly-20261010/`): WK `110731` still references
66 removed `.build/u-endstate-kernel` objects. Both all-120 arms use LLVM 18.1.3,
one frozen compiler, canonical IR/features and original ELF streamed from its
existing archive, with 25 canonical descriptors. No canonical assets copied.
Only the eight restored bodies use scoped WK `073245` compilation/stock KVM.
`__fentry__`, `__sw_hweight32/64`, `ftrace_stub` and `ftrace_stub_graph` admit;
`copy_page`, `__clear_pages_unrolled` and `memmove` compile but their pointer
prototypes prevent own-body checking (V). Native/BPF family executions are
separate, canonical native Linux / retained `070ca0e24` L1 respectively.
Unsized recovery ranges, missing descriptors, unknown ABI and context state
remain explicit requirements. The previous **35/47/38** report used available
relocatable objects and different BTF; it is a different input set. WK's next
full run supplies admission/closure attribution; no P-owned completed-run loss.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| MC `MOV64rc; MOV64cr` in one void asm site, same declared GP clobber, current CR3 only | **1 scoped canonical original:** `bpf_ebpfos_x86_reload_cr3`, 4 instructions. WK full delta pending | **1,024 matching KVM pairs**; RAX/R10 BPF forms, live scalars and unchanged CR3; 27 new host contract shapes and six refusal methods pass |

[Combined-CR3 CSV](combined-cr3-20261010.csv) cites
[`results/p-combined-cr3-20261010.tar.gz`](../../results/p-combined-cr3-20261010.tar.gz)
(expanded run `results/p-combined-cr3-20261010/`): frozen WK `073245` stages,
LLVM 18.1.3, canonical 25-descriptor BTF in both scoped arms. The baseline
refuses `MOV64rc`; stock KVM validates the candidate's named global body,
with unchanged limits. The family runs separately on retained L1 `070ca0e24`:
native Linux's unchanged CR3 read/reload functions are called through a test
transport; BPF executes the MC-lifted pair. Canonical test-run returned `-524`
before any case. TLB invalidation, interrupts and task switches are untested.
A metadata-negative failure and mixed-header plugin crash are retained; strict
MC parsing and a coherent binding-plugin rebuild repair them. No P-owned loss
in completed WK; core hubs still need descriptor/type or U GS rules. This
inline-only change does not rerun the prior all-120 **35/47/38 plus one variant**
overlay. No separate whole-image compilation/load batch; WK measures its gain.

[MC-index CSV](mc-index-20261010.csv) cites
[`results/p-mc-index-20261010.tar.gz`](../../results/p-mc-index-20261010.tar.gz)
(expanded run `results/p-mc-index-20261010/`): primary LLVM 18.1.3, isolated MC
20.1.2, frozen compiler and matching 77-descriptor BTF. All-120 overlay remains
byte-identical: **35 definitions/47 aliases/38 unavailable plus one variant**,
79 inline bindings. Candidate withdrawn; no full-image compile/load or KVM run.
WK `110731` compilation losses are argument-ABI failures, not P regressions.

[Protected REP MOVSQ/CSV](rep-words-20261010.csv) cites
[`results/p-rep-word-20261010.tar.gz`](../../results/p-rep-word-20261010.tar.gz)
(expanded run `results/p-rep-word-20261010/`): LLVM 18.1.3, frozen compiler,
matching L1 `070ca0e24`/BTF with 77 descriptors. Same-input old/new all-120
MC runs add `rep_movs_alternative`: **35 definitions/47 aliases/38 unavailable
plus one variant**, 79 inline bindings, zero lost definitions. Scoped WK
`073245` stages reach codegen, which rejects its `{i64,ptr,ptr}` return ABI (V);
zero original admissions. WK must use the matching image/BTF and fresh binding
plugin; full-run acceptance pending. Initial caller-bound host controls refused:
helper formals retain no arbitrary caller range; decoded shifts prove the bound.
Actual page faults and MCE remain untested. No separate whole-image compile/load.

[BUG-record probe/CSV](bug-records-20261010.csv) cites
[`results/p-bug-records-20261010.tar.gz`](../../results/p-bug-records-20261010.tar.gz)
(expanded run `results/p-bug-records-20261010/`): LLVM 18.1.3, one frozen
compiler snapshot, only WK's 252 TRAP-failure originals lowered. The candidate
read configured source layouts and relative ELF records, preserving warning,
once, argument and taint flags. Canonical configuration/ELF and 382 residual
sites establish zero applicability; candidate product edits were removed.
All-120 remains **34 definitions/47 aliases/39 unavailable plus one variant**,
79 inline bindings, overlay byte-identical with matching L1/BTF `7d066656c`.
No full-image compile/load, new KVM execution or admission claim. The core
hubs retain their recorded descriptor/U/V obligations; completed WK `073245`
has no P-owned admission loss. Raw includes failed setup, controls and patch.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Newer LLVM MC incoming-index candidate withheld | **0 new bodies/bindings.** Nine LKGS sites decode; three formal-register facts improve. `copy_mc_to_kernel` has no observed incoming direct caller, so entry RDX remains unknown and still blocks `copy_mc_enhanced_fast_string` | Host index/byte comparison only; no new differential execution or admission claim |
| Protected REP MOVSQ, Linux exception types 3/14; byte footprints proven nonoverflowing, RCX word progress and byte index advancement retained | **0 original admissions; one newly lifted body:** `rep_movs_alternative` (41 MC instructions). Next barrier: BPF aggregate-return ABI. WK pending | **1,024 matching KVM pairs**, counts 0–3 words, overlapping/unaligned buffers, guards and CF/ZF/SF/OF/PF; stock admits family (989 processed instructions), rejects null destination and source/destination eight-byte overruns. 25 REP controls, 33 refusal controls, 50 report tests |
| Configured Linux BUG-table interpretation: candidate withheld | **0.** Canonical `CONFIG_BUG` disabled; ELF has no `__bug_table`. All 382 residual TRAP sites in the selected 252 originals lack records | 15 section/constraint controls, 33 refusal controls, 50 report tests. Scoped IR unchanged after removing diagnostic metadata; all-120 overlay byte-identical. No differential execution: no semantic rule retained |
| Keep the failed MC opcode and prefix flags in residual-site diagnostics, including multi-instruction sites | **0 new admissions.** Host check: 22 originals, 53 residual sites, 35 clearer requirements; six name a later opcode. Core hubs retain their descriptor/U/V blockers; WK pending | Diagnostic change: 33 MC controls and 50 report tests; LLVM IR byte-identical after removing only refusal metadata, successful BPF object byte-identical. No new instruction semantics or KVM execution |
| Ordinary MOVNTI32/64: exact typed destination, source registers/flags retained; source SFENCE stays separate | **0 original admissions; one newly compiled:** `__memcpy_flushcache` (172 instructions). Load stops before stock checking at missing `boot_cpu_data` BTF (SC). WK delta pending | **1,024 matching KVM pairs**, two widths, unaligned addresses, buffer guards, full inputs and CF/ZF/SF/OF/PF; stock admits family (828 processed instructions), rejects null and eight-byte store beyond a 32-byte map. Eight MC controls, five protected-store/REP methods |
| Retain MC LOCK prefixes in logical-memory failure diagnostics; classify atomic storage/result obligations with U | **0 new admissions.** All 109 originals have matching locked sites: OR8mi 61, AND8mi 29, XOR8mi 18, XOR8mr one. No P-owned regression in completed WK | 36 MC prefix controls and 50 report tests; source IR unchanged. The unrelated unlocked-XOR candidate was withheld after 1,024 matching KVM pairs and two stock bounds/null rejections |
| INS/OUTS8/16/32, one instruction operation per width; REP and typed memory indices in IR; preserve source DF facts across port IO | **0 original admissions; 6/6 newly compiled** (`ioread{8,16,32}_rep`, `iowrite{8,16,32}_rep`, 31–40 instructions). All stop before stock checking at unresolved `bad_io_access.count` (SC). Full-run delta pending | **1,024 matching KVM pairs**, bare/REP, counts 0–8, unaligned buffers, guards, indices, count, full DX/AX and CMP flags; stock admits family (458,705 processed instructions). Four-byte INSL into a one-byte stack buffer rejects. Four host methods |
| Source C-call length ranges for indexed private frames; candidate withheld | **0 gains.** `sha256_ni_finup2x` still fails its eight-byte indexed access in a 128-byte frame, including with the caller's proven length range. No product rule retained | Host LLVM MC/range probe only; no BPF load or differential execution because lifting still fails |
| MC immediate IN/OUT8/16/32 port operands use the existing instruction operations; no source DX read or write | **4 scoped original admissions:** `default_get_nmi_reason` (5 instructions), `i8259A_shutdown` (9), `rtc_cmos_write` (11), `rtc_cmos_read` (10). **27/29 newly compiled**; 23 unresolved data bindings, two remaining context/input requirements. Full-run delta pending | **1,024 matching KVM pairs**, register/immediate forms, live full RDX, partial accumulator writes, flags and neighboring device bytes; stock family admission (916 processed instructions). Fifteen host methods |
| Native MC integer definitions: ADC/SBB/INC/DEC/NEG/NOT/IMUL/BSWAP32 clear register high halves | **0 original admissions.** Four additional proven inline sites (75→79): `get_tsc_mode` (one), `__x64_sys_prctl` (three). Both retain U segmented MOV64 failures | **1,024 matching KVM pairs**, corrected old/new leaf lifting 0→2; stock admits family (49 processed instructions). Thirteen host methods with eight positive families/eight partial or wide negatives |
| Native MC facts specialize direct C-call contexts; unknown callers retain the original declaration; scalar C ABI excludes stack `byval` | **0 admissions; 1 new assembly variant compiled (6 instructions)** for `copy_mc_enhanced_fast_string`: eight calls in four core functions rebound. Its stock check stops before the body at an incomplete pointer prototype (V). The four original compiler outcomes are unchanged | **1,024 matching KVM pairs**, C i32 counts consumed as full RDX; two unproved exported callers remain unresolved. Stock admits the family program (65 processed instructions); 13 host tests |
| Native MC C-call/tail-transfer register facts; source/native address escapes retain unknown bits | **0 original admissions.** All-120 remains **34 definitions/47 aliases/39 unavailable**, 75 inline bindings; `copy_mc_enhanced_fast_string` (8,643 closures) retains unbound full RDX | **1,024 matching KVM pairs**, ordinary C i32 counts forwarded through tail wrappers and read as full RDX; stock admits (65 processed instructions). Eleven host tests, including nonzero/partial/unknown state and native pointer escapes |
| Register-port IN/OUT8/16/32; one KOperation per MC opcode, partial accumulator writes and source flags | **13 original admissions; 71/73 newly compiled** against matching L1/BTF. Next: two CPU-context bindings (U), four nullable-pointer rejects (V), one loop reject (U); 53 named bodies unmeasured (34 unresolved imports, 18 entry stops, one non-global root) | **1,024 matching KVM pairs**, byte/word/dword device reads/writes, neighbors, accumulator high bits and CMP flags; stock admits family program (560 processed instructions); three width/12 negative controls and two generated-data checks |
| Native MC upper-register facts retained at inline CALL alternatives | **0 admissions; 1 newly compiled:** `clear_page` (17 instructions). Load stops before verifier: missing `init_top_pgt` BTF. **75 sites** annotated across image, remaining compile gain awaits WK | **1,024 matching pairs**, live i32 inputs with configured ADD/ROR/XOR replacing CALL; 12 CFG/two register controls. Canonical admits; test-run `-524`; execution uses existing L1 image |
| Unlocked BTC64 memory; CF/inverse/ignored result; `local_btc64` | **0 original admissions; 1 newly compiled:** `input_handle_event` (439 instructions; 81 closures). Unmeasured: unresolved `input_handle_abs_event`. Canonical descriptor absent | **1,024 matching pairs**; signed offsets, immediate wrap, aligned/unaligned words, guards/ignored CF. Stock rejects bit 256 beyond 8-byte map. Three constraints/21 BTF/two descriptor checks |
| RDRAND/RDSEED64 flags, SETCCm, RDRAND KOperation | **1 wrapper admission:** `bpf_ebpfos_x86_rdseed64` (24 instructions); **4/4 newly compiled**, including `extract_entropy` (175 closures). Others unmeasured: `do_clear_cpu_cap`, `_raw_spin_lock_irqsave`, `blake2s_update` unresolved. Canonical compiles only wrapper | **1,024 pairs**, zero flag/value-relationship failures; register/memory SETcc, defined flags. Out-of-bounds store rejects. Independent random availability; no hardware failures observed, failure-return untested. Five constraints/three descriptor checks |
| Memory-KOperation classification/first-failure rank | **0.** Four already compiled: `rb_commit`, `rb_move_tail`, `perf_swevent_event`, `perf_swevent_set_period`. Canonical lacks `local_add64`/`local_cmpxchg64`; `wake_q_add`/`mark_oom_victim` need V. Corrected 238 owners, including `copy_from_kernel_nofault` → U | Ten memory/48 report checks; four byte-identical objects. KVM: two nullable rejects, unresolved IRQ, entry complexity; no own-body verdict/execution |
| Unlocked BTS/BTR64, CF/inverse; nonvolatile memory clobbers | **0 admissions; 4/4 newly compiled:** `xas_set_mark`, `xas_clear_mark`, `do_clear_cpu_cap`, `vt_kdskbsent`. XArray nullable read rejects at instruction 10 (V); others recursion/unresolved `strlen` | **1,024 matching pairs**; signed/wrapped/aligned/unaligned indexes, neighbors. Bounds reject; six bit/BTF controls |
| Padding-free initialized byte/short arrays; LOCK AND/OR/XOR8 spans | **3 original admissions:** `native_calibrate_tsc` (80 instructions), `rfds_apply_mitigation` (19), `tsa_apply_mitigation` (41). **21/23 newly compiled**; 18 unresolved loads, two missing spans | **1,024 matching pairs**; SF/ZF, array/guard bytes; seven host controls |
| Typed CPU/storage → U; MC/recovery → P | **0.** Eight prior admissions blocked; eleven original checks/44 report tests | Unchanged semantics; differential unrun |
| Existing MOV64 exception lowering | **0.** `sized_strscpy` compiles with L1 `fa4111f7e`; named body rejects at instruction 21, `mem_or_null` arithmetic (V) | Load only |

[MC-refusal raw](../../results/p-mc-refusals-20261010.tar.gz)/[CSV](mc-refusals-20261010.csv): `results/p-mc-refusals-20261010/` contains the configured 22-function diagnostic comparison, C++ read-only site queries and IR comparison, frozen compiler sources, final controls and failed setup attempts. LLVM 18.1.3; both arms use one source snapshot. Removing only `ebpfos.asm.mc-refusal` gives identical IR; a successful arithmetic/flag control also gives identical BPF objects. Existing exception, segmented and atomic diagnostics retain their contracts; whole-function entry/frame proofs have no fabricated refused opcode. The all-120 MC run uses the existing source-object catalog and matching `7d066656c` image/BTF, with 76 descriptors: **34 definitions/47 aliases/39 unavailable plus one call-context definition**, 79 inline bindings, no lost definitions. Canonical inputs were read in place. No full-image compile/load batch, new KVM run, original admission or regression repair is claimed. WK remains the admission oracle; newly completed `073245` has one V-owned loss and no P-owned loss. Its frozen compiler predates this repair.

[Ordinary-store raw](../../results/p-ntstores-20261010.tar.gz)/[CSV](ntstores-20261010.csv): `results/p-ntstores-20261010/` records the all-120 MC run, one scoped original in frozen WK `035509` stages, and separate native/BPF KVM family executions. All-120 remains **34 definitions/47 aliases/39 unavailable plus one call-context definition**, 79 inline bindings, no lost definition. No P-owned regression in completed WK. Both scoped compiler arms use fresh discovery of 76 descriptors in the same matching image; both plugins rebuilt from one frozen header snapshot, with only the emitter rule changed. LLVM 18.1.3; L1 kernel `7d066656c` (built from `39766d799` plus its recorded patch), stock verifier/limits unchanged. Native oracle uses canonical Linux #10; BPF/checks use the derived Linux #1. The original was loaded, never executed, and is unmeasured. Header generation and kernel build commands, first failed host assertions and final controls are retained. The family tests data/flags with SFENCE; concurrent publication, cache behavior and unprotected faults were not tested. WK needs the new `ntstore32/64` descriptors and matching BTF; its full run supplies admission attribution. Matching derived image/BTF retained in `.build/p-ntstore-kernel-20261010/`; canonical inputs read in place.

[LOCK diagnosis raw](../../results/p-memory-xor-20261010.tar.gz)/[CSV](locked-logical-20261010.csv): only WK's 109 first-failure logical-memory originals were inspected in C++; no full compile/load batch and no original execution. The opcode-only cluster had hidden the MC LOCK flag, so the unlocked-XOR candidate touched none of the 19 XOR failures. Its compiler/kernel changes were removed. Its separate native/BPF KVM comparison covers only local, unprefixed instructions, not atomicity, the originals or WK gains. Raw retains both candidate patches, failed setup logs, final KVM logs and the diagnostic source/controls. LLVM 18.1.3; candidate image built from kernel `39766d799` plus the archived local-XOR descriptor patch, without verifier changes; stock family processed 464 instructions. All-120 results remain the preceding string-port run, unchanged by this diagnostic-only step.

[String-port raw](../../results/p-string-ports-20261010.tar.gz)/[CSV](string-ports-20261010.csv): `results/p-string-ports-20261010/` retains the all-120 MC run, six-function WK compilation/load checks, separate native/BPF KVM executions and failed setup controls. LLVM 18.1.3; WK `035509` stages with only the assembly rule changed between arms; both use current discovery of **74** descriptors in matching L1 `39766d799` BTF/image. Stock limits unchanged. All-120 remains **34 definitions/47 aliases/39 unavailable plus one call-context definition**, 79 native inline bindings, no lost definition. No P-owned regression in completed WK; the original six bodies were loaded, never executed, and remained unmeasured at their data binding. WK alone supplies the image headline.

The old census named removed build objects. The [C++ catalog reader](rebind-objects.cpp) rechecks rebuilt objects against image extents outside understood relocation fields: **66 source matches**, zero against an empty build. Twenty-nine source objects are retained in the raw archive. For WK, compile that reader and pass `--object-build .build/p-string-port-kernel-20261010 --rebind-tool <reader>` to [prepare-batch.py](prepare-batch.py); the matching image/BTF and these objects remain in that build. The archive includes the rebound catalog and commands. Entry/switch context requirements and the core hubs' descriptor/U/V obligations remain open.

[Frame-context raw](../../results/p-frame-context-20261010.tar.gz)/[CSV](frame-context-20261010.csv): `results/p-frame-context-20261010/` retains the scoped C++ probe, partial source IR, matched assembly object, rejected header overlays and commands. LLVM 18.1.3 derives argument 3 `[64,65537)` at the actual `sha256_finup_2x` call. Passing that fact into the MC body still fails at `pc.2042`: the offset range is `[65,2147483769)`, beyond the 128-byte frame for an eight-byte access. A PHI-range trial also fails unchanged. Counter and finalization-state joins need further proof; no range is assumed for independent entries. No product edit, stock load, execution or whole-image batch. Existing all-120 results remain the immediate-port run below. Completed WK has no P-owned admission loss; core hubs retain the previously recorded descriptor/U/V obligations.

[Immediate-port raw](../../results/p-port-immediate-20261010.tar.gz)/[CSV](immediate-ports-20261010.csv): `results/p-port-immediate-20261010/` retains all-120 MC, scoped compilation/load and separate native/BPF executions, compressed after publication. All-120 remains **34 definitions/47 aliases/39 unavailable plus one call-context definition**, no lost definitions; 79 native inline bindings. Same WK `035509` stages and matching L1 `286c34d8b` BTF/image, unchanged stock limits; the current binding-discovery plugin supplies **68 descriptors in both arms** (the frozen plugin found only 62). Of 30 first-failure WK rows, 29 are canonical originals; generated `__ebpfos_callback_194` is left to WK. `native_io_delay` still has an unbound source AL; emergency restart needs LIDT execution context. The four originals were loaded, not executed; the family executed against QEMU's existing port test device. Old family lowering retains eight immediate templates. Failed setup logs remain separate; no P-owned admission regression in the completed WK run. WK alone measures the full-image delta and needs matching port descriptors.

[Integer-definition raw](../../results/p-native32-20261010.tar.gz)/[CSV](native32-20261010.csv): same frozen WK `035509` stages and L1 `286c34d8b` BTF/image; canonical IR/ELF/features read in place. All-120 **34 definitions/47 aliases/39 unavailable plus one call-context definition**, overlay byte-identical, no lost definitions; only two affected originals compiled in each scoped arm. Neither reaches stock checking. The first differential control contained a later MOV32 and did not isolate this rule; the corrected control refuses both leaves under the old rule, lifts both under the new rule and matches 1,024 separately executed native/BPF pairs. NOT/NEG are C-generated native definitions; the other tested definitions use source inline assembly. A disappearing shared plugin was restored from retained WK compiler binaries into the lane build. Failed attempts and final logs retained. Completed WK losses are U/V-owned; no P-owned regression. No attribution to this rule in the completed headline; next WK run supplies it.

[Call-context raw](../../results/p-caller-cfg-20261010.tar.gz)/[CSV](call-contexts-20261010.csv): all 120 real entries processed together; **34 image definitions/47 aliases/39 unavailable plus one call-context definition**, no lost definitions. Eight direct calls in `_copy_mc_to_iter`, `copy_page_range`, `folio_mc_copy` and `handle_mm_fault` use the MC-lifted body; unknown calls remain open. Scoped WK `035509` stages with matching L1/BTF (`286c34d8b`): the new body compiles to six instructions but its global pointer prototype stops checking; `folio_mc_copy` remains 42 instructions and load stops at missing `vmemmap_base` BTF; the other three retain U segmented arithmetic or SC indirect-call failures. ABI correction leaves the all-120 overlay and scoped input byte-identical. LLVM 18.1.3; canonical IR/ELF referenced in place; unchanged limits; native/BPF family runs separate in KVM. No whole-image compile/load batch here; WK supplies full-run attribution.

[C-caller raw](../../results/p-c-abi-20261010.tar.gz)/[CSV](c-abi-20261010.csv): canonical IR, ELF and linker map read in place; LLVM 18.1.3, WK `035509` instruction bindings, unchanged stock limits. Native and BPF execute separately on the existing kernel `286c34d8b`; admission also succeeds on canonical `2d3e88d9f`. The final all-120 overlay is byte-identical to the preceding MC run, with no lost definitions versus the port-I/O batch. LLVM MC cannot decode LKGS at `load_gs_index+10`; the incomplete native caller index supplies no entry-register facts. Narrow C parameter types alone do not establish upper bits. No separate whole-image compile/load run; WK supplies the next full-run attribution. The rule is verified for the representative family, with **no original-kernel admission gain**.

[Port-I/O raw](../../results/p-port-io-20261010.tar.gz)/[CSV](port-io-20261010.csv): scoped WK `035509` stages, old/new MC rules with the same matching L1 BTF. Test image `.build/p-port-kernel-20261010/` (kernel `286c34d8b`) has **68 bindings**; canonical lacks the six new descriptors. Native oracle and eBPF ran separately on that image, with `CONFIG_X86_IOPL_IOPERM=y` for the oracle. The [QEMU ISA test device](https://github.com/qemu/qemu/blob/v7.2.0/hw/misc/pc-testdev.c) supplies an observable port register. First KVM load rejected unregistered descriptors; registration repaired, final objects/logs retained. All-120 MC **34/47/39**, no lost definitions; zero P-owned regressions in completed WK's 53 losses. No full compile/load batch here; WK must rebuild with matching image/BTF to measure full-run gain. Immediate-port forms and P7/P8 context code remain open.

[Register raw](../../results/p-call-registers-20261010.tar.gz)/[CSV](call-registers-20261010.csv): scoped WK `035509` stages, same compiler with/without native facts. All-120 MC **34/47/39**, zero lost bodies; no separate full compile/load batch. WK next full run supplies admission attribution.

[BTC raw](../../results/p-btc-20261010.tar.gz)/[CSV](btc-20261010.csv): zero P-owned losses among WK's 53.
Matching `.build/p-btc-kernel-20261010/` has 62 bindings; canonical has 25,
lacks `fault_mov64`/carry/BTC descriptors. Numeric IDs differ; WK requires
matching BTF/fresh compilation. All-120 MC matching **34/47/39**, frozen
canonical **29/47/44**: different inputs, no losses. P7/P8 context/stack open;
limits unchanged, boot/BusyBox untested.

[Full report, evidence and rounds](../../archive/history/2026-10-10-p-asm-files-rounds.md#btc-report-before-condensation).
[Cleanup audit](../../results/docs-cleanup-p-btc-report-20261010.tar.gz); [CSV](cleanup-p-btc-report.csv).

[Locked XOR rule and CSVs](locked-xor-20261011.md): 15/20 scoped original bodies now compile; two load attempts stop at unresolved `folio_wake_bit`, zero original admissions measured. Separate native/eBPF KVM matches 1,024 pairs; all 27 controls pass. All-120 MC coverage remains 35/47/38 plus five caller variants; WK full-run credit pending. Matching image/BTF/plugins/overlay: `.build/p-locked-xor-20261011/`; kernel `743b4ca42` pushed.

[Register-progress rule and CSVs](register-progress-20261011.md): one assembly auxiliary, `rep_stos_alternative`, newly compiles to 169 instructions; its KVM load stops before the body at an unknown-size pointer prototype. Separate native/eBPF KVM matches 1,024 pairs, including bounded 32-bit tails and early exits. All-120 remains 35/47/38, no lost definition; WK admission pending. Overlay/tools: `.build/p-register-progress-20261011/`.

[Word/tail register results and CSVs](register-alignment-20261011.md): `rep_movs_alternative` newly compiles to 146 instructions; its scoped KVM load stops before the body at an unknown-size pointer prototype. All-120 remains 35/47/38 with five caller variants and no lost definitions. The arithmetic family matches 1,024 separate native/eBPF KVM pairs under canonical stock admission; protected-copy and REP-loop refusals remain explicit. WK admission pending. Overlay/tools: `.build/p-register-alignment-20261011/`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| [Typed configured STAC/CLAC window](user-window-20261011.md); separate bounded descriptor registry | 0 measured; `_copy_from_user` advances to protected CALL; WK pending | 1,024 native/eBPF KVM pairs, zero differences; 11 host and seven guest load controls |

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| [Original type-9 RDMSR recovery](rdmsr-unchecked-20261011.md); retain once-warning/stack and full AX/DX zeros | 0 measured; two scoped real bodies emit; WK pending | 1,024 native/eBPF KVM pairs, 256 faults, one warning/stack per guest; type-1/11 controls retained |
