# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | yes | not checked | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | P |
| `copy_from_kernel_nofault` | yes | not checked | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__mod_zone_page_state` | yes | rejected | pointer_provenance: # invalid mem access 'mem_or_null' | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `b63c364385ed`; verifier image `2038aa1b6991`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T113641451896Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0; 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **17831/20,965**; own-body admitted **3176/20,965**; closure-complete **2866/20,965**. All-eBPF boot/BusyBox untested. Compiler/image-context delta versus `wk-20261011T235356Z`: compiled +181 (195 gained/14 lost); own-body admitted +161 (165 gained/4 lost); closure-complete +84 (88 gained/4 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. [Named delta/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-completed-name-delta.md). Lost admissions: `read_current_timer`, `use_mwaitx_delay`, `use_tpause_delay`, `use_tsc_delay`, all compiled but unchecked at delay externs. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2038aa1b6991` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Audit: 18,331 unique complete loads, 12 exact cached records; 303 failed loads retain named global successes. Recovery counters (29,694 executed/11,556 reused operations) include retries/replay; the accumulated active-window clock is not uninterrupted incremental latency.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12818 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 345 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 304 | P |
| loop_bound: infinite loop detected at insn # | 196 | U |
| verifier_limit: The sequence of # jumps is too complex. | 183 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 140 | V |
| pointer_provenance: # invalid mem access 'scalar' | 129 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 110 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `__ebpfos_bound_apic_call_read` 12807 (unavailable body or binding, SC); `__const_udelay` 12803 (not compiled, SC); `__ebpfos_bound_apic_call_write` 12788 (unavailable body or binding, SC); `__mod_zone_page_state` 12779 (not compiled, U); `fwnode_property_read_int_array` 12778 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause/idiom/callee rankings and named gradient flags are retained in `results/wk-history/wk-20261012T032234Z.tar.gz`; real compiler/KVM payloads remain in compressed P9 records. After pushed analysis/CSV, completed payloads retire; compressed cache inputs and compact named comparison tables remain.

Active P9 wave `wk-20261012T082200Z`: four host workers, six preparation workers; each guest four CPUs/4 GiB, limits unchanged. Compilation checkpoint: 17,932 originals (+101 gained/0 lost versus the completed run); admission/closure pending. Canonical inputs stay in place; P9 caches remain enabled. Fixture-free refresh image `5685a9928bbe` is built from pin `e538a77cc`, canonical configuration restored ([host repair/CSV](../../docs/history/wk-runs/wk-typed-store-image-e538a77cc-link-threads.md)); [Six-hub KVM check/CSV](../../docs/history/wk-runs/wk-hubs-20261012T092131448942Z.md) now completes: 4 compiled/0 own-body admitted/0 closed hubs; both copies reach body rejections. Full admission/closure remain pending.

Retirement checkpoint **80.08%** (from 93%): [retirement/CSVs](../../docs/history/wk-runs/wk-20261012T082200Z-disk-retention.md). Another 532 MB of inactive published scope/build payloads is retired. Compressed CAS uses host scratch; active unit/object paths link to identical blobs; exactly two WK image trees remain. Inputs/limits are preserved; 18,719 recent cache records pass CRC checks.

Full preparation is complete: 18,440 original/auxiliary bodies compiled, 18,437 load candidates; **16,228 exact records reused / 2,209 need KVM**, including 66 marked limited records within reuse. KVM batches are completing; full admission/closure pending ([checkpoint/CSV](../../docs/history/wk-runs/wk-20261012T082200Z-verification-checkpoint.md)). First fresh 128-name batch: 20 own-body admitted / 12 rejected / 96 unchecked at extern/binding stops; zero matched admission gains/losses. [Hub cleanup/publication repair/CSV](../../docs/history/wk-runs/wk-20261012T082200Z-hub-publication-race.md): scoped delta 0/0/0 with 13 records reused; two consumed files retained.
