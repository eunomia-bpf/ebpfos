# Whole-image type rules

Regression recovery below comes from WK's completed stock-KVM batches, read with
its per-function verdict parser. All four original V losses are independently
accepted again; seven repaired bodies are confirmed including later losses.
WK `181325` now reports +75 admitted bodies (82 gained, seven lost), with no
per-rule attribution. Four new V losses stop in drivers before body verification.
No separate image round ran.

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Checkpoint: packed-reader recheck candidate deferred while U tests the typed memory model; no compiler change shipped | 0 claimed; WK unchanged | Not run. Focused LLVM check only; raw candidate and core input in `results/v-packed-read-checkpoint-20261010.tar.gz` |
| Follow pointer and full-width address-word freezes through closed read graphs; preserve freezes, comparisons, branches and read exclusions | Pending WK. Core `perf_event_groups_first` emits four checked source reads through WK stages, completing the preceding prototype repair. Four repaired V regression drivers still compile | Existing volatile/barrier read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; NULL/live links covered. Both source functions and two readers independently accepted, 132 processed instructions under unchanged limits. Baseline rejects nullable memory. Five eligible graphs and six exclusions pass |
| Recover a promoted pointer's source identity through every real private caller, including another promoted formal; retain logical prototypes and executable values | Pending WK. Core `perf_event_groups_first`, from the 111 unknown-reference-size failures, emits a three-input BTF prototype with its actual `rb_node *` register and no removed cgroup input. Frozen-pointer reads are addressed by the rule above. Four repaired V regression drivers still compile | Existing read control after LLVM argument promotion: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words. Promoted leaf and three other globals independently accepted; 150 processed instructions under unchanged limits. Baseline rejects the removed opaque input. Eight exclusions cover missing/conflicting identities, public or escaping callers, cycles, unions, partial cells and annotations |
| Check dynamically indexed complete scalar cells in mapped source arrays through ordinary readers; retain indices, guards, widths and volatility, and leave bounded reads unchanged | Pending WK. Core `inactive_is_low`, from the 76 unbounded-memory failures, emits two checked counter reads through WK's stages without an added index restriction. Four repaired V regression drivers still compile | Existing global-array control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words and 4,096 distinct returned-value pairs. Root and two readers independently accepted; 1,054 processed instructions under unchanged limits. Baseline independently rejects the root's unbounded read; twelve exclusions cover source annotations, ambiguous/partial cells, atomics and unsupported indices |
| Describe complete integer-only records passed or returned in one LLVM register as scalar BTF; retain their logical source layouts for linking | Pending WK. Core `number` and `string` lose their unsupported `printf_spec` register descriptions through WK's stages, with executable instructions unchanged. Four repaired V regression drivers still compile | Existing argument control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences, including signed fields, nested records and record results. Both globals independently accepted; 79 processed instructions under unchanged limits. Baseline rejects the record result; source-layout mismatches, pointers, floating fields, padding, unions, bitfields and annotations remain excluded |
| Check decoded reads from complete integer fields independently of their other scalar consumers; preserve the field load, tag arithmetic and lookup calls | Pending WK. Core `get_work_pool` from the 113 scalar-memory failures emits BPF with its tag-decoded load checked. Four repaired V regression units still compile. The queued nullable-memory rules cover core `find_mergeable_anon_vma` and `ip6_compressed_string`; remaining core examples require writable pointer handling | Existing integer-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words, decoded reads, lookup paths and NULL inputs. Seven functions independently accepted; 447 processed instructions under unchanged limits. Three eligible graphs and nine exclusions pass; baseline rejects scalar memory |
| Carry closed read addresses through caller-owned scalar words before source offsets without a usable non-null fact; recheck prepared bodies and recognize existing five-argument readers | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `find_mergeable_anon_vma` emits BPF with the incoming address in a word slot and its same two checked source reads. All four repaired V regression units still compile | Existing forwarded-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words and NULL/live links. Five globals independently accepted, 132 processed instructions under unchanged limits. Guarded and explicitly non-null interfaces stay unchanged in focused checks; writers, escapes, atomics and annotated sources remain excluded |
| Lower closed memcpy source addresses through checked byte readers even when the source arguments fit registers; recheck copies reconstructed by optimization | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `ip6_compressed_string` emits BPF through WK stages with its 16-byte source copy replaced by a checked byte loop | Existing argument control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; fixed copies, lengths 0–7, NULL zero-length inputs and loaded pointer bits covered. Seven globals independently accepted, 525 processed instructions under unchanged limits. Writers, unknown calls and annotated source inputs remain excluded |
| Recognize loaded callback results as scalar address bits; retain the logical function signature for linking and check the closed read graph | Pending WK. Largest V cluster: 172 nullable-memory failures in `181325`. Core `wq_worker_last_func` compiles through WK stages with three checked reads instead of three raw pointer loads | Existing read control extended for callback results: 4,096 paired native/eBPF KVM cases, zero differences across six words, all eight selectors, NULL/loaded alternatives and input callback bits. Seven globals independently accepted, 217 processed instructions under unchanged limits; baseline rejects scalar memory. Invocation, unknown callees and annotated input contracts remain excluded |
| Define unused reader arguments as scalar zeros in LLVM; preserve the untrusted address, source widths, alignment and volatility | Pending WK next full run. Four newly unmeasured bodies compile: `rcu_normal_store`, `rcu_expedited_store`, `deferred_probe_timeout_setup`, `mount_param`. Their WK drivers carried an unrelated stack pointer into a reader at depth eight | Existing forwarded-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; five globals independently accepted, 111 processed instructions under unchanged limits. Real Linux parser passes the former driver failure and independently verifies its callers; `_parse_integer_limit` still exceeds the stock 8,193-jump limit, so no parser execution comparison is claimed |
| Recognize bounded indexed global address cells; check every possible source offset, retain the mapped cell load and check downstream reads | Pending WK. Whole-image LLVM verification adds 195 checked reads in 94 functions, including generated helpers, none lost. Core `bpf_ksym_find` compiles through frozen WK stages with three checked reads and its original root load, sequence reads and retry barrier | Existing global-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; both selected roots, NULL/live links and guards covered. Function and readers independently accepted, 433 processed instructions under unchanged limits; baseline rejects scalar memory access |
| Close numeric address observations stored into declared mutable integer/enum output slots; retain exact widths, offsets and stores, including the non-null output ABI after BTF recovery | Pending WK. Whole-image LLVM verification adds 17 checked reads across six functions and five address descriptions, none lost. `array_map_direct_value_addr` and `array_map_direct_value_meta` compile with two checked reads each; WK `151459` rejected nullable input reads. `parse_header` was already admitted | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences; 64-bit address identity, 32-bit offsets, unchanged error outputs and guards agree. Function and reader independently accepted, 267 processed instructions under unchanged limits; baseline rejects nullable input memory |
| Close loaded-address graphs across PHI/select choices; check every origin before copying bits into complete unowned slots | Pending WK. Whole-image LLVM verification adds six writer descriptions and seven checked reads, none lost. Core `hrtimer_update_next_event` gains a 640-byte writable requirement with both stores and executable sections unchanged; WK `151459` stopped at a store through its read-only untrusted record input. `rcu_segcblist_advance` was already admitted | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words; loaded/NULL choices, address identities and guards covered. Writer and reader independently accepted, 248 instructions under unchanged limits; baseline rejects nullable writer memory. Incoming/fabricated origins, writes through selected pointers, escapes, owned slots and atomic copies remain excluded |
| Treat const integer/enum union members as read aliases when a separate mutable numeric view covers the access; prove zero fills using complete pointer slots before overlapping short numeric views | Pending WK. Whole-image LLVM verification adds two writer descriptions, none lost: `inode_init_once` (504 bytes) and `vma_set_page_prot` (192 bytes). `inode_init_once` emits identical executable sections through WK stages; both previously rejected nullable memory | Existing output control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; zero fill, self-links, RCU NULL initialization, volatile writes, 32-bit atomic wraparound and guards covered. Writer independently accepted, 153 instructions under unchanged limits; baseline rejects nullable memory. Qualification/ownership, partial slots and nonzero pointer fills remain excluded |
| Keep read graphs closed across complete local pointer-slot copies; use exact stack/source layouts from declarations or whole-object assignment markers | Pending WK. Whole-image LLVM verification adds 85 checked reads in 29 functions, none lost; core `find_mergeable_anon_vma` emits BPF with two checked input reads and its original iterator/callee calls | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including NULL/live saved addresses. Caller, iterator reader and two memory readers independently accepted, 113 processed instructions under unchanged limits; baseline rejects nullable memory. Owned/RCU/const, partial/outside/dynamic/untyped slots and atomic graphs excluded; existing incoming-copy regressions pass |
| Retain a writable record contract when it saves an incoming read address and observes it through a compiled read-only callee; recheck bodies and preserve extracted read contracts | Pending WK. Whole-image LLVM verification adds one contract, none lost: `set_default_d_op`, 1,280 bytes. Its executable sections remain identical; WK `151459` rejects its nullable record access | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL/live inputs and saved-address identity covered. Writer, callee and reader independently accepted, 124 processed instructions under unchanged limits; baseline rejects nullable memory. Mutating/unknown callees, source annotations and partial/owned slots excluded; extraction and changed bodies checked |
| Recognize complete global pointer/address-word cells at fixed record and array offsets; retain cell loads, guards and ordering, and check downstream reads through ordinary readers | Pending WK. Whole-image LLVM verification adds 343 checked reads in 120 functions, with no lost read graphs. Core allocation routine `__absent_pages_in_range` emits BPF with four checked reads through `memblock.memory.regions` | Existing global-read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words. Three exports and two readers independently accepted, 477 processed instructions under the unchanged 1,000,000 limit; baseline rejects scalar memory access. Writes, escapes, annotated/atomic/partial cells, unions and dynamic cell offsets excluded |
| Carry numeric-only pointer inputs in address-word slots even for small signatures; retain hashes, comparisons and container offsets without granting a pointee | Pending WK. Whole-image preparation and LLVM verification pass; 303 additional argument profiles are compiler descriptions, not admissions. Core `__lookup_mnt` emits an address-word record through WK stages | 4,096 paired native/eBPF KVM cases, zero differences across six words. Hash and container observers independently accepted (307 instructions); previous compiler rejects nullable `container_of` arithmetic. Extracted interfaces and changed bodies checked; reads, writes, escapes and reconstructed index bases excluded |
| Preserve required memory null exclusion through constant byte offsets and pointer joins; retain actual object bounds | Two bodies restored in completed WK `181325` batches: `proc_pid_arch_status` and `seq_put_decimal_ull`. The latter's load still rejects separate callee `seq_put_decimal_ull_width` for nullable memory; mixed full-run delta +75; no per-rule attribution | Existing output control: 4,096 paired native/eBPF KVM cases, zero differences. Both globals independently accepted, 64 instructions under unchanged limits; old checker rejects `buffer + 8`. Stock KVM still rejects an out-of-object variant |
| Preserve decoded scalar atomic memory footprints through KOperation calls so writable argument analysis sees the original accesses | Four bodies restored in completed WK `181325` batches: `refcount_inc.3570` (four-byte contract), `ihold`, `iput_not_last` and `internal_container_klist_get` (504-byte contracts). Each load succeeds and independently accepts its named global; mixed full-run delta +75; no per-rule attribution | Original `refcount_inc.3570`: 4,096 paired cases, native canonical Linux and compiler-generated eBPF in separate KVM boots, zero differences across six words. All 128 edge selections cover zero, signed boundaries and saturation (512 saturated outputs). Independently accepted, 48 instructions under unchanged limits. Positive counters 1–256 also pass 4,096 pairs |
| Initialize literal undefined integer call operands after optimization, preserving defined arguments and prototypes | `free_area_init_core` body restored in completed WK `181325` batch; all three zone calls emit `r3 = 0`. Its load still rejects separate callee `init_currently_empty_zone` at a memory store without a terminating diagnostic; mixed full-run delta +75; no per-rule attribution | Existing output control in separate KVM boots: old ABI pass rejects `R3 is not a scalar`, repaired pass accepts with zero differences. Focused tests preserve pointers, defined integers, intrinsics, wide integers and host-target operands |
| Retain numeric length/count uses across real callees and extraction; check integer call results before treating pointer observations as numeric | Pending next WK full run. Whole-image preparation/LLVM verification passes; core `strstr` gains an untrusted needle input and one checked byte read (two total, no raw byte loads). Both versions emit BPF | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words, lengths 0–31 and equal/different buffers. Four globals independently accepted, 1,349 processed instructions under the unchanged 1,000,000 limit; baseline rejects the pointer result. Reconstruction, stores, unknown calls and integer memory indices stay excluded |
| Carry read-only input views through scalar-return callers as address words; follow pointer and decoded integer call results and check downstream reads | Pending next WK full run. Whole-image preparation adds 149 function profiles; core `kstrtoull`/`_kstrtoull` gain checked reads and retain source linking types. No isolated compilation gain | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words. Eleven globals independently accepted, 201 processed instructions under the unchanged 1,000,000 limit; baseline rejects a read through a scalar call result. Writes, escapes, atomics and unknown calls remain excluded |
| Retain bounded writer extents and return same-object cursors as scalar byte offsets; reconstruct the source view at calls | One confirmed newly admitted: `ip6_string` in WK `151459`, after rejection in `121314`. Both rules are present in the new compiler and absent in the old; isolated effect unavailable in the mixed +17 run. `put_dec_trunc8` and `put_dec_full8` still reject unbounded accesses | Existing bounded-writer and cursor-result controls: 8,192 paired native/eBPF KVM cases total, zero differences across six words. Writers independently accepted, 2,021/1,876 processed instructions under unchanged limits; old compilers reproduce nullable memory or pointer/scalar arithmetic failures |
| Check addresses calculated from ordinary source integer inputs; retain scalar interfaces, integer arithmetic, volatility and barriers | Pending WK full run containing this rule. Whole-image LLVM checks add 26 checked reads across 11 functions, nine with prior WK scalar-access rejections. Core `native_apic_mem_read` gains one checked read after assembly lowering and still compiles; these are lowering counts, not admissions | Existing read control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live states, all eight tags/elements, signed address words and 32-bit offsets. Six globals independently accepted; previous compiler rejects scalar memory access |
| Check reads through addresses stored in global integer words; retain cell loads, decoding and volatility | Pending next WK full run. Whole-image LLVM checks pass: 59 additional checked reads across 25 functions, including WK scalar-access rejection `early_ioremap_pmd` and six in core allocation function `krealloc_node_align_noprof`, which still hits an opcode failure; these are lowering counts, not admissions | Existing read control, compiled as separate units with shared source cells: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live states, all eight tags/elements. Five globals independently accepted; previous compiler rejects scalar memory access |
| Read pointer-derived integer indices through checked readers; carry incoming addresses in the existing argument record and retain source linking types | Pending next WK full run. Whole-image preparation adds four reader interfaces: `set_ps_flags`, `is_free_buddy_page`, `find_entry`, `find_subdir`; LLVM type/argument verification passes. The two core page functions gain checked reads; no isolated compilation gain | Existing read control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live inputs, backward offsets 0–3 and all eight elements. Four globals independently accepted; previous compiler rejects the negative offset |
| Carry incoming or mixed returned read views through caller-owned address words; check reads separately and retain source linking types | Pending next WK full run. Whole-image preparation describes 94 functions; LLVM type/argument verification passes. Core `strchr`, `strnchr` and `__next_zones_zonelist` gain checked reads and scalar result-compatible inputs; no isolated compilation gain | Existing read control, compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,496 NULL and 1,600 live results, all eight byte offsets. Eight globals independently accepted; previous compiler cannot pass the returned scalar into the next reader's pointer interface |
| Retain a writer's complete source extent when it also calls a closed reader through an exact record or const subobject view | Pending next WK full run. Whole-image LLVM verification adds 12 writer contracts, none lost; core `mark_ptr_or_null_reg` gains its 112-byte contract and passes the linked non-null call check that failed previously | Existing link control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and limits 0–3. Six globals independently accepted; previous compiler rejects nullable writable memory |
| Check closed scalar-only reads through ordinary readers; erase native record identity only from the physical read interface, retaining source linking types | Pending next WK full run. Whole-image LLVM verification adds 4,968 checked reads; core `ip6_string` gains three while retaining stores, masks, shifts and joins | Existing read control: 4,096 paired native/eBPF KVM cases, zero differences across six words; volatile 8/16/32/64-bit fields, union-byte selection, signed bitfields and NULL-preserving forwarding. Eight globals independently accepted |
| Retain exact source records on extracted writer declarations; forward complete matching subobjects and check reads through compiled scalar address results | Pending next WK full run. Whole-image LLVM verification adds 885 checked reads; core `xas_find_conflict` and `xas_find` gain 56-byte state contracts and nine/eight checked reads, preserving stores, masks, joins and volatility | Existing link control, compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and limits 0–3. Five globals independently accepted; previous compiler fails the required non-null call contract |
| Save loaded or decoded read cursors in complete unowned source slots; check origins and every downstream read separately | Pending next WK full run. Whole-image LLVM verification adds 100 checked reads; core `xas_find_marked` gains its 56-byte writer contract and 15 checked reads, retaining 11 stores, masks, joins and four volatile reads | Existing link control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, NULL/live cursors and iteration limits 0–3. Cursor, address reader and both word readers independently accepted; previous compiler rejects nullable memory |
| Retain complete read graphs and source prototypes on extracted callee declarations; recheck real bodies and remove stale profiles | Pending next WK full run. Whole-image LLVM verification passes; no isolated compilation gain in the three core diagnostics | Existing forwarded-link control compiled as separate units: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL/live links, scalar-only forwarding and a non-first pointer input. Both callers, callee and readers independently accepted; previous compiler rejects nullable memory |
| Follow full-width AND/OR/XOR address decoding in closed read graphs; retain masks and keys, check each dereference in ordinary readers | Pending next WK full run. Whole-image LLVM verification adds 17 checked reads, including ten in core `lookup_address_in_pgd_attr`; its masks, branches, stores and output contracts are unchanged | Existing encoded-address control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all eight tags, high-bit restoration, XOR keys and 2,048 zero sentinels. Both decoders and readers independently accepted; previous compiler rejects scalar memory |
| Include returned loaded address bits in closed read graphs and writer-slot observations; keep the existing scalar result ABI and source result types | Pending next WK full run. Whole-image LLVM verification passes; core `xas_start` gains its 56-byte writer contract and six checked reads, retaining all three stores | Existing volatile-link control: 4,096 paired native/eBPF KVM cases, zero differences across six words; NULL, live-address and encoded-error results. Root and reader independently accepted. Previous compiler rejects nullable memory; a separate returned-pointee write remains rejected as scalar memory |
| Expand selected read-only `memcpy` sources into byte loads before extraction; carry their addresses in argument slots and check the loads in ordinary readers | Pending next WK full run. Whole-image LLVM verification passes; `vfs_path_parent_lookup` now emits BPF. Devres tracepoints pass the argument ABI, then fail assembly/opcode 22 | Existing ABI control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including lengths 0–7, NULL inputs and aliased output scalars. Root, forwarding function and readers independently accepted; previous compiler fails stack arguments and `memcpy` codegen |
| Accept the retained read-graph attribute during address argument conversion; recheck available definitions | Pending next WK full run. Prepared address count remains 70; no isolated core compilation gain. `__ftrace_set_clr_event_nolock` compiles in both versions; its locking wrapper still fails x86 assembly lowering | Existing forwarded-copy control: 4,096 paired native/eBPF KVM cases, zero differences across six words; copying, NULL inputs and output aliases covered. Root and forwarding global independently accepted. Previous compiler fails stack arguments; changed writers, atomic reads, unknown calls and graph values remain excluded |
| Recover promoted pointer types through local/inlined pointer values, nested field loads, uniform source arrays and agreeing merges | Pending next WK full run. Whole-image LLVM verification passes; 11 additional source prototypes (16 pointer values), no lost prototypes. Core `invoke_bpf_prog` now emits BPF; previous compiler fails stack arguments | Existing promoted-argument control: 4,096 paired native/eBPF KVM cases, zero differences; both link selections and NULL/live payloads. Named global independently accepted. Conflicting source types, unknown merges and partial-element strides remain rejected |
| Bind known NULL pointer inputs at ordinary direct calls that still exceed four memory registers; compile the real specialized body with its remaining source types | Pending next WK full run. Whole-image preparation creates 33 bodies and passes LLVM verification; these are not admissions. Core `proc_dointvec` and `btf_resolve_size` now emit BPF through WK stages; tracepoint callers still fail the return-address opcode | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; conditional volatile writes and aliases covered. Specialized global independently accepted. Old per-function caller fails argument count; dynamic bindings, musttail and source-type mismatches remain protected |
| Close read-only argument graphs through ordinary callees, including non-first inputs and copies of loaded addresses into complete unowned slots; retain the read profile before extraction | Pending next WK full run. Largest active V compile cluster: 161 argument ABI failures. Preparation describes 14 additional address arguments and passes whole-image LLVM verification; `bpf_get_uprobe_info` emits BPF, while `arch_prepare_bpf_trampoline` still fails an inner callee ABI | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; all 16 NULL/link/output-alias combinations covered. Root and reader independently accepted. Previous compiler fails stack arguments; changed writer bodies and mismatched source records remain rejected |
| Keep caller-owned source return views on the caller debug frame after ordinary inlining | Pending next WK full run. WK `035116` reports 126 carrier failures, including 70 previously compiled functions; whole-image LLVM verification now passes and `console_on_rootfs` emits BPF through WK stages | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences; 2,048 NULL and 2,048 encoded errors. Named global independently accepted; old pass reproduces the debug-scope error; executable IR unchanged |
| Recover promoted pointer parameters from exact source field loads at every direct caller; retain the original logical prototype before extraction | Pending next WK full run. Preparation projects 25 pointer values in 15 functions and passes whole-image LLVM verification; these are not admissions. Core `check_reg_type` and `__process_kf_arg_ptr_to_graph_root` now emit BPF through WK's compiler stages | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL/live and direct/record-caller cases each. Promoted function, callers and readers independently accepted. Previous compiler fails stack arguments; incompatible pointer-field targets still fail linking |
| Make LLVM by-value record copies explicit in private callee storage; retain complete source prototypes before extraction | Pending next WK full run. Whole-image LLVM verification passes; six lowered arguments are not admissions. Core `arg_track_join` loses its stack-argument failure but still fails aggregate-return codegen | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words, including an aliased output, private volatile writes and initialized padding. Root and reader independently accepted; previous compiler fails the by-value ABI; incompatible source members still fail linking |
| Pack inputs of pointer-returning functions; describe the physical return register as integer bits and retain the source pointer prototype for linking | Pending next WK full run. Core `mempool_create_node_noprof` now emits BPF through WK's compiler stages. Whole-image LLVM verification passes; 35 additional packed functions are not admissions | 4,096 paired native/eBPF KVM cases, zero differences across six words: 1,300 NULL and 2,796 encoded errors. Named global independently accepted. Previous compiler fails stack arguments or the stock pointer-return prototype check; source return-record mismatches still fail linking |
| Put converted address words in caller-owned argument slots, including numeric observations; allow fewer register arguments. Follow closed read chains and ignored forwarding, retaining source linking types | Pending next WK full run. Core `__bpf_trace_devres` emits one pointer, one scalar and a 32-byte record; whole-image lowering passes LLVM verification. WK's active earlier snapshot has +33 compilation gains from argument ABI, admission pending | 4,096 paired native/eBPF KVM cases with real pointer inputs, zero differences across six words; 2,048 NULL/live each. Named global independently accepted. Previous compiler rejects the real-pointer caller with `R2 is not a scalar`; limits unchanged |
| Give optimized unused/read-only arguments their actual access profile ahead of retained writer requirements; preserve logical source types when erasing pointees | Pending next WK full run; core `mm_free_global_asid` no longer describes `void *` as a non-null writable object. Source instructions unchanged; WK's latest table still reports its old prototype failure | Existing record control: 4,096 paired native/eBPF KVM cases, zero differences across six words. Stores disappear through ordinary optimization; unused and read-only globals independently accepted. Previous compiler fails its non-null call requirement |
| Carry excess closed read-only addresses in the caller-owned argument record, retaining four pointer registers; check the source scalar loads in ordinary global readers and retain logical linking types | Pending next WK full run; five address slots in four canonical functions described, not admissions. `ZSTD_buildFSETable_body_bmi2` now emits BPF through WK's compiler stages; whole-image LLVM verification passes | Existing argument control extended with five volatile inputs: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live addresses. Root and reader independently accepted, limits unchanged. Previous compiler reproduces stack-argument failure; typed linker rejects different source records |
| Describe by-value records split into exact LLVM pointer/scalar fields before extraction and ordinary argument packing; retain logical source layouts | Pending next WK full run; original `__copy_xstate_to_uabi_buf` now emits BPF through WK's compiler stages. Eight source prototypes projected, not admissions; whole-image LLVM verification passes | Generic split-record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 NULL and 2,048 live field values. Global independently accepted; previous compiler reproduces stack-argument failure; linker rejects a different record layout |
| Replace wholly unused excess pointer inputs with zero scalar arguments before packing; retain logical source types, caller operand effects and musttail prototypes | Pending next WK full run; `ftrace_cpudump_callback` and `irq_domain_xlate_onecell` now emit BPF through WK's compiler stages. Preparation retains native executable bytes | Existing argument control: 4,096 paired native/eBPF KVM cases, zero differences across six words; global independently accepted. Previous compiler reproduces stack-argument failures; linker still rejects different source pointer records for ignored arguments |
| Pass numeric-only excess pointer arguments as their scalar address values; retain source pointer types across extracted declarations and ordinary scalar packing | Pending next WK full run; core `__bpf_trace_devres` now emits BPF with one original pointer, three scalar registers and two scalar slots. Preparation retains its native executable bytes | Existing address-argument control: 4,096 paired native/eBPF KVM cases, zero differences; global independently accepted. Previous compiler reproduces stack-argument codegen failure; linker still rejects different source pointer records |
| Describe private LTO argument promotion/removal before whole-image extraction exports each body; retain source-sized scalar types and existing pointer identities | Pending next WK full run; core `__perf_tp_event_target_task` now emits BPF with four pointer registers and two scalar slots. Preparation leaves its executable instructions and physical source signature unchanged | Existing promoted-argument control: 4,096 paired native/eBPF KVM cases, zero differences; promoted global independently accepted. Unprepared control reproduces the stack-argument codegen failure |
| Describe source enclosing-record suffixes as required writable bytes; retain scalar accesses and check nested reads through word readers. Size WK test inputs from the compiled contract | Pending next WK full run; core `min_vruntime_cb_rotate` gains two 240-byte suffixes, preserves all ten store operations and its source signature. WK `191144` still rejects its old 24-byte member view | Existing enclosing-record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 each writing/inactive and NULL/live child paths. Global independently accepted; previous compiler reproduces nullable-memory rejection |
| Infer generic memory contracts from source arguments and access graphs when LLVM symbols differ from debug names; keep native BTF matching on the actual symbol | Pending next WK full run; core `btf_id_cmp_func.10397` gains two read-only untrusted arguments with identical executable bytes and source signature. WK `151701` stops at its unknown pointee size | Existing read-only control with a renamed LLVM symbol: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 each NULL/live paths, all eight byte-window offsets. Global independently accepted; previous compiler reproduces the unknown-size rejection |
| Describe union intervals that are mutable scalar storage in every alternative; preserve all accesses and ordering | Pending next WK full run; core `noop_dirty_folio` gains its writable record contract with identical executable bytes and source signature. WK `151701` rejects its nullable access at instruction 7 | Existing union/atomic control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,920 atomic sets, 2,176 already-dirty paths, guard and pointer words unchanged. Global independently accepted; previous compiler reproduces nullable-memory rejection |
| Keep bounded scalar-record writer contracts while outlining closed nested pointer reads | Pending next WK full run; core `vfs_setpos` keeps its source signature, gains its 168-byte writer contract and emits BPF through WK's normal compiler stages. WK `151701` rejects its nullable access at instruction 13 | Existing mixed record control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,760 writes, 2,336 unchanged paths, 2,048 each NULL/live links. Writer and both readers independently accepted; previous compiler reproduces nullable-memory rejection |
| Describe closed copies of loaded address representations through complete unowned output slots; retain output requirements across checked integer reads | Pending next WK full run; core `in_task_stack` gains its checked input reader and non-null output-record contract, preserving its source signature, comparisons and stores | Existing address-range control: 4,096 paired native/eBPF KVM cases, zero differences across six words; 1,512 inside, 2,584 outside, 64 wrapped ends. Root and integer reader independently accepted; previous compiler reproduces nullable-memory rejection |
| Preserve required writable extents through extracted callee declarations; require complete mutable scalar coverage | One confirmed newly admitted: `__file_ref_put` in WK `191144`; isolated rule total unavailable in the mixed +92 run. Core writer bytes and source signature are unchanged | Existing writer control compiled with separate caller types: 4,096 paired native/eBPF KVM cases, zero differences across six words; 2,048 writing paths, 2,048 inactive paths, 320 wrapping updates. Named global independently accepted; previous compiler cannot prove the required non-null call argument |
| Recognize BPF comparison intrinsics in closed numeric-use graphs; retain predicates, operands and branches | Pending next WK full run; prepared core `folio_pte_batch` gains its read-only folio contract with identical executable bytes and source signature | Generic comparison/read control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 3,968 greater and 128 less-or-equal cases. Independent global accepted; previous compiler rejects nullable arithmetic |
| Include bounded masked/guarded GEP intervals in scalar-buffer and record writer contracts; preserve accesses and atomic ordering | Pending next WK full run; six canonical parameters gain descriptions, including `find_get_entries`, `find_lock_entries` and `__e820__range_add`. WK `151701` still stops these core bodies at assembly or printk dependencies | Generic indexed-writer control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 1,024 per index, 644 ordinary and 416 atomic wrapping updates. All three writers independently accepted; previous compiler rejects nullable arithmetic |
| Include fixed memcpy/memmove/memset intervals in scalar/void output-buffer contracts; retain overlap and source types | Pending next WK full run; original `hchacha_block_generic` gains a 32-byte output contract with identical executable sections | Generic fixed-buffer control: 4,096 paired cases in separate native/eBPF KVM boots, zero differences across six words; 1,024 cases each unchanged, overlapping move, fill and move-then-fill. Independently accepted; previous compiler rejects nullable memory |
| Describe complete source pointer slots for NULL writes, zero fills and numeric observations; retain qualifiers and source types | One confirmed newly admitted: `arch_uprobe_init_state` in WK `191144`; isolated rule total unavailable in the mixed +92 run | Original `arch_uprobe_init_state` and `mutex_init_generic`: 8,192 paired KVM cases, zero differences; both independently accepted. Previous compiler reproduces the arch routine's nullable-store rejection with identical executable bytes |
| Carry complete writable record contracts through closed scalar-member calls; preserve non-null member addresses at calls | Pending next WK full run; seven source parameters gain the writer profile. Core `event_trigger_parse_num` has identical code with a writable output-record contract; its previous WK check stops at a callee prototype | Generic record/scalar-call control: 4,096 paired KVM cases, zero differences across six words; 2,048 writing and 2,048 unchanged paths, 320 wrapping updates. Wrapper independently accepted; previous compiler refuses its missing non-null contract |
| Describe integer bitfield storage units as required writable bytes; retain masks, access widths and source layouts | One confirmed newly admitted: `ptrace_fill_bp_fields` in WK `191144`; isolated rule total unavailable in the mixed +92 run. Its executable code is unchanged | Generic bitfield-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 conditional writes and 2,048 unchanged high-field paths. Previous compiler rejects nullable storage |
| Describe fixed scalar/void output buffers by their required writable byte extent; retain source pointer types and instructions | Pending next WK full run; +10 parameter descriptions, not admissions. Core `get_avenrun` keeps identical code with a 24-byte output contract | Generic array-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 conditional writes and 2,048 unchanged paths. Previous compiler rejects nullable output memory |
| Preserve scalar-record write contracts through closed calls and whole-image extraction; keep source record identity, offsets and calls | Pending next WK full run; +8 parameter descriptions, not admissions. WK currently rejects `radix_tree_iter_tag_clear` for nullable memory; core accounting/signal targets remain compilation-blocked | Generic record-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 write and 2,048 unchanged paths, including 320 wrapping additions. Both record globals independently accepted; previous compiler refuses the wrapper’s missing non-null contract |
| Describe writable scalar fields from complete source record layouts; retain instructions and require non-null incoming objects | Pending next WK full run; +53 parameter descriptions, not admissions | Original core `__setparam_fair`: 4,096 paired KVM cases, zero differences across five fields and the return; both clamp limits, 960 interior values and 32 default-runtime cases. Previous compiler rejects nullable output memory with identical executable instructions |
| Preserve complete scalar-output contracts through closed writer calls and whole-image extraction; keep the calls and require non-null incoming objects | Pending WK's next full run; canonical LLVM analysis adds 110 parameter descriptions, not admissions | Generic scalar-output control: 4,096 paired KVM cases, zero differences across six words; 2,048 writes and 2,048 unchanged-output paths. Previous compiler refuses the wrapper's missing non-null contract |
| Retain numeric address observations and existing read-only/no-capture call contracts when describing read-only arguments | Pending WK's next full run; canonical LLVM verification adds 189 parameter descriptions, not admissions | Generic incomplete-record/field control: 4,096 paired KVM cases, zero differences across six words; live, NULL and encoded error pointers covered. Previous compiler rejects the incomplete pointee size |
| Describe bounded integer atomic writers as complete writable objects; keep atomic operations and ordering | Pending WK's next full run; both original global-lock routines emit BPF with four-byte contracts and unchanged code | Generic scalar-output control: 8,192 paired KVM cases, zero differences across six words; 4,096 atomic cases include 2,048 successful and 2,048 failed compare-exchanges and 1,065 wrapping additions. Previous compiler rejects nullable atomic memory |
| Describe conditional integer/enum outputs as complete writable objects; require non-null incoming objects even on nonwriting paths | Pending WK's next full run; canonical LLVM verification adds 207 parameter descriptions, not admissions | Generic scalar-output control: 4,096 paired KVM cases, zero differences across six result/state words; 2,048 writes and 2,048 unchanged-output returns. Three globals independently accepted; previous compiler rejects nullable output memory |
| Follow closed read graphs through encoded integer fields, low-tag masks and source address discriminators | Pending WK's next full run; whole-image LLVM verification outlines 4,123 reads versus 4,093, not admissions | Generic encoded-word/offset control: 4,096 paired KVM cases, zero stored-result differences; all seven readers independently accepted. Covers all eight tags, live bases, NULL sentinels and tagged/untagged tail addresses; previous compiler rejects nullable memory |
| Describe always-written integer/enum output pointees as complete writable memory; check non-null objects at incoming calls | Pending WK's next full run; whole-image LLVM verification adds 91 argument descriptions, not admissions | Generic 32/64-bit output and volatile update control: 4,096 paired cases in separate native/eBPF KVM boots, zero stored-result differences; both globals independently accepted. Previous compiler rejects nullable output memory |
| Full x86 barriers to system SC fences; late BPF exchange uses initialized stack storage | Not isolated in the mixed WK delta | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or state differences |
| Default ELF visibility for global BPF exports preserves independent prototype checking | Not isolated in the mixed WK delta; `siginfo_layout` and `__printk_cpu_sync_put` independently admitted | Original core `siginfo_layout`: 4,096 paired cases, zero differences, eleven results |
| Carry extra integer arguments in a caller-owned array; retain logical scalar types for linking | Not isolated in the mixed WK delta | Generic seven-argument ABI control: 4,096 paired cases, zero differences; independently accepted global |
| Stock zero-extent read-only contract for unobserved void/primitive pointer arguments; NULL for unobserved direct-call operands | `__bpf_prog_ret1` newly independently admitted; isolated total unavailable | Original `__bpf_prog_ret1`: 4,096 paired cases, zero differences; independently accepted global |
| Keep up to four pointer arguments in registers for wide signatures; carry only integers in the array | Not isolated in the mixed WK delta | Generic nine-argument ABI control: 4,096 paired cases, zero differences, 3,076 results; independently accepted global |
| Select small immutable data-table contents directly; preserve actual pointer roots, modular GEP indices and dominating source index tests | Pending next WK full comparison; LLVM verification across the image passed (348 functions transformed, not an admission count) | Original `intel_pmu_event_map`: 4,096 paired cases, zero differences, nine results. Generic pointer-table control: 4,096 paired cases, zero differences, three results. Both independently accepted globals |
| Complete empty forward enum descriptions from one unannotated matching-image definition, including enum64 | Pending next WK full comparison; whole-image LLVM verification passed (four descriptions completed, not an admission count) | Generic nested-enum control: 4,096 paired KVM cases, zero differences, 1,236 results; independently accepted global |
| Project private prototypes after LLVM argument promotion/deletion before lowering wide signatures; retain fixed allocas in the new entry block | Pending next WK full comparison; whole-image LLVM verification passed (15 prototypes projected, not an admission count) | Generic promoted/deleted-argument control: 4,096 paired KVM cases, zero differences, 3,460 results; independently accepted global |
| Lower native SysV integer/pointer varargs to caller-owned GP/overflow storage; keep copied list offsets as separate scalar fields | `sscanf` newly independently admitted in WK `042115`; isolated total unavailable, its closure rejects at `vsscanf` | Generic native-ABI control: 4,096 paired KVM cases, zero differences, 3,968 results; independently accepted global. Covers signed integers, pointer dereference/equality, GP-to-overflow transition, observed GP offset, repeated start and copy |
| Pack valid direct-only targets independently of unrelated unrecoverable prototypes with the same LLVM shape; keep indirect groups consistent | Pending WK's next full run; whole-image LLVM verification packs 571 functions versus 568, not admission counts | C-derived ABI collision control: 4,096 paired KVM cases, zero differences, 4,086 results; independently accepted global. The old compiler leaves the unchanged C body unable to codegen when the unrelated declaration is present |
| Describe one-field integer records with their actual integer register BTF; retain original record layout for linking | Pending WK's next full run; whole-image LLVM verification corrected 128 descriptions in 101 functions, not admission counts | Original `pgprot2cachemode`: 4,096 paired KVM cases, zero differences, three results; independently accepted global |
| Resolve native types and stock argument contracts by executable symbol after debug-name changes; retain layout checks | Pending WK's next full run; full-image LLVM recovery retains 6,080 parameter contracts, not admissions | Original `__bpf_prog_ret1` with a renamed debug scope: 4,096 paired KVM cases, zero differences; independently accepted global |
| Emit zero-extent BTF for unobserved record/function pointers; preserve source types for linking | Pending WK's next full run; whole-image LLVM verification changes 2,418 argument descriptions in 1,978 exported bodies, not admissions | Original core `alloc_rt_sched_group`: 4,096 paired KVM cases, zero differences; independently accepted global. This configuration returns one |
| Infer non-null inputs from every direct caller of original private functions; carry complete generic memory contracts into stock BTF | Pending next WK full run; whole-image LLVM inference establishes 746 formal contracts, not admissions | Generic caller-owned record read/write control with Linux null-pointer semantics: 4,096 separate native/eBPF KVM cases, zero return or stored-field differences; independently accepted global |
| Lower 128-bit products and variable shifts into 64-bit limbs after optimization; retain carries and both result words | Pending WK's next full run; original core `delta_to_ns_safe` now emits BPF | Generic timekeeping-expression and full-width product control: separate native/eBPF KVM boots, 4,096 carry cases, zero differences; independently accepted `v_wide_high` |
| Describe read-only, non-escaping primitive/void inputs with stock untrusted memory; retain observed addresses and NULL checks | Pending WK's next full run; original `printk_parse_prefix` input contract corrected without instruction changes | Generic byte-window/void-read control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-value differences; both globals independently accepted |
| Describe read-only scalar field accesses through records/unions as generic fault-safe memory when no native contract matches; retain source types for linking | Pending WK's next full run; original core `task_prio` contract corrected without instruction changes | Generic record/union/bitfield control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-value differences; both globals independently accepted. Previous compiler rejects nullable pointer arithmetic |
| Prove read-only scalar memory from derived-address uses when volatile loads prevent LLVM attribute inference; preserve the loads | Pending WK's next full run | Original core `sched_task_on_rq`: 4,096 paired cases in separate native/eBPF KVM boots, zero differences, both results exercised; independently accepted global. Previous compiler rejects nullable memory |
| Outline read-only pointer-chain loads into ordinary global BPF functions with stock untrusted-memory arguments; return loaded bits as integers | `srcu_batches_completed` admitted in WK `060838`; comparable total unavailable (different L1 guest image) | Original core `srcu_batches_completed`: 4,096 paired cases in separate native/eBPF KVM boots, zero differences; root and both generated readers independently accepted. Previous compiler rejects nullable memory |
| Establish read-only pointer-chain contracts from address uses when volatile loads prevent LLVM attributes; preserve barriers | Pending WK's next full run | Generic volatile-link/full-barrier control: 4,096 paired cases in separate native/eBPF KVM boots, zero stored-result differences; both readers independently accepted. Previous compiler rejects nullable memory |
| Give equality-only incomplete-record and callback arguments zero-extent stock BTF; preserve address values and source types | Pending WK's next full run | Generic address-identity control: 4,096 cases in separate native/eBPF KVM boots, zero differences; both comparison globals independently accepted. Previous compiler rejects the unknown pointee size |
| Outline closed read graphs through pointers loaded from source globals; retain the global cell loads, guards and ordering | Pending WK's next full run | Generic global-table/nested-chain control: 4,096 cases in separate native/eBPF KVM boots, zero stored-result differences; both globals independently accepted. Previous compiler rejects a scalar memory access |
| Carry dominating NULL guards at every direct call into private input contracts; preserve the caller branches | Pending WK's next full run | Generic guarded read/write control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-field differences; update and caller independently accepted. Previous rule rejects nullable memory |
| Outline closed read graphs from void, indirect and array inputs; describe read-only indirect/array arguments as zero-extent memory | Pending WK's next full run | Generic volatile/indirect/indexed-array control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-result differences; all three readers independently accepted. Previous compiler rejects the unknown BTF pointee size |
| Check read-only enclosing-record views beyond the declared member through ordinary global readers; retain source address choices and linking types | Pending WK's next full run | Original core `ns_cmp`: 4,096 cases in separate native/eBPF KVM boots, zero differences; all three results exercised; root and reader independently accepted. Previous compiler rejects the negative member access |
| Read pointer fields used only as boxed integers through checked integer readers; retain source casts, masks and volatility | Pending WK's next full run | Original core `mp_irqdomain_ioapic_idx`: 4,096 cases in separate native/eBPF KVM boots, zero differences, 60 results; root and reader independently accepted. Previous compiler reproduces WK's non-scalar return rejection |
| Follow closed 64-bit integer address round trips, offsets and joins to checked reads | Pending WK's next full run | Generic offset/volatile-loop control: 4,096 cases in separate native/eBPF KVM boots, zero return or stored-result differences; all four readers independently accepted. Previous compiler rejects nullable memory |

Local-slot raw: `results/v-pointer-joins-20261009.tar.gz` (whole-image comparison,
core input/lowering, slot and incoming-copy tests, exact compiler sources/binaries,
separate KVM logs/comparison and baseline rejection). Types built from clean
`da5d495e` plus this rule; other stages frozen from WK `181325`. Image #108 is
referenced in place. The initial control lacked assignment-marker support and
rejected; only the final comparison executed 4,096 pairs. WK's active compiler
includes regression repairs `a03e02b1`/`480d7d97`; their admission recovery is pending.

Saved-read call raw: `results/v-saved-read-calls-20261009.tar.gz` (whole-image
writer comparison, core before/after objects and exact stages, source/callee
exclusion tests, separate KVM logs/comparison, baseline rejection and initial
name-query failure). Types and preparation built from clean `f4c71ab5` plus this
rule; other stages frozen from WK `181325`. Image #108 is referenced in place.
WK admission and regression recovery remain pending its next full run.

WK delta raw: `results/v-wk-delta-151459-20261009.tar.gz` (selected before/after
per-function records, frozen compiler identities, named delta and existing
differential comparisons). The two new admission losses stop before body
verification at non-null call checking; repair `480d7d97` predates this report
but follows frozen compiler `3bab68bc`. The earlier atomic/scalar regression
repair `a03e02b1` is also absent from that compiler. Recovery awaits WK.

Global-record raw: `results/v-global-record-addresses-20261009.tar.gz` (whole-image
read comparison, core before/after lowering, source-cell/extraction tests, exact
compiler binaries/snapshots, baseline rejection and separate KVM logs/comparison).
Types built from clean `4e3a2f29` plus this rule; WK `151459` stages with previously
committed `480d7d97`/`b6645c3e` subprogram/packet binaries. Runtime image #108, SHA
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Initial target-triple and verifier-name harness failures are retained and explained;
only the final comparison executed 4,096 pairs. WK admission/recovery pending.

Cursor-result raw: `results/v-cursor-offset-results-20261009.tar.gz`
(`core-summary.json`, whole-image LLVM logs, cursor/extraction/linking regressions,
`differential-final-after/`, earlier KVM failures, source/compiler snapshots).
Compiler base `66db43fe` plus this rule; other stages frozen from WK `091650`.
Core execution and WK admission delta are unmeasured. No separate whole-image
load loop ran; canonical files are referenced only.

Bounded-writer raw: `results/v-bounded-writer-loops-20261009.tar.gz`
(`global-root-contract-delta.json`, whole-image LLVM logs, `core-observations.json`,
`byte-writers-verified/`, separate KVM boots/verifier logs, compiler snapshots and
recipes). The final rule excludes large symbolic loop domains: an initial
comparison imposed unusable 1 GiB bitmap requirements. Executable bytes and
source linking types remain unchanged; no separate whole-image load loop ran.
Core execution, pointer-result admission and WK delta are unmeasured.

Integer-input raw: `results/v-integer-input-reads-20261009.tar.gz`
(`whole-changed-readers.json`, whole-image LLVM logs, `core-interfaces.json`,
`regression-final/`, separate KVM boots/verifier logs, compiler snapshots and
recipes). Actual source types exclude transported pointer words and annotated
inputs. Literal-address `apic_mem_wait_icr_idle` and output-buffer rejection
`ip6_compressed_string` remain unchanged. Core execution and WK delta are
unmeasured; no separate whole-image load loop ran.

Scalar-read raw: `results/v-scalar-read-20261009.tar.gz` (`whole-type-counts.json`,
`core-observations.json`, `records-complete/`, `chains/`, `writers/`,
`differential-final/`, `observations.json`, baseline logs and compiler snapshots).
The baseline load fails native record matching before the root is checked;
its eBPF execution has zero cases. The first after-run passed verification but
failed the harness's source-name match. Core execution and WK delta are unmeasured.



Record-forward raw: `results/v-record-forward-20261009.tar.gz` (`source-check.json`,
`core-observations.json`, `required-complete/`, `writer-complete/`,
`differential-final/`, baseline compiler failure, initial diagnostics, compiler
snapshots and `observations.json`). Core execution and WK admission increase
remain unmeasured.

Saved-cursor raw: `results/v-read-cursors-20261009.tar.gz` (whole-image LLVM
checks, `source-check.json`, `core-observations.json`, contract regressions,
`differential/`, baseline rejection, compiler snapshots and `observations.json`).
Core execution and WK admission increase remain unmeasured.

Forwarded-read raw: `results/v-forward-reads-20261009.tar.gz` (whole-image LLVM
checks, WK core rows and frozen stages, core comparisons, host exclusions,
separate native/eBPF KVM boots and stock verifier logs). Preparation retains
3,278 read-profile changes, including five removed after complete graph checks;
these are not admissions. The three core
bodies still compile in both versions. Regression expectations from the two
preceding rules are corrected; actual 32-bit address steps remain excluded.

Bitwise-read raw: `results/v-read-uses-20261009.tar.gz` (whole-image LLVM
checks, selected WK failure, frozen compiler stages, core before/after code,
host exclusions and separate native/eBPF KVM boots/verifier logs). The first
driver attempt failed raw map-pointer arithmetic; the executed comparison gets
address bits through a compiled field-reader export. The atomic-read exclusion
is LLVM-only because LLVM 18 BPF cannot select its unchanged atomic load.
Preparation retains the same 692 writer descriptions; checked-read totals are
5,671 versus 5,654, not admission counts.

Returned-read raw: `results/v-return-read-20261009.tar.gz` (host exclusions,
whole-image LLVM checks, frozen WK compiler stages, selected WK failures,
core before/after compilation, separate native/eBPF KVM boots and verifier logs).
The whole-image pass outlines 5,654 reads versus 4,473 and prepares ten additional
writer descriptions; these are compiler counts, not admissions. No separate
whole-image verifier batch was run.

Read-copy raw: `results/v-read-copy-20261009.tar.gz` (host tests, separate KVM
boots/verifier log, source/compiler snapshots, baseline failures, selected WK
rows, core compiler comparison and whole-image LLVM checks). The generic control
uses standard C semantics on both sides; Linux NULL-pointer-semantics diagnostics
stop at the existing non-null member proof. Eight additional address descriptions
and nine expanded copies are preparation counts, not admissions.

Enclosing-view raw: `results/v-enclosing-writers-20261008.tar.gz` (source/type
exclusions, record/union regressions, differential/baseline KVM, compiler/driver
snapshots, core source/store and entry-size checks, coverage audit and whole-image
LLVM verification). WK `191144` provides the three confirmed older-rule gains above;
its buffer entry failures motivate sizing from the compiled contract. The new
core body is compiled, with admission/execution unmeasured; stock limits unchanged.


Source-name raw: `results/v-source-names-20261008.tar.gz` (host and renamed
read/write regressions, separate KVM differential/baseline, verifier logs,
core source/code checks, coverage audit, whole-image LLVM verification,
compiler snapshots/plugins and initial test diagnostics). Core execution and
WK admission delta remain unmeasured; stock rules and limits unchanged.


Common-union raw: `results/v-common-union-20261008.tar.gz`
(`host/`, `records/`, `fills/`, `mixed-writers/`, `differential/`, `baseline/`,
execution artifacts, `core-*`, `wk-row.json`, source check, coverage audit,
`whole-image-verify.log`, compiler snapshots/plugins/patch, verification commands,
build logs, initial CLI diagnostic and rule checks). Whole-image LLVM verification passed; original core execution
and WK admission delta remain unmeasured. Stock rules and limits unchanged.

Mixed-record raw: `results/v-mixed-record-reads-20261008.tar.gz`
(`host/`, `records-final/`, `slots-final/`, `copies/`, `chains/`, `readonly/`,
`differential/`, `baseline/`, execution artifacts, `core-*`, `wk-row.json`,
coverage audit, `whole-image-verify.log`, rule checks and verification commands,
compiler snapshots/plugins/patch, build logs and initial diagnostics).
Whole-image LLVM verification passed; original core execution and WK admission
delta remain unmeasured. Stock verifier rules and limits unchanged.

Pointer-copy raw: `results/v-pointer-representations-20261008.tar.gz`
(`host-final-complete/`, `record-regression/`, `slots-regression/`,
`readonly-regression/`, `declarations-regression/`, `differential/`,
`baseline/`, `core-*`, `wk-row.json`, `differential-coverage.json`,
`coverage-audit.py`, `whole-image-verify.log`, compiler snapshots/patch,
build/core commands and scripts, source-signature check, `rule-checks.json`, initial diagnostics).
Whole-image LLVM verification passed. Core execution and WK admission delta
remain unmeasured; stock verifier rules and limits unchanged.

Extracted-writer raw: `results/v-extracted-writer-calls-20261008.tar.gz`
(`host-final/`, `record-regression/`, `differential/`, `baseline/`, `core-*`,
`*-contract.json`, `wk-row.json`, `differential-coverage.json`,
`coverage-audit.py`, `whole-image-verify.log`, compiler snapshots/patch,
build/representative commands and scripts, `rule-checks.json`, initial diagnostics).
Whole-image LLVM verification passed; core execution and WK admission delta
remain unmeasured. Stock verifier rules and limits unchanged.

BPF-comparison raw: `results/v-writer-observations-20261008.tar.gz`
(`record-host/`, `memory-host/`, `chains-host/`, `differential/`, `baseline/`,
`differential-coverage.json`, `coverage-audit.py`, `core-*`, `prepared-core-*`,
`whole-image-final-*`, `*-whole-image-final.log`, `wk-core-observation.json`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image BPF
optimization and LLVM type verification passed: one additional parameter
description, not an admission. Original core execution and WK admission delta
remain unmeasured; stock rules/limits unchanged.

Bounded-index raw: `results/v-bounded-writer-indices-20261008.tar.gz`
(`bytes-final/`, `record-final/`, `self-links-regression/`, `differential/`,
`baseline/`, `differential-coverage.json`, `coverage-audit.py`,
`whole-image-final-verify.log`, `*-analysis.log`, `wk-canonical-observation.json`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image LLVM
verification passed. Parameter descriptions are not admissions; original
core execution remains untested. Stock verifier rules and limits unchanged.

Fixed-intrinsic raw: `results/v-fixed-memory-intrinsics-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `differential-coverage.json`,
`original-*`, `wk-observation.json`, `whole-image-verify.log`, `*-analysis.log`,
`rule-checks.json`, compiler snapshots/patch, `initial-*`). Whole-image LLVM
verification passed. One canonical source parameter gains the buffer profile;
this is not an admission count. WK `152148` still rejects the original output
access; original execution remains untested. Stock rules and limits remain.

Source-slot raw: `results/v-source-null-slots-20261008.tar.gz`
(`host-final-verified/`, `record-compatible/`, `tracepoint-differential/`,
`tracepoint-baseline/`, `differential/`, `baseline/`, `*-coverage.json`,
`tracepoint-*`, `core-*`, `compatible-*`, `bitfield-regression/`,
`member-regression/`, `rule-checks.json`, compiler snapshots/patch, `initial-*`).
Whole-image LLVM verification passed. Mutex initialization also passes the
old native-BTF profile; the arch routine isolates this source-layout change.
The initial hidden-root load was refused by the harness; linkage now runs
with the BPF triple. Stock verifier rules and limits remain unchanged.

Scalar-member raw: `results/v-scalar-member-calls-20261008.tar.gz`
(`host-final/`, `record-regression/`, `byte-regression/`, `differential/`,
`differential-coverage.json`, `core-*`, `whole-*.log`, `baseline-*.log`,
`wk-observation.json`, compiler snapshots/patch, `initial-static-check-failure/`).
Whole-image LLVM verification passed; tag counts are unchanged and do not
measure contract strength. Original core admission/execution remain unmeasured.

Bitfield-storage raw: `results/v-type-writer-spans-20261008.tar.gz`
(`host-*`, `record-regression-current/`, `differential*/`, `baseline/`, `core-*`, `whole-*.log`,
`rule-checks.json`, `differential-coverage.json`, `wk-observation.json`,
compiler snapshots/patch, `diagnostics/`). Whole-image LLVM verification passed;
the isolated parameter-tag count remains 8,265 and does not measure contract strength.
Original `ptrace_fill_bp_fields` retains its source ABI and executable bytes;
its admission and execution remain unmeasured. Stock rules and limits remain.

Fixed-output raw: `results/v-fixed-array-outputs-20261008.tar.gz`
(`host/`, `readonly-regression/`, `record-regression/`, `differential/`,
`baseline/`, `core-*`, `whole-image-*.log`, `rule-checks.json`,
`differential-coverage.json`, `wk-observation.json`, compiler snapshots/patch).
Whole-image LLVM verification passed. Original `get_avenrun` source ABI,
instructions and executable bytes are unchanged; its execution and admission
remain unmeasured. WK owns whole-image admission; stock rules and limits remain.

Forward-record raw: `results/v-forward-records-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `rule-checks.json`,
`source-abi*`, `wk-observation.json`, `changed-contracts*`,
`prepare-diagnostic*`, `diagnostics/`, compiler snapshots/patch and `program.o`).
Preparation marks 393 required extents with unchanged
instructions and zero LLVM non-null attributes. The first KVM object loaded
but its encoded measurement names failed the harness match; the final run
uses ordinary component names. The differential is a compiler control.

Source-record raw: `results/v-source-records-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `instruction-checks.json`,
`source-abi*`, `wk-observation.json`, `diagnostics/`, compiler snapshots/patch
and `program.o`). Both runs use the private source default 700000; source
signatures and executable instructions stay unchanged. Raw native codegen
still fails; the driver removes native backend attributes on both sides.

Forward-output raw: `results/v-forward-outputs-20261008.tar.gz`
(`host-final/`, `readonly-regression/`, `differential-final/`, `baseline/`,
`differential-coverage.json`, `whole-image*.log`, `whole-image-summary.json`,
compiler snapshots/patch and `program.o`). One-body extraction followed by O2
retains the required ABI; NULL-sensitive, offset and mismatched callees remain
excluded. Canonical preparation marks 843 arguments with unchanged instructions
and zero LLVM non-null attributes. WK's admitted delta remains pending.

Read-address-test raw: `results/v-read-address-tests-20261008.tar.gz`
(`host/`, `memory-host/`, `differential/`, `baseline/`, `diagnostics/`,
`differential-coverage.json`, `whole-image*.log`, `rule-checks.json`,
`wk-observation.json`, `core-*`, `source-abi*`, compiler snapshots/patch and
`program.o`). Original core `btf_record_equal` retains its instructions,
source linking types and real `bcmp` call; both inputs now use read-only views.
BPF codegen passes; original execution/admission remains unmeasured. The rule
adds no optimizer attributes, bounds, native identity or non-null requirement.

Scalar-atomic raw: `results/v-scalar-atomics-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `differential-coverage.json`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `1843-*`,
`1844-*`, `source-abi*`, compiler snapshots/patch and `program.o`).
Original `__acpi_acquire_global_lock` / `__acpi_release_global_lock` retain
source linking types, volatile reads, compare-exchanges and loops; their
execution/admission is unmeasured. Raw canonical argument counts stay unchanged:
these atomics become LLVM operations in WK's assembly stage. Stock limits stay.

Conditional-output raw: `results/v-conditional-outputs-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `differential-coverage.json`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `rcu-*`,
`source-abi*`, compiler snapshots/patch and `program.o`). Original core
`rcu_segcblist_nextgp` keeps its instructions, source linking types and
eight-byte output pointee; BPF codegen passes. Its execution/admission remains
unmeasured. NULL-sensitive outputs remain excluded; source-valid NULL on an
inactive path is outside this compiled ABI. Stock rules and limits unchanged.

Tagged-read raw: `results/v-tagged-reads-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `diagnostics/`, `whole-image*.log`,
`differential-coverage.json`, `rule-checks.json`, `wk-observation.json`,
`page-*.log`, `page-*.ll.gz`, `page.o`, `source-abi*`, compiler snapshots/patch,
extraction commands and `program.o`). Original core `page_address_in_vma`
now has ten checked reads versus seven, with its source linking types retained;
BPF codegen passes, original execution and admission remain unmeasured. Of
4,096 paired inputs, 2,048 exercise the tagged branch; all stored results are
compared individually. The initial pointer-OR producer rejection and default
input-range coverage gap are retained. The control constructs equal tag bytes
through bounded offsets into aligned live storage in both separate guests.

Read-address raw: `results/v-read-addresses-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `diagnostics/`, `whole-image*.log`,
`core-*.log`, `srcu*.ll.gz`, `srcu.o`, `rule-checks.json`,
`wk-observation.json`, `program.o`, `source-abi.cpp`, `source-abi.log`,
`compiler-rule.patch`, `*-types.cpp`, `product-subprograms.cpp`,
`build-*.log`, `extract*.log`, `extract-commands.json`, `*.log`).
Whole-image LLVM verification outlines 4,093 reads versus 3,964, not
admissions. Original core `srcu_readers_active` now emits BPF with five
checked reads and its source linking signature retained; execution is untested.
Masks used as addresses, narrowing, writes, atomics, unknown calls and assembly
remain excluded. The first exclusion-test failure and its corrected run are
retained. Stock verifier rules and limits unchanged.

Numeric-field raw: `results/v-numeric-fields-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `whole-image*.log`,
`wk-observation.json`, `rule-checks.json`, `program.o`, `mp-source.bc.gz`,
`compiler-rule.patch`, `*-types.cpp`, `product-subprograms.cpp`,
`build-*.log`, `extract*.log`, `extract-commands.json`, `*.log`).
Whole-image LLVM verification outlines 3,964 reads versus 3,739, not
admissions. The reusable driver initializes the original 168-byte IRQ-domain
object's numeric pointer field with the same word in each VM; NULL, high bits
and signed 32-bit boundaries are exercised. Pointer reconstruction, stores,
unknown calls and assembly remain excluded. Stock rules and limits unchanged.

Read-view raw: `results/v-readonly-views-20261008.tar.gz`
(`host-product/`, `differential-final/`, `baseline/`, `diagnostics/`,
`whole-image*.log`, `ns-source.bc.gz`, `rule-checks.json`, `wk-observation.json`,
`program.o`, `build-*.log`, `source-abi.cpp`, `compiler-rule.patch`,
`product-types.cpp`, `before-types.cpp`). Whole-image LLVM verification passed:
3,739 reads outlined versus 3,487, not admissions. The reusable driver owns the
complete 256-byte aggregate and passes its member at offset 152 to the original
body. Reads inside a compatible native member keep that contract; writes,
escapes and explicit tags remain excluded. Source NULL choices and read
alignment remain. The BTF-only attempt's literal-address rejection is retained.
Stock verifier rules and limits are unchanged.

Read-root raw: `results/v-read-root-types-20261008.tar.gz`
(`host-product/`, `unobserved-product/`, `records-product/`,
`differential-product/`, `baseline-product/`, `core/`, `diagnostics/`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `program.o`,
`build-*.log`, `compiler-rule.patch`, `product-types.cpp`, `before-types.cpp`).
Whole-image LLVM verification outlines 3,487 reads versus 3,377; these are not
admissions. Original core tracing comparator `cmp_instances` now emits six
reader calls; this is compiler-only evidence. Explicit inner tags, writes,
escapes and atomics remain excluded. Source widths, alignment, volatile reads,
indices and linking signatures remain; no trust or extent is added. The first
control load succeeded but its runner used the wrong encoded BTF root name;
that diagnostic is retained. Stock verifier rules and limits are unchanged.

Guarded-contract raw: `results/v-guarded-contracts-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `whole-image*.log`, `rule-checks.json`,
`wk-observation.json`, `program.o`, `before.cpp`, `before-callsite.h`,
`build-*.log`). Whole-image LLVM verification passed: inferred non-null formals
increase from 746 to 1,024; these are not admissions. The control exercises
2,048 NULL and 2,048 non-NULL inputs. Mixed paths, non-dominating guards,
escapes and public interfaces remain excluded. Caller/callee dereferences
still establish no non-null fact under Linux's null-pointer semantics.
Guards supply only non-nullness; source types continue to supply extents.
Instructions, verifier rules and limits are unchanged.

Global-read raw: `results/v-global-read-roots-20261008.tar.gz`
(`host/`, `differential/`, `baseline/`, `core/`, `whole-image.log`,
`rule-checks.json`, `wk-observation.json`, `program.o`, `build-*.log`,
`image-control.cpp`). Original core `trace_find_tgid` now emits one checked
reader call; its volatile global cell load and acquire compiler barrier remain.
This core result is compiler-only. Whole-image LLVM verification passed with
424 additional reads outlined, not admissions. The KVM control exercises
NULL roots, nested NULL links, variable indices and the source range guard.
No pointer trust or extent is created; verifier rules and limits are unchanged.

Address-equality raw: `results/v-address-equality-20261008.tar.gz`
(`host/`, `memory/`, `records/`, `differential-called/`, `baseline-called/`,
`diagnostics/`, `whole-image.log`, `wk-observation.json`, `rule-checks.json`,
`program.o`, `build-*.log`, `image-control.cpp`). Host checks retain executable
bytes and linking signatures and exclude ordering, address encodings and
explicit contracts. Whole-image LLVM verification passed; 82 additional
argument contracts are not admissions. The control compares NULL, shared and
distinct data addresses and real callback addresses; callbacks are static and
their real bodies execute. Earlier callback input-builder failures remain in
`diagnostics/`. Verifier rules and limits are unchanged.

Read-effect raw: `results/v-read-effects-20261008.tar.gz`
(`host-barriers/`, `differential-owned/`, `baseline-owned/`, `core/`,
`diagnostics/`, `whole-image.log`, `wk-observation.json`, `rule-checks.json`,
`program.o`, `build-*.log`, `image-control.cpp`). Whole-image LLVM verification
passed. The core `rcu_segcblist_nextgp` read graph is lowered; its writable
output remains unchanged and is not claimed admitted. The control covers
2,048 NULL and 2,048 non-NULL links, not concurrent RCU lifetime. The earlier
input-builder pointer-select rejection remains in `diagnostics/`.

Pointer-chain raw: `results/v-readonly-chains-20261008.tar.gz`
(`host-product/`, `records/`, `primitive/`, `differential-final/`, `baseline/`,
`core/`, `diagnostics/`, `whole-image-product.log`, `srcu-source.bc.gz`,
`wk-observation.json`, `program.o`, `final-object.sha256`, `build-*.log`,
`image-control.cpp`). Reads retain their source width, alignment, address and
volatile behavior; source interface types remain available for linking.
Whole-image LLVM verification passed; its transformation counts are not admissions.
The reusable driver owns both complete source objects. This tests the SRCU
counter read, not concurrent RCU lifetime. Stock rules and limits are unchanged.

Volatile-read raw: `results/v-volatile-readonly-20261008.tar.gz`
(`host/`, `primitive/`, `unobserved/`, `differential/`, `baseline/`, `core/`,
`whole-image.log`, `sched-source.bc.gz`, `wk-observation.json`, `program.o`,
`build-*.log`, `image-control.cpp`). Whole-image LLVM verification passed.
The reusable driver owns source-sized storage; native and eBPF arms run the
original Linux body. Stock rules and limits are unchanged.

Record-read raw: `results/v-readonly-record-20261008.tar.gz`
(`host-contracts-final/`, `primitive-final/`, `unobserved-final/`,
`differential-final/`, `baseline-final/`, `core-task-prio/`, `whole-image.log`,
`wk-observation.json`, `program.o`, `diagnostics/`, `build-*.log`,
`image-control.cpp`). Whole-image LLVM verification passed. The differential
is a compiler control; stock rules and limits are unchanged.

Read-only memory raw: `results/v-readonly-memory-20261008.tar.gz`
(`host-final/`, `unobserved/`, `differential-level2/`, `baseline/`, `core-printk/`,
`whole-image-guards.log`, `wk-observation.json`, `program.o`, `diagnostics/`,
`build-*.log`, `image-control.cpp`). Whole-image LLVM verification passes.
The differential is a compiler control; stock rules and limits are unchanged.

Wide-integer raw: `results/v-wide-integers-20261008.tar.gz`
(`host-shifts/`, `differential-carries/`, `differential-shifts/`, `core-diagnostic/`,
`delta-source.bc.gz`, `program.o`, `diagnostics/`, `build-*.log`,
`whole-image-shifts.log`, `wk-observation.json`, `wk-delta-baseline-*.gz`).
Whole-image LLVM verification passes; no whole-image load loop was run.
The differential is a compiler control, not Linux-source coverage.

Caller-contract raw: `results/v-callsite-contracts-20261008.tar.gz`
(`host-metadata/`, `differential-current/`, `baseline-kvm/`, `unused-current/`,
`renamed-current/`, `diagnostics/`, `whole-image-*.log`, `image-control.cpp`,
`build-*.log`, `wk-observation.json`, `inspect.cpp`, `inspect.log`,
`cluster-functions.txt`, `program.o`, `final-object.sha256`).
The previous compiler rejects the control through nullable memory. Public,
unknown, weak, aliased and escaped inputs remain excluded; source dereferences
do not establish non-nullness. This is a compiler control, not Linux-source coverage.

Unused-pointee raw: `results/v-unused-pointee-20261008.tar.gz`
(`host-final/`, `existing/`, `renamed/`, `differential-bpf/`, `baseline-kvm/`,
`diagnostics/`, `whole-image-*.log`, `image-control.cpp`, `build-*.log`,
`alloc-rt-bpf.bc.gz`, `program.o`, `final-object.sha256`, `wk-observation.json`).
The previous compiler rejects the same scheduler body because its argument
reference size is unknown. Source-layout mismatches remain rejected at linking;
observed pointers, type tags and explicit argument contracts remain excluded.

WK's completed `20261008T042115Z` table records 13,268/20,965 compiled,
1,475 independently admitted bodies and 1,417 closure-complete functions:
+311 compiled, +31 admitted and +23 closure-complete from the previous full run.
It mixes compiler rules with a measurement-call repair; no isolated per-rule
total is available. Its compiler snapshot is `074d5f47`, before the integer-wrapper,
debug-name, unused-pointee and caller-contract rules above. The largest remaining
type cluster is invalid access through nullable memory (748).
Whole-image admission comes only from WK, with stock rules and limits unchanged.

Debug-name rule raw: `results/v-debug-name-contracts-20261008.tar.gz`
(`host/`, `existing/`, `differential/`, `whole-image-*.log`,
`wk-observation.json`, `wk-printk-*`, `rule-checks.json`, `program.o`,
`final-object.sha256`, `*.cpp`, `build-*.log`, `core-parameters.log`,
`cluster-contracts.log`, `printk-*.log`). WK's linked printk bodies lost
contracts after debug renaming; executable symbols identify the prototypes.
Duplicate native record names remain excluded under the stock matching rule.

Integer-wrapper raw: `results/v-scalar-value-abi-20261008.tar.gz`
(`host/`, `whole-image.log`, `differential-with-data/`, `differential/`,
`wk-observation.json`, `program.o`, `final-object.sha256`, `rule-checks.json`,
`build-*.log`, `extract*.log`). Host controls preserve instructions and reject
incompatible source records after register coercion. The original Linux body
and its actual table ran in separate native/BPF four-vCPU KVM boots.
The first extraction omitted the table definition and failed to link; the
completed test includes it. No whole-image load loop was run by this lane.

Prototype isolation raw: `results/v-abi-isolation-20261008.tar.gz`
(`host/`, `existing/`, `collision-differential/`, `whole-image-*.log`,
`unrelated-prototypes.log`, `collision-baseline*.log`, `wk-observation.json`,
`program.o`, `final-object.sha256`, `rule-checks.json`,
`measurement-name-mismatch/`). Escaped targets and indirect calls with a
conflicting prototype remain unchanged. The differential is a compiler
control, not Linux-source coverage; the measurement-plugin diagnostic
loaded successfully but failed the harness's source-name match.

Varargs raw: `results/v-native-varargs-20261008.tar.gz`
(`host-product2/`, `barrier-ssa2/`, `differential-product2/`,
`differential-ssa2/`, `whole-image-product2.log`,
`whole-image-late-product2.log`, `core-signatures-product2.log`,
`wk-observation.json`, `before-*.log`, `before-commands.json`,
`program.o`, `final-object.sha256`, `rule-checks.json`).
Both optimization paths ran the same 4,096 inputs in separate native/BPF
four-vCPU KVM boots. The earlier stock rejection lost the GP offset bounds
after a wide list copy; field copies followed by SROA preserve those bounds.
Standalone core `_printk`, `trace_event_printf` and `acpi_debug_print`
prototype lowering passed LLVM verification; their admission is unmeasured.
Floating/aggregate profiles and address-escaped variadic functions remain
unresolved. The differential is a compiler control, not Linux-source coverage.

New table rule raw: `results/v-constant-table-loads-20261008.tar.gz`
(`whole-image.log`, `host/summary.json`, `differential/comparison.json`,
`pointer-differential/comparison.json`, both `stock-verifier.log` files,
`wk-observation.json`). Host controls cover modular wraparound, source
index-based NULL tests, and exclusions for mutable, weak, externally
initialized, volatile, atomic, mismatched, poisoned and function tables.
The native source and BPF source execute in separate four-vCPU KVM boots.
Canonical IR/BTF/images are referenced in place.

Enum rule raw: `results/v-forward-enums-20261008.tar.gz`
(`host/summary.json`, `whole-image.log`, `enum-differential/comparison.json`,
`enum-differential/stock-verifier.log`, `before-kvm.log`, `kvm.log`).
The recorded `x86_del_exclusive` object previously lost BTF because its
nested `intel_cpu_type` callback return emitted a zero-sized enum. Stock
BTF now accepts the description; independent verification still rejects
its unbounded array access. The enum differential is a compiler control,
not Linux-source coverage.

Private argument rule raw: `results/v-lto-argument-types-20261008.tar.gz`
(`whole-image-final.log`, `host-verified/`, `existing-final/`, `differential2/`,
`program.o`, `final-object.sha256`, `wk-observation.json`, `rule-checks.json`,
`abi-*-codegen.log`, `abi-verified.log`, `control-baseline*.log`,
`entry-alloca-before.log`). Original `__perf_tp_event_target_task` and
`ZSTD_decompressSequencesLong_bmi2` now receive the physical ABI; direct
codegen of the raw perf extraction still fails on an unsupported instruction.
The differential is a compiler control, not Linux-source coverage.

Scalar output rule raw: `results/v-scalar-outputs-20261008.tar.gz`
(`host-final/`, `differential/`, `baseline/`, `diagnostics/`,
`whole-image*.log`, `rule-checks.json`, `wk-observation.json`, `clock-*.log`,
`clock-*.ll.gz`, `clock.o`, compiler snapshots/patch and extraction logs).
Original core `clocks_calc_mult_shift` keeps its five-argument signature and
instructions, with two four-byte output contracts; LLVM verification and BPF
codegen pass. Original execution remains untested. Host controls retain source
pointee widths and exclude optional/NULL-sensitive writers; a literal NULL
incoming call is rejected statically. The differential is a compiler control,
not Linux-source execution coverage. WK remains the whole-image load owner.

Private-preparation raw: `results/v-packet-bools-20261008.tar.gz`
(`host-final/`, `differential-final/`, `baseline/`, `core/`, `snapshots/`,
`program.o`, build/whole-image logs, patch, observation and notes JSON).
Whole-image preparation projects 396 debug signatures and passes LLVM verification;
this is not admission. Public mismatches and unidentified pointers remain excluded.
Core execution/admission is unmeasured; initial diagnostics are retained.

Pointer-result raw: `results/v-pointer-return-20261009.tar.gz`
(`host-results-verified/`, `host-address-final/`, `host-packets-verified/`,
`differential-complete/`, negative controls and initial KVM diagnostics,
core pool/trace before-after compiler outputs, whole-image LLVM logs,
coverage, WK rows, compiler sources/binaries). The trusted-return control still
fails stock checking with `R0 is not a scalar value (mem_or_null)`. The rule
retains executable instructions and grants no pointer authority. Core execution
and the WK admission delta remain unmeasured; `alloc_buffer` still hits GS assembly.

Address-slot raw: `results/v-chain-address-20261009.tar.gz`
(`host-final-verified/`, `packets-final-verified/`, `differential-complete/`,
`differential-forwarding/`, `baseline-slots/`, core before/after logs,
whole-image preparation/verification logs, coverage, WK observation,
compiler snapshots and binaries). The read-chain/ignored-forwarding control
also has 4,096 paired KVM cases with zero differences. Canonical core execution
and this rule's WK admission delta remain unmeasured.

Address-argument raw: `results/v-register-addresses-20261008.tar.gz`
(`host-final-passed/`, `existing-passed/`, `promoted-passed/`, `differential-prepared/`,
`baseline/`, `core/`, snapshots, compiler artefacts/diagnostics, coverage/observation
JSON and whole-image logs).
Four argument descriptions in whole-image preparation are not admissions;
LLVM verification passes. Core execution/admission is unmeasured.

Unused-argument raw: `results/v-unused-pointer-args-20261008.tar.gz`
(`host-final-complete/`, `existing-complete/`, `promoted-final/`,
`differential-verified/`, core/baseline logs and objects, whole-image preparation
and verification logs, coverage/observation JSON, snapshots and compiler patch).
Preparation adds 44 argument descriptions, not admissions; LLVM verification
passes. Trace/IRQ execution and WK admission delta remain unmeasured.

Optimized-profile raw: `results/v-entry-tags-20261009.tar.gz`
(`host-profile/`, `differential-complete/`, core prototype/byte comparisons,
WK rows, compiler snapshots and diagnostics). Source core execution and
the WK admission delta remain unmeasured; intermediate KVM failures are retained.

Read-address ABI raw: `results/v-read-address-abi-20261009.tar.gz`
(`host-complete/`, `existing-complete/`, `differential-complete/`,
`zstd-complete-compile/`, observations, whole-image preparation/verification,
compiler snapshots and diagnostics, including the initial scalar-register rejection).
Canonical source execution and WK admission delta remain unmeasured.

Split-record raw: `results/v-fragment-abi-20261008.tar.gz`
(`host-complete/`, `host-complete-final/`, `differential-complete/`,
`core/`, `core-prepared-final/`, baseline objects and logs, whole-image
preparation/verification logs, coverage/observation/notes JSON, native byte
comparisons, compiler snapshots and patch). Source xstate execution
remains untested; the initial control's pointer-selection rejection is retained.

Earlier raw: `results/v-whole-fences-20261007.tar.gz`,
`results/v-wk-type-diagnosis-20261007.tar.gz`,
`results/v-scalar-arg-packets-20261007.tar.gz`,
`results/v-zero-extent-arguments-20261008.tar.gz`,
`results/v-scalar-pointer-registers-20261008.tar.gz`.
Stock canonical admission image SHA256:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image SHA256:
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`
(the canonical image's syscall test execution previously returned `-524`).

By-value raw: `results/v-byval-arguments-20261009.tar.gz`
(`v-promoted-pointer-20261009/`: host copy/type exclusions and regressions,
`differential-matching/` separate KVM logs, earlier diagnostics, core before/after
compiler outputs, whole-image LLVM logs, compiler sources/binaries and commands).
Core execution and WK admission delta are unmeasured; stock limits unchanged.

Promoted-pointer raw: `results/v-promoted-pointer-fields-20261009.tar.gz`
(`host-final-control/`, `regression-*/`, `differential-types/`, `baseline/`,
`core-*/`, whole-image LLVM logs, observations, compiler snapshots and artefacts).
The KVM run uses WK's full source-type recovery; initial input-selection and
narrow type-pass rejections are retained. Core execution and WK admission delta
are unmeasured; executable values and stock verifier limits are unchanged.

Type-ABI raw: `results/v-type-abi-20261009.tar.gz`
(`host-returns-only/`, `host-final-extracted/`, `regression-*/`,
`differential-returns/`, `differential-named/`, `baseline-forward/`, `core-*/`,
whole-image LLVM logs, WK rows, coverage/observation JSON, compiler snapshots
and artefacts). Core execution and both WK admission deltas remain unmeasured;
initial diagnostics are retained. Canonical IR/BTF/images are referenced only.

NULL-argument raw: `results/v-arg-read-graphs-20261009.tar.gz`
(`host-final-linked/`, `regression-address/`, `differential-final/`, `baseline/`,
`core-*/`, `final-core-*/`, whole-image preparation/verification logs, WK rows,
coverage/observation JSON, compiler snapshots/artefacts and initial diagnostics).
Core execution and the WK admission delta remain unmeasured. Existing address
slots are retained; no pointer capability is placed in a scalar slot.

Local-pointer raw: `results/v-local-pointer-20261009.tar.gz` (direct/chain
regressions, whole-image preparation/LLVM checks, WK rows, corrected core
compiler comparison, separate KVM boots and stock logs, baseline stack-argument
failure, source/compiler snapshots). Dynamic stack pointer-array selection
still rejects with scalar provenance; the execution control uses two constant
element loads. Core execution and WK admission delta remain unmeasured.

Read-contract raw: `results/v-type-forward-20261009.tar.gz` (contract tests,
whole-image preparation/LLVM checks, core compiler comparisons and WK rows,
separate native/eBPF KVM boots, baseline stack-argument failure, source/compiler
snapshots). Core execution and WK admission increase remain unmeasured.

Writer/read-view raw: `results/v-type-views-20261009.tar.gz`
(whole-image LLVM checks, exact compiler snapshots, WK prior rows, core compiler
and linked-call comparisons, declaration/read/writer regressions, separate KVM
boots and stock logs). Core execution and WK admission increase remain unmeasured.

Returned-read-view raw: `results/v-read-results-20261009.tar.gz` (whole-image
LLVM checks, core compiler comparisons, caller-fact/module-order/extraction
regressions, separate KVM boots and stock logs, exact source/binary snapshots).
Compiler base `8b49eaef` plus this rule; other stages frozen from WK `091650`.
Core execution and WK admission increase remain unmeasured; canonical files are
referenced only. The KVM execution image is the separately identified #108 image.

Indexed-read raw: `results/v-nullable-types-20261009.tar.gz` (whole-image LLVM
checks, core compiler comparisons, extraction/index/exclusion/repeat-pass tests,
separate native/eBPF KVM boots, baseline negative-offset failure, exact compiler
sources/binaries and commands). Compiler base `815b5264` plus the two type rules;
other stages frozen from WK `091650`. Core execution and WK admission increase
remain unmeasured. Canonical files are referenced only.

Global-address-word raw: `results/v-global-address-words-20261009.tar.gz`
(whole-image LLVM checks and changed-reader comparison, core compiler outputs,
source-type/exclusion regressions, separate KVM boots, exact source/binary
snapshots and commands). Initial driver pointer-tag rejection and duplicated-cell
mismatch are retained. Core execution and WK admission increase remain unmeasured;
canonical IR/BTF/images are referenced only.

Regression-repair raw: `results/v-wk-type-regressions-20261009.tar.gz`
(WK failures, four compiler comparisons, focused tests, separate native/eBPF
KVM boots and both baseline rejections, frozen compiler sources/binaries).
Compiler base `46c9f111` plus these repairs; execution image #108. Recovery is confirmed in the table above. Existing writer tests fail identically before/after on
`hidden_pointer` and `partial_union`; those diagnostics are retained.

Enclosing-atomic regression raw: `results/v-enclosing-atomic-regression-20261009.tar.gz`
(WK fifth loss and raw verifier failure, unchanged core executable sections,
7 positive/10 excluded views, separate native/eBPF KVM boots and old-type
rejection). Uses the compiler repair already pushed in `a03e02b1`; no new rule.
Compiler binaries are retained in `results/v-wk-type-regressions-20261009.tar.gz`.
Recovery for all five type regressions is confirmed in the table above.

Cursor-member regression raw: `results/v-cursor-member-regression-20261009.tar.gz`
(exact WK compiler recipe and failure, repaired object, focused call/byte-contract
tests, separate native/eBPF KVM boots, baseline compiler rejection, compiler
sources/binaries, stock out-of-object rejection and initial diagnostics).
The KVM execution image is #108; WK now confirms the caller body above.
No whole-image load loop ran;
canonical IR/BTF/images were referenced in place. WK now confirms caller recovery above.

Scalar-view-caller raw: `results/v-read-view-contracts-20261009.tar.gz`
(whole-image compiler check, core comparisons, extraction/exclusion tests,
separate native/eBPF KVM boots, baseline rejection, compiler sources/binaries).
Compiler base `480d7d97` plus this rule; other stages frozen from WK `151459`.
Execution image #108; core admission and new-rule admission awaits WK.

Second cursor regression raw: `results/v-seq-cursor-regression-20261009.tar.gz`
(exact WK recipe, baseline failure and repaired object; existing `480d7d97` rule).
Uses the same differential evidence and compiler retained in the cursor-member archive.

Numeric-call read raw: `results/v-numeric-call-reads-20261009.tar.gz`
(whole-image compiler check, core read comparison, extraction/exclusion tests,
separate native/eBPF KVM boots, baseline rejection, compiler sources/binaries).
Compiler base `d46c16d8` plus this rule; other stages frozen from WK `151459`.
Execution image #108; core-body admission remains pending WK.

Numeric-only input raw: `results/v-numeric-address-inputs-20261009.tar.gz`
(whole-image LLVM checks, core compiler comparison, extraction/exclusion tests,
separate KVM boots, baseline rejection, compiler sources/binaries and commands).
Compiler base `6db9c4d8` plus this rule; other stages frozen from WK `151459`,
with the existing `480d7d97` call-contract repair. Execution image #108.
Core admission and new-rule admission awaits WK; no separate image load loop.

Union-alias/fill raw: `results/v-const-union-alias-20261009.tar.gz`
(whole-image description comparison, unchanged core executable sections/BTF,
focused tests, separate KVM boots, baseline rejection and initial diagnostics,
source/binary snapshots). Type source base `b47c9d38` plus these rules; other
stages frozen from WK `181325`. Execution image #108; kernel admission and
new-rule admission awaits WK. Canonical IR/BTF/images referenced only.

Loaded-address-join raw: `results/v-loaded-address-joins-20261009.tar.gz`
(whole-image comparison, core BTF/stores/executable sections, WK raw store
failures, focused tests, separate KVM boots, baseline rejection and initial
diagnostic, exact sources/binaries). Type base `0345cc29` plus this rule;
other stages frozen from WK `181325`, execution image #108. Kernel admission
and new-rule admission awaits WK; canonical files referenced only.

Scalar-address-output raw: `results/v-scalar-address-output-20261009.tar.gz`
(whole-image compiler comparisons, map compiler outputs, WK rows, focused
exclusions, separate KVM boots, initial diagnostics, exact sources/binaries).
Type/argument source base `fa93af72` plus this rule; other stages frozen from
WK `181325`, execution image #108. Kernel admission and earlier regression
recovery await WK; canonical files referenced only.

Indexed-global-cell raw: `results/v-indexed-global-cells-20261009.tar.gz`
(whole-image LLVM comparison, core compiler outputs and prior WK row, focused
exclusions, separate KVM boots, baseline rejection and initial diagnostics,
exact sources/binaries). Type source base `5c1c7a93` plus this rule; other
stages frozen from WK `181325`, execution image #108. Kernel admission and
new-rule admission awaits WK; canonical IR/BTF/images referenced only.

Regression confirmation raw: `results/v-wk-regression-check-20261009.tar.gz`
(seven WK objects, exact BTF/LLVM/disassembly, completed WK batch members and
per-function verdicts, real refcount native/eBPF KVM logs, commands and binaries).
WK compiler `0c4d4d1c`; no new compiler rule. Native uses canonical image #10;
eBPF execution uses existing image #108 with KOperations compiled against its
matching BTF. Canonical eBPF loading independently accepts the refcount body,
but test execution returns `-524`; that diagnostic is retained. Canonical assets
are referenced only; the completed build directory is removed.

Reader-register regression raw: `results/v-reader-registers-20261009.tar.gz`
(four WK failures and repaired compilations, focused exclusions, parser failure,
existing native/eBPF KVM control, commands and tested compiler binaries). Native
uses canonical Linux #10; eBPF execution uses existing #108. Canonical assets
are referenced only; whole-image admission remains WK's measurement.

Callback-result raw: `results/v-callback-result-reads-20261009.tar.gz`
(core compiler comparison, focused extraction/exclusion tests, separate native/eBPF
KVM boots, baseline failure and tested binaries). Other compiler stages are frozen
from WK `181325`; execution images are native #10 and eBPF #108. Core admission
awaits WK; canonical IR/BTF/images are referenced only.

Small-copy raw: `results/v-small-copy-reads-20261009.tar.gz` (original Linux
function compiler comparison, focused extraction/optimization/exclusion tests,
separate native/eBPF KVM logs, baseline codegen failure, initial driver diagnostic,
commands and tested binaries). Other stages frozen from WK `212020`; type binary
from the reader-register repair. Native image #10, eBPF image #108. Core admission
awaits WK; canonical IR/BTF/images referenced only. Completed lane build removed.

Nullable-read-offset raw: `results/v-nullable-read-offsets-20261009.tar.gz`
(core compiler comparison, four regression compilations, focused exclusions and
unchanged non-null interfaces, separate native/eBPF KVM logs, initial non-BPF
input diagnostic, commands and tested binaries). Other stages frozen from WK
`212020`; type binary from the reader-register repair. Native image #10, eBPF
image #108. Core admission awaits WK. Canonical assets referenced only; completed
lane build removed.

Decoded-word raw: `results/v-decoded-word-reads-20261009.tar.gz` (core compiler
comparison, four regression compilations, focused checks, separate KVM logs,
baseline rejection and initial diagnostics, tested sources/binaries). WK's
`__remove_hrtimer` diagnostic retains the unproved loaded writable argument;
this read rule supplies no write authority. Native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Indexed-scalar raw: `results/v-indexed-global-scalars-20261009.tar.gz` (core
compiler comparison, four regression compilations, focused checks, separate
KVM logs, independent baseline rejection and initial driver diagnostic,
tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Integer-record raw: `results/v-integer-record-abi-20261009.tar.gz` (two core
compiler comparisons, four regression compilations, focused layout/linking
checks, separate KVM logs, baseline rejection, frontend ABI diagnostic and
tested sources/binaries). LLVM 18.1.3; native image #10, eBPF image #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Private-pointer raw: `results/v-private-pointer-projection-20261009.tar.gz`
(focused source/prototype comparison, four regression compilations, exclusions,
separate KVM logs, baseline rejection, initial static-root diagnostic and tested
sources/binaries). Compiler source base `a6bd9913`; native image #10, eBPF #108;
canonical assets referenced only. Admission awaits WK; completed build removed.

Frozen-read raw: `results/v-frozen-pointer-reads-20261010.tar.gz` (focused core
lowering, four regression drivers, exclusions, exact compiler snapshots/binaries,
separate KVM comparison and baseline rejection). Compiler base `7a964c94`; other
stages frozen from WK `212020`. WK admission counts remain pending.
