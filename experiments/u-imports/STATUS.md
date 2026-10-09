# U — whole-image effect rules, 2026-10-09

WK `20261009T091650Z`: **13,572 compiled / 2,676 admitted / 2,492 closure-complete** of 20,965; delta **−13 / +76 / +77**. Four previously differential-tested U rules now have **seven matching new admissions**, all seven also closure-complete. The full run combines concurrent rules; +76 is not exclusive U attribution. Raw matched verdicts: `results/u-wk-acceptance-20261009.tar.gz` (`full-wk-matches.json`); summary: `results/u-wk-acceptance-20261009/full-wk-acceptance.json`; WK audit: `results/wk-20261009T091650Z/whole-run-audit.json.gz`.

| Rule / step | Whole-image output | Newly admitted | Differential test |
| --- | --- | --- | --- |
| Finite-effect cleanup runs only after a loop was actually unrolled; unrelated late zero-count scans retain their original form | WK regression set: **13 loop bodies restored**; V's existing atomic writer repair (`a03e02b1`) also restores **2 store bodies** | Paired canonical stock four-vCPU KVM: **0 → 15 named body admissions**, **13 complete objects load**; `get_total_entries` and `cppc_perf_ctrs_in_pcc` pass before their callees' offset-bound rejections. `hybrid_set_capacity_of_cpus` still stops at the same scalar-pointer dereference before and after U's repair; type recovery remains. **Next full WK delta pending**; this is a regression check | `nr_processes`: unchanged native source body, separate four-vCPU native/BPF KVM, **4,096 pairs / zero differences**, all 256 CPU masks and varied per-instance counts. Execution image `0146fe98459e` (Linux `7.1.8+`; no KOperations in this object); canonical stock loads measured separately. Host effect/order and unchanged-body controls pass. Raw: `results/u-regressions-20261009.tar.gz`; summary: `results/u-regressions-20261009/summary.json`; additional four paired regression loads: `results/u-cpu-context-20261009.tar.gz` (`remaining-regressions/verdicts.json`) |
| Bounded per-CPU instance views through direct compiled calls; retain source record and pointer slots; metadata-only function addresses preserve the instance-capability ABI | Whole canonical image: **73 → 93** storage objects, **127 → 277** explicit selections, **27 → 34** captured current-CPU offsets; **118** additional object/function access pairs, including scheduler and tracing state | `cpufreq_remove_update_util_hook`: **0 → 1** on canonical stock KVM. **Next full WK delta pending**; storage coverage is not admission. `current_task` remains unresolved; pointer-slot loads receive no trust or ownership | **328 host controls**, including recursion, negative field offsets, unknown callees, returned/stored pointer escapes and out-of-object accesses. Separate four-vCPU native/BPF KVM: unchanged native body, **4,096 pairs / all four instance slots / zero differences**. Execution image `0ee843ca8425` (Linux `7.1.8+`, L1 instruction support; no KOperations in this object); canonical stock image loads measured separately. Raw: `results/u-percpu-callviews-20261009.tar.gz`; summary: `results/u-percpu-callviews-20261009/summary.json` |
| Complete unowned GS pointer representations and NULL erasure; bounded indexed instance views (**discarded**) | Whole-image lifter: **107 additional sites / 91 functions**; paired affected compilation **1 → 19**, no losses: **8 Linux gains**, **10 removed transitional bodies excluded**; instance objects **93 → 94** | **Zero new measured admissions** in four-vCPU canonical stock KVM. All eight new Linux bodies stop at unresolved call/storage dependencies before verification. Existing `fpu_idle_fpregs` loads; its measured body contains no NULL-store operation. No product change kept; raw: `results/u-cpu-context-20261009.tar.gz`; summary: `results/u-cpu-context-20261009/summary.json` | Not run: candidate failed the admission criterion. **157 effect / 123 indexed-view host controls** pass; local-atomic host test fails in both baseline and candidate, raw logs retained |
| GS operand bridge (discarded; storage model still blocks core) | Whole prepared image: **18,775 lowered / 14,904 unmapped** before and after; **zero new GS bindings**. All **2,532** bound `current_task` and **828** `cpu_number` calls decode as GS, but template addresses also escape into JIT instruction emission; `current_task` additionally has pointer-valued boot stores | **Not measured**: no newly bound source operations; no compiler rule landed. Next implementation must preserve common per-CPU layout and JIT-visible template addresses, then establish task pointer ownership/lifetime; selecting a slot supplies neither | **28 host controls**, no KVM execution or admission claim. Raw: `results/u-percpu-ranges-20261009.tar.gz`; summary: `results/u-percpu-ranges-20261009/summary.json` |
| Branch-free count-zero arithmetic for loop/complexity failures (discarded) | Whole IR: **14 cttz / 67 ctlz sites**; all **385** WK loop/limit failure rows paired: **385 → 385 compiled**, 372 identical objects / 13 changed; **26 complete four-vCPU canonical KVM load records** for the changed pairs | Changed bodies: **0 → 0** named admissions, no gains or losses; surrounding loop barriers remain, allocator `pgdat_balanced` stops at an unresolved callee. Unchanged objects were not remeasured; no product rule landed | No execution or differential claim. **279,152 host comparisons** and branch-free IR controls pass. Raw: `results/u-branchfree-counts-20261009.tar.gz`; summary: `results/u-branchfree-counts-20261009/summary.json` |
| Compiler-proven small maximum effect-loop unrolling through upstream LLVM (discarded; writes, then reads) | **427** WK writer/loop/jump failure rows paired, including three auxiliaries: **427 → 427 compiled**, six changed write-loop objects plus four additional read-loop variants; **437 complete four-vCPU canonical KVM load records** | **7 → 7** named admissions for both variants; **zero gains or losses**. Changed bodies retain store, loop or unresolved-callee barriers; no product rule landed | No execution or differential claim. Candidate host checks include **12,544** event-order cases; restored pass's host test passes. Raw: `results/u-bounded-effects-20261009.tar.gz`; summary: `results/u-bounded-effects-20261009/summary.json` |
| Diagnostic exact integer-count extension (discarded) | **265 retained of 267** previous WK loop/jump rows; **265 → 265 compiled**, 262 identical objects / three changed; **268 complete four-vCPU canonical KVM load records** | **0 → 0** named admissions; no gain or loss. Changed units retain jump-complexity or unresolved-symbol barriers; not a landed rule | No execution or differential claim. Raw: `results/u-loop-probe-20261009.tar.gz`; summary: `results/u-loop-probe-20261009/summary.json` |
| Close cross-record constructor address graphs together, retaining each mutable source extent; saved links remain representations | **155 retained of 157** WK writer failures paired: **152 → 152 compiled / 15 → 16 admitted**, no losses; **304 complete load records**; all 152 executable units unchanged | `gov_attr_set_init`: **0 → 1**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged initializer, **4,096 pairs / nine observations across two windows / zero differences**; both private records' links and scalar initialization; exact object canonical stock-admitted; independent 111/112-byte and 15/16-byte callers rejected |
| Const incoming read views retain their complete source layouts for address copies; member and destination qualifiers stay protected | **155 retained of 157** WK writer failures paired: **152 → 152 compiled / 14 → 15 admitted**, no losses; **304 complete load records** | `ZSTD_copyDDictParameters`: **0 → 1**; no new core match. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged body, **4,096 pairs / 21 observations across five windows / zero differences**; numeric copies and relocated table-view identities; exact object canonical stock-admitted; 95,959-byte output rejected against 95,960 bytes |
| Closed incoming read graphs may copy fixed in-object address views and full unowned pointer-slot representations; original instructions retained | **155 retained of 157** WK writer failures paired: **152 → 152 compiled / 13 → 14 admitted**, no losses; **304 complete load records** | Tracing core `fgraph_init_ops`: **0 → 1**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged constructor, **4,096 pairs / ten observations across two windows / zero differences**; flags window covers **992 NULL / 1,056 live parents**; exact object canonical stock-admitted; 199-byte output rejected against 200 bytes |
| Exact small effect loops fully unroll through upstream LLVM; ordinary alias optimization recovers same-record links; complete empty source members occupy no zero-fill bytes | **155 retained of 157** WK writer failures paired: **152 → 152 compiled / 12 → 13 admitted**, no losses; **304 complete load records**. Unrolling alone: **12 → 12** | Allocator core `lruvec_init`: **0 → 1**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged native initializer, **4,096 pairs / 19 observations across four windows / zero differences**; relocated links and both complete poison words; exact object canonical stock-admitted; 135-byte output rejected against 136 bytes |
| Closed incoming addresses may be saved in full unowned slots when every sibling use is a scalar read, NULL equality or numeric observation; output requires its complete writable source extent | **155 available rows of 157** latest WK writer failures paired: **152 → 152 compiled / 10 → 12 admitted**, no losses; **304 complete load records** | `btf_field_iter_init`, `acpi_tb_init_table_descriptor`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged `btf_field_iter_init`, **4,096 pairs / 16 observed views across four windows plus return / zero differences**; private saved-address identity; exact object canonical stock-admitted; 47-byte output rejected against 48 bytes |
| Exact user-domain address copies lower to full integer stores and address-word packets; logical tags retained | All **168** WK writer failures paired: **165 → 165 compiled / 21 → 22 admitted**, no losses; **330 complete stock load records** | Core verifier `bpf_vlog_init`: **0 → 1**. **Full WK `091650Z`: matched new admission and closure-complete; differential passed** | Separate four-vCPU native/BPF KVM: unchanged native body, **4,096 pairs / three written fields and return / zero mismatches**; **119 address words, 64 NULL cases**, both return values; exact object canonical stock-admitted; 1,063-byte output rejected against 1,064 bytes |
| Full unowned pointer XCHG lowers to integer XCHG; closed address-bit inputs use caller-owned packets, including short signatures; ordering retained | All **168** latest WK writer failures paired: **165 → 165 compiled / 20 → 21 admitted**, no losses; **330 complete stock load records** | Core locking `rt_mutex_init_proxy_locked`: **0 → 1**. **Full WK `091650Z`: matched new admission and closure-complete; differential passed** | Separate four-vCPU native/BPF KVM: unchanged native body, **4,096 pairs / four original views plus tag bits / zero mismatches**, **1,984 NULL / 2,112 private-object inputs**; exact object canonical stock-admitted; 31-byte caller rejected against 32 bytes |
| Bounded arrays of complete unowned pointer-representation slots retain original indexed reads and stores; every reachable slot is checked | All **168** latest WK writer failures paired: **165 → 165 compiled / 18 → 20 admitted**, no losses; **330 complete stock load records** | Core RCU `rcu_segcblist_advance` and `rcu_segcblist_accelerate`: **0 → 1 each**. **Full WK `091650Z`: matched new admission and closure-complete; differential passed** | Separate four-vCPU native/BPF KVM: unchanged native accelerator, **4,096 pairs / 10 original views / three windows / zero mismatches**, including **4,010 write cases**; exact object canonical stock-admitted; 119-byte caller rejected against 120 bytes |
| Fixed bounded `bcmp`/`memcmp` equality exposes exact bytes; full unowned address slots stay numeric, with closed source readers and bounded writer contracts | All **168** latest WK writer failures paired: **165 → 165 compiled / 15 → 16 admitted**, no losses; **330 complete stock load records** | Core verifier `maybe_widen_reg`: **0 → 1**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged native body and comparators, **4,096 pairs / 34 original views / seven windows / zero mismatches**, including **19 guarded-write cases**; exact object canonical stock-admitted; 111-byte output rejected against 112 bytes |
| Same-object pointer differences retain scalar byte offsets through acyclic PHI/select paths; closed record output joins require every incoming extent | All **170** latest WK writer failures paired: **167 → 167 compiled / 20 → 23 admitted**, no losses; **334 complete stock load records** | Core BPF `array_map_gen_lookup`, `percpu_array_map_gen_lookup`, `array_of_map_gen_lookup`: **0 → 1 each**. **Full WK `091650Z`: matched new admission and closure-complete; differential passed** | Separate four-vCPU native/BPF KVM: unchanged native emitter, **4,096 pairs, 44 original views across nine windows, zero mismatches**; all three return outcomes in every window; exact object stock-admitted; 79-byte caller rejected against 80 bytes |
| Closed integer-record output sequences declare the actual bounded byte extent, retaining source element types and operations | All **170** latest WK writer failures paired: **167 → 167 compiled / 18 → 20 admitted**, no losses | Core `init_scattered_cpuid_features` and `pe_prog_convert_ctx_access`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged BPF instruction emitter, **4,096 pairs, 11 original views across three windows, zero mismatches**; both special-offset branches covered; exact object stock-admitted; 15-byte caller buffer rejected against the 16-byte contract |
| Full pointer-representation copies through declared union views require every alternative to be unowned; preserve source stores and grant no pointee authority | All **170** latest WK writer failures paired: **167 → 167 compiled / 15 → 18 admitted**, no losses | Core `set_timer_callback_state`, `set_task_work_schedule_callback_state`, and `freader_init_from_mem`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged timer constructor body, **4,096 pairs, 83 field observations across 17 windows, zero mismatches**; exact execution object also canonical stock-admitted |
| Narrow declared numeric union views may update an overlapping unowned representation; retain untouched bytes and grant no pointer authority | All **170** latest WK writer failures paired: **167 → 167 compiled / 13 → 15 admitted**, no losses; executable bytes unchanged | `pe_prog_is_valid_access` and core BPF `set_user_ringbuf_callback_state`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged callback-state body, **4,096 pairs, 121 fields across 25 windows, zero mismatches**; exact execution object also canonical stock-admitted |
| Declared numeric union views may overlap complete unowned representations; no pointer interpretation or ownership transfer | All **170** latest WK writer failures paired: **167 → 167 compiled / 9 → 13 admitted**, no losses; executable bytes unchanged | Core `intel_pebs_aliases_core2`, `intel_pebs_aliases_snb`, `intel_pebs_aliases_ivb`, `intel_pebs_aliases_skl`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged Core 2 body, **4,096 pairs, zero mismatches**; **64 rewritten / 4,032 unchanged** outcomes; exact execution object also canonical stock-admitted |
| Complete non-atomic NULL writes to non-owning RCU slots contribute to bounded writer contracts | All **170** latest WK writer failures paired with identical bodies and compiler stages: **167 → 167 compiled / 7 → 9 admitted**, no losses; executable bytes unchanged | Core `freq_constraints_init` and `simple_offset_init`: **0 → 1 each**. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged `freq_constraints_init`, **4,096 pairs across six windows covering 26 original views, zero mismatches**; exact execution object also canonical stock-admitted |
| Immutable record walks expose their actual integer field values; one-record recurrence with a mandatory nonempty header read | Whole-image scan: **28 record-walk functions**; all 28 paired: **17 → 17 compiled / 2 → 3 admitted**, no admission losses | Core `init_scattered_cpuid_features`: **0 → 1 admitted**; original atomic capability write and CPUID operations retained. **Next full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs, three observation windows covering 11 scalar slots, zero mismatches**; original native body unchanged |
| Exact scalar field declarations from IR/BTF | 9,323 stores / 2,725 functions; table not wired into WK | Unmeasured | 25 host controls; no new admission claim |
| Late `cttz` expansion after O2 bitmap recognition | Core RCU example reaches later assembly failures | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; unchanged `_find_first_bit`; canonical load passes |
| Late ordinary dynamic `memcpy` / `memset` expansion after O2 loop recognition | Exact same `slab_alloc_node` unit: baseline unsupported `memset` → BPF object emitted | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 160 bytes, zero mismatches; both transfer bodies admitted; canonical load passes |
| LLVM overlap-aware dynamic `memmove` expansion | 113 move sites expanded in the whole IR; core `record_print_text` and `widen_string` now emit | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 80 bytes, both overlapping directions, zero mismatches; canonical load passes |
| Constant `memcpy` / `memset` larger than 1,024 bytes become LLVM loops | Whole IR: 37 copies / 40 clears; same `early_ioremap_init` unit changes unsupported `memset` → emitted BPF | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 2,208 bytes, zero mismatches; both transfer bodies admitted; same object passes canonical stock load |
| Scalar 32/64-bit `ctlz` expansion, including after O2 | Whole IR: 67 sites; identical-input replay of all eight WK `ctlz` failures: 0 → 8 emitted, including core `seq_put_hex_ll` | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 4 values, zero mismatches; count and hexadecimal-width family; same object passes canonical stock load |
| MC-decoded LOCK arithmetic with zero/sign output, separate effect lowering | Whole IR: 3 newly lifted flag sites in `prepare_kernel_cred`, `rcu_barrier`, `rcu_barrier_tasks`; 186 volatile atomic sites across 129 functions | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: 1,024 pairs × 40 values and 40,000 concurrent calls, zero mismatches; same object admitted on canonical image |
| Matching-image KOperation IDs from libbpf BTF, before MC effect lowering | 24 existing descriptors; 619 KOperation sites / 422 affected functions, including `_raw_spin_lock_irqsave`, `__schedule`, and core TLB paths; unmapped sites 17,555 → 16,931 | Pending next full WK run; candidate | Separate four-vCPU native/BPF KVM: CPUID and PUSHF64 IF/fixed-bit reads, 1,024 pairs × 5 values, zero mismatches; canonical stock admission |
| Whole-image GS storage identity, CPU selection and scalar effects called by P's MC lifter | 35 newly lifted accesses / 29 functions, including printk, IRQ and scheduler accounting; unmapped sites 17,151 → 17,116 | WK `030431`: these 29 candidates move 0 → 3 compiled, 0 → 1 admitted; `ktimerd_should_run` closure-complete. Concurrent rules also contribute | Separate four-vCPU native/BPF KVM: 4,096 pairs × 16 values, zero mismatches; 8/16/32/64-bit reads/writes and LOCK XADD/CMPXCHG32/64; padded CPU instances; canonical stock admission |
| Shared GS / explicit CPU-offset storage, with instance capabilities at direct callee boundaries | Whole image: 67 explicit selections / 37 functions; two CPU-argument ABIs lowered; one additional GS read (`perf_sample_event_took`) | WK `042115`: **2 newly admitted and closure-complete** (`arch_asym_cpu_priority`, `sched_set_itmt_core_prio`); both were rejected for unbounded CPU offsets in `030431` | Separate four-vCPU native/BPF KVM: 4,096 pairs × 8 values, zero mismatches; unchanged canonical native bodies; canonical stock admission; unbounded caller index rejected |
| Unlocked GS INC/DEC/ADD/SUB, same-operation ZF/SF, coherent storage through linker metadata | Whole IR: 3,461 arithmetic sites / 1,439 functions, including `__schedule`, `vprintk_emit`, `_raw_spin_lock_irqsave`; 57 coherent objects and 83 explicit CPU selections | Pending full WK on updated L1 pin; candidate, no admission-gain claim | Separate four-vCPU native/BPF KVM: 4,096 pairs × 24 values, zero mismatches; stock matching-image admission; ordinary load/store proof, one unlocked native XADD |
| Source-call lifetime markers for generated SysV GP varargs storage | Largest U stack cluster: 418/430 rows use this lowering (397 have ≥3 calls); exact unchanged `__add_used_map` changes stack failure → emitted BPF | Pending full WK `055751`, whose compiler includes the rule | Separate four-vCPU native/BPF KVM: 4,096 four-call pairs, zero mismatches; same object admitted on canonical stock image |
| MC-decoded unlocked XADD32/64 using existing local-add KOperations | Whole IR: **13 new sites in 12 core functions** (NMI, trace and perf); LOCK stays distinct; ordinary unlocked XADD no longer gains LOCK semantics | Pending next matching-image full WK run; current `060838` predates this rule | Separate four-vCPU native/BPF KVM: **4,096 pairs × 32 values, zero mismatches**; old/new GS and ordinary values; stock matching-image admission |
| GP-only SysV varargs save area: 48 bytes instead of 176 | Frozen WK replay: **3 more emitted** (`kmem_dump_obj`, `dump_page`, `acpi_ns_lookup`); whole-IR diagnostic: 20 functions / 371 call profiles | Pending next full WK; emitted is not admitted | Separate four-vCPU native/BPF KVM: **4,096 four-call pairs, zero mismatches**; same object admitted on original canonical stock image |
| Unlocked CMPXCHG32/64 through one local memory instruction; MC output binding follows constraint order | Whole IR: **14 newly lowered sites / 7 core functions**, including `__schedule`, `finish_task_switch`, `handle_softirqs`; pointer slots remain unresolved | Pending next matching-image full WK; lowering is not admission | Separate four-vCPU native/BPF KVM: **4,096 pairs × 56 values, zero mismatches**; matching-image stock load passes; read-only memory rejects even on a failed comparison |
| Closed `arch_raw_cpu_ptr` views capture the CPU at the exact MC-decoded `this_cpu_off` read | Whole IR: **9 more coherent scalar objects, 42 more explicit selections, 27 captures / 20 core functions**; same lifter/image: unmapped assembly **13,400 → 13,359** | Pending next full WK; no new compiled/admitted-count claim | Separate four-vCPU native/BPF KVM: **4,096 pairs × 8 values, zero mismatches**; identical object admitted on original canonical stock image |
| MC-decoded unlocked AND/OR8/16/32/64, one memory instruction and coherent byte-register/immediate CPU operands | Whole IR: **30 new bitwise sites / 26 core functions**; coherent objects **66 → 73**; same lifter/image unmapped assembly **13,359 → 13,221** | Pending next matching-image full WK; no new admitted-count claim | Separate four-vCPU native/BPF KVM: **4,096 pairs × 32 values, zero mismatches**; stock matching-image load; read-only halfword rejects OR-with-zero |
| Depth-zero return/frame snapshots as raw scalar KOperations in the compiled x86 call frame | Whole IR: **608 sites / 379 functions**, including allocation and trace paths; targets the **348 unimplemented-opcode** rows | Paired full WK: **14,310 → 14,408 compiled (+98), 2,016 → 2,016 admitted, 1,857 → 1,857 closure-complete**. No admission gain; not accepted | Separate four-vCPU native/BPF KVM: **1,024 pairs, zero mismatches** for call-site identity and nested-frame ordering; stock matching-image admission; raw-frame dereference rejected as scalar |
| Closed scalar record writers use the stock bounded writable-memory ABI; compiled callers establish non-nullness statically | Largest U load cluster: **361 silent store rejections**; generic BTF/IR rule, unchanged source layout and instructions; scheduler, RCU, timer and trace writers included | Full WK `151701`: all **50** former diagnostic gains are now newly admitted (50/58 selected rows); concurrent rules also contribute | Separate four-vCPU native/BPF KVM: unchanged `prandom_u32_state`, **4,096 pairs × four updated fields plus return, zero mismatches**; stock global-function admission |
| Scalar-only union views within closed record writers | **29 additional whole-image interfaces**, including spin-unlock helpers; pointer, bitfield and opaque alternatives excluded | Full WK `151701`: all **five** former diagnostic gains are now newly admitted, including scheduler `init_dl_bw` and `perf_ibs_set_period`; concurrent rules also contribute | Separate four-vCPU native/BPF KVM: unchanged `init_dl_bw`, **256 pairs × three written fields, zero mismatches**; fixed canonical scalar configuration; stock global-function admission |
| Numeric-only pointer-field reads in closed scalar writers | Largest U load cluster: **361 silent stores**; whole-IR profile adds core `rcu_segcblist_disable`; exact pointer slots supply opaque bits, never pointee access | Same representative: **1 → 1 compiled, 0 → 1 admitted**. **Full WK delta pending; candidate**, not a whole-image gain | Separate four-vCPU native/BPF KVM: **4,096 pairs × three observed fields, zero mismatches**; original volatile reads and scalar flag store; named global stock admission |
| Exact full-slot zero/NULL stores within bounded record writers | **15 additional whole-image interfaces**, including `mutex_init_generic` and `__init_rwsem`; eight were in the 361-store cluster | Same core representative: **1 → 1 compiled, 0 → 1 admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: unchanged `mutex_init_generic`, **1,024 pairs × four initialized fields, zero mismatches**; named global stock admission |
| Split ordinary coalesced integer accesses across adjacent scalar fields before deriving the writer ABI | **128 whole-image accesses**; no layout change, pointer/padding access, atomic or volatile decomposition | Core `cpu_detect`: latest WK rejected its store; changed body stock-admitted. **Full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs in two windows covering all nine original scalar views, zero mismatches**; fixed CPU/CPUID configuration |
| Prove adjacent scalar byte spans in writer ABI analysis; replace the byte-splitting rule | **41 accesses in 14 whole-image writer interfaces**, including CPU detection and printk; source instructions remain intact, including volatile/atomic width and ordering | `cpu_detect` remains stock-admitted with its original coalesced accesses. **Full WK admission delta pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all nine original views, zero mismatches**; source-sized objects and fixed CPU 0 |
| Fixed scalar `memset` ranges contribute to bounded record-writer contracts | **14 fill sites in 11 whole-image interfaces**, including memory reporting; source clear and layout stay intact; dynamic lengths, pointer storage and padding excluded | Core `si_meminfo`: **1 → 1 compiled / 0 → 1 stock-admitted**, same compilers except this rule. **Full WK admission delta pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs covering all seven original written views, zero mismatches** |
| Fixed scalar `memcpy`/`memmove` ranges contribute to bounded record-writer contracts; source uses do not themselves grant writes | **13 transfer sites in 12 whole-image writer interfaces**; five previously stopped at stores, including verifier-core `coerce_reg_to_size_sx`; original transfers/layout preserved | `coerce_reg_to_size_sx`: **1 → 1 compiled / 0 → 1 stock-admitted**, only this rule changes. **Full WK admission delta pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs covering all ten original scalar views, zero mismatches** |
| Fixed zero fills may erase complete pointer slots; BTF storage proofs retain const and declaration tags | **12 fills in ten additional whole-image writer interfaces**, including scheduler and lock initialization; six previously stopped at stores; padding, partial slots, nonzero fills and pointer transfers remain excluded | `rt_mutex_base_init`: **1 → 1 compiled / 0 → 1 stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **1,024 pairs × four original initialized views, zero mismatches** |
| Within-record pointer links in bounded writer contracts; no loaded-pointer or reference authority | **41 self stores in 14 additional whole-image interfaces**; 12 were WK store failures, including worker, wait-queue and RCU initialization | `rcu_cblist_init`: **1 → 1 compiled / 0 → 1 stock-admitted**. **Full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **1,024 pairs × three original views including tail-to-own-head identity, zero mismatches** |
| Complete mutable scalar-only storage includes numeric padding in bounded writer proofs; original instructions stay intact | **Six additional whole-image interfaces**; three still stop at stores in WK `151701`, including scheduler `init_entity_runnable_average` | Representative **1 → 1 compiled / 0 → 1 stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs across all nine original views, zero mismatches** |
| Forwarded writes to exact declared mutable record subobjects, including nested arrays; original caller and helper bodies stay intact | **Six additional whole-image interfaces**; four currently stop at nonnull call linking, two at unresolved dependencies | WK `215402`: **3 of six candidate functions newly admitted**: `acpi_decode_space`, `acpi_dev_resource_address_space`, `acpi_dev_resource_ext_address_space`; concurrent rules, no exclusive attribution | Separate four-vCPU native/BPF KVM: **1,024 pairs covering all four written resource fields and return value, zero mismatches** |
| Exact numeric byte spans include padding between known mutable source members; pointer slots remain separate | **Three additional whole-image interfaces**, all WK store failures: core `rcu_sync_init` and two trace-event initializers | WK `215402`: **all three candidate functions newly admitted**: `rcu_sync_init`, `dynevent_arg_init`, `dynevent_arg_pair_init`; concurrent rules, no exclusive attribution | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all six initialized chunks and both list-link identities, zero mismatches** |
| Bounded PHI/select writer addresses retain one source record and every alternative's scalar span | **Seven additional whole-image interfaces**, including scheduler `place_entity` and core allocator `pcpu_chunk_refresh_hint`; no profile losses | WK `215402`: **2 of seven candidate functions newly admitted**: `gotoxy`, `place_entity`; concurrent rules, no exclusive attribution | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all ten accessed fields, zero mismatches**; original bytecode unchanged |
| Original loop induction ranges and complete pointer-slot destinations contribute to writer contracts | **Six additional whole-image interfaces**, including core `rcu_segcblist_init` and `drain_zonestat`; no profile losses | WK `215402`: **3 of six candidate functions newly admitted**: `rcu_segcblist_init`, `parse_legacy`, `alps_decode_packet_v7`; concurrent rules, no exclusive attribution | Separate four-vCPU native/BPF KVM: **3,072 pairs covering all eleven original views, zero mismatches**; executable bytes unchanged |
| Closed numeric address observations written to declared scalar bytes of the same record | **One additional whole-image interface**, core `ns_tree_node_init`; zero losses; targets the **203 silent store** rows | Representative **1 → 1 compiled / 0 → 1 stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: original initializer, **1,024 pairs × three written views, zero mismatches**; encoded parent and both self-link identities |
| Complete mutable pointer slots accept literal marker bits and constant-only PHI/select choices | **Two whole-image interfaces**, including locking-core `rt_mutex_proxy_unlock`; no losses; arbitrary addresses, live pointers, tags, partial slots and atomics remain excluded | Core representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: original function, **1,024 pairs × two views, zero mismatches**; both NULL and marker-one outcomes |
| Closed pointer arguments supply opaque address bits to complete mutable unowned output slots | **19 additional whole-image writer interfaces**, including printk buffer, device, allocator, trace and scheduling initialization; zero losses | `cdev_set_parent`: **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **1,024 pairs, zero mismatches**, including NULL and source-object identity; executable bytes unchanged |
| Complete unowned same-layout record copies and zero initialization retain bounded byte representations | **Four additional whole-image writer interfaces**, including core `copy_irq_alloc_info` and `init_irq_alloc_info`; zero losses | Core representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all 72 destination bytes, zero mismatches**; NULL clear and non-NULL copy; executable bytes unchanged |
| Union writer spans intersect numeric fields and masked bitfield storage units across every declared alternative | **13 additional whole-image interfaces**, including interrupt, printk context and perf writers; zero losses | `ioapic_set_alloc_attr`: **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all 72 output bytes, zero mismatches**; all four flag values; executable bytes unchanged |
| Fixed zero spans include complete unowned pointer/union subobjects, numeric bytes and padding | **Five additional whole-image interfaces**, all verifier-core register-state writers; zero losses | `bpf_mark_reg_unknown_imprecise`: **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Full WK delta pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs covering all 18 original output views, zero mismatches**; executable bytes unchanged |
| Numeric byte spans may cross mutable bitfield storage units and adjacent padding | **One additional whole-image interface**, `fileattr_fill_flags`; zero losses; original fills, masks and widths retained | Representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **2,048 pairs covering all six original views, zero mismatches**; unchanged executable bytes |
| Bounded source and destination self-link ranges stay inside one complete mutable source record | All **187** WK silent-store functions analyzed after the same lifter/optimization stages: **one new interface**, scheduler `init_rt_rq`; zero losses | Representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**, unchanged **45-instruction** bytecode. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs, zero mismatches**, all **208 observed views** through 42 windows; native retains its original assembly |
| Bounded strided scalar writes and zero fills check actual array-element spans, retaining intervening pointer/owned fields | Whole-image interfaces **603 → 605**, zero losses; all **187** WK store rows analyzed after the lifter: **30 → 31**, verifier-core `init_func_state` | Representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**, unchanged **171-instruction** object. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs, zero mismatches**, all **228 original views** through 46 windows; exact execution object also canonical stock-admitted |
| Acyclic PHI/select writers retain every same-layout argument and close each argument's full use graph | Whole-image interfaces **605 → 607**, zero losses; all **187** WK store rows analyzed after the lifter: **31 → 33**, both arguments of verifier-core `regs_refine_cond_op` | Representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**, unchanged **482-instruction** object. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs, zero mismatches**, all **22 original views** through five windows; exact execution object also canonical stock-admitted |
| Complete embedded same-layout copies retain unowned representations; closed copy sources declare required bounded memory | Whole-image writer interfaces **607 → 616**, zero losses; all **187** WK store rows: **33 → 34**, verifier-core `set_loop_callback_state` | Representative with valid calling entry **1 → 1 compiled / 0 → 1 canonical stock-admitted**, unchanged **107-instruction** body and executable input bytes. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs, zero mismatches**, all **87 original views** through 18 windows; exact execution object also canonical stock-admitted |
| Union scalar spans intersect each alternative's actual extent; shorter alternatives contribute padding without extending pointer, const or owned fields | Whole-image writer interfaces **616 → 623**, zero losses; all **187** WK store rows: **34 → 36**, core `fpstate_init_user` and `amd_pmu_lbr_hw_config` | Core representative **1 → 1 compiled / 0 → 1 canonical stock-admitted**, unchanged **10-instruction** body and executable input bytes. **Next full WK gain pending; candidate** | Separate four-vCPU native/BPF KVM: **4,096 pairs × four original views, zero mismatches**; native body and feature-test assembly unchanged; exact execution object also canonical stock-admitted |

- Cross-record raw: `results/u-writer-next10-20261009.tar.gz`; summary:
  `results/u-writer-next10-20261009/summary.json`. **Three host contracts /
  sixteen exclusions**, existing incoming-copy controls and diagnostic output
  controls pass. Each touched record keeps its own qualifiers, ownership and
  complete required extent; copied addresses gain no pointee authority. This
  tests private sequential construction, not publication or reference transfer.
  Native body LLVM diff is zero; exact execution object SHA256
  `ab97bd41361861d4581e6655757f647dc08b5d220d7b7699f1484068aee55400`.
  The returned-address writer candidate gained zero admissions and was reverted;
  diagnostics are `results/u-writer-next9-20261009.tar.gz`. Latest completed WK
  remains **2,600 admitted / 2,415 closure-complete**; full-run gain is pending.

- Indexed-slot raw: `results/u-writer-next2-20261009.tar.gz`; summary:
  `results/u-writer-next2-20261009/summary.json`. Eight host contracts,
  23 unsafe-view exclusions and two atomic exclusions pass. The final plugin
  changes only the two candidate headers and reproduces all 168 measured units.
  Original indices, stores and volatility stay; no optimizer nonnull fact,
  dereference capability or ownership transfer is added. The differential
  supplies private read-only leaf slots and separately observes relocated
  identity and opaque bits. It checks sequential results, not concurrent RCU
  publication. Full WK acceptance remains pending.

- Fixed-equality raw: `results/u-memory-equality-20261009.tar.gz`; summary:
  `results/u-memory-equality-20261009/summary.json`. **5,376 host comparisons**,
  two writer contracts, five unsafe storage exclusions and five excluded result
  forms pass; the final plugin reproduces all 168 paired outputs. Expansion
  requires a fixed length at most 1,024 and only zero/nonzero uses; ordering,
  magnitude, dynamic lengths, disabled builtins and owned/address escapes stay
  unchanged. It adds no optimizer nonnull, bounds or pointee authority. The
  first differential corpus never reached the write guard; corrected shared
  numeric inputs still use separate private objects and exercise writes in
  every window. Native comparators come from the original canonical IR.
  The nullable-writer attempt moved no admissions and was reverted (diagnostics:
  `results/u-nullable-writers-20261009.tar.gz`). Latest completed WK is
  **13,423 compiled / 2,576 admitted / 2,392 closure-complete**; full-run
  acceptance and kernel boot remain pending.

- Pointer-distance raw: `results/u-pointer-difference-20261009.tar.gz`;
  summary: `results/u-pointer-difference-20261009/summary.json`. Five writer
  contracts, six unsafe writer exclusions and four pointer-model exclusions
  pass; existing record-sequence and byte-writer controls also pass. Only the
  three gained bodies change executable bytes. Cancellation requires the
  identical SSA base and full-width integral pointers; foreign roots, cycles
  and address escapes remain excluded. No bounds, nonnull optimizer facts or
  pointer authority are added. The native body matches its extracted original
  under LLVM diff. Private readonly inputs include the enclosing source
  object's observed footprint; no production storage or contract is extended
  by that diagnostic. Latest full WK remains **13,794 compiled / 2,495 admitted /
  2,338 closure-complete**; full-run acceptance and kernel boot remain pending.

- Record-sequence raw: `results/u-record-sequences-20261009.tar.gz`; summary:
  `results/u-record-sequences-20261009/summary.json`. Nine host contracts /
  twelve exclusions and existing eleven byte contracts / eighteen exclusions
  pass. All 167 real function bodies retain identical executable bytes; two
  diagnostic entries allocate the larger declared extent. The native body is
  unchanged. Callers must supply the required writable memory: the stock
  verifier rejects the isolated 15-byte output against 16 bytes. No LLVM
  nonnull fact, ownership transfer or pointer authority is introduced. Each
  special offset (168 and 176) occurs sixteen times in the differential;
  private-object testing does not establish kernel boot. Latest completed
  full WK remains **13,794 compiled / 2,495 admitted / 2,338 closure-complete**;
  the full-run gain is pending.

- Union-pointer raw: `results/u-union-pointer-slots-20261009.tar.gz`; summary:
  `results/u-union-pointer-slots-20261009/summary.json`. Four union-copy
  contracts / 23 exclusions, plus existing pointer, numeric, self-link and
  zero-fill controls pass. Owned, RCU, const, undeclared and partial views
  stay excluded. The callback constructors now use the existing independently
  checked scalar reader for copied address bits; their bytecode changes.
  The `freader` initializer's executable bytes remain identical. No reference
  is consumed and no copied address gains dereference authority. The native
  constructor body matches the original extracted body under LLVM diff;
  the exact executed object (`df1853f1e4bc…`) is also admitted on canonical
  stock Linux. Private-object differential results do not establish concurrent
  publication or kernel boot. Latest completed full WK remains **13,794
  compiled / 2,495 admitted / 2,338 closure-complete**; acceptance is pending.

- Narrow-union raw: `results/u-narrow-union-20261009.tar.gz`; summary:
  `results/u-narrow-union-20261009/summary.json`. Seventeen host contracts and
  nineteen exclusions pass; atomic/volatile widths, stores and executable bytes
  remain unchanged. A declared numeric view must cover the actual access;
  qualified, owned, RCU and uncovered spans remain excluded. No pointer
  authority or reference consumption follows from the representation write.
  The differential uses private objects, retaining copied input values and the
  original initializer; no concurrent publication claim. The attempted address
  join extension moved **zero** admissions across all 170 rows and was reverted;
  its raw diagnostics are archived. Latest full WK remains
  **13,794 compiled / 2,495 admitted / 2,338 closure-complete**; full-run gain
  remains pending.

- Numeric-union raw: `results/u-numeric-union-20261009.tar.gz`; summary:
  `results/u-numeric-union-20261009/summary.json`. Thirteen host contracts and
  sixteen exclusions pass, including partial overlaps, ownership/RCU tags and
  dereferences. Atomic/volatile operations remain intact. Diagnostic input
  rotation exercises the real event-code equality branch missed by the default
  corpus; neither source body changes. Latest full WK remains
  **13,794 compiled / 2,495 admitted / 2,338 closure-complete**.

- RCU NULL-write raw: `results/u-writer-cluster-20261009.tar.gz`; summary:
  `results/u-writer-cluster-20261009/summary.json`. Six host contracts and
  sixteen exclusions pass. RCU tags describe dereference domains; NULL erasure
  grants no dereference authority or reference consumption. Ownership tags,
  live pointers, atomic/partial writes and reads remain excluded. This tests
  private initialization, not concurrent publication. Latest full WK remains
  **13,794 compiled / 2,495 admitted / 2,338 closure-complete**.

- Record-walk raw: `results/u-record-table-20261009.tar.gz`; summary:
  `results/u-record-table-20261009/summary.json`. Stock canonical admission;
  execution uses the existing NET=y image with its own matching KOperation
  descriptor IDs. The atomic observation diagnostic checks sequential results
  on private objects, not concurrent linearizability. Failed wrong-image,
  incomplete-extraction and log-overflow diagnostics are retained. The record
  controls include skipped reads, zero-byte witnesses, nonunit/reverse walks,
  mutable/interposable/volatile/atomic tables and poison fields. Latest full
  WK is **13,794 compiled / 2,495 admitted / 2,338 closure-complete**; the
  new rule's full-run delta is pending.

- Union-padding raw: `results/u-union-padding-20261009.tar.gz`; summary:
  `results/u-scalar-bitfields-20261009/summary.json`. **10 contracts / 12
  exclusions** pass; bounds, overlapping pointer/const/owned bytes and original
  atomic/volatile instructions remain checked. Paired canonical load processes
  13 instructions with the unchanged 1,000,000 limit. Executed object SHA256
  `8a66d762dc2bc735f207cc042ab3586a6f19136591e8663a6c0a3695f9d49299`.
  The separate native diagnostic owns a 336-byte scalar configuration input
  derived from the pinned CPU-feature table; its assembly is neither replaced
  nor patched. The generic diagnostic option excludes pointer storage and
  compiled-kernel storage, preserves padding and source alignment, and passes
  the unchanged-body and negative host controls. No runtime storage provider.
  The zero-store/bitfield probes added no interfaces and were reverted.
  Latest completed WK remains **13,761 compiled / 2,382 admitted / 2,228
  closure-complete**; this rule awaits the next full run.

- Embedded-copy raw: `results/u-subobject-copies-20261009.tar.gz`; summary:
  `results/u-subobject-copies-20261009/summary.json`. **17 contracts / 20
  exclusions** pass; NULL-sensitive sources retain nullable interfaces, with
  no LLVM nonnull fact, ownership transfer or pointee authority. Canonical
  execution-object load processes **3,280** instructions, limit 1,000,000.
  The frozen WK test entry instead stops before the body at an uninitialized
  unused scalar argument; that failed measurement is retained, not counted.
  Full WK remains **13,761 / 2,382 / 2,228**; the new rule's gain is pending.

- Argument-join raw: `results/u-write-spans-20261009.tar.gz`; summary:
  `results/u-write-spans-20261009/summary.json`. **14 contracts / 15 exclusions**
  pass, including unsafe uses of the other argument, const, different layouts,
  nullable arms, bounds, volatility and atomics. Source instructions and
  executable bytes remain unchanged; stock calls still require both complete
  writable objects. Canonical loads process 892 instructions for the paired
  unit and 2,126 for the execution object, limit 1,000,000. Native body unchanged;
  execution uses the existing NET=y unchanged-checker image. Two zero-gain
  probes were reverted. Full WK remains **13,761 / 2,382 / 2,228**; this rule's
  full-run admission delta is pending.

- Strided-writer raw: `results/u-record-effects-20261009.tar.gz`; summary:
  `results/u-record-effects-20261009/summary.json`. **12 contracts / 16 exclusions**
  plus zero-fill, transfer, induction and observation controls pass. Final
  objects match the loaded/executed objects byte for byte; native body unchanged.
  Canonical load processes 472 instructions, limit 1,000,000. Execution uses
  the existing NET=y image with the unchanged checker; native Linux runs
  separately on the canonical image. Source Boolean load ranges constrain only
  private test inputs. The atomic-pointer probe gained no admission and was
  reverted; the initial extracted unit's missing `tnum_unknown` definition is
  retained in raw failures. Full WK remains **13,761 / 2,382 / 2,228**; this
  rule's full-run admission delta is pending.

- Moving-self-link raw: `results/u-moving-selflinks-20261009.tar.gz`; summary:
  `results/u-moving-selflinks-20261009/summary.json`. **8 contracts / 20 exclusions**
  and **9 static-link contracts / 16 exclusions** pass with unchanged IR and
  executable bytes. Stock canonical admission: 1,922 processed instructions,
  unchanged 1,000,000 limit. Generic diagnostic windows observe original
  fields directly; the native initializer is unchanged. Full WK remains
  **13,761 compiled / 2,382 admitted / 2,228 closure-complete**; this rule's
  full-run gain is pending. The nullable-writer probe gained no paired
  admissions and was reverted.

- Bitfield-span raw: `results/u-zero-stores-20261009.tar.gz`; summary:
  `results/u-zero-stores-20261009/summary.json`. **15 contracts / 16 exclusions**
  pass, including const, shared ownership bits, pointer overlap and bounds.
  Canonical stock load processes 233 instructions (limit 1,000,000); the same
  object (`d2ad8ca87060…`) runs on the unchanged-checker NET=y variant.
  Canonical NET=n test-run returns `-524` after admission. All 128 scalar
  input corpus positions are exercised; private storage, no ownership transfer.
  Latest completed WK: **13,761 compiled / 2,382 admitted / 2,228 closure-complete**
  (**+3 / +35 / +34**); eleven queued U writer candidates gain admission.
  That concurrent full run predates this new rule; attribution is not isolated.

- Subobject-zero raw: `results/u-pointer-choice-20261009.tar.gz`; summary:
  `results/u-pointer-choice-20261009/summary.json`. **12 clear contracts / 18
  exclusions** and **11 transfer contracts / 12 exclusions** pass. Original
  `tnum_unknown` is fixed at `{0, UINT64_MAX}` on both sides. The same object
  (`527e85a3277d…`) is canonical stock-admitted: 415 processed instructions,
  limit 1,000,000; NET=n test-run returns `-524`. Partial slots, touched ownership,
  const and dynamic fills stay excluded; no reference obligation is consumed.
  The zero-gain representation-choice experiment was reverted. Full WK pending.

- Union-bitfield raw: `results/u-writer-values-20261009.tar.gz`; summary:
  `results/u-writer-values-20261009/summary.json`. **20 writer contracts / 21
  source-layout contracts / 26 exclusions** pass, including pointer, const,
  ownership and short-alternative controls. Same object (`5eb9a38fc18f…`) is
  canonical stock-admitted: 333 processed instructions, limit 1,000,000; NET=n
  test-run returns `-524`. Execution uses the existing NET=y stock-checker image.
  No active-member assumption, ownership or boot claim; full WK remains pending.

- Representation-transfer raw: `results/u-writer-guards-20261008.tar.gz`; summary:
  `results/u-writer-guards-20261008/summary.json`. Transfer **11 contracts/12
  exclusions**, clear **eight/14**, and seven compiled-caller controls pass.
  Original source tags must establish mutability even when image BTF omits them;
  ownership, const, partial and mismatched-layout cases stay excluded. The same
  object (`4d914e092d22…`) passes canonical stock admission (558 instructions,
  limit 1,000,000); NET=n test-run returns `-524`, while the existing NET=y
  stock-checker image executes it. Private representation bits confer no
  pointee access or ownership transfer. Latest full WK **13,758 / 2,347 / 2,194**
  predates this rule; its successor is still preparing loads.

- Argument-bits raw: `results/u-storage-shapes-20261008.tar.gz`; summary:
  `results/u-storage-shapes-20261008/summary.json`. Four contracts/seventeen
  exclusions and two atomic exclusions pass; ownership declaration/type tags,
  dereferences, returns and unknown escapes stay excluded. Seven caller controls
  pass. Original two-instruction body is unchanged; final object `18856326c6ed…`
  passes canonical stock admission (93 processed instructions, limit 1,000,000).
  NET=n test-run returns `-524`; the identical object executes on the existing
  unchanged-checker NET=y image: 64 NULL and 960 identity observations. This
  tests private borrowed address bits, not ownership transfer or publication.
  Latest full WK **13,758 / 2,347 / 2,194** predates this rule.

- Literal-marker raw: `results/u-writer-footprints-20261008.tar.gz`; summary:
  `results/u-writer-footprints-20261008/summary.json`. Six contracts/ten exclusions
  pass with source and matching-image layouts; atomic markers stay excluded.
  Original stores remain intact; no pointer or ownership authority is created.
  Final object `e2f2b4a38317…` passes canonical stock admission (106 instructions,
  unchanged limit); NET=n test-run returns `-524`. The identical object runs
  on the existing NET=y image. This tests private lock-state writes, not paired
  locking or concurrency. The first diagnostic section-relocation failure and
  discarded non-core/zero-gain probes remain recorded. Latest full WK
  **13,758 / 2,347 / 2,194** predates this rule; its full-run gain is pending.


- Induction-slot raw: `results/u-slot-inductions-20261008.tar.gz`; retained
  `results/u-slot-inductions-20261008/summary.json`. Six contracts/fourteen
  exclusions, exact observation checks and existing writer/caller controls pass.
  All scalar fields and fixed self-link identities are observed; no ownership
  or concurrent RCU claim. Original canonical stock admission consumes 374
  instructions against the unchanged 1,000,000 limit. The identical object
  executes on the existing NET=y image; canonical test-run returns `-524`.
  WK `191144` now reports **13,758 / 2,347 / 2,194** (compiled/admitted/closure;
  **+8 / +92 / +99**), and stores **243 → 203**; it predates this rule.
  Variable-length transfer probes had no useful core gains and were dropped.

- Joined-writer raw: `results/u-writer-joins-20261008.tar.gz`; retained summary:
  `results/u-writer-joins-20261008/summary.json`. Frozen before/after sources
  isolate the rule; 7 contracts/12 exclusions, 42 direct join checks and existing
  writer/caller controls pass. The diagnostic observes every fixed alternative.
  No pointer or reference ownership is inferred. Canonical baseline stops at
  the first store; final consumes 250 instructions against the unchanged
  1,000,000 limit. Its exact object executes on the existing NET=y image;
  canonical test-run remains unsupported (`-524`). Latest full WK remains
  **13,750 compiled / 2,255 admitted / 2,095 closure-complete**; active `191144`
  predates this rule. The per-CPU accessed-span probe had zero gains and was
  dropped; its raw profile is archived with this step.

- Mixed-padding raw: `results/u-mixed-padding-20261008.tar.gz`; retained
  summary: `results/u-mixed-padding-20261008/summary.json`. Original accesses,
  clear, volatile links and layout stay intact. Member extents must match their
  source types; intersected pointers, qualifiers, tags and unknown layouts
  remain excluded. Zero fills retain the separate complete-pointer-slot proof.
  The diagnostic starts observed link slots as NULL and accepts only NULL or one
  fixed self-link per pointer output; arbitrary, differing-target and overlapping
  writes are refused (4/5 controls, plus four host input-domain checks).
  Final integration emits the identical canonical-stock-loaded object. The
  canonical guest cannot execute test-run (`-524`); the existing NET=y image
  supplies execution, with native Linux run separately. Wrong-name and unsupported
  test-run attempts remain recorded. Initialization is tested, not RCU concurrency.
  Latest full WK remains **13,750 / 2,255 / 2,095** (compiled/admitted/closure);
  active `191144` predates this rule and has no new admission result yet.

- Nested-writer raw: `results/u-nested-writers-20261008.tar.gz`; retained
  summary: `results/u-nested-writers-20261008/summary.json`. Exact source record
  identity, qualifiers and member extents are checked; all real callee accesses
  remain bounded by the original caller object. Four contracts/11 exclusions,
  unchanged-body/debug-identity checks and seven caller controls pass; existing
  record and self-link controls pass. No pointer ownership is acquired.
  `tty_encode_baud_rate` still exceeds the stock instruction budget; its failure
  is retained. The optional-NULL probe was dropped: only one old store row moved.
  Latest completed WK remains **13,750 compiled / 2,255 admitted / 2,095
  closure-complete**. Active `191144` reports **13,758 compiled (+8)** with
  admission/closure pending and predates this rule; no full admission gain yet.

- Scalar-storage raw: `results/u-scalar-storage-20261008.tar.gz`; retained
  summary: `results/u-scalar-storage-20261008/summary.json`. Bounds and caller
  initialization stay stock obligations; pointer-bearing gaps, const/tags,
  float and bitfield storage remain excluded. Fill, transfer, coalesced,
  pointer-slot, self-link, record and seven caller controls pass; instructions
  and executable bytes stay unchanged. The diagnostic driver retains the
  source object's alignment. Current integration stock-loads and reproduces
  the result; initialization is tested, not scheduling or concurrency.

  Latest full WK `151701`: **13,750 compiled / 2,255 admitted / 2,095
  closure-complete** (net **−6 / +246 / +250**). It predates this padding rule.
  Its gains include all **50** prior scalar-writer candidates and all **five**
  scalar-union candidates; membership is measured, sole attribution is not.
  The next full watcher round is active; this step has no whole-image gain yet.

- Self-link raw: `results/u-self-records-20261008.tar.gz`; retained summary:
  `results/u-self-records-20261008/summary.json`. Six contracts/19 exclusions
  pass on both BTF and source layouts; existing writer and seven caller checks
  pass. Original stores and executable bytes stay intact. Foreign pointers,
  escapes, atomic pointer stores, padding, partial slots and annotated/const
  storage remain excluded. Observation compares within-record topology between
  independently owned guests, not relocated addresses. This tests RCU-list
  initialization, not callbacks, ownership transfer or concurrent RCU.

- Frame full A/B: `results/u-frame-address-20261008/compact-whole-comparison.json`,
  frozen inputs and completed `wk-20261008T152148Z` tables; compressed raw:
  `results/u-frame-address-20261008.tar.gz`. Same matching image,
  only the frame-binding plugin changes. **Compiled +98, admitted +0,
  closure-complete +0**; clearing code generation alone did not pass the later
  barriers: all 98 gains stop at unresolved extern bindings before their body
  is checked. The representative differential still passes, but the rule remains
  unaccepted by the full-image admission criterion.

- Zero-slot raw: `results/u-store-remaining-20261008.tar.gz`; retained summary:
  `results/u-store-remaining-20261008/summary.json`. Five contracts/15 exclusions,
  record/fill/transfer/adjacent and seven caller controls pass; instructions and
  executable bytes stay intact. Controls reproduced the old BTF path's const
  and tagged NULL-store acceptance; both now refuse a writable contract. Erasing
  address bits releases no reference and grants no pointer authority. The final
  current integration was stock-loaded and rerun; this tests initialization,
  not lock contention. Latest completed WK remains **13,756 compiled / 2,009
  admitted / 1,845 closure-complete**; active full rounds predate this rule.

- Transfer raw: `results/u-record-transfers-20261008.tar.gz`; retained summary:
  `results/u-record-transfers-20261008/summary.json`. Six contracts/ten exclusions,
  existing record/fill/adjacent controls and seven caller controls pass; source
  instructions and executable bytes remain unchanged. Each guest owns the
  original constant `tnum_unknown`; scalar test inputs select widths 1..4,
  without constraining the real body or verifier prototype. Current integration
  emits the identical stock-loaded object. Latest completed WK remains
  **13,756 compiled / 2,009 admitted / 1,845 closure-complete**; its active rounds
  predate this rule, so no full-image gain is claimed.

- Fixed-fill raw: `results/u-fixed-record-fills-20261008.tar.gz`; summary:
  `results/u-fixed-record-fills-20261008/summary.json`. Four accepted/eight refused
  controls retain instructions and executable bytes; record, adjacent-field and
  seven caller controls pass. The diagnostic owns source-initialized read-only
  scalar counter aggregates in each guest; no live-counter or concurrency claim.
  The baseline's raw store rejection and a test against concurrent bitfield edits
  remain in the archive; final controls use committed headers plus U's change.
  Latest completed WK remains **13,756 compiled / 2,009 admitted / 1,845
  closure-complete**; the active rounds predate this rule.

- Adjacent-field raw: `results/u-coalesced-contracts-20261008.tar.gz`; summary:
  `results/u-coalesced-contracts-20261008/summary.json`. Four contracts, eight
  exclusions, unchanged executable bytes, existing record/wide-integer controls
  and seven static caller controls pass. Committed compiler headers plus U's
  change isolate this measurement from concurrent bitfield edits. The old frozen
  linker predates caller non-null checks and failed that control; final KVM runs
  use the rebuilt linker. Bounds and initialization remain stock checks; byte
  coverage grants no pointer authority. Latest completed canonical WK remains
  **13,756 compiled / 2,009 admitted / 1,845 closure-complete**. The final isolated frame
  A/B is **14,310 → 14,408 compiled (+98)**, **2,016 → 2,016 admitted**,
  **1,857 → 1,857 closure-complete**; the earlier +99 was provisional.

- Coalesced-access raw: `results/u-coalesced-writes-20261008.tar.gz`; summary:
  `results/u-coalesced-writes-20261008/summary.json`. Twelve thousand two hundred
  eighty-eight host comparisons, six unchanged exclusions and existing wide-integer
  controls pass. Native `cpu_detect` comes from canonical IR; both guests own
  source-sized records, use CPU 0 and execute CPUID leaves 0/1. Outputs are constant
  on this CPU. No concurrency or boot claim. Failed table/name lookups remain in
  the archive. Latest canonical WK: **13,756 compiled / 2,009 admitted / 1,845
  closure-complete**; the active full rounds predate this rule. The isolated
  frame-address full comparison reports **compiled +98 / admitted +0 /
  closure-complete +0** on the same image.

- NULL-store raw: `results/u-null-record-writes-20261008.tar.gz`; summary:
  `results/u-null-record-writes-20261008/summary.json`. Twenty-six ABI controls
  and seven static caller controls pass; instructions and executable bytes
  stay identical. Partial/nonzero stores, atomic pointer stores and pointer
  unions remain excluded. Erasing address bits discharges no caller reference
  obligation. The constructor's four outputs are zero; this does not test
  contention. Its byte-memory ABI uses canonical source BTF and owned
  source-layout storage, without kernel pointer identity. The initial attempt
  mixed in the differential image's different waiter pointee graph and failed;
  those logs stay in the archive. No type-matching rule was relaxed.

- Numeric writer-read raw: `results/u-numeric-writer-reads-20261008.tar.gz`;
  retained summary: `results/u-numeric-writer-reads-20261008/summary.json`.
  Twenty-one ABI/layout controls and seven caller-contract controls pass.
  Source instructions and executable bytes are identical; current compiler
  integration also retains the stock-tested object's BTF. Complete non-atomic
  pointer slots may be discarded, tested against NULL or explicitly converted
  to numeric-only values. Pointer writes, dereferences, escapes, reconstructed
  addresses and union interpretations remain excluded. Caller bounds,
  initialized storage and non-nullness still apply; no trust or reference
  ownership is inferred. The differential observes 64 NULL and 4,032 non-NULL
  head representations and 25 final flag values. This tests the configured
  RCU leaf, not callback execution or concurrent RCU. Other attempted view
  extensions were dropped and their diagnostics are archived. Latest completed
  canonical WK remains **13,736 compiled / 1,759 admitted / 1,648 closure-complete**.

- Scalar-union raw: `results/u-scalar-union-writes-20261008.tar.gz`; summary:
  `results/u-scalar-union-writes-20261008/summary.json`. Sixteen ABI/layout controls
  pass with source instructions and executable bytes unchanged. The differential
  owns scalar configuration copies at canonical defaults (period 1,000,000,
  runtime 950,000); outputs are constant under that configuration. No reference
  ownership or active pointer-member assumption is invented. NULL-comparison
  and packed-write probes exposed no additional rows in this store cluster and
  were dropped. Initial harness failure and remaining 24 barriers are retained.

- Writer raw: `results/u-record-writes-20261008.tar.gz`; retained summary:
  `results/u-record-writes-20261008/summary.json`. Twelve layout/ABI controls and
  seven static caller-contract controls pass, including unoptimized debug
  parameters. Complete original object extent,
  initialized writable storage and non-nullness are caller preconditions;
  pointer fields, escapes, unknown offsets and NULL-sensitive views stay excluded.
  The pinned stock verifier admitted a literal NULL caller (**never executed**);
  the compiler now rejects it statically. Stock checks reject read-only and
  undersized objects. No kernel/verifier change, runtime check or LLVM nonnull
  inference. Unknown callers may fail compilation; next full WK must measure
  these regressions as well as gains. Latest completed WK remains
  **13,736 compiled / 1,759 admitted / 1,648 closure-complete**.

- Memory rule: [compiler](../../tools/componentizer/idioms/memory_loops.cpp),
  [host controls](../../tools/componentizer/idioms/test_memory_loops.py).
  Twenty shape controls and 33,922 host byte cases pass before/after/O2.
  Small constants, constant moves, volatile transfers and non-default-address-space moves retain their lowering.
  Raw: results/u-memory-late-20261007.tar.gz (commands, identities, both KVM logs,
  canonical load, exact core before/after, rejected first test-harness attempt).
  Move raw: results/u-memmove-20261007.tar.gz (whole-image pass, core before/after,
  host controls, native/BPF execution and fresh canonical admission).
  Constant-transfer raw: results/u-memory-constants-20261007.tar.gz (same-input
  before/after, whole-IR pass, host controls, separate KVM runs, canonical load).
  The first loader attempt overflowed its 4 MiB diagnostic buffer; a 32 MiB
  test-runner buffer admits identical bytecode, with verifier budgets unchanged.
  Transfer-family execution is private caller context; no allocator/printk execution
  claim. Dynamic pointer-order comparisons still need a stock-verifiable form.
- Bitmap raw: results/u-cttz-late-20261007.tar.gz;
  [compiler](../../tools/componentizer/whole_kernel/lower_cttz.cpp).
- Leading-count raw: results/u-ctlz-20261008.tar.gz; 16 shape controls and
  279,152 host value cases; zero-defined and zero-poison forms. No execution
  claim for the eight original bodies. The memory-cluster replay, recorded in
  results/u-memory-cluster-20261008.tar.gz, clears the first memory blocker in
  132/210 rows (five core functions), with no compilation regressions.
- Field table raw: results/u-field-write-table-20261007.tar.gz;
  [consuming API](../../tools/componentizer/idioms/field-write-table.md).
  Unioning linked functions' declarations would violate per-function write authority.
- LOCK raw: results/u-locked-effects-20261008.tar.gz;
  [effect lowering](../../tools/componentizer/idioms/x86_locked_effects.h),
  [controls](../../tools/componentizer/idioms/test_x86_locked_effects.py).
  Twenty shapes / eight exclusions / 2,002,000 host comparisons pass. One
  exact-width `atomicrmw volatile seq_cst` supplies both the memory effect and
  the wrapping result's flags; no racing reload. P owns MC decoding. Aligned
  32/64-bit accesses only; unsupported flags, subword, GS and unaligned forms
  remain explicit failures. The first KVM harness hit an unrelated array-bound
  rejection, retained in raw evidence; corrected input indexing passes. These
  are instruction-family executions, not executions of the three kernel bodies.
- The opcode cluster contains 130 `CTTZ_ZERO_UNDEF` rows covered by the landed
  late expansion, 149 `RETURNADDR`, nine `FRAMEADDR`, and one `CTLZ_ZERO_UNDEF`.
  Return/frame addresses need a compiled call-frame/code-address contract;
  replacing them with zero or native-caller helpers would change semantics.
  The ctlz/eight-failure work is finished at `061415c8`; no further replay work.
- Descriptor raw: results/u-kop-bindings-20261008.tar.gz; twelve real-BTF controls,
  ABI widths/pointer shape/arity checked before binding; the image table overrides
  stale numeric IDs. No native import registrations. Per-CPU pointer provenance
  is excluded. Rebuilt final compiler emits byte-identical tested objects.
- Per-CPU raw: results/u-percpu-effects-20261008.tar.gz; 77 LLVM/MC controls.
  [Storage and effects](../../tools/componentizer/idioms/percpu_effects.h),
  [whole-image identity analysis](../../tools/componentizer/idioms/percpu_sources.h).
  One initialized, aligned instance array per source object; configured CPU count
  from matching BTF or whole-image IR; CPU bound from stock helper 8. The proof
  survives cutting units. Ordinary/escaping template addresses and literal asm
  symbols remain unresolved. Pointer bytes, including `current_task`, gain no
  capability. Unlocked local RMW still needs a single-instruction KOperation:
  split accesses lose local interruption atomicity; LOCK adds remote atomicity.
  The family test does not execute whole kernel functions or prove kernel boot.
- CPU selection raw: results/u-percpu-selection-20261008.tar.gz. Whole-image
  analysis recognizes 41 objects (previously 28); aliases and pointer slots remain
  excluded. The original `arch_asym_cpu_priority` and `sched_set_itmt_core_prio`
  bodies come directly from canonical IR, with no source rewriting. CPU selection
  moves to their direct compiled callers; body prototypes retain the actual
  four-byte integer pointee. Source and call memory effects include argument
  accesses. Stock rejection of the unbounded caller establishes that the ABI
  does not hide an unchecked CPU index. Host controls cover escaping views,
  out-of-object offsets, non-selection CPU uses and address-taken callees.
  The test executes those accessors and GS observers, not scheduler placement
  or kernel boot. The first attempts retain their linker/debug-visibility failures.
- Local arithmetic summary: results/u-gs-local-20261008/summary.json;
  raw: results/u-gs-local-20261008.tar.gz; 230 LLVM/MC controls
  and 59 CPU-selection controls. `.lto_discard` and module `.export_symbol`
  records do not constitute executable template accesses; aliases and other
  literal relocations still exclude an object. Aligned 32/64-bit scalar storage
  only; CF, LOCK, pointer slots and unsupported operations remain unresolved.
  CPU pinning must span selection through the instruction; the differential
  uses fixed affinity. It tests the instruction family, not scheduling or boot.
  L1 commit `fe7f5b3a1` adds the two descriptors without changing the verifier.
  WK must use matching descriptor BTF and image: `.build/u-minimal-local-kernel`
  retains canonical NET=n / NR_CPUS=8 config; canonical IR is referenced directly.
  This minimal image admits the family; NET=n's upstream syscall test-run returns
  `-524`, so execution uses the NET=y image with its own descriptor bindings.
  The original image has only 24 descriptors and lowers zero local operations.
- Latest completed WK result, results/wk-20261008T042115Z: **13,268 compiled,
  1,475 own-body admitted and 1,417 closure-complete / 20,965**; delta
  +311/+31/+23 includes concurrent rules and measurement repairs. The paired
  scheduler rows show U's two new admissions; no claim that U explains the full
  delta. The arithmetic descriptors remain unmeasured in a full round: active
  canonical `055751` and matching-image `060838` include the arithmetic and
  lifetime rules, but predate the new XADD rule.
- WK matching-image selection landed with `af87884d`: an explicit
  `--kernel-build .build/u-minimal-local-kernel` selects both descriptor BTF and
  image, records their hashes and restores them on replay. Default rounds keep
  the canonical pin. [Six host controls](../wk-whole-kernel/test_image.py), 19
  existing batch controls and a real four-vCPU WK stock load pass (`rc=0`) on
  the updated minimal image. This is admission plumbing, not another compiler
  gain or execution claim. Raw: results/u-wk-image-20261008.tar.gz, including
  paired scheduler rows, exact image identities and KVM diagnostics.
- Native coexistence removal is complete; [inventory](../../docs/history/2026-10-06-transitional-removal.md).
  Earlier scoped closure results remain historical, outside the WK gradient.

- Stack rule raw: results/u-stack-20261008.tar.gz; same source unit and frozen
  WK plugins, except the lifetime rule. The source body has no allocas; the old
  lowering created 832 bytes for four call packets. The resulting BPF frame is 224 bytes. LLVM colors synchronous
  call lifetimes without per-CPU/global scratch or an increased stack budget.
  The SysV variadic frame and copies of its va_list cannot outlive the source
  invocation; pointer arguments still refer to their original objects. The
  existing ABI family control now varies scalar values and pointer pointees
  over four calls. Whole-image admission remains the acceptance measurement.

- XADD raw: results/u-local-xadd-20261008.tar.gz; summary:
  results/u-local-xadd-20261008/summary.json. **334 LLVM/MC controls** pass,
  including missing descriptors, alignment, LOCK, aliases and ordinary storage;
  final whole-module verification passes. The 13 sites include `exc_nmi`,
  `trace_call_bpf` and `__perf_event_overflow`. Old and updated words come from
  one unlocked instruction. No verifier or L1 changes; CPU pinning must span
  instance selection and operation. This tests the instruction family, not NMI
  execution or kernel boot. Interrupted matching round `060515` has no result;
  its raw output was archived and its unused build removed.

- Compact GP raw: results/u-varargs-gp-20261008.tar.gz; summary:
  results/u-varargs-gp-20261008/summary.json. GP offsets 0..47, overflow slots,
  fp_offset and the 24-byte list stay unchanged; unsupported FP, aggregate,
  foreign-ABI and escaping profiles retain their source form. Canonical `055751`
  compilation clears 413/430 old stack rows (concurrent changes); the remaining
  17 were replayed with its frozen plugins, changing only the save-area rule.
  Three emit and 14 still exceed the stock stack limit. Failed diagnostic
  attempts retain their missing-plugin and BTF-name mismatches. No verifier
  change, scratch storage or allocation helper. Matching round `060838` keeps
  all compiled rows and resumes with WK’s committed load-preparation repair;
  its successor includes the XADD and compact GP rules.

- Local CMPXCHG raw: results/u-local-cmp-20261008.tar.gz; summary:
  results/u-local-cmp-20261008/summary.json. L1 `7c59c5133`;
  **558 LLVM/MC controls** and
  100,000 LOCK host comparisons pass. C++ emits both instruction descriptors;
  their stock proofs check a write on both comparison outcomes. Ordinary
  unlocked sources no longer gain LOCK ordering. The final whole-module
  verification passes; the initial diagnostic exposed Linux's different
  memory-output position, which is now handled without function cases.
  Missing descriptors, unaligned operands, FS and pointer slots stay unresolved.
  CPU pinning must span instance selection through the operation; the family
  test uses fixed affinity and does not execute scheduling or prove kernel boot.
  The successor to matching round `060838` rebuilds its same NET=n variant
  before measuring the new descriptors; active image pins stay unchanged.

- Current-offset raw: results/u-cpu-offset-20261008.tar.gz; 84 LLVM/MC controls
  and 59 existing CPU-selection controls. RCU/context tracking, scheduler
  balancing and SMP call paths are among the 20 functions. Only bounded scalar
  template views share the existing GS/explicit storage; pointer slots, escaped
  addresses and unknown offset producers stay unresolved. CPU pinning remains
  required; the differential uses fixed affinity and does not run those core
  bodies. The next matching WK round consumes this rule with the queued rules.

- Local bitwise raw: results/u-local-bits-20261008.tar.gz; **536 LLVM/MC controls**,
  59 selection and 84 current-offset controls. Preemption, softirq, scheduler,
  RCU and printk sites are included. C++ emits eight opcode descriptors; stock
  proofs check the exact read/write spans, without LOCK or native storage.
  Flags, unknown aliases and pointer-valued CPU slots remain unresolved. CPU
  pinning spans selection through the instruction; the family test does not
  execute the 26 original core bodies. Latest completed WK remains
  **13,268 compiled / 1,475 admitted / 1,417 closure-complete**; this step has
  no measured admission delta yet. The indexed-view experiment was reverted
  because it moved no whole-image sites.

- Frame-address raw: `results/u-frame-address-20261008-pilot.tar.gz`; **104 LLVM/MC controls** (including transitive pure-call contracts). L1 `b2d4ace48` emits one MOV for each descriptor; unsigned proof results grant no pointer authority. Depths above zero, tail-call-reachable programs and exception callbacks remain unsupported. Code/stack addresses relocate: the differential compares identity and ordering, not numeric addresses across guests. The first load exposed a missing proof-service binding; the fixed registration passes. The final transitive-contract rule was rerun with the same 1,024 zero-mismatch pairs and scalar rejection; raw: `results/u-frame-address-20261008-chain.tar.gz`. Whole-image A/B orchestration and results: `results/u-frame-address-20261008/`. Latest canonical WK is **13,736 compiled / 1,759 admitted / 1,648 closure-complete**; this rule is still a candidate until the paired full-image admission delta is known.

  Both snapshot MOVs carry P's source-DF preservation fact. The regenerated differential object is byte-identical to the stock-loaded, executed chain pilot (`de8f112ffe30…`); final 104 controls pass. Raw: `results/u-frame-address-20261008-direction.tar.gz`.

- Pointer-exchange raw: `results/u-writer-next3-20261009.tar.gz`; summary:
  `results/u-writer-next3-20261009/summary.json`. Five lowered and nine excluded
  LLVM controls, existing pointer-storage and argument-packet regressions pass.
  The same execution object (`448fb15edcaa…`) passes the original canonical
  stock image and runs on the unchanged-checker NET=y variant. Native LLVM body
  diff is zero. The private constructor clears its wait tree before reading it;
  the tagged-owner branch and concurrent lock behavior are not claimed. The
  first NULL-input driver exposed BPF select masking of an address; explicit
  diagnostic input branches fix it, with raw failure retained. No product
  runtime guard, native binding or verifier change. Latest completed WK remains
  **13,423 compiled / 2,576 admitted / 2,392 closure-complete**; full acceptance
  awaits the next matching WK run.

- Numeric address raw: `results/u-address-writers-20261008.tar.gz`; summary:
  `results/u-address-writers-20261008/summary.json`. **Seven contracts / 14
  exclusions** pass against source and image layouts; atomic address stores
  remain excluded in LLVM. Original instructions and executable bytes stay
  unchanged. The initializer's same object (`ac80796669fd…`) is admitted on
  the original canonical stock image and executed on the unchanged-checker
  NET=y variant; canonical NET=n test-run returns **-524** after admission.
  Its three observations compare relocated identities, not raw addresses.
  This establishes private initialization, not tree traversal or ownership.
  Latest completed WK **13,758 compiled / 2,347 admitted / 2,194
  closure-complete** predates this rule; the full-run gain remains pending.

- User-address raw: `results/u-writer-next4-20261009.tar.gz`; summary:
  `results/u-writer-next4-20261009/summary.json`. Two lowered / 12 excluded
  controls check domain/type mismatch, const/owned slots, partial/unbounded
  access, dereference, escape and atomics; whole-image preparation retains the
  same logical contract. Final isolated source reproduces all 168 units and the
  executed object (`cc46834051be…`); native LLVM body diff is zero. No user-memory
  I/O or pointee authority is claimed. Latest complete WK is **13,585 compiled /
  2,600 admitted / 2,415 closure-complete** and predates this rule; active
  `wk-20261009T091650Z` supplies the next full-run measurement.

- Incoming read-copy raw: `results/u-writer-next5-20261009.tar.gz`; summary:
  `results/u-writer-next5-20261009/summary.json`. Three closed copies / 12
  exclusions; all 155 final isolated units reproduce the measured output.
  Native LLVM body diff is zero; exact object `406e5d869244…`. Output bounds
  remain stock checks, and saved bits acquire no ownership or writable
  pointee. Two latest writer units were unavailable in the retained archive
  (`bpf_live_stack_query_init`, `states_equal`); neither is counted.
  Active `wk-20261009T091650Z` predates this rule; its admission and closure
  counts are still pending. The next compiler snapshot supplies acceptance.

- Finite effect-loop raw: `results/u-writer-next6-20261009.tar.gz`; summary:
  `results/u-writer-next6-20261009/summary.json`. Host checks retain volatile
  event order and atomic updates; unknown bounds and early exits stay loops.
  Two empty-layout cases / eight exclusions / ten oversized spans pass.
  Native LLVM body diff is zero; exact executed object `897b9e3e11f2…`.
  Final isolated types reproduce execution IR byte for byte. This checks
  private initialization, not concurrent list use. Two unavailable writer
  units remain uncounted. Active WK predates this rule; full-run acceptance
  awaits its next compiler snapshot.

- Fixed incoming-view raw: `results/u-writer-next7-20261009.tar.gz`; summary:
  `results/u-writer-next7-20261009/summary.json`. Five closed copies / 19
  exclusions; final isolated source reproduces execution IR byte for byte.
  Native LLVM body diff is zero; exact object `57f11e15dfb8…`. Saved views
  grant no pointee or ownership authority; hash traversal, callback execution
  and concurrent tracing behavior are untested. Two unavailable writer units
  remain uncounted. Active WK predates this rule; full-run acceptance awaits
  its next compiler snapshot.

- Const incoming-view raw: `results/u-writer-next8-20261009.tar.gz`; summary:
  `results/u-writer-next8-20261009/summary.json`. Six closed copies / 21
  exclusions, including const-source writes and owned source members. Native
  LLVM body diff is zero; exact object `68e8d7d56fce…`. The private test copies
  parameters; dictionary-view dereference and decompression are untested.
  Two unavailable writer units remain uncounted; full WK acceptance is pending.
