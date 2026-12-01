# KOperations: instruction-family census, 2026-11-04

## Question and scope

Which original inline-assembly instruction families occur in the paper targets and the passing rung-1 Native49/AOT51 `native_sequence` class, and which already have implementation modules?

**The census covers all 4,956 original class members and all 25 targets.** Its ranking is distinct **blocked-function source incidence**: a function belongs to the original `native_sequence` rejection class and contains that family in its own original source body. Families overlap. This is neither a causal per-opcode rejection count nor a count of functions newly verifiable after fixing one family. The original verifier rejects the opaque native sequence; it does not attribute that rejection to an individual x86 opcode. Earlier successful lowering can remove some source instances. Unknown later barriers remain conjunctive.

The CSV has one ranked source-family row per family, one row per target, and an explicit undecoded-encoding row. `functions` on a family row counts distinct class members, not instruction sites. `target_names` crosses that family with the 25 target bodies, taking the earliest retained rung containing each target. Exact MC opcodes retain widths/forms; family names use the existing inventory's leading alphabetic MC opcode prefix. Thus `XSHA256` groups as `XSHA`, and `PREFETCHT0` as `PREFETCHT`. This grouping is diagnostic, never a lowering rule.

## Setup and method

- Original rejection authority: `/workspaces/verify-inputs/passing-recorded/classified.json.gz`, 19,194 trusted definitions, including 4,956 `native_sequence` rows. This census reuses those observations; it does not publish a new image share.
- Accepted rung 1 source: `/workspaces/VERIFIER-inputs/rung1-current/linked-ir.bc` plus the two PI modules in its `source-modules.json`. The main module has 21,233 definitions; the PI modules supply the remaining three, including the exact `__pi_` names. They must not be silently dropped.
- Network-only targets: `/workspaces/IMAGE-inputs/02-network-current-v6/linked-ir.bc` (Native42). Ext4-only target: `/workspaces/IMAGE-inputs/03-filesystems-dynamic-matched/linked-ir.bc` (Native36). These target observations do not enlarge the rung-1 class denominator.
- Reused `p-x86-inline-mc-inventory` from `tools/componentizer/plan/asm_inline_inventory.h`. It expands LLVM operand constraints and decodes through LLVM MC. The existing `p-x86-koperation-data` pass supplies `btf-bindings.tsv` and `opcode-manifest.tsv`; kernel descriptor source supplies operations not enumerated there. No product scanner, decoder, report generator, gate, test, or alternate implementation was added.
- Executed plugin: `/var/tmp/orgt-test-tools/content/plan-x86_ir_pass/85d2ac06b34278306d2193aaf81bdaeff81967ddb9e782eb09ac0bed4a3af77d/plan-x86_ir_pass.so`. Entry repository revision `33f94b281b`; main advanced concurrently during inspection. Existing plugin and retained sources are declared explicitly rather than presented as a clean current-main compilation.
- Main-module MC inventory exits 0 in 30.421 s, peak RSS 1,363,820 KiB. It sees 32,401 sites, 32,362 decoded sites, 31 MC parse failures and 8 empty-template indirect-constraint failures. PI and extracted network/filesystem target inventories also exit 0. Streaming original-IR collection and target extraction peak at 1,980,840 KiB; the target/PI MC runs peak at 164,652 KiB. These are host diagnostics, not KVM acceptance.
- Exact asm/constraint strings join the raw inventory and source owners. Validation caught LLVM's escaped backslashes in exception-table macros; the join was corrected, and every one of the seven literal-byte failure forms now matches its exact reported site count.

Raw receipts: `results/kops-20261104-census/` (`inputs.json`, `mc-status.json`, `mc.stderr`, `catalog.*`, `lower-status.json`, `lower.stderr`). Compact reusable data: `/workspaces/kops-inputs/` (`native49-source-mc.json`, `pi-*-mc.json`, `rung*-targets-mc.json`, `literal-mc.json`, `source-sites-*.json.gz`, `definitions.json`, `target-source-bodies.json`, `census-data.json`, `existing-family-map.json`). Original source modules are reused in place. Own generated target BC and scratch are retired after publication; no other workstream input is removed.

## Largest families in the rejected class

| Rank | MC family | Rejected functions containing it | Existing implementation evidence |
| ---: | --- | ---: | --- |
| 1 | MOV | 2905 | bpf_ebpfos_kop_read_cr0; bpf_ebpfos_kop_read_cr2; bpf_ebpfos_kop_read_cr3; bpf_ebpfos_kop_read_cr4; bpf_ebpfos_kop_read_selector_cs; bpf_ebpfos_kop_read_selector_ds; bpf_ebpfos_kop_read_selector_es; bpf_ebpfos_kop_read_selector_fs; bpf_ebpfos_kop_read_selector_gs; bpf_ebpfos_kop_read_selector_ss; bpf_ebpfos_kop_reload_cr3; bpf_ebpfos_kop_write_cr0; bpf_ebpfos_kop_write_cr4; percpu_read{8,16,32,64};percpu_area_read*;percpu_store*;fault_load*;fault_store*;buffer_*;read_cr* |
| 2 | DEC | 1532 | percpu_dec{8,16,32,64};percpu_area_dec*;atomic{32,64} legacy variants |
| 3 | INC | 1472 | percpu_inc{8,16,32,64};percpu_area_inc*;atomic{32,64} legacy variants |
| 4 | CALL | 1443 | No descriptor found in inspected catalog/modules |
| 5 | CMPXCHG | 984 | atomic{32,64};local_cmpxchg{32,64};percpu_cmpxchg* |
| 6 | XADD | 433 | xadd64;local_add{32,64};percpu_xadd* |
| 7 | TRAP | 386 | ud2_terminal (conditional on BUG/CFI/FRED configuration) |
| 8 | ADD | 280 | percpu_add*;local_add*;atomic{32,64} legacy variants |
| 9 | POP | 275 | No descriptor found in inspected catalog/modules |
| 10 | PUSHF | 261 | bpf_ebpfos_kop_pushf64 |
| 11 | STI | 231 | bpf_ebpfos_kop_sti_restore |
| 12 | CLI | 230 | bpf_ebpfos_kop_cli_save |
| 13 | TZCNT | 177 | No descriptor found in inspected catalog/modules |
| 14 | BTS | 174 | bit64;local_bit64_carry |
| 15 | OR | 147 | percpu_or*;locked_or{8,16};atomic{32,64} legacy variants |
| 16 | CLAC | 143 | user_access_close (legacy user-window recipe) |
| 17 | STAC | 143 | user_access_open (legacy user-window recipe) |
| 18 | BT | 132 | No descriptor found in inspected catalog/modules |
| 19 | AND | 124 | bpf_ebpfos_kop_ptr_tag_parts; percpu_and*;locked_and{8,16};atomic{32,64} legacy variants |
| 20 | PAUSE | 120 | No descriptor found in inspected catalog/modules |
| 21 | MOVSB | 119 | fault_rep*;buffer_mov* (legacy checked sequences) |
| 22 | JCC | 114 | No descriptor found in inspected catalog/modules |
| 23 | TEST | 113 | No descriptor found in inspected catalog/modules |
| 24 | JMP | 112 | No descriptor found in inspected catalog/modules |
| 25 | OUT | 112 | bpf_ebpfos_kop_out16; bpf_ebpfos_kop_out32; bpf_ebpfos_kop_out8 |

All 114 ranked families and exact MC opcode names are in [census.csv](census.csv). All 4,956 class members have at least one decoded instruction after including the PI modules; that does **not** mean every site in each function decoded.

Additional overlapping source-form indicators within the class: **3,478 functions / 7,810 sites** contain explicit `%gs:` addressing; **1,900 functions / 4,110 sites** contain the literal `lock ` spelling; **174 functions / 212 sites** carry `runtime_ptr_` or `runtime_shift_` patch records. These are source-form indicators, not a second semantic classifier or guaranteed gain. Empty compiler statements occur in 1,751 class functions / 4,324 sites and must not become artificial KOperations.

Literal-byte follow-up uses `llvm-mc-18 --disassemble --show-inst --triple=x86_64-pc-linux-gnu`, not guessed instruction spellings. It identifies INVLPGB (7 sites / 3 class functions), TLBSYNC (6 / 3), SERIALIZE (5 / 5), TPAUSE (1 / 1), XSHA256 (1 / 1), and TILERELEASE (1 site, no class member). The remaining `f2 0f 00 f7` has 10 sites across six source functions; LLVM 18 reports an invalid encoding. Its owners are recorded explicitly in the raw JSON and the class intersection in the CSV. No opcode semantics or descriptor coverage is credited to that undecoded form. The eight empty-template constraint failures contain no opcode to assign.

## Every paper target

The first rejection below is the **original Native49 observation**, not a current-main replay result. Four targets are outside rung 1; their first rejection is not inferred from a different source cohort. A blank family means no decoded machine instruction in the own-body asm sites; it does not imply the function or its callees verify.

| Target | Source rung | Own asm sites | Own MC families | Original rung-1 first rejection |
| --- | ---: | ---: | --- | --- |
| `vfs_read` | 1 | 5 | MOV, TRAP | native_sequence |
| `vfs_write` | 1 | 19 | ADD, CALL, DEC, INC, MOV, TRAP | native_sequence |
| `ksys_read` | 1 | 2 | CMPXCHG, MOV | native_sequence |
| `ksys_write` | 1 | 2 | CMPXCHG, MOV | native_sequence |
| `rw_verify_area` | 1 | 0 | none | pointer_provenance |
| `vfs_fstatat` | 1 | 0 | none | native_call_contract |
| `vfs_statx` | 1 | 0 | none | native_call_contract |
| `cp_new_stat` | 1 | 4 | CALL, CLAC, MOV, MOVSB, STAC | native_sequence |
| `vfs_getattr` | 1 | 0 | none | native_call_contract |
| `page_cache_sync_ra` | 1 | 6 | BSR, CALL, DEC, INC | native_sequence |
| `page_cache_async_ra` | 1 | 7 | AND, BSF, CALL, DEC, INC | native_sequence |
| `page_cache_ra_order` | 1 | 1 | none | pointer_provenance |
| `filemap_read` | 1 | 5 | BTS, DEC, XOR | pointer_provenance |
| `filemap_get_pages` | 1 | 11 | BTS, DEC, MOV, OR, XOR | native_sequence |
| `generic_file_read_iter` | 1 | 1 | none | pointer_provenance |
| `ext4_file_read_iter` | 3 | 0 | none | not_in_rung1 |
| `anon_pipe_read` | 1 | 6 | CMPXCHG, MOV | native_sequence |
| `anon_pipe_write` | 1 | 5 | CMPXCHG, MOV | native_sequence |
| `unix_stream_sendmsg` | 2 | 2 | MOV, XADD | not_in_rung1 |
| `tcp_sendmsg` | 2 | 0 | none | not_in_rung1 |
| `tcp_recvmsg` | 2 | 1 | MOV | not_in_rung1 |
| `futex_wake` | 1 | 1 | ADD | native_call_contract |
| `futex_wait` | 1 | 2 | MOV, PAUSE | native_sequence |
| `balance_dirty_pages` | 1 | 10 | BSR, MOV | native_sequence |
| `folio_mark_accessed` | 1 | 10 | AND, CALL, DEC, INC, MOV, OR | native_sequence |

Target-family incidence, independently of first rejection: MOV 13, DEC 6, CALL 5, CMPXCHG 4, INC 4, ADD 2, AND 2, BSR 2, BTS 2, OR 2, TRAP 2, XOR 2, BSF 1, CLAC 1, MOVSB 1, PAUSE 1, STAC 1, XADD 1.

Thirteen targets originally first reject on `native_sequence`; four first reject on pointer provenance, four on native-callee contracts, and four are absent from rung 1. Fixing own assembly can therefore advance a target without immediately admitting it. `rw_verify_area`, `vfs_fstatat`, `vfs_statx`, `vfs_getattr`, `ext4_file_read_iter`, and `tcp_sendmsg` have no own inline-asm sites in their selected original source. `page_cache_ra_order` and `generic_file_read_iter` each have one empty compiler statement. Their current work is not justified by inventing an opcode.

`vfs_read` and `vfs_write` both contain the patched `runtime_ptr_USER_PTR_MAX` MOV and GS reads; `vfs_read` also contains UD2, while `vfs_write` contains preemption-counter INC/DEC and `preempt_schedule_thunk`. The compiler already has `tools/componentizer/indirect/runtime_constants.h` and runtime-capture binding. A missing captured value or a missed supported MOV form belongs there; ordinary MOV semantics do not require a new machine-effect operation. Page-cache and folio bodies additionally expose GS arithmetic, locked BTS/OR/XOR/DEC, and bit scans. The existing per-CPU and atomic modules are the implementation starting points.

## Existing KOperations are not automatically complete coverage

`census.csv` records source existence and exact module locations, not a per-instance soundness verdict. Width, operand ABI, flags, atomicity, memory/field authority, context, CPU feature, exception continuation, and real image BTF binding remain separate obligations.

- `kernel/kernel/ebpfos/koperation_percpu_reads.h` emits one GS load, including the selected original field offset; `percpu_arithmetic.c`, `percpu_stores.c`, `percpu_xadd.c`, and `percpu_cmpxchg.c` already provide the adjacent families. Extend those modules; do not create a new per-function implementation.
- `koperation.c`, `locked_bits.c`, and `locked_xchg.c` already cover selected atomic/bit widths and results. Many older `atomic32/64`, XADD and flag-return recipes include argument/result bookkeeping instructions. A family name or descriptor match does not establish the maintainer's one-emitted-opcode requirement.
- `irq_restore_if` emits MOV/TEST/JE/STI (12 bytes); the buffer MOV recipes emit 43-49 bytes including dynamic bounds checks and LFENCE. They cannot be credited as compliant single-instruction KOperations merely because they have that name. `opcode-manifest.tsv` separately exposes source-instruction bytes and emitted native recipes; PUSHF, CLI, STI, CPUID and other recipes also need operation-by-operation review before reuse.
- A normal or patched CALL belongs to existing typed-call, static-call binding and machine-context lowering. An opaque universal CALL KOperation would not establish its callee protocol. Existing `fault_call` exception annotation is a separate mechanism.
- Pure bit scans/arithmetic/ordinary memory operations with an eBPF meaning should use the existing compiler. Only effects without that meaning need the per-opcode KOperation proof. Native source bytes remain valid trusted-tier fallback, and normal verifier rejection must preserve that tier.

## Configuration discovery and limits of the attempted residual check

Rung configuration uses `tinyconfig`, fragments, then `allnoconfig`. The fragments enable EBPFOS/BPF/JIT but omit EBPFOS_KOPERATION, suppressing its default-y-if-EBPFOS. Retained rung 1-4 configs disable it; accepted Native49 has zero `bpf_ebpfos_kop_*` symbols. Step 1 enabled it in an own disposable minimal build: `make ... LLVM=-18 -j1 kernel/ebpfos/` exits 0, 31 objects. Final link, BTF registration, boot and KOperation execution were not established. The earlier memory shortage is historical evidence, not a claim that memory is still unavailable.

To distinguish source incidence from actual residual lowering, a diagnostic ran existing `p-x86-lower,p-x86-inline-mc-inventory` directly on the original whole module. It stops with **`x86 module assembly requires MC object preparation before BPF retargeting`**, exit -6, 21.140 s, peak RSS 1,364,832 KiB. This attempted shortcut supplied neither the production unit preparation nor configured machine/capture metadata. No residual census is claimed from it. Module asm was not erased and no preparation requirement was bypassed. The original full-class prepared/lowered replay products have been retired; their surviving directories contain logs only. A formal replay must use the normal shared compiler and its MC preparation.

Consequently the CSV gives an auditable source census of the real rejected class, including existing-operation coverage, but does not pretend to identify the independently causal opcode or an exact post-lowering residual count. That attribution and admission delta require the Step 3 production lowering and Step 4 current-main replay. No new KVM acceptance, verified-function gain, full-image `native_sequence` count, or six-number measurement is asserted here. No `tools.eval measure` was run.

## Implementation order and workstream separation

1. Start vertically with the targets: reuse runtime-constant capture/binding for the patched MOV; bring up existing matching-image operation bindings and audit the GS load/arithmetic families. Their large overlapping class incidence makes them higher value than isolated system opcodes. The census does not require a new per-function annotation or inserted check.
2. Continue through existing exact-width locked/atomic and UD2 modules as their soundness records and native-vs-KVM tests establish the emitted single instruction. Ordinary bit/branch/arithmetic lowering and native CALL contracts retain their existing modules.
3. After a family lands, run the authorized current-main class/target replay and report actual native_sequence refusals, newly verified bodies, and the next barrier per target. Source incidences are not promised gains.

Checked VERIFY's source-contract/current-task and sample work (`4c7e314986`, `6b34155724`, `f571ae57a4`), VPOINTER's enclosing/storage changes (`d21e827f75`, `3141033415`) and active composed replay inputs, and ADMIT's original write-scope changes (`c12b1f3236`, `6cf9df8171`). Their existing work remains in place. This commit changes only this analysis and its static CSV; no compiler, verifier, JIT, kernel config, design file or other workstream edit is included. It is the requested census-first commit before implementation.

## Step 3a: retain original runtime-patch dependencies (2026-11-04)

This is the first generic compiler repair from the target-led order, **not a new KOperation**. MOV and SHR have ordinary eBPF meanings. Their existing lowering in `tools/componentizer/indirect/runtime_constants.h` already checks the instruction, patch relocation and boot-capture binding. The missing dependency was earlier: `runtime_ptr_*` and `runtime_shift_*` names occur inside assembly section strings, outside LLVM's operand graph. Per-function extraction discarded their source globals and original capture cells. In the original Native49 source, both `vfs_read` and `vfs_write` have the correctly shaped `runtime_ptr_USER_PTR_MAX` MOV, and both required objects already exist.

The existing assembly dependency decoder already discovers runtime storage names. `whole_kernel/assembly_declarations.h` now carries those names through its existing cache. After unit DCE, `batch_units.cpp` uses its existing reference materializer to retain the named original source global and any existing ptr/shift capture cells. Stale DCE mappings are removed before restoration. This applies to every extracted body, with no function names, synthesized object, permission, inserted check, runtime helper, kernel change or production configuration change. The native-byte trusted path and normal verifier refusal remain unchanged.

### Soundness record: runtime MOV/SHR extraction

The invariant is transport of an existing source fact, not creation of one. A restored capture keeps its original initializer and `ebpfos.runtime.capture`/`ebpfos.runtime.native` metadata through the existing remapper. The lifter still validates the exact patch group, opcode/operand form and capture binding; the storage binder still checks the matching native image's allocation, type and immutability after boot. Mutable source values are not substituted for the patched immediate. Unknown names obtain no synthesized declaration or capture. The compiler emits the existing ordinary eBPF load/shift; there is no new machine-only opcode, proof sequence or JIT recipe to claim here. Later field/pointer/callee or assembly failures can still keep the whole function trusted.

### Validation and limits

Small results are in [runtime-mov-results.csv](runtime-mov-results.csv). Raw commands, logs and JSON are under `results/kops-20261104-runtime-mov/` (ignored raw evidence); reusable inputs are under `/workspaces/kops-inputs/`.

- A controlled extractor rebuilt from the saved pre-KOPS source loses both source and capture; the candidate retains both. The existing lazy/eager extraction case passes, with identical output bytes between modes. Existing non-runtime controls remain byte-identical to that controlled pre-change extractor. Canonical host checks pass (40.867 s and 36.616 s).
- On two freshly extracted units from the same original Native49 linked IR, `p-x86-lower,verify` changes runtime-patch assembly from 1 to 0 and capture loads from 0 to 1 in **each** target. Remaining assembly is `vfs_read` 5 to 4 and `vfs_write` 17 to 16. This is a static unit comparison, not a verifier admission or a whole-class count.
- The existing runtime-constant guest test now extracts the two original readers before lowering and storage binding. Real KVM reports **4096 comparisons, 0 errors, 4096 mutable-source controls**, exit 0. Both `p_runtime_native_word` and `p_runtime_native_shift` independently validate once as safe for any matching prototype arguments; no verifier option reliance appears. The driver compares against the kernel's native reader instructions after changing the original mutable globals, exercising the actual original boot-capture cells. Test time is 32.888 s.
- The detached-BTF negative control grants zero typed kernel bindings: it reports two immutability refusals and two address-only native relocations. Its old nonzero-process-exit assertion predated main's normal-verifier fallback (`63e04c7404`); it is updated to check the current binding contract. With the matching ELF supplied, both typed bindings succeed and the production pass is IR-equivalent to the standalone binder. No new pre-verifier rejection gate was added.

The KVM image uses the pre-existing prepared fixture source `/workspaces/ebpfos-p-inputs/c4/record-result-source` and its recorded `/workspaces/ebpfos-p-inputs/c4/record-image/config`, built through `tools/compiler.py whole-kernel build-source-image`. That fixture profile already enables KOperations; this is **not** acceptance of a current-main kernel or a production rung with the option enabled. An initial minimal-profile build failed at BTF generation (`missing original code symbol cpuidle_play_dead`); reusing the matching recorded fixture profile built successfully. System Python lacked pytest; the existing Workspace test venv supplied it. An early fixture string escaping error and an already-updated cached extractor were excluded from the controlled result; the final comparison uses a raw IR string and an explicit pre-change-source build.

Before the kernel build, available memory exceeded 12 GiB. When it later fell below that threshold, only this workstream's build processes were paused and resumed after availability recovered; no foreign job was stopped. The workstream's completed scratch was below 1 GiB and is removed after publication; reusable inputs are below 0.1 GiB. No other workstream's scratch is removed.

Shared-main validation head was `9cbf87b17e65ed90f75a8cb311123c9aa824e2cb`; compiler builds included the already present shared-tree drafts, while the controlled comparison held those other dependencies fixed. Only the KOPS extraction hunks, its two existing test cases and this record/CSV belong to this change. VERIFY/native-memory-contract hunks in `batch_units.cpp`, ADMIT's staged files and the foreign kernel changes are excluded. VPOINTER's latest E9 record (`348879c0de`) is separate. **Current-main native_sequence count, newly verified functions and all targets' next verifier barriers remain unmeasured until Step 4 replay.** The original 4,956 census must not be reported as a fresh count or a zero-gain result.

## CALL family follow-up before descriptors (2026-11-04)

The original CALL-family incidence is 1,443 Native49 `native_sequence` roots. Inspecting **only their own-body sites in `source-sites-0.json.gz`** accounts for that entire function set; no rung-2/3 body is substituted. [call-forms.csv](call-forms.csv) records the forms and raw callee spellings. Function incidences overlap and are not independent admission gains.

| Source form | Functions | Assembly sites | Interpretation |
| --- | ---: | ---: | --- |
| Preemption thunk | 1,244 | 1,635 | 1,152 `preempt_schedule_thunk` and 483 `preempt_schedule_notrace_thunk` calls; every site has an RSP input/output transport constraint. |
| Alternatives | 147 | 213 | `rep_movs_alternative` 166, `__sw_hweight64/32` 31, `rep_stos_alternative` 9, `write_ibpb` 4 and `__clear_pages_unrolled` 3. The source CALL can be an inactive alternative. |
| Uaccess helper | 84 | 169 | `__put_user_${4:c}` 96, `__get_user_${4:c}` 45, nocheck get 17 and nocheck put 11. The template operand supplies the helper width; this is a callee ABI/exception obligation. |
| IRQ stack switch | 19 | 19 | `${2:c}` binds an actual interrupt/softirq handler in LLVM IR. Eighteen sites also call both `irq_enter_rcu` and `irq_exit_rcu`, giving 55 CALL instructions across these 19 templates. RSP switching and restoration are explicit. |

There is no `__SCT__` operand or `.static_call_sites` record in these CALL sites. The templated IRQ handler operand is not evidence of a static call. Static calls elsewhere in the source and source-graph callees are outside this own-asm classification. This follow-up is source evidence, not a residual census after CPU-feature selection or an E9 load result.

The largest component is therefore the existing preemption CALL boundary, rather than an unimplemented universal CALL opcode descriptor. `native_set/call_declarations.h` already restores a missing registered void(void) declaration only when the original image prototype and RSP transport match; it deliberately leaves machine state, DF, stack, register outputs and memory effects to the normal CALL machinery. `component_link/constant_text_variants.cpp` already reads alternatives/static-call records. Ordinary configured alternatives, typed native-call contracts, uaccess exception continuations and IRQ stack state must be handled by those existing compiler/context modules. A CALL descriptor that ignores its callee effects would not establish the stated semantics. No descriptor, function-specific case, runtime instruction or product configuration is added by this follow-up. The maintainer's requested KOperations-on E9 replay supplies next-barrier evidence separately; no admission is inferred from this source table.

## KOperations-on E9 replay (2026-11-04)

The existing KOperation machinery is active, and most sampled native-sequence first barriers disappear. The actual sample still verifies **3 / 250**, with **0 newly verified and 0 lost verified** against E9 `20261104T034023Z`. Configured targets still verify **0 / 21**. Per-function tiers, deciding diagnostics and raw receipts are in [e9-kops-results.csv](e9-kops-results.csv); [e9-kops-config.json](e9-kops-config.json) records the recipe and inputs.

| Scope | Prior E9 | KOperations on |
| --- | ---: | ---: |
| Sample verified | 3 | 3 |
| Sample trusted | 211 | 205 |
| Sample binding failures | 36 | 42 |
| Sample native_sequence first barrier | 71 | 5 |
| Configured target native_sequence first barrier | 13 | 0 |
| Configured target trusted | 21 | 18 |
| Configured target binding failures | 0 | 3 |

The passing sample functions are unchanged: `is_hpet_enabled`, `lpit_read_residency_count_address`, and `test_ti_thread_flag`. All 71 original sample native-sequence rows are accounted for: five retain that barrier; the successors are 17 Native-callee contracts, 17 pointer-provenance failures, 19 field-authority failures, three write-authority failures, one bounds failure, two `unreachable insn` refusals, one KOperation registration refusal, and six capture-binding failures. No other sample first-barrier class changes. The 13 originally blocked targets advance to six pointer barriers, three Native contracts, one field-authority barrier and three capture-binding failures. The last three do not reach the verifier, so the falling native-sequence count is not an admission claim.

### Every paper target

| Function | Actual tier | Next barrier |
| --- | --- | --- |
| `vfs_read` | pipeline_bug | unresolved_symbol: Unresolved original/native extern '__ebpfos_captured_runtime_ptr_USER_PTR_MAX'; load_error=-3 |
| `vfs_write` | pipeline_bug | unresolved_symbol: Unresolved original/native extern '__ebpfos_captured_runtime_ptr_USER_PTR_MAX'; load_error=-3 |
| `ksys_read` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `ksys_write` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | native_call_contract: native function do_getname requires a complete memory contract |
| `vfs_statx` | trusted | native_call_contract: native function filename_lookup requires a complete memory contract |
| `cp_new_stat` | pipeline_bug | unresolved_symbol: Unresolved original/native extern '__ebpfos_captured_runtime_ptr_USER_PTR_MAX'; load_error=-3 |
| `vfs_getattr` | trusted | native_call_contract: native function vfs_getattr_nosec requires a complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer_provenance: R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | trusted | native_call_contract: native function get_futex_key requires a complete memory contract |
| `futex_wait` | trusted | native_call_contract: native function futex_setup_timer requires a complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field_authority: pointer store: field authority missing for func#0 type=42270 off=0 size=1 |

### Setup and activation

The compiler snapshot is main `150b39abdc` and the native kernel is committed pin `e8dbdd6d180c4615f527dd60e62eaa2cadc47967`, excluding shared kernel drafts. The previous E9 kernel was `b9f8b0f3790a234ca5f596d941e75be8914ee5aa`; its frozen build inputs plus the six committed kernel-file changes reproduce this native build. The Native49 source cohort and its original source config are retained. The requested test-image configuration difference is **CONFIG_EBPFOS_KOPERATION=y**. Rung fragments and production configuration are unchanged. This is a composed current-main snapshot, not a causal ablation of only the KOperation switch: the kernel pin and frontend also advance.

The image builds and boots in KVM. It contains 219 defined `bpf_ebpfos_kop_*` symbols; the existing binder finds **216 matching image descriptors**. Those are symbol/descriptor counts, not a claim of 216 sound, single-instruction operations. An original GS arithmetic site in `__printk_deferred_enter` is encoded with KOperation metadata by the unchanged production lifter (`activation-control-assembly.gz`). No new descriptor or per-function lowering is introduced. The two census-packaging/extraction tools and frontend are rebuilt where committed consumers changed; unchanged E9 plugins and the modified LLVM target archive are reused.

All 271 present definitions are freshly extracted and lowered for the new image, then emitted and packaged with existing production modules. Five real KVM batches offer 64, 64, 64, 64 and 15 canonical functions, with **271 load attempts and zero duplicate preflight attempts**. Each batch has its complete canonical load CSV. Exporters return 1 because binding failures prevent publication; that return code does not replace the per-row outcomes. No combined AOT image is published. Admission is not a function-body execution or workload-equivalence test. The original five `native_sequence` survivors are `icl_update_topdown_event`, `bio_alloc_irq_cache_splice`, `__getname_maybe_null`, `fred_sysvec_error_interrupt`, and `__sbitmap_queue_get_batch`. `bio_chain` and `BUG_func` now reject unreachable instructions; `extract_entropy` reports `kfunc btf_id 33450 is not registered as a KOperation`. These remain actual deciding receipts.

### Export-layout repair and validation

The first attempted cold export stops before KVM because `source_layout` treats the KOperation availability switch as a member-layout mismatch. In the fixed kernel pin, CONFIG_EBPFOS_KOPERATION is used to select operation objects and the native-result dispatch implementation; it guards no conditional data member. The existing comparison now excludes only that switch. `config_values` still records it for JIT/cache identity, and other configuration differences retain the existing layout refusal. The focused existing host case covers both switch directions and still rejects the CGROUPS mismatch: **1 passed in 4.20 s**. The five real KVM batches above validate the corrected export path. No runtime instruction, runtime check, permission or verifier/JIT rule is added by this Python repair. Source configuration files are not relabeled to match the image.

An earlier preparation attempt selected the prior frontend-only directory without the unchanged plugin set. It fails at source-control preparation and has no guest loads. Its logs are retained and excluded. The plugin set is restored from the original E9 compiler inputs, then all affected preparation is rerun. The subsequent config-mismatch attempt also has no guest loads. Only the final five actual batches contribute verdicts.

### New capture barrier and limits

The six new sample binding failures and three target binding failures all name `__ebpfos_captured_runtime_ptr_USER_PTR_MAX`. The new test image has the original USER_PTR_MAX symbol in BSS but lacks the captured cell. The existing storage binder reports **runtime capture is not immutable after boot**, then preserves an address-only relocation; libbpf cannot resolve that capture symbol. Reading the mutable USER_PTR_MAX instead would not establish the patched immediate semantics and is not done. The next capture work must reuse the existing native runtime-constant preparation and its original patch-point capture, rather than granting a mutable-source view or adding a per-function exception. The earlier 4096-comparison capture test used a prepared fixture image that has those native cells; it does not establish their presence in this E9 image.

The remaining target barriers separate naturally into the existing workstreams: Native contracts (VERIFY), pointer/storage views (VPOINTER), and field-write authority (ADMIT). This replay supplies their concrete successors; it does not implement competing contracts. Existing legacy KOperation recipes still need the per-operation single-instruction/soundness review identified above. Merely enabling them and obtaining verifier receipts is not that proof.

This is the requested bounded E9 replay, **not** a replay of all 4,956 original native-sequence roots or a whole-image six-number measurement. No new whole-class count or `tools.eval measure` result is asserted. Native is zero in this bounded load cohort; the 42 sample and three target binding failures remain pipeline bugs, not trusted or Native successes.

### Resources and retained evidence

Before the native build, 22 GiB was available. Only this workstream's preparation process was paused when shared availability fell, then resumed after at least 12 GiB returned. The final native link's sampled availability stays at or above 12 GiB. Kernel build/preparation takes 3764.384 s and peak child RSS is 3557576 KiB; final replay of the prepared objects takes 261.179 s. Raw logs and deciding compressed receipts remain under `results/kops-e9-20261104/`. Reusable image/compiler/unit inputs are under `/workspaces/kops-inputs/e9-kops-20261104/`. Finished owned native build and temporary source outputs are removed; other workstreams' caches, scratch and staged edits are preserved.

### Publication correction

The initial result commit `972de5dc29` used a private index prepared before shared main advanced. It therefore omitted five newly committed CODEGEN updates from its Git tree. The working files and real index retained those updates throughout. Forward-only correction `fa178d4ad9` restores the five paths exactly from the erroneous commit's parent, without writing the working tree or real index. No reset, revert, amend or history rewrite is used. Relative to that parent, the corrected tree changes only the five KOPS exporter/test/record paths. The mistaken commit and its correction remain visible in history. Raw details are in `results/kops-e9-20261104/shared-index-correction.json`; the results and runtime test evidence are unchanged. This error is disclosed separately from the E9 outcome.


## Preserve the native function source across data-only final links

The default native-image producer exposed a second preparation defect while
qualifying the existing boot captures: its exported `linked-ir.bc` was 93,000
bytes with zero function definitions and debug input `init/version-timestamp.c`.
The later data-only full-LTO invocation overwrote the earlier kernel function
module. This file was not used as E9's selected source; E9 kept its recorded
Native49 input. The newly built image did contain all seven native capture
cells inside its `ro_after_init` allocation.

`NativeSource` now leaves the existing capture intact when the current LTO
module has no function definitions. The data-only native object still links;
no emitted native instruction, kernel runtime check, JIT rule, descriptor or
verifier rule is changed. Retained source can now complete missing BTF storage
views. The predicate covers every data-only module, including modules which
retain external function declarations, without selecting a function or symbol.

The existing native-record-extent guest test now performs that final data-only
link after capturing its code-bearing module. The old producer overwrites the
capture and fails the byte-preservation assertion. The repaired producer
preserves it and the same test executes the native/BPF record-layout comparison
in KVM: `verdict=pass`, `tier=verified`, `independent=yes`. This extends one
existing test; no test function was added. The two controls are recorded in
[source-capture-controls.csv](source-capture-controls.csv); raw commands and
logs are under `results/kops-e9-capture-20261104/extent-before/` and `extent-after-isolated/`.
The full E9 replay after this producer repair remains a separate result below.


## E9 with native boot captures and the repaired source producer

This run answers the next concrete barrier exposed by the prior KOPS replay:
the native image must provide the existing, boot-patched capture cells before
its compiled consumers can bind. It uses the existing `build-source-image`
producer and existing E9 lowering/export/load recipe, without a new descriptor,
per-function lowering, runtime check or alternate implementation.

The final compiler snapshot is main `e1be059af7`, with kernel
`1891ea03e9` and KOperations enabled. The native producer is the earlier frozen
producer plus the four-line repair committed in `746eaa0900`; its relevant
source matches the committed producer at the replay snapshot. The same retained
Native49 function definitions supply E9's 250 sample and 25 named targets.
Twenty-one targets are present; four remain absent from this configuration.
The restored source artifact has 144,145,224 bytes and 22,355 LLVM function
blocks, rather than the timestamp-only zero-function module. That artifact
count is not a coverage measurement. All seven native capture cells lie inside
the image's `ro_after_init` allocation.

| Real load result | Prior KOPS | Correct capture image, before source repair | Final main replay |
| --- | ---: | ---: | ---: |
| Sample verified | 3 | 2 | 3 |
| Sample trusted | 205 | 219 | 218 |
| Sample binding/pipeline failures | 42 | 29 | 29 |
| Sample first `native_sequence` | 5 | 10 | 10 |
| Present targets verified | 0 | 0 | 0 |
| Present targets trusted | 18 | 21 | 21 |
| Target binding/pipeline failures | 3 | 0 | 0 |
| Target first `native_sequence` | 0 | 1 | 1 |

The final run makes 271 canonical load attempts in five fresh KVM batches,
with no extra preflight or reused verdict. Lowering plus loads took 905.500 s;
the five exporter invocations took 109.022 s, separately from image and tool
preparation. The retained verified sample is exactly `is_hpet_enabled`,
`lpit_read_residency_count_address` and `test_ti_thread_flag`: zero newly
verified and zero lost versus the earlier KOPS replay. The initially lost
`is_hpet_enabled` stopped on a scalar access because its boolean image VAR
was missing. After preserving the real source module, the existing storage
binder again supplies its typed view and the real load is verified.

All nine earlier capture-symbol binding failures are gone: six sample members
and `vfs_read`, `vfs_write`, `cp_new_stat`. The first two targets now stop at
`rw_verify_area`'s missing complete memory contract; `cp_new_stat` reaches an
inline native sequence. Total binding failures fall by 13 in the sample and
by three in the targets. The rise from five to ten sample native-sequence
barriers is fully explained by five functions whose old first barrier was
binding: `devkmsg_read`, `put_timespec64`, `amd_e400_c1e_apic_setup`,
`environ_read`, `futex_wait_multiple_setup`. The original five survive too.
The target increase is the newly exposed `cp_new_stat`. These are deeper
barriers, not newly introduced assembly. The maintainer's earlier KOP-off
E9 reference was 71 sample and 13 target native-sequence barriers; that is a
historical checkpoint, not a controlled estimate of one patch's effect.

### Every paper target after the repaired replay

| Target | Tier | Next barrier |
| --- | --- | --- |
| `vfs_read` | trusted | rw_verify_area: complete memory contract |
| `vfs_write` | trusted | rw_verify_area: complete memory contract |
| `ksys_read` | trusted | fdget_pos: complete memory contract |
| `ksys_write` | trusted | fdget_pos: complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | do_getname: complete memory contract |
| `vfs_statx` | trusted | filename_lookup: complete memory contract |
| `cp_new_stat` | trusted | native_sequence: inline bytes remain trusted |
| `vfs_getattr` | trusted | vfs_getattr_nosec: complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer provenance: R3 arithmetic on an untrusted nullable pointer |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | absent from retained rung-1 source |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | absent from retained rung-1 source |
| `tcp_sendmsg` | not_in_configuration | absent from retained rung-1 source |
| `tcp_recvmsg` | not_in_configuration | absent from retained rung-1 source |
| `futex_wake` | trusted | get_futex_key: complete memory contract |
| `futex_wait` | trusted | futex_setup_timer: complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field authority: pointer store, offset 0, size 1 |

The per-function rows, including remaining diagnostics, are in
[e9-capture-results.csv](e9-capture-results.csv). The first 271-load result,
including the recovered admission regression, remains in
[e9-capture-before-results.csv](e9-capture-before-results.csv).
[e9-capture-config.json](e9-capture-config.json) records the snapshots, batch
receipts, timing, tier totals and exposed-barrier lists.

### Preparation failures and limits

Before any KVM load, the frozen SDK needed its generated `unifdef` and
`bpf_helper_defs.h` prerequisites. A replay alias loop also shadowed the entry
dictionary; it was corrected, retaining the completed lowering IR. These
preparation failures are excluded from the load totals. The shared Workspace
was OOM-killed at 08:13:28 UTC while the KOPS link had already been paused
since 08:10:46 UTC. The volatile scratch disappeared; source, compiler and
logs survived. Existing Workspace bootstrap restored the same LLVM 18.1.3.
Recovery used standard Kbuild and retained completed native link inputs; no
Workspace, credential or other workstream was restarted by KOPS.

A concurrent, uncommitted native-contract hook appeared in the shared producer
file while the fix was being prepared. Its working edits were left intact.
Only the four owned lines were committed; the isolated producer test and
final image exclude that hook. GitHub twice returned an Internal Server
Error during publication, then the existing `ws.sh` route pushed successfully.

This is an admission replay of E9's retained source, not execution equivalence
for every target or a replay of all 4,956 native-sequence functions. It does
not establish single-opcode conformance or per-operation soundness for every
legacy KOperation. No new operation or descriptor was added. Source, image
and compiler identities differ from the previous KOPS checkpoint, so the
report does not assign every changed barrier to the source-capture repair.


## Existing protected-CALL qualification on the KOperations image

The repaired E9 leaves ten sample functions and one target first blocked by
native sequences. Reapplying the unchanged recorded per-unit lowering to
those exact source units identifies six first CALL refusals: four configured
copy alternatives, and two uaccess register-ABI calls. The other first MC
refusals are CLI in two functions, RDPMC in one, IRQ-stack POP in one, and
locked AND in one. This is a residual diagnosis of the selected E9 cohort,
not another census or replay of the full 4,956-function class. Raw decoded
refusals are in `results/kops-residual-20261104/residual-before.json`.

The copy group includes `cp_new_stat`, `devkmsg_read`, `put_timespec64` and
`environ_read`. The configured instruction is a CALL to
`rep_movs_alternative` with a Linux type-3 exception record. Replacing that
CALL with the inactive original MOVSB would discard the selected CPU path.
The existing `plan/asm_file_batch.h`, `asm_protected_call.h` and
`asm_register_results.h` already handle it. A diagnostic using the real
native object and unchanged batch module lifts its 41 MC instructions,
rebinds one protected source call and leaves zero unresolved call sites.
No function-specific rule, new descriptor or second implementation is needed.
The earlier E9 recipe extracted raw source and ran `p-x86-lower`; it had not
applied the already-existing file-assembly preparation used before normal
whole-image extraction. The complete prepared-source replay is recorded
separately below.

### Soundness scope of the reused CALL mechanism

MC selects the configured alternative and retains its exception record.
The existing translator proves the source register ABI, direction-flag
precondition, result/count/pointer projections and observed RSP identity.
The callee is its real translated body, not an opaque CALL implementation.
The existing `fault_call` annotation changes no argument or memory contract:
its proof reads the initialized R1, its native emitter emits zero bytes, and
the ordinary CALL owns its one native instruction and exact type-3 extable.
The normal verifier checks the real callee and both ordinary CFG successors,
including initialization and cleanup on the exception path. This introduces
no runtime check. Unknown ABI, state or callee obligations retain normal
refusal and the trusted fallback. This qualification claims no new
single-opcode KOperation and grants no blanket conformance credit to other
legacy recipes.

### Focused native and KVM controls

Current compiler main is `fec1e52119`; the matching execution/admission image
is the already-built KOperations-on kernel `1891ea03e9`. The existing
`archive/experiments/p-inline-asm/run-family.py --family protected-calls` reports
1,024 paired native/eBPF cases and zero differences. The BPF guest reports
all three real loaded function bodies, 272 JIT bytes and 1,024 executed
cases. A separate ordinary load of that same family is accepted. Existing
`protected_call_controls.c` supplies 17 load-only cases: five expected
acceptances and twelve expected rejections, zero failed expectations and
zero executions. These include fault-path initialization, bypassed or
malformed annotations, bad real-callee arguments, CFG cycles, and IRQ cleanup.
[protected-call-controls.csv](protected-call-controls.csv) preserves each
case and raw receipt.

The first fixture build found that the historical family script still names
`archive/experiments/u-imports/write_closure_runner.c`, removed by `4afb12ed5c`.
Only that existing test transport was recovered from its parent revision in
the private frozen test input; no deleted product file was restored. The
failed setup and exact test-input revision remain in the raw record.
Production compiler code is captured from committed main, excluding peer
drafts. No compiler, kernel, JIT or verifier code changes in this qualification.

The differential deliberately does not fault a native CALL or native stack.
It therefore does not prove actual fault delivery, arbitrary user-memory
access, or execution of every original copy consumer. The real-caller E9
admission and next barriers remain separate from this bounded control.


## Preserve per-CPU aliases when importing native storage

**The declaration-based transport in this first repair is superseded by the address-identity correction below.** Its recorded tests passed but did not cover alias/base equality.

The complete assembly preparation reached a real compiler failure after
1,234.550 s: `Alias must point to a definition`, naming `__pi_gdt_page`.
The untouched Native49 input passes LLVM verification. Its original hidden
alias points to the real initialized `gdt_page`; the existing per-CPU
`exposeCpuSymbol` then clears that initializer to import the original native
allocation. Leaving a `GlobalAlias` pointing to that declaration produces
invalid LLVM IR and stops the batch. This is not a verifier admission result,
a configuration failure or evidence that the source input was already invalid.
No E9 root was loaded in that failed preparation.

The same existing `idioms/percpu_effects.h` module now converts each affected
alias to an external native-symbol declaration with its original name, address
space and value type before exposing the storage. This is thirteen added
implementation lines, including the required LLVM alias header. It preserves
strong, weak/interposable, offset and chained alias identities instead of
replacing them with a possibly different base symbol. No new runtime storage,
instruction, helper, descriptor, type capability or check is emitted. Native
symbol resolution and the ordinary verifier retain all later identity, type,
address, field and memory obligations. Unknown bindings are not granted a
permission merely because they were source aliases.

The existing `test_percpu_effects.cpp` now includes those four alias forms
and repeated exposure: 229 checks pass, with LLVM verification after each
case. The existing per-CPU guest source also includes an original alias in
its defined-storage arm, reproducing the dangling-alias form without adding
a test function. Its existing KVM test passes in 46.85 s: defined/external
storage and existing/selected paths total 512 comparisons, zero failures,
across four guest CPUs. The test also disassembles each JIT result and requires
GS accesses with no CALL. [percpu-alias-controls.csv](percpu-alias-controls.csv)
records these controls and the failing complete batch. This validates the
compiler representation repair, not arbitrary new alias memory authority or
a new single-opcode KOperation.

The focused build uses committed `fec1e52119` plus the owned per-CPU repair
and fixture changes; none of those three source paths changed in committed
main between that capture and this repair. Peer working edits are excluded.
The complete source preparation and E9 admission must now run with this fix;
no verified-function or native-sequence delta is inferred from the host or
bounded KVM controls above.


## Forward correction: retain alias address identity

The first alias repair (`fa9343068a`) was not sound for address comparisons.
I converted an alias and its original storage into distinct imported LLVM
globals. InstCombine then folds their equality to false even though the
native alias denotes the original allocation. A separate native host control
reproduces the error: the original alias reports `same=1`, while the imported
declarations report `same=0`. The earlier structural/KVM controls did not
exercise that equality and therefore did not establish this property.

Only this workstream's preparation/replay processes were stopped, and their
intermediate inputs and logs were retained. No canonical E9 load receipt had
been produced. No native image, Workspace, credential, peer process or peer
working edit was changed. Whether a peer used this intermediate source
commit is not established here; the forward correction replaces it on main.

The existing per-CPU module now replaces each non-interposable alias with
its exact original address expression before importing the storage. Offset
and chained relations are retained rather than replaced by separate objects.
A replaceable alias or base is left unchanged until its actual binding is
known; existing callers propagate the ordinary unavailable-lowering result.
That is a compile-time semantics precondition, not a runtime condition or a
new function-specific admission rule. No new native storage, KOperation,
helper or runtime check is introduced.

The existing host case now checks reference/equality identity, offset and
chain forms, repeated exposure, and unchanged replaceable-alias IR. Its
226 checks pass. The existing per-CPU KVM check passes again in 43.52 s:
512 comparisons, zero failures, and GS/no-CALL JIT checks in the two existing
storage modes. Those execution cases test the per-CPU paths; source alias
identity is established by the focused LLVM controls, not by claiming an
unrun arbitrary-alias KVM comparison. See
[percpu-alias-identity.csv](percpu-alias-identity.csv) for the counterexample
and corrected controls. The original declaration-transport results remain
historical in the preceding section and CSV; they are not counted as proof
of the corrected identity rule. No E9 result from the discarded intermediate
IR is credited.


### Protected CALL body retention (2026-11-04)

The prepared `cp_new_stat` unit contained an annotated protected CALL to
`rep_movs_alternative`, but extraction retained only its declaration. The
ordinary direct-call closure did not see the function operand of the `callbr`.
The translated target has a projected register ABI, so importing the original
native symbol instead is not equivalent. Extraction now reuses the existing
`protectedCallTarget` decoder and retains each available decoded target body.
The ordinary CALL policy and unavailable-body behavior are unchanged. This is
compiler transport of an existing implementation, not a new KOperation or a
claim that the legacy compound fault descriptor meets the one-opcode rule.

The existing extraction test covers body retention with the native symbol
present, a declaration-only target, an invalid zero descriptor identity, and an
unannotated function operand. All four pass, as do the existing three DF
controls. Actual prepared `cp_new_stat` now retains the real
`rep_movs_alternative` definition. A newly extracted three-function protected
CALL fixture executes 1,024 paired cases in KVM with zero native/BPF differences.
The real fault-delivery path was not exercised. The original native oracle
uses the retained canonical image; BPF execution uses the pinned KOperation-on
1891ea03 kernel. Raw commands, IR and verifier/execution logs are under
`results/kops-e9-call-prepared-20261104/protected-extraction-*`.
See `protected-extraction-controls.csv` for the small evidence ledger.


### E9 after existing CALL preparation, fixed older paired image

Compiler main `af979c7ee0`, paired kernel `1891ea03e9`, KOperation enabled,
production verifier, retained Native49 source cohort. This is an older-kernel
comparison: main already points to `b14c38b30d`; the exact-main kernel build and
replay are separate and are not implied by this result.

Five complete real-load batches cover 250 sampled functions and 21 configured
targets (271 unique loads; four targets have no source definition). The sample
is **3 verified, 218 trusted, 29 unresolved bindings**, with **zero newly
verified and zero lost** versus `7a66854c8d`. The same three functions pass:
`is_hpet_enabled`, `lpit_read_residency_count_address`, `test_ti_thread_flag`.
Sample first `native_sequence` rejections fall **10 to 5**; configured-target
first `native_sequence` rejections fall **1 to 0**. `cp_new_stat` advances to
`koperation_registration` (BTF id 44115), not verified. All 21 present targets
remain trusted. This is conjunctive-barrier progress, not an admission gain.
No fresh whole-4,956 replay has been run.

Remaining sample `native_sequence` roots are `icl_update_topdown_event`,
`bio_alloc_irq_cache_splice`, `amd_e400_c1e_apic_setup`,
`fred_sysvec_error_interrupt`, and `__sbitmap_queue_get_batch`. Five sample
functions now first reach KOperation registration. Nothing in this transport
fix authorizes registering every legacy compound descriptor in components.
The one-opcode rule and per-operation proof remain the governing requirements.

The default RAM-export attempt for batch 003 fell back to UART and exited
without the completion marker. Its partial output is not a canonical receipt.
The same 64 inputs succeeded with the existing test-local
`KVM_EXPORT_TRANSPORT=serial`; the last 15 inputs use that transport too.
All 271 canonical results have complete load rows. No product transport code
was changed. Raw attempts and commands are retained under
`results/kops-e9-call-prepared-20261104/`.
`e9-call-before-main-results.csv` lists every function and its next barrier;
`e9-call-before-main-config.json` records exact versions and receipts.

| Paper target | Result | Next barrier |
|---|---|---|
| `vfs_read` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `vfs_write` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `ksys_read` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `ksys_write` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | native_call_contract: native function do_getname requires a complete memory contract |
| `vfs_statx` | trusted | native_call_contract: native function filename_lookup requires a complete memory contract |
| `cp_new_stat` | trusted | koperation_registration: kfunc btf_id 44115 is not registered as a KOperation |
| `vfs_getattr` | trusted | native_call_contract: native function vfs_getattr_nosec requires a complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer_provenance: R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | trusted | native_call_contract: native function get_futex_key requires a complete memory contract |
| `futex_wait` | trusted | native_call_contract: native function futex_setup_timer requires a complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field_authority: pointer store: field authority missing for func#0 type=53156 off=0 size=1 |


### Current-main KOperation-on E9: af979c7ee0 / b14c38b30d

The final replay freezes compiler main `af979c7ee0` and its recorded kernel
`b14c38b30d`. KOperation is enabled; `CONFIG_EBPFOS_VERIFIER_ABLATION` is unset
and no ablation boot parameter is supplied. The current committed BTF completer
was rebuilt too. These are ordinary production-verifier load results.

All five batches completed: **271 unique real loads**, comprising the unchanged
250-function sample and 21 configured paper targets; four targets are absent.
The sample is **3 verified, 219 trusted, 28 unresolved bindings**. The verified
set remains `is_hpet_enabled`, `lpit_read_residency_count_address`, and
`test_ti_thread_flag`: **zero newly verified and zero lost** versus `7a66854c8d`.
First `native_sequence` rejections fall **10 to 5** in the sample and **1 to 0**
among present targets. This is barrier removal, with no new admission gain.
All 21 present targets remain trusted: 9 next require Native-callee memory
contracts, 10 pointer provenance, 1 KOperation registration, and 1 field
write authority. The whole 4,956-function class was not freshly replayed.

`cp_new_stat` now reaches KOperation registration (BTF id 44115), following its
real translated `rep_movs_alternative` body. The remaining sample
`native_sequence` roots are `icl_update_topdown_event`,
`bio_alloc_irq_cache_splice`, `amd_e400_c1e_apic_setup`,
`fred_sysvec_error_interrupt`, and `__sbitmap_queue_get_batch`. Source diagnostics
identify RDPMC, CLI/STI, IRQ-stack POP, and locked AND respectively. Registering
legacy compound descriptors wholesale is not justified by this result.

Against the fixed older-image control `74b6e0b3ba`, one binding failure advances:
`bpf_validate_kop_proof_seq` now loads in the trusted tier and next stops at
`callx requires a non-NULL trusted BTF function pointer`. This is a composed-main
measurement; it does not isolate KOPS changes from other workstreams' landed work.

The exact-main image retained 22,355 real LLVM function definitions in its
144,165,220-byte paired source module. Assembly input selection uses the
21,233 actual function definitions in the retained Native49 cohort and actual
current ELF text extents. `llvm-nm` on bitcode also enumerates module assembly
symbols, so it was unsuitable as a source-body inventory: that preliminary
catalog was corrected before any canonical load. The final 1,805 candidates
produce 35 translated native functions through the existing preparation pass.
These are input/preparation statistics, not verifier acceptance counts.
The refreshed committed completer produced byte-identical BTF on this image;
its provenance was nevertheless checked against the frozen main source.

Existing host extraction/DF controls pass, and the extracted protected-CALL
fixture has 1,024 paired native/BPF executions with zero differences on the
recorded 1891ea03 kernel. Actual native fault delivery remains untested.
This step changes compiler transport; no new opcode descriptor was added and
no new single-opcode conformance claim is made for a legacy descriptor.
The unsound intermediate alias-declaration change `fa9343068a` was corrected
forward by `a1259a3772`; final inputs use the correction. Use of that intermediate
commit by other workstreams is unknown.

Raw commands and complete load rows are under
`results/kops-e9-main-kernel-20261104/`. Actual object/IR load inputs are retained
under `/workspaces/kops-inputs/e9-call-main-kernel-20261104/loaded-inputs`.
The three owned scratch trees and superseded extraction/preparation outputs
were deleted after all owned jobs ended; no other workstream's path was removed.
`e9-call-main-results.csv` gives every function's next barrier and
`e9-call-main-config.json` records versions, all five receipts and cleanup.

| Paper target | Result | Next barrier |
|---|---|---|
| `vfs_read` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `vfs_write` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `ksys_read` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `ksys_write` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | native_call_contract: native function do_getname requires a complete memory contract |
| `vfs_statx` | trusted | native_call_contract: native function filename_lookup requires a complete memory contract |
| `cp_new_stat` | trusted | koperation_registration: kfunc btf_id 44115 is not registered as a KOperation |
| `vfs_getattr` | trusted | native_call_contract: native function vfs_getattr_nosec requires a complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer_provenance: R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | trusted | native_call_contract: native function get_futex_key requires a complete memory contract |
| `futex_wait` | trusted | native_call_contract: native function futex_setup_timer requires a complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field_authority: pointer store: field authority missing for func#0 type=53156 off=0 size=1 |

### Ordinary direct CALL exception metadata (2026-11-04)

The previous `fault_call` descriptor emitted zero bytes and only annotated the
following ordinary BPF CALL. It was registered for SYSCALL but not the component
program type, causing the paired E9 `cp_new_stat` registration refusal. CALL
already has eBPF meaning. This change retires the zero-byte descriptor and puts
EX_TYPE_UACCESS (3) in the immediate of the existing verifier-visible MAY_GOTO
immediately before the real pseudo-CALL. The MC source decoder, source exception
projection, real callee body extraction and trusted native bytes are unchanged.
There is no function-name case and no new KOperation.

Soundness boundary: the stock verifier analyzes the ordinary CALL's target and
arguments, plus both MAY_GOTO successors. The recovery state is the state before
the CALL; x86's exception table covers the CALL instruction itself, not faults
inside its callee. A fault on this instruction precedes callee execution. The
existing EX_TYPE_UACCESS handler redirects to the relocated recovery PC without
claiming a return value, initialized memory or additional pointer authority.
Normal execution follows the ordinary BPF CALL semantics. Recovery must be
forward and inside the same function. Entry directly into the CALL, unsupported
exception data and annotated CFG cycles are rejected. Existing private-frame,
tail-call and CALL_THUNKS restrictions remain. The no-JIT fallback rejects this
metadata instead of exposing it to the interpreter.

The JIT emits no machine instruction for the exception branch and emits the
ordinary single CALL using its existing emitter, plus its existing exception
entry. It adds no dynamic check, loop counter, helper call or additional stack
slot. The now-unused descriptor boolean remains in the native `bpf_kop` data
layout because the unchanged Native49 source cohort accesses this structure;
there is no descriptor registration or conditional compatibility path.

Validation and replay results follow below. Normal native/BPF execution and
load-only refusal controls do not constitute an induced native stack fault;
actual fault delivery is not exercised by these tests.

The registered host extraction test passed 8 controls, including
MC-derived source assembly generated without a descriptor binding table and
retention of the actual protected callee definition. The existing KVM family
passed 1,024 native/BPF paired outputs with zero differences on the candidate
image; all 32 load-only controls matched their expected result (13 accepted,
19 rejected), including component admission. Every accepted load reported
nonzero JIT bytes. The image has BPF_JIT_ALWAYS_ON; the non-always-on interpreter
fallback branch is source-audited, not exercised by this image.

The first load-only attempt reused one map across two program types; component
admission saw the previous program's RCU-retained exclusive map ownership and
returned EBUSY. It was not an exception-CALL refusal. The rerun creates a fresh
test map for every admission; the missing-pointer-provenance negative then
reaches its actual scalar-memory rejection. Failed logs remain under
`results/kops-call-exception-20261104/controls-map-reuse/`.

See `call-exception-controls.csv` and `call-exception-config.json`. The matching
kernel code is `e8a43f3011cb02c73c4b26a16535bbf26e6177e1`. The complete Native49 sample/target
replay is recorded separately after publication; these focused controls make
no whole-cohort verified-count claim.

The current-main BTF refresh exposed a compile-only integration defect in
`SourceStaticVariables::initializerReference`: libdw's C ELF header defines
`ET_EXEC`, expanding the qualified `ELF::ET_EXEC` spelling into `ELF::2`.
Importing the ELF namespace locally and using `ET_EXEC` preserves the exact
executable-image comparison in both include orders. Both current metadata
helpers then compiled successfully and the ordinary image relink began. This
repair changes no allocation identity or binding permission. The failed
compile log is retained as `e9/metadata-compile-macro-collision.log`.

### Paired E9 replay after ordinary CALL exception metadata (2026-11-04)

Frozen main `a9b00501bc9a6865836d00bad6b19401ec37aff2`, kernel
`e8a43f3011cb02c73c4b26a16535bbf26e6177e1`, KOperations enabled,
verifier ablation disabled. This includes VPOINTER's `87791be510` argument
requirements change; it is a composed snapshot, not an isolated KOPS A/B.
Both metadata helpers and the native linkage pass have byte-identical relevant
source dependencies between their build inputs and this frozen main snapshot;
the dependency comparison receipts are in the raw run.

All 271 configured roots produced real guest load records in five batches
(64, 64, 64, 64, 15), with an initially empty verdict cache. Four requested
names have no source definition in the selected Native49 configuration.
The source module remains the original 21,233-definition Native49 input;
the 1,801 no-source native symbol candidates were identified from actual ELF
text extents and actual LLVM `define` records, yielding 35 retained bodies.

The 250 samples have **3 verified, 219 trusted and 28 symbol resolution
failures**, unchanged from `e9-call-main-results.csv`: zero newly verified and
zero lost. The verified functions remain `is_hpet_enabled`,
`lpit_read_residency_count_address` and `test_ti_thread_flag`.
**native_sequence remains 5 samples and 0 configured targets.** These are
sample/target counts; the historical full-image 4,956 count was not replayed.
All 21 configured targets remain trusted: 9 native-call contracts, 10 pointer
provenance, 1 field authority and 1 KOperation registration barrier.

The four previous first refusals at `fault_call` (three samples plus
`cp_new_stat`) now reach **`bpf_ebpfos_kop_fault_store64`**, current native BTF
ID 44128. The source CALL and actual callee body are retained and checked;
the next refusal is the existing single-instruction faulting store's component
registration. No new verified function is claimed. This exposes the next
conjunctive obligation without adding a runtime check. The other visible
KOperation refusals are `fault_movzx32rm8` and `rdtsc`.

The same 28 names fail original/native symbol resolution as before. LIVE's
newer kernel now attempts `ldimm64` resolution and returns ENOENT (-2), where
the previous userspace binding path returned ESRCH (-3). The copied collector
labels these rows `pipeline_bug`; the public CSV preserves that actual tier
and the raw classifier field, and names the observed next barrier
`unresolved_symbol`. There is no completed trusted fallback for these rows.

See `e9-call-exception-results.csv` for all 275 requested names,
`e9-call-exception-targets.csv` for every paper target, and
`e9-call-exception-config.json` for the source, commands, receipts and timing.
Raw logs: `results/kops-call-exception-20261104/e9/`.

| Target | Actual tier | Next barrier |
| --- | --- | --- |
| `vfs_read` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `vfs_write` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `ksys_read` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `ksys_write` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | native_call_contract: native function do_getname requires a complete memory contract |
| `vfs_statx` | trusted | native_call_contract: native function filename_lookup requires a complete memory contract |
| `cp_new_stat` | trusted | koperation_registration: bpf_ebpfos_kop_fault_store64 |
| `vfs_getattr` | trusted | native_call_contract: native function vfs_getattr_nosec requires a complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer_provenance: R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | trusted | native_call_contract: native function get_futex_key requires a complete memory contract |
| `futex_wait` | trusted | native_call_contract: native function futex_setup_timer requires a complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field_authority: pointer store: field authority missing for func#0 type=53146 off=0 size=1 |

The next KOPS operation to qualify is the existing `fault_store64`: it is
now the first refusal for three samples and `cp_new_stat`. Reuse its existing
descriptor, proof and emitter; no function-name special case is needed.

The 271 actual loaded `program.o`/`load.bc` pairs are retained under
`/workspaces/kops-inputs/call-exception-20261104/e9/loaded-inputs/`
(240,737,484 bytes). The entire owned `/var/tmp` scratch,
extracted units, intermediate assembly IR and temporary export packages were
removed after all jobs ended. Total `/workspaces/kops-inputs` is
8,861,468,493 bytes, below the maintainer's 15 GB bound.

### Ordinary faulting MOV stores (2026-11-04)

The previous record called `fault_store64` a single-instruction operation.
Inspection disproved that description: each regular `fault_store*` descriptor
emitted a five-instruction status wrapper around MOV. Registering that wrapper
would violate the governing one-instruction rule. The four regular descriptors
are now retired. MOV already has eBPF meaning: all decoded faulting MOV stores
use ordinary BPF ST/STX, with the source exception continuation retained as
verifier-visible metadata. No function name participates in lowering.

The existing ordinary CALL exception annotation now also describes ST/STX.
The x86 JIT emits zero bytes for the annotation, one ordinary MOV for the store,
and an exception-table entry with the source handler type (1 or 3) and source
recovery block. The CALL path also loses its previous two local JA stubs;
recovery offsets may be signed within the same function. Branching directly
to the protected instruction while bypassing its annotation is rejected.
No timeout counter, runtime check, fallback wrapper or new limit is inserted.
Fault branches no longer acquire MAY_GOTO's eventual-exit witness: ordinary
loop analysis accepts bounded loops and rejects unbounded ones. Normal
MAY_GOTO behavior is unchanged.

Soundness records for the retired operations:

| Source opcode | Ordinary eBPF meaning and emitted instruction |
| --- | --- |
| MOV8mr / MOV8mi | Store exactly the low 8 bits; BPF STX/ST B emits MOV byte. |
| MOV16mr / MOV16mi | Store exactly the low 16 bits; BPF STX/ST H emits MOV word. |
| MOV32mr / MOV32mi | Store exactly the low 32 bits; BPF STX/ST W emits MOV dword. |
| MOV64mr / MOV64mi32 | Store 64 register bits or sign-extend encoded imm32; BPF STX/ST DW emits MOV qword. |

Each width retains its decoded address and memory footprint. The ordinary
verifier checks destination authority, bounds, value type and lifetime; the
fault edge supplies no nullable-pointer refinement. Both normal continuation
and the original recovery block are checked from the pre-store state. The
normal path performs the ordinary store. The JIT exception table routes a
fault to the existing source recovery block without synthesizing a status
write. NTSTORE's legacy wrappers remain unchanged and are not qualified here.
Trusted lowering still retains native bytes; verifier rejection still leaves
a function trusted through the existing loader.

Focused qualification used main `90b9e2c3ef982cccf0fdce83bc54a51ee875c356`
and kernel `e8a43f3011cb02c73c4b26a16535bbf26e6177e1` plus exactly the owned
patches. KOperations are enabled and verifier ablation is disabled. Three
KVM native/BPF comparisons pass: 1,024 register-store cases, 1,024 immediate
store cases and 1,024 protected-CALL regression cases, all with zero output
differences. Store cases cover all four widths, handler types 1/3, unaligned
normal addresses, negative immediates and untouched neighboring bytes.
There is no induced page-fault dispatch test; this evidence covers normal
execution and verifier/JIT structure, not actual exception delivery.

All 64 load controls match expectations: 41 accepted and 23 rejected,
through both SYS_BPF and the component loader. They execute no body. Every
accepted body has emitted JIT code. All 16 annotated/plain store pairs have
identical JIT lengths. The bounded-loop, unbounded-loop, skipped pointer store,
callee cleanup and malformed annotation controls retain their expected result.
Fifteen host write-footprint controls and nine source extraction/DF controls
also pass. See `fault-store-checks.csv` and `fault-store-config.json`;
raw logs are under `results/kops-fault-store-20261104/`.

The first composed replay of this family exposed a producer-dispatch defect
before guest loading: `devkmsg_read`, `put_timespec64`, `environ_read` and
`cp_new_stat` failed full code generation with `unsupported fixed-register
operand {r1}`. The focused family driver used a different backend entry.
The ordinary-store producer now declares the existing `bpf.asm` attribute,
so the full frontend retains its BPF instruction words instead of sending
them to the x86 native-sequence encoder. No backend exception, opcode-text
heuristic or function case was added. The registered extraction control passes.
With the real modified frontend, the generated store emits successfully;
removing only that producer marker reproduces body error 8. See
`fault-store-producer-checks.csv`. This invalid replay was stopped before
any guest loads; its four failures and compilation log remain in the raw run.

### Paired E9 replay after ordinary MOV exception stores (2026-11-04)

Frozen main `1b9b57c3e5ba855599ab2b26acc0a93cb885ac05`, kernel `97d8c2151ef7407231e11df88e3fb2f3a234fde4`, KOperations enabled and verifier ablation disabled. This is a composed main snapshot, not an isolated KOPS A/B. The native image was built at main `6ed5d38d5ba6f56b1324576b5103c77371c30dc4`; native preparation and both metadata helpers have byte-identical relevant source dependencies at the final frozen main (4, 4 and 25 files). Those comparison receipts are retained.

The corrected producer and current dependencies were rebuilt, assembly preparation and all function compilation were rerun, and a fresh empty verdict cache supplied five real guest load batches (64, 64, 64, 64, 15). All 271 configured roots have load records. The source cohort remains the original 21,233-definition Native49 input; actual ELF extents yield 1,770 no-source candidates and 35 retained bodies. The interrupted first attempt performed no guest load and is excluded from these counts.

Samples: **3 verified, 219 trusted, 28 load failures**. Versus `e9-call-exception-results.csv`, newly verified: 0; lost verified: 0. Verified names: `is_hpet_enabled`, `lpit_read_residency_count_address`, `test_ti_thread_flag`.

**native_sequence: 5 samples and 0 configured targets.** The historical whole-image 4,956 count was not replayed. Configured target tiers: {'trusted': 21, 'not_in_configuration': 4}; next-barrier counts: {'native_call_contract': 9, 'pointer_provenance': 10, 'koperation_registration': 1, 'field_authority': 1}. Four requested targets remain absent from this Native49 configuration.

Newly verified targets:  (count 0); lost verified targets: 0.

The first-barrier count for the retired fault-store family falls from three samples and one target to zero. All four advance to `fault_rep_movsq`; the broader KOperation-registration count remains five samples and one target. These barriers are conjunctive: no newly verified function is claimed.

The four former `fault_store64` first refusals now reach:

| Function | Actual tier | Next barrier |
| --- | --- | --- |
| `devkmsg_read` | trusted | bpf_ebpfos_kop_fault_rep_movsq; koperation_registration: kfunc btf_id 44125 is not registered as a KOperation |
| `put_timespec64` | trusted | bpf_ebpfos_kop_fault_rep_movsq; koperation_registration: kfunc btf_id 44125 is not registered as a KOperation |
| `environ_read` | trusted | bpf_ebpfos_kop_fault_rep_movsq; koperation_registration: kfunc btf_id 44125 is not registered as a KOperation |
| `cp_new_stat` | trusted | bpf_ebpfos_kop_fault_rep_movsq; koperation_registration: kfunc btf_id 44125 is not registered as a KOperation |

Each paper target follows. The CSV preserves complete details, both observed tiers, the prior barrier and the raw collector class. Kernel symbol-resolution failures retain their actual failed-load tier; they have no completed trusted fallback.

| Target | Actual tier | Next barrier |
| --- | --- | --- |
| `vfs_read` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `vfs_write` | trusted | native_call_contract: native function rw_verify_area requires a complete memory contract |
| `ksys_read` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `ksys_write` | trusted | native_call_contract: native function fdget_pos requires a complete memory contract |
| `rw_verify_area` | trusted | pointer_provenance: R2 invalid mem access 'untrusted_ptr_or_null_' |
| `vfs_fstatat` | trusted | native_call_contract: native function do_getname requires a complete memory contract |
| `vfs_statx` | trusted | native_call_contract: native function filename_lookup requires a complete memory contract |
| `cp_new_stat` | trusted | bpf_ebpfos_kop_fault_rep_movsq; koperation_registration: kfunc btf_id 44125 is not registered as a KOperation |
| `vfs_getattr` | trusted | native_call_contract: native function vfs_getattr_nosec requires a complete memory contract |
| `page_cache_sync_ra` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_async_ra` | trusted | pointer_provenance: R7 invalid mem access 'untrusted_ptr_or_null_' |
| `page_cache_ra_order` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_read` | trusted | pointer_provenance: R5 invalid mem access 'untrusted_ptr_or_null_' |
| `filemap_get_pages` | trusted | pointer_provenance: R3 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first |
| `generic_file_read_iter` | trusted | pointer_provenance: R7 invalid mem access 'trusted_ptr_or_null_' |
| `ext4_file_read_iter` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `anon_pipe_read` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `anon_pipe_write` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `unix_stream_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_sendmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `tcp_recvmsg` | not_in_configuration | not_in_configuration: No source definition in retained Native49 rung-1 linked IR |
| `futex_wake` | trusted | native_call_contract: native function get_futex_key requires a complete memory contract |
| `futex_wait` | trusted | native_call_contract: native function futex_setup_timer requires a complete memory contract |
| `balance_dirty_pages` | trusted | pointer_provenance: R1 invalid mem access 'untrusted_ptr_or_null_' |
| `folio_mark_accessed` | trusted | field_authority: pointer store: field authority missing for func#0 type=53118 off=0 size=1 |

See `e9-fault-store-results.csv`, `e9-fault-store-targets.csv` and `e9-fault-store-config.json`. Raw logs are under `results/kops-fault-store-20261104/e9/`. These loads establish admission or its next barrier, not execution of original functions or actual page-fault delivery.

The 271 offered `program.o`/`load.bc` pairs are retained at `/workspaces/kops-inputs/fault-store-20261104/e9/loaded-inputs` (240,884,080 bytes). All owned `/var/tmp` scratch, extracted units, assembly intermediate and temporary export packages were removed after workers ended. Total `/workspaces/kops-inputs` is 11,280,853,383 bytes, below 15 GB.


### Single-instruction faulting REP MOVS (2026-11-04)

The existing MOVSB/MOVSQ descriptors emitted four/seven-instruction ABI
wrappers. They are repaired in place. MOVSB now emits only `f3 a4`; MOVSQ
only `f3 48 a5`. Native RDI/RSI/RCX are BPF r1/r2/r4; the remaining element
count returns in r4. The compiler declares r0/r1/r2/r3/r5 clobbered and retains
the source DF=0 obligation. Recompile and rebind for this descriptor ABI;
existing semantic identities are updated. Trusted lowering keeps native bytes.

Per-operation soundness records:

| Operation | Proof/instruction correspondence |
| --- | --- |
| REP MOVSB | Move source r2 to proof-service r3 and count r4 to both byte extents. The existing typed copy effect checks complete destination and readonly source ranges; its unknown remaining-byte result becomes r4. Each repetition copies one byte, advances RDI/RSI and decrements RCX. Faults retain architectural partial progress. |
| REP MOVSQ | The same proof uses count*8 for both extents. Overflow saturates into an invalid huge footprint instead of wrapping into a small object. For admitted extents, the existing qword effect returns remaining elements in r4. Each completed repetition copies eight bytes and advances pointers by eight; RCX remains an element count. |

Both services check read/write ranges on the destination, so the proof does
not assume complete initialization of an uninitialized buffer after a fault.
Call effects forget scratch/pointer registers. The compiler reconstructs
logical pointer progress from original minus actual remaining count on both
continuations; it does not assume zero on the normal edge. REP preserves
flags. No count conversion, PUSHFQ/POPFQ, MOV wrapper or remaining-count test
runs at the boundary. Only the proof uses the C service ABI; it never runs.

Generic post-effect exception metadata exposes both paths after the proof.
It emits no bytes and redirects the operation's existing single exception
entry to the original same-function recovery block. It requires matching
handler data, a fault opcode at offset zero and ordinary fixup at opcode end.
Bypassing the bundle rejects. Ordinary CALL/store pre-effect metadata remains
unchanged, and stock loop analysis rejects unbounded recovery cycles.
Registration extends the existing non-sleepable component context with the
same descriptors/services as SYS_BPF. No function name selects behavior.

KVM normal execution matches 1,024 MOVSB, 1,024 MOVSQ and 1,024 protected-CALL
regression cases, covering handlers 3/14, zero counts, unaligned/overlapping
buffers, full buffer contents, pointer/count progress and source flags.
The native-guest physical MOVSQ encoding control has zero candidate differences;
the old SHR wrapper negative control has 1,024 flag differences.

A separate disposable kernel compares native REP with the real KOp JIT emitter
and exception writer: **1,620 cases, 1,080 actual page faults, zero differences**.
Checked vmalloc guards are in kernel address space. Source and destination
faults cover both opcodes/handler types, all intra-element offsets, zero
through eight elements and zero through four complete elements before a guard.
Actual RCX, RDI/RSI advancement, continuation and complete destination pages
match. Deliberately invalid addresses bypass verification, following the
existing INTERNAL JIT test construction; this is instruction/fixup evidence,
not verified admission. No fixture hook remains in the production kernel.
Machine checks and user-range SMAP faults are not injected.

All **112 load-only controls** match (61 accepted, 51 rejected), through
SYS_BPF and the component loader. Null/nonzero counts, either short extent,
overflowing MOVSQ count, wrong handler, bundle bypass, unknown post-count
access and unbounded loops reject; null/zero and bounded loops accept.
All eight plain/post-annotation REP JIT-length pairs are equal; sixteen
ordinary-store regression pairs stay equal. Fifteen host writer controls,
ten source extraction controls and the real modified BPF frontend smoke pass.

The first family script expected an obsolete NULL-error phrase; the correct
program already rejected. Its assertion now matches the typed nonzero-size
obligation. The diagnostic build's missing extable declaration was corrected
before execution. See `rep-checks.csv`, `rep-config.json` and raw
`results/kops-rep-20261104/`. E9 follows after publication.
