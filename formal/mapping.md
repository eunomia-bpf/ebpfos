# Formal theorem-to-implementation mapping (M7)

## Source correspondence after the November20 sweep

Read against kernel `c6426300d83284b1a41d6fc039ca20944912e017` using Git objects,
not will's separate `a8b5e8dcc` checkout; parent `origin/main` at `88144b61bc21a3372f7c4bcbbccb8c3f791a7088`.
This is the coordinator-requested source mapping update, not a resumed six-hour
audit. No build, test or guest was run. The coordinator reports today's134-file,
869-theorem/lemma Lean development builds without sorry; this edit does not
revalidate that report or alter a theorem. Older PASS entries below retain their
historical dates/logs. A passing model build does not instantiate Linux bridges.

The appended status cell applies to EVERY guarantee row below, including the
historical F1 tables. Its M references resolve code AND test paths in the index;
the index supersedes old file:line navigation and old enforcement/test claims.
"Present" means source exists, not that its body proves the theorem. Existing
test files are not execution receipts. Missing tests have their deletion commit;
they were often retired by TESTCUT, not by a kernel/tools sweep row. Inventory
row numbers are CSV physical lines (header=1), covering removed sites in the
cited FILE, not claiming every listed site implements each theorem in that row.
Standalone `verifier/` algorithms and moved tests supply no production admission.
No proposed check is reintroduced by documenting a missing premise.

| Reference | Original code/test path | Current state | Removed sweep sites | Correspondence consequence |
|---|---|---|---|---|
| <a id="M01"></a>M01 | `formal/Instances/Examples/field_readers.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M02"></a>M02 | `formal/Instances/Examples/finite_records.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M03"></a>M03 | `formal/Instances/Examples/inplace_records.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M04"></a>M04 | `formal/Instances/Examples/inplace_records_example.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M05"></a>M05 | `formal/Instances/Examples/late_graph.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M06"></a>M06 | `formal/Instances/Examples/late_rules.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M07"></a>M07 | `formal/Instances/Examples/native_graph.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M08"></a>M08 | `formal/Instances/Examples/native_graph_example.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M09"></a>M09 | `formal/Instances/Examples/plugin.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M10"></a>M10 | `formal/Instances/Examples/plugin_host.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M11"></a>M11 | `formal/Instances/Examples/rolling.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M12"></a>M12 | `formal/Instances/Examples/x86_publication.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M13"></a>M13 | `kernel/arch/x86/kernel/text-poke-epoch.c` | present | kernel.csv rows 33-36 | stop_machine, release/acquire completion and sync_core survive; preflight/assertions removed; operation-idle/participant premises remain external. |
| <a id="M14"></a>M14 | `kernel/arch/x86/net/bpf_jit_comp.c` | present | kernel.csv rows 149, 167, 169-171, 296, 300 |  |
| <a id="M15"></a>M15 | `kernel/kernel/bpf/syscall.c` | present | kernel.csv rows 2-9, 19-26, 145-146, 221-222, 369 |  |
| <a id="M16"></a>M16 | `kernel/kernel/bpf/verifier.c` | present | kernel.csv rows 37-38, 94, 113, 172-175, 204-219, 257, 259, 266-269, 279, 298, 314-317, 345, 347-364, 370, 372-373 | check_component_field_authority is gone (kernel.csv215-216,65e0ecf34), not the old return-0 stub. Ordinary verifier memory analysis is not scope authority. |
| <a id="M17"></a>M17 | `kernel/kernel/ebpfos/function_contract.h` | present | kernel.csv rows 46 | cell_callable resolves an address; its result is ignored by binding_open_pure; it is not the old compatibility admission. |
| <a id="M18"></a>M18 | `kernel/kernel/ebpfos/function_entries.c` | present | kernel.csv rows 58-59, 153, 200, 226, 288-290, 295, 321-328, 331-332 | Entry publication/retirement survives; ownership, stopped-scan and expected-old-set admission removed; grace periods do not prove full modeled quiescence. |
| <a id="M19"></a>M19 | `kernel/kernel/ebpfos/function_entry_epoch.h` | present | kernel.csv rows 291 |  |
| <a id="M20"></a>M20 | `kernel/kernel/ebpfos/kernel_rule.c` | present | kernel.csv rows 39-41, 95 | Selection/cache exists; helper/context/scope eligibility removals do not establish ScopeAdmitted. |
| <a id="M21"></a>M21 | `kernel/kernel/ebpfos/operations.c` | present | kernel.csv rows 43-45, 119-125, 168, 178-179, 293, 312, 329-330, 374 |  |
| <a id="M22"></a>M22 | `kernel/kernel/ebpfos/rule_tasks.c` | present | kernel.csv rows 310 |  |
| <a id="M23"></a>M23 | `runtime/link/component_version.c` | present | tools.csv rows 212-220, 300-302, 307 |  |
| <a id="M24"></a>M24 | `runtime/link/component_version.py` | present | tools.csv rows 97-103 |  |
| <a id="M25"></a>M25 | `runtime/link/epoch_capture.h` | present | tools.csv rows 61-66 | Enumeration/copy loops survive; capacity/range/population checks were removed; enumeration is not a disjointness certificate. |
| <a id="M26"></a>M26 | `runtime/link/epoch_population.bpf.c` | present | tools.csv rows 72-73 |  |
| <a id="M27"></a>M27 | `runtime/link/epoch_snapshot.h` | present | tools.csv rows 51-60 | Copy/clear/backup/commit survive; stride, extent, overlap and readiness preflights do not discharge Valid/Ready. |
| <a id="M28"></a>M28 | `runtime/link/state_admission.c` | standalone only at `verifier/runtime/link/state_admission.c` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M29"></a>M29 | `runtime/link/state_contract.c` | standalone only at `verifier/runtime/link/state_contract.c` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M30"></a>M30 | `runtime/link/state_contract.py` | standalone only at `verifier/runtime/link/state_contract.py` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M31"></a>M31 | `runtime/tests/field_readers.bpf.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M32"></a>M32 | `runtime/tests/field_readers_check.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M33"></a>M33 | `runtime/tests/object_factory_check.c` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M34"></a>M34 | `runtime/tests/scalar_leaf_check.c` | absent; b4d831d9ac CONFORM: retire the separate cgroup entry publisher | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M35"></a>M35 | `runtime/tests/test_component_cgroup_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M36"></a>M36 | `runtime/tests/test_component_entries_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M37"></a>M37 | `runtime/tests/test_core_fields.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M38"></a>M38 | `runtime/tests/test_entry_link_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M39"></a>M39 | `runtime/tests/test_epoch_capture.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M40"></a>M40 | `runtime/tests/test_kernel_rule_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M41"></a>M41 | `runtime/tests/test_mixed_entry_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M42"></a>M42 | `runtime/tests/test_operations_entry_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M43"></a>M43 | `runtime/tests/test_owned_epoch_kvm.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M44"></a>M44 | `runtime/tests/test_state_contract.py` | standalone only at `verifier/runtime/tests/test_state_contract.py` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M45"></a>M45 | `runtime/tests/test_state_contract_kvm.py` | standalone only at `verifier/runtime/tests/test_state_contract_kvm.py` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M46"></a>M46 | `tests/test_byte_words.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M47"></a>M47 | `tests/test_entry_switch_state.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M48"></a>M48 | `tests/test_finite_transfer.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M49"></a>M49 | `tests/test_inplace_records.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M50"></a>M50 | `tests/test_local_contract_boundaries.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M51"></a>M51 | `tests/test_operations_preparation.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M52"></a>M52 | `tests/test_operations_retirement.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M53"></a>M53 | `tools/componentizer/component_link/link.cpp` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M54"></a>M54 | `tools/componentizer/effects/contract.h` | standalone only at `verifier/tools/componentizer/effects/contract.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M55"></a>M55 | `tools/componentizer/effects/differential.h` | standalone only at `verifier/tools/componentizer/effects/differential.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M56"></a>M56 | `tools/componentizer/effects/field_authority.h` | standalone only at `verifier/tools/componentizer/effects/field_authority.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M57"></a>M57 | `tools/componentizer/effects/field_certificate.h` | standalone only at `verifier/tools/componentizer/effects/field_certificate.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M58"></a>M58 | `tools/componentizer/effects/scalar.py` | standalone only at `verifier/tools/componentizer/effects/scalar.py` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M59"></a>M59 | `tools/componentizer/effects/scalar_certificate.h` | standalone only at `verifier/tools/componentizer/effects/scalar_certificate.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M60"></a>M60 | `tools/componentizer/effects/test_field_authority_consumer.cpp` | absent; 49dcab1d04 TREE: remove unregistered field effects harnesses | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M61"></a>M61 | `tools/componentizer/effects/test_field_certificate.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M62"></a>M62 | `tools/componentizer/effects/test_store_certificate.py` | absent; d5724826bb TESTCUT: apply approved host keep set and remove unused test support | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M63"></a>M63 | `tools/componentizer/migrate/contained_graph.cpp` | present | tools.csv rows 79-87, 241-246, 254-264, 268-269 | Generator/transformation survives; deleted admission does not establish plan validity, ownership, bounds or source/machine refinement. |
| <a id="M64"></a>M64 | `tools/componentizer/migrate/core_fields.cpp` | present | tools.csv rows 665-667, 760, 762 | Generator/transformation survives; deleted admission does not establish plan validity, ownership, bounds or source/machine refinement. |
| <a id="M65"></a>M65 | `tools/componentizer/migrate/side_fields.cpp` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. | Generator/transformation survives; deleted admission does not establish plan validity, ownership, bounds or source/machine refinement. |
| <a id="M66"></a>M66 | `tools/componentizer/migrate/test_version_pass.py` | present | No matching sweep row for this path; absence/move is not attributed to the sweep. |  |
| <a id="M67"></a>M67 | `tools/componentizer/migrate/value_relayout.cpp` | present | tools.csv rows 375-379, 547, 551, 553-557, 561-562, 725, 833 | Generator/transformation survives; deleted admission does not establish plan validity, ownership, bounds or source/machine refinement. |
| <a id="M68"></a>M68 | `tools/componentizer/migrate/version_pass.cpp` | present | tools.csv rows 361-366 | Generator/transformation survives; deleted admission does not establish plan validity, ownership, bounds or source/machine refinement. |
| <a id="M69"></a>M69 | `verifier/correspondence.py` | standalone only at `verifier/correspondence.py` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M70"></a>M70 | `verifier/runtime/link/state_admission.c` | standalone only at `verifier/runtime/link/state_admission.c` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |
| <a id="M71"></a>M71 | `verifier/tools/componentizer/effects/scalar_certificate.h` | standalone only at `verifier/tools/componentizer/effects/scalar_certificate.h` | No matching sweep row for this path; absence/move is not attributed to the sweep. | Disconnected from production admission; Lean does not prove this C++/C/Python checker sound. |

## Proof increment: typed pointer fields and certified component calls (2026-11-21)

This increment extends the former scalar/32-bit-field fragment with a general
word-cell typing model. It adds no production check or admission path. A typed
heap and register file, stable schema/live-target relation, and readable/writable
authority are explicit premises. No permission predicate executes in tick/run.
Call certificates carry an actual resolved finite component body, its derived
output-register types, and its instruction certificate; they do not assume the
call postcondition. call_exists proves the modeled call actually returns.

Focused validation: `lake build Core.TypedFields Instances.EBPFOS.TypedFields --wfail`.
Full validation: **PASS**, `lake build --wfail` on will, Lean4.19.0,
ELAN_HOME=/workspaces/elan, job1104/trial1795279804273924124, returncode0.
Log: `/workspaces/store/queue/job-1104/trials/1795279804273924124/worker.log`.
Earlier1103 failed on an import appended after declarations;87cb226083 moved
the import to the file beginning, the export target passed, and1104 checked
the entire Replacement target successfully before publication. This is proof checking,
not a restarted six-hour audit or a kernel/image build.

| New theorem | Implementing code / model correspondence | Check | Gap left |
|---|---|---|---|
| `Replacement.TypedFields.step_typed` | `formal/Core/TypedFields.lean`: Each load/store preserves heap typing and derives the next register typing. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.pointer_load` | `formal/Core/TypedFields.lean`: A load from a pointer-typed field yields a target with the declared live type. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.pointer_store` | `formal/Core/TypedFields.lean`: A certified pointer store has write authority and stores a live target of the field type. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.write_frame` | `formal/Core/TypedFields.lean`: A step preserves every cell outside its write address. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.scoped_access` | `formal/Core/TypedFields.lean`: Readable/writable authority within Visible derives the existing calculus Access premise. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.program_typed` | `formal/Core/TypedFields.lean`: Arbitrary finite certified instruction lists preserve typed heaps and output registers. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.program_frame` | `formal/Core/TypedFields.lean`: The entire component preserves every cell outside its syntactic store footprint. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.call_exists` | `formal/Core/TypedFields.lean`: A resolved certified component executes its finite body and returns a result. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.call_typed` | `formal/Core/TypedFields.lean`: An actual component call preserves heap typing and the certified output register interface. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.call_frame` | `formal/Core/TypedFields.lean`: An actual component call preserves cells outside its resolved body write footprint. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.TypedFields.call_then_continue` | `formal/Core/TypedFields.lean`: The returned typed interface composes with a certified caller continuation. | Focused Lean target above; full Replacement build | Word-cell model, not byte-addressed C memory. Allocation/lifetime stability, ABI/stack clobbers and native/compiler/JIT simulation remain explicit bridges. |
| `Replacement.EBPFOS.TypedFields.certified_pointer_load` | `formal/Instances/EBPFOS/TypedFields.lean`: matches Linux bpf_insn fields for LDXDW0x79 or STXDW0x7b, resolved nonnegative offset, alignment and nonwrapping address, then transports typed-word results. Existing native counterpart is `kernel/kernel/bpf/verifier.c` memory/BTF access analysis; standalone field certificates under `verifier/` are not production authority. | Focused Lean target above; full Replacement build | Opcode shape is not compiler/JIT refinement. Base-pointer provenance, 8-byte packing/overlap, live allocator-owned targets, instruction-PC execution and CALL/return ABI still need bridges. |
| `Replacement.EBPFOS.TypedFields.certified_pointer_store` | `formal/Instances/EBPFOS/TypedFields.lean`: matches Linux bpf_insn fields for LDXDW0x79 or STXDW0x7b, resolved nonnegative offset, alignment and nonwrapping address, then transports typed-word results. Existing native counterpart is `kernel/kernel/bpf/verifier.c` memory/BTF access analysis; standalone field certificates under `verifier/` are not production authority. | Focused Lean target above; full Replacement build | Opcode shape is not compiler/JIT refinement. Base-pointer provenance, 8-byte packing/overlap, live allocator-owned targets, instruction-PC execution and CALL/return ABI still need bridges. |

The first gap is narrowed, not closed: direct finite component-call composition
now carries authority, register types and write footprints in the model; decoded CALL resolution and modeled stack/register preservation are supplied
by the next increment; recursive execution and the native bridge remain open.
The 64-bit field source map is a certificate over resolved model operations,
not a claim that arbitrary emitted or JIT code already simulates them. Untrusted
writers/native callers still have to preserve the declared preconditions.

## Proof increment: decoded BPF CALL/EXIT and typed call frames (2026-11-21)

The second increment supplies an executing finite call-frame model. enter saves
PC+1, caller registers and caller-local stack, installs a fresh stack/FP, and
body executes the certified typed-field instructions. leave returns R0, restores
R6-R10 and caller stack/frame chain, and retains actual caller-clobbered bits
without pointer-type claims for them. The model permits callee writes to saved
registers; the return theorem derives restoration. No check runs in production.

| New theorem | Code / statement | Check | Remaining correspondence gap |
|---|---|---|---|
| `Replacement.TypedCalls.entry_registers_typed` | `formal/Core/TypedCalls.lean`: Call entry preserves input register types and gives the allocated FP its live stack type. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.return_registers_typed` | `formal/Core/TypedCalls.lean`: Returned R0 and restored R6-R10 are typed; caller-clobbered registers claim scalar bits only. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.invoke_exists` | `formal/Core/TypedCalls.lean`: Executing enter/body/leave actually yields a returned state. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.return_program_counter` | `formal/Core/TypedCalls.lean`: An actual completed call returns to the saved caller PC+1. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.return_stack` | `formal/Core/TypedCalls.lean`: An actual completed call restores caller-local stack and the outer frame chain. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.return_callee_saved` | `formal/Core/TypedCalls.lean`: Each register R6-R10 equals the saved caller value after return. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.return_result` | `formal/Core/TypedCalls.lean`: R0 equals the value the callee body produced, not a recomputed caller value. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.invoke_typed` | `formal/Core/TypedCalls.lean`: Certified body execution plus a live allocated frame derives typed heap and return interface. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.TypedCalls.invoke_frame` | `formal/Core/TypedCalls.lean`: The call preserves every heap cell outside its body store footprint. | Focused Core.TypedCalls target; full Replacement build | Heap remains word-cell based; stack is separate modeled local storage. Fresh allocation/disjointness, stack-spill address mapping, liveness, nested execution and hardware ABI/JIT simulation remain open. |
| `Replacement.EBPFOS.TypedCalls.decode_relative_call` | `formal/Instances/EBPFOS/TypedCalls.lean`: Decode signed 32-bit pseudo-call displacement relative to PC+1, including backward calls. | Focused Instances.EBPFOS.TypedCalls and Instances.EBPFOS export; full Replacement build | Function-table membership/body correspondence, instruction-address fetch, stack-spill byte semantics, rewritten call targets, native_frame/custom registers, exception/tail calls, LLVM and x86 simulation remain premises or later bridges. |
| `Replacement.EBPFOS.TypedCalls.call_instruction_executes` | `formal/Instances/EBPFOS/TypedCalls.lean`: The matching0x85 pseudo-call produces the model enter transition. | Focused Instances.EBPFOS.TypedCalls and Instances.EBPFOS export; full Replacement build | Function-table membership/body correspondence, instruction-address fetch, stack-spill byte semantics, rewritten call targets, native_frame/custom registers, exception/tail calls, LLVM and x86 simulation remain premises or later bridges. |
| `Replacement.EBPFOS.TypedCalls.exit_instruction_executes` | `formal/Instances/EBPFOS/TypedCalls.lean`: The0x95 instruction dispatches to the actual modeled leave operation. | Focused Instances.EBPFOS.TypedCalls and Instances.EBPFOS export; full Replacement build | Function-table membership/body correspondence, instruction-address fetch, stack-spill byte semantics, rewritten call targets, native_frame/custom registers, exception/tail calls, LLVM and x86 simulation remain premises or later bridges. |
| `Replacement.EBPFOS.TypedCalls.encoded_call_returns_typed` | `formal/Instances/EBPFOS/TypedCalls.lean`: Decoded CALL, certified finite body, and EXIT return typed state, caller PC, stack and frames. | Focused Instances.EBPFOS.TypedCalls and Instances.EBPFOS export; full Replacement build | Function-table membership/body correspondence, instruction-address fetch, stack-spill byte semantics, rewritten call targets, native_frame/custom registers, exception/tail calls, LLVM and x86 simulation remain premises or later bridges. |
| `Replacement.EBPFOS.TypedCalls.decoded_component_typed` | `formal/Instances/EBPFOS/TypedCalls.lean`: Execution fetches the body from the decoded target table before invoking it; an unrelated body certificate cannot certify another target. | Focused Instances.EBPFOS.TypedCalls and Instances.EBPFOS export; full Replacement build | Function-table membership/body correspondence, instruction-address fetch, stack-spill byte semantics, rewritten call targets, native_frame/custom registers, exception/tail calls, LLVM and x86 simulation remain premises or later bridges. |

Native source navigation at kernelc6426300d8: kernel/bpf/core.c:2182 documents
R1-R5 clobber/R6-R9 preservation/R0 return; JMP_CALL_ARGS:2191 uses
insn+imm+1. arch/x86/net/bpf_jit_comp.c:2980 handles CALL and:3331 handles EXIT,
including native_frame variants. These are existing implementation references,
not discharged machine-code refinements. The source-map theorem explicitly
executes body lookup (bodies target=some code); real ELF/linker metadata must
instantiate that table. Initial heap/register typing and a live allocated FP
remain explicit, and the body fragment is finite typed-field operations.

Focused targets passed with --wfail. Full `lake build --wfail`: **PASS**,
job1105/trial1795280279878297342, returncode0, before push. Log:
`/workspaces/store/queue/job-1105/trials/1795280279878297342/worker.log`.
No sorry, project axiom or third-party library is introduced. formal/design.md is unchanged.

## Proof increment: queued lineage, cancellation and retirement drain (2026-11-21)

This increment extends the existing RuleSelection.Step, not a parallel queue
calculus. Successful pending cancellation is modeled explicitly; it removes a
queued token and never removes an active callback. Existing preservation,
fixed-choice simulation, origin and memory-invariant proofs cover this new case.
No scheduler or production admission check is added.

| New theorem | Code / statement | Check | Remaining correspondence gap |
|---|---|---|---|
| `Replacement.RuleSelection.task_choice_from_record` | `formal/Core/RuleSelection.lean`: A coherent task selects exactly the recorded origin configuration. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.queued_history_configuration` | `formal/Core/RuleSelection.lean`: After arbitrary live histories, every queued descendant retains its root choice and every selected provider remains resident. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.active_history_configuration` | `formal/Core/RuleSelection.lean`: After arbitrary live histories, an in-flight/resumed descendant retains its root choice and selected resident providers. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.enqueue_preserves_lineage` | `formal/Core/RuleSelection.lean`: An actual queue event copies its actual active parent choice/origin and supplied work input. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.resume_preserves_lineage` | `formal/Core/RuleSelection.lean`: An actual resume moves the queued task unchanged to the active slot and removes only that queue token. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.action_history_configuration` | `formal/Core/RuleSelection.lean`: A later actual action uses the original root scope/provider despite arbitrary intervening rule/context updates. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.active_blocks_retirement` | `formal/Core/RuleSelection.lean`: A referenced in-flight provider cannot satisfy retirement Unreferenced. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.retirement_requires_drain` | `formal/Core/RuleSelection.lean`: Any actual step removing an already resident provider entails pre-step cache, active and queued drain. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.retired_state_has_no_references` | `formal/Core/RuleSelection.lean`: A nonresident provider after a well-formed actual step has no remaining cache/active/queue reference. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.finish_keeps_queued_lease` | `formal/Core/RuleSelection.lean`: Finishing a parent operation leaves pending descendants and their provider residency intact. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.cancel_preserves_other_work` | `formal/Core/RuleSelection.lean`: Successful cancellation removes just its pending token, preserving all active and other queued work. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |
| `Replacement.RuleSelection.cancellation_keeps_active_lease` | `formal/Core/RuleSelection.lean`: Cancellation cannot discharge an already active callback lease or its selected provider residency. | Focused Core.RuleSelection --wfail; full Replacement build | Native queue capture/resume/cancel hooks, complete reference accounting, all callback kinds and scheduler progress still require a bridge. This proves safety, not eventual finite-time drain. |

The retirement result is an inversion of actual allowed transitions, not a
claim that Linux scheduling supplies Unreferenced. Outstanding callbacks can
keep code alive forever. Cache references also matter; draining just the parent
or just the queue is insufficient. Cancellation races are interleaved with resume:
only pending work is removed, while executing work keeps its separate lease.

Source navigation at kernelc6426300d8: kernel_rule.c298-305 gets an inherited
cached decision;345-352 offers quiescent inheritance. rule_tasks.c38 releases a
task decision, and105 handles task resume. function_entries.c268-318 retains
quiescence/retirement mechanisms. However targeted source inspection found no
eBPFOS capture/restore hook in include/linux/workqueue_types.h, timer_types.h,
wait.h, kernel/workqueue.c or kernel/time/timer.c. Thus timers/work items/wait
entries can instantiate the model only once their actual capture, lifetime and
release transitions are connected; those native facts are NOT claimed here.
The old model's retire constructor already required Unreferenced; this work
makes the full history and cancellation consequences explicit instead of
claiming that assumption was proved about kernel reclamation. Sweep removal of
entry scan adapters (kernel.csv288-293) remains a correspondence gap.

Focused Core.RuleSelection and Instances.RollingUpgrade.RuleSelection passed.
Full `lake build --wfail`: **PASS**, job1107/trial1795280759799421199, rc0,
before push. Log: `/workspaces/store/queue/job-1107/trials/1795280759799421199/worker.log`.
Initial1106 exposed the missing cancel case in Rolling.Rules.accepted_step;
that resource-preserving case was added, its focused target passed and the
whole Replacement build then passed. No sorry, project axiom or third-party library. formal/design.md remains unchanged.

<!-- SAFETY correspondence start -->
## Proof increment: allocator roots and finite reachable transfer (2026-11-21)

`Core/RootDiscovery.lean` extends the existing `NativeArena`/`NativePointer`/
`PointerTransfer` development. It does not introduce another allocator or a
production root scanner. Every modeled allocator root slot is enumerated by
the existing finite `indices`; root pointers seed a graph of typed pointer
fields. A scan removes one discovered object from the remaining finite
inventory. The inventory size supplies enough fuel, even with cycles, aliases,
duplicate roots, NULL, interior and one-past pointers. One-past references retain
their object; they confer no dereference permission. Scalar bits never create
an edge. `discovery_exact` derives both soundness and completeness, rather than
assuming that the supplied discovered set is closed or complete.

The resulting reachable plan is passed to the EXISTING `PointerTransfer.copy`.
Its reachable fields have the new representation; destination fields outside
the plan are unchanged by copying. `allocated_reachable_transfer` uses the
EXISTING reserve/allocate/fill primitives and proves allocation validity,
reachable-field transfer, and translation of the enumerated root word list.
Root-list translation is not a proof of physical root-slot publication.

Native/source navigation (not an execution refinement):
`tools/componentizer/migrate/object_roots.h:63-82` finds owner-argument loads;
`static_roots.cpp:96-167` binds configured static spans and explicitly leaves
dynamic population completeness open; `contained_graph.cpp:118-123,151`
requires owned stable roots/aliases and quiesced users. Kernel
`c6426300d8:kernel/ebpfos/operations.c:181-195` allocates operation storage,
not a complete inventory of Linux objects/roots. Related existing examples/tests
are `formal/Instances/Examples/native_graph.c`, `native_graph_example.c`,
`runtime/tests/test_static_roots_kvm.py` and
`tools/componentizer/migrate/test_contained_graph.py`; none was run for this
proof increment and none establishes arbitrary allocator completeness.
Deleted `epoch_capture.h` preconditions are tools.csv rows61-66 (M25), and
contained-graph admissions rows79-87,241-246,254-264,268-269 (M63). No deleted
check is restored or treated as a discharged premise.

Remaining premises: a complete, stable finite allocator slot/object inventory;
faithful typed fields and root words; bounds/nonwrapping placements; disjoint
fresh destination; no hidden roots outside the inventory unless separately
accounted for; quiescent source/root contents; generated-code/native execution
and root publication correspondence. The theorem does not derive that Linux
meets these premises. Concurrency and compiler/JIT bridges remain later steps.

Focused validation: `lake build Core.RootDiscovery --wfail` PASS on will,
Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1108/trial1795281401242525022, returncode0.
Log: `/workspaces/store/queue/job-1108/trials/1795281401242525022/worker.log`;
Replacement and transitive imports built successfully before push.
No kernel/image build or audit was started.

All names below have prefix `Replacement.RootDiscovery`; implementation is
`formal/Core/RootDiscovery.lean`. Each row is checked by the focused Lean target
and full Replacement target, with native source/test/remaining premises as above.

| Theorem | Proved connection | Native gap |
|---|---|---|
| `enabled_iff` | Scan readiness is a root or an edge from a visited object. | Faithful typed edge extraction. |
| `walk_exact` | Inventory-length fuel yields exactly the inductively reachable nodes. | Complete finite inventory and initially sound visited set. |
| `discovery_exact` | Fin enumeration discharges inventory coverage and derives exact reachability. | Fin inventory must correspond to native live objects. |
| `discovered_root` | Every root object is visited. | Native root inventory. |
| `discovered_successor` | All outgoing targets of visited objects are visited. | Stable native graph. |
| `allocator_root_enumerated` | Every finite allocator-owned slot occurs in the root list. | Actual allocator slot enumeration. |
| `allocator_root_discovered` | Every non-NULL owned root retains its target object. | Typed native root words. |
| `pointer_field_edge` | A typed pointer field creates its target edge. | Native field typing/layout. |
| `graph_edge_exact` | Every edge and only an actual typed pointer field creates a target. | Faithful graph-to-memory representation. |
| `pointer_target_discovered` | Pointers out of a visited object retain their targets. | Native lifetime discipline. |
| `owned_discovery_exact` | Owned-root traversal is exactly graph reachability. | External/hidden roots accounted for separately. |
| `reachable_plan_exact` | Copy-plan membership is exactly discovered-object membership. | Native plan generation/refinement. |
| `reachable_copy` | Every field reached from owned roots has its new encoded value. | Typed stable source, disjoint placements. |
| `unreachable_field_unchanged` | Copying leaves destination fields outside the discovered plan unchanged. | Byte/native store correspondence; fill is a separate phase. |
| `allocated_reachable_transfer` | Successful existing allocation plus derived plan preserves reachable fields and rewrites all enumerated root words. | Allocator/hidden-root completeness, quiescence and physical publication. |


## Proof increment: typed fields under shared-memory TSO interleavings (2026-11-21)

`formal/Core/ConcurrentFields.lean` lifts the existing `TypedFields` programs
over the EXISTING `X86TSO` memory machine. Each CPU has its own registers,
derived register types and remaining instruction list; all CPUs share memory
and FIFO write buffers. A program step consumes its actual head instruction.
Loads forward the latest local buffered value, stores enqueue, and environment
steps reuse `X86TSO.Step` for flush/fence/exchange and external writers. This is
not a second memory semantics. `execution_memory` and `run_memory` preserve
the entire original TSO event trace. The existing `X86TSO.store_buffering`
counterexample still rules out assuming sequential consistency.

The type invariant includes committed memory, EVERY pending buffered write,
EVERY CPU register file, and each remaining program certificate. Arbitrarily
many interleaving CPUs and finite prefixes/infinite-run positions preserve it.
Other threads may write the same field; disjoint thread heaps are not assumed.
Read results, including forwarded pointer values, satisfy the fixed live-target
relation. Authority remains proof evidence derived from the consumed program
certificate, never an instruction-time permission test.

For a common functional invariant, `Preserves I address value` requires a write
to preserve I for any I-satisfying memory encountered at its eventual commit.
`StableStep` supplies this semantic rely/guarantee for EVERY store/exchange,
including native/trusted/environment writers, and initially buffered writes
carry it too. This is stronger than preservation only at issue time. The
existing component `Covered`/`Respects` envelope discharges it when the actual
declared source write is known (`covered_write_stable`). Type and write
authority alone do not discharge it. Invariants needing multi-write lock
protocols require their own protocol/atomicity argument; this theorem does not
silently treat those writes as one atomic transaction. A buffered local view
is not a snapshot spanning several interleaved loads.

Native navigation at kernel `c6426300d8`: `arch/x86/net/bpf_jit_comp.c:2660-2665`
emits STX including DW; `kernel/bpf/core.c:2346-2379` contains atomic exchange/
compare-exchange paths. These locations do NOT prove emitted-code semantics,
alignment/atomicity or compiler correctness. The former authority adapter was
deleted (M16, kernel.csv215-216,65e0ecf34); nothing restores it here. Existing
`runtime/tests/test_core_fields.py` and
`formal/Instances/Examples/x86_publication.c` are limited field/publication
examples, not tests of arbitrary typed-field concurrency. No native/guest
test execution or complete native concurrency test is claimed for this step.

Remaining premises: fixed schema and live-target relation throughout the run;
initial typed memory/registers/buffers and per-CPU certificates; typed external
writes (the explicit environment rely); normal coherent aligned atomic cells,
FIFO store buffers and the existing TSO fence/exchange rules; all-writer
functional preservation when claiming a shared invariant. Addresses/values
are model Nats: byte overlap, wraparound, tearing, MMIO/non-temporal accesses,
allocation/free/reuse, actual caller/callee execution, native/compiler/JIT
refinement and source synchronization are not derived. No fairness or eventual
flush is needed for these safety results, and no progress bound is claimed.
Composition of this TSO data trace with RuleSelection/switch/call traces remains
open; this increment does not declare the whole concurrency gap closed.

Focused validation: `lake build Core.ConcurrentFields --wfail` PASS on will,
Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1109/trial1795282021060535822, returncode0.
Log: `/workspaces/store/queue/job-1109/trials/1795282021060535822/worker.log`;
Replacement and transitive imports built successfully before push.
No image/kernel build or audit was started.

All names below have prefix `Replacement.ConcurrentFields`; their implementation
is the Core file above, checked by that focused target and the full Replacement
target. Native code/test correspondence and its open premises are stated above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `enqueue_buffered` | Enqueue retains all old write evidence and adds the new write. | New write satisfies its declared predicate. |
| `flush_buffered` | FIFO-head commit retains every remaining buffered obligation. | Actual existing TSO flush. |
| `covered_write_stable` | Existing component envelope yields delayed-write preservation. | Actual declared source command and all-member envelope. |
| `shared_step` | Shared invariant and buffered obligations survive every TSO transition. | All issued writes satisfy a predicate implying preservation. |
| `typed_write` | A field-compatible value preserves heap typing. | Fixed schema/live-target relation. |
| `typed_shared_step` | Typed memory and buffers survive TSO steps. | Typed writes from every writer. |
| `pending_typed` | Latest matching buffered value has its field type. | All buffered entries typed. |
| `read_typed` | Both forwarded and committed reads are typed. | Initially typed shared state. |
| `issue_memory_step` | A field instruction delegates exactly to an existing TSO step. | Resolved model instruction/address. |
| `step_memory` | Every lifted transition has the same TSO memory event. | Native trace bridge still open. |
| `issued_write_typed` | A certified instruction issues a field-compatible write. | Typed source registers. |
| `issue_typed` | Executing the actual program head preserves all CPU certificates and types. | Initial WellTyped state. |
| `step_typed` | Arbitrary instruction/environment interleavings preserve typing. | Explicit typed environment rely. |
| `execution_typed` | Every finite interleaved execution preserves typing. | Same initial premises. |
| `run_typed` | Every position of an infinite run preserves typing. | Same initial premises; no liveness claim. |
| `execution_memory` | Finite execution projects to the identical TSO trace. | Not an SC or native refinement. |
| `run_memory` | Infinite execution projects to the identical TSO state/event stream. | Same native correspondence gap. |
| `instruction_access` | Actual certified head gives visible read/write authority. | Authority-to-scope visibility and native authority correspondence. |
| `issue_other_thread` | Issuing one CPU instruction leaves other CPU registers/types/code unchanged. | Shared memory may still change. |
| `shared_pointer_read` | Shared/forwarded pointer values satisfy the live-target relation. | Stable live relation, no free/reuse proof. |
| `invariant_step` | A stable-write step preserves committed invariant and pending guarantees. | Every issued write is stable at delayed commit. |
| `invariant_execution` | Every finite stable-write interleaving preserves the common invariant. | All writers, including trusted/native. |
| `invariant_run` | Every position of a stable-write run preserves the common invariant. | Same all-writer evidence. |
| `apply_buffer_invariant` | Applying a CPU's entire pending buffer preserves the invariant. | Each buffered write is stable. |
| `buffered_view_invariant` | Each individual buffered view satisfies the common invariant. | Not a multi-load snapshot. |
| `protected_cell_step` | A cell excluded from pending and issued writes is unchanged by any TSO step. | All writers and prior buffered writes included. |


## Proof increment: captured configurations composed with TSO data (2026-11-21)

`formal/Core/RuleTSO.lean` composes EXISTING `RuleSelection` states/steps with
`ConcurrentFields.Machine` as their generic resource. No original theorem or
selector/memory transition is replaced. Original selection, rule update,
begin/action, enqueue/resume/cancel, finish and retirement steps remain intact.
An additional composition transition delegates natural silent flushes to
`X86TSO.Step`, including when no operation is active or after its finish.

`BodyBridge` states the component-model action/data correspondence explicitly.
For a concrete finite field-program body the bridge is PROVED, not assumed:
`fieldBody` binds provider, entry and local program offset to the actual
remaining CPU code, then uses the existing field issue primitive.
`field_body_bridge` derives `ConcurrentFields.Step` from those equations.
`field_execution` therefore needs no caller-supplied arbitrary model bridge.
It still assumes that the component-code table and CPU/program binding model
the intended execution; it does not decode native/BPF instructions.

Finite and infinite live traces are the SAME captured-choice traces, with
identical data observations, origins, queued/in-flight choices and providers.
All-thread typing and shared-memory invariant results survive rule/queue
metadata interleavings and late natural flushes. Data projection erases only
outer bookkeeping. Its `WithIdle` closure permits an unchanged silent state
for metadata; it never calls that idle an actual TSO flush. Actual natural
flushes remain real existing TSO steps. They do not reread a new rule result.
`finish_then_flush` explicitly admits the two-step finish/flush execution.

Scope/provider consistency is a LOGICAL dispatch result, not an assertion that
the selected native body has the proper authority. `StableBody` retains the
all-writer delayed-commit guarantee from ConcurrentFields. Retirement still
extracts the original cache/active/queued `Unreferenced` premise. This is not
a theorem that all TSO buffers are empty at code retirement, or that native
root/data lifetime accounting is complete. A late flush does not execute
retired code. Changing layouts/freeing data needs its own drain/lifetime proof.

Native navigation remains kernel `c6426300d8:kernel/ebpfos/kernel_rule.c:298-305,
345-352` for inherited decisions, `rule_tasks.c:38,105` for task lifetime/resume,
and `function_entries.c:268-318` for publication/retirement. STX emission is
`arch/x86/net/bpf_jit_comp.c:2660-2665`. These are not native trace refinements.
Deleted authority and stopped-frame scan adapters remain absent (M16/M18;
kernel.csv215-216,288-293). Existing kernel-rule/owned-epoch tests (M40/M43)
and x86_publication.c (M12) are limited mechanism tests; none was run here,
and no native combined rule/TSO/typed-field concurrency test is claimed.

Remaining premises: initial rule WellFormed state, all-CPU WellTyped state,
fixed schema/live relation, typed external-write rely, normal coherent aligned
atomic TSO cells and FIFO buffering, native code/CPU/task/scope binding and
authority correspondence, all-writer stability for shared functional invariants.
Concrete physical text publication/switch simulation, CALL/EXIT frames,
allocation/free/reuse and byte/native/compiler/JIT correspondence remain open.
RuleSelection.update is a logical rule update, not an assumed hardware text
transaction. This increment does not claim full Linux concurrency or an
unconditional no-gap result; it adds the joint model theorem with named premises.

Focused validation: `lake build Core.RuleTSO --wfail` PASS on will, Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full validation: **PASS**, `lake build --wfail`,
job1110/trial1795282591472968373, returncode0. Log:
`/workspaces/store/queue/job-1110/trials/1795282591472968373/worker.log`.
Replacement and transitive imports built successfully before push.
No kernel/image build, guest run or audit was started.

All names below have prefix `Replacement.RuleTSO`; implementation is the Core
file above. Every row is checked by the focused target and full Replacement
target; native source/test correspondence and remaining premises are above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `field_body_bridge` | Provider/entry/offset-bound field body executes the existing field machine. | Native component-code and task/CPU binding. |
| `flush_wellformed` | Updating only the TSO resource preserves all rule invariants. | Existing metadata WellFormed state. |
| `preservation` | Rule and natural-flush transitions preserve rule invariants. | Original selection lifetime premises. |
| `reference_step` | One live composite step is the identical fixed-choice step. | WellFormed origin/choice accounting. |
| `consistency` | Every finite live trace is the same captured-choice trace. | Same initial rule premise. |
| `infinite_consistency` | The same state/event stream satisfies fixed-choice execution. | No progress/fairness conclusion. |
| `data_step` | Each composition step is an existing field step or a silent unchanged resource. | Named BodyBridge for generic bodies. |
| `memory_step` | Each step projects to actual TSO or a metadata idle. | No idle is passed off as a TSO flush. |
| `data_trace_append` | Data projection preserves concatenation and exact observations. | Only bookkeeping labels erased. |
| `memory_execution` | Finite composite execution projects to the original TSO with metadata idles. | Existing TSO/platform premises. |
| `memory_run` | Infinite state/event stream projects to the same TSO transitions/idles. | Same premises, no eventual flush. |
| `typed_step` | Rule bookkeeping/field execution/late flush preserve all-CPU typing. | Initial typed state and model body bridge. |
| `typed_execution` | Every finite composite interleaving remains typed. | Fixed schema/live relation and external rely. |
| `typed_run` | Every position of an infinite composite run remains typed. | Same premises. |
| `written_step` | Every projected write inherits the body's delayed-write guarantee. | StableBody for all actual writers. |
| `invariant_step` | Composite step preserves committed invariant and buffered guarantees. | Initial committed/buffered guarantee. |
| `invariant_execution` | Finite interleavings preserve the common functional invariant. | All-writer stability. |
| `invariant_run` | Every infinite-run position preserves the common invariant. | Same stability, not serializability. |
| `origin_step` | Metadata or natural flush never rewrites an existing operation origin. | Recorded origin. |
| `origin_history` | A recorded origin survives arbitrary composite history. | Same recorded origin. |
| `queued_configuration` | Pending work retains the initial origin choice and resident providers. | Complete logical queue accounting. |
| `active_configuration` | In-flight work retains the initial origin choice and resident providers. | Complete logical active accounting. |
| `retirement_requires_drain` | Disappearing code residency requires the original cache/active/queue drain. | Not native accounting or TSO/data-layout drain. |
| `action_configuration` | Each action uses its recorded scope/provider through all updates/flushes. | Native dispatch/authority bridge remains. |
| `finish_then_flush` | A previously issued write can flush after its operation finishes. | Actual FIFO TSO flush, stable data lifetime. |
| `joint_execution` | Finite execution jointly has captured choice, typing and exact TSO projection. | Generic body correspondence named explicitly. |
| `joint_run` | Infinite execution jointly has captured choice, typing and exact TSO stream. | Same initial/model premises. |
| `field_execution` | Concrete finite component field code instantiates the joint theorem with a proved bridge. | Native/compiler/JIT and physical switch/call bridges. |


## Proof increment: regions of one interleaved TSO machine (2026-11-21)

`formal/Core/TSORegions.lean` supplies the shared-memory projection needed to
combine cold publication with running data threads. It uses ONE existing
global `X86TSO.Machine`; it does not assume independently running code/data
machines. A mathematical `Region` embeds local addresses into global memory
and selects exactly those addresses. Its address injectivity is derived.
`project` decodes memory values and filters every CPU's write buffer in order.
`pending_project` proves preservation of the NEWEST matching buffered value,
not merely occurrence of a matching value. Arbitrary value decoding is allowed;
native encoding fidelity is a separate premise, not inferred from decoding.

Every global load/store/flush/fence/exchange projects to an existing TSO step
or a silent unchanged state outside the region. Other-region writes and
flushes do not modify the projected state. Finite projected idles can be
erased, yielding an actual original TSO execution with exact decoded load
results. Infinite runs retain those idles: an infinite other-region workload
does not imply infinite local progress. Two Sum-address regions are constructed
without assuming an address-partition axiom, and both projections are proved
for the SAME global run. No converse reconstruction/merge theorem drops the
cross-region FIFO order of that global run.

Global buffer drain implies each projected buffer is empty. Both complementary
Sum regions empty imply the global buffer is empty. Crucially, one region alone
does NOT: `one_region_is_not_global_drain` gives a concrete pending other-region
write with an empty left projection. Thus code-publication completion cannot
be substituted for the globally drained fence/stop acknowledgment premise.
Global fences/exchanges retain their ORIGINAL full-buffer-empty requirement.

This increment is the region-projection foundation, not yet the complete
publication/data coupled step proof. Existing `TSOPublication.Step` admits only
the publisher's code writes/flushes/observations and parks other code writers.
The next composition must show actual publication steps while unrelated data
steps project to idles, preserve its remaining patch program, and carry native
participant/synchronization and address/code/data separation premises explicitly.
It must not simply remove `X86Switch.commit`'s old quiet premise. CALL/EXIT,
allocation/free/reuse and native/compiler/JIT instruction refinement remain open.

Native navigation at kernel `c6426300d8` remains
`arch/x86/kernel/text-poke-epoch.c` (M13), `kernel/ebpfos/function_entries.c`
(M18) and STX emission `arch/x86/net/bpf_jit_comp.c:2660-2665` (M14).
These execute raw stores/publication; no runtime region selector/check is
introduced or proposed. The Region selector is proof notation only. Removed
text-publication preflights (kernel.csv33-36) and stopped-frame adapters
(288-293) remain absent and do not discharge native premises. Existing
`formal/Instances/Examples/x86_publication.c` is a limited publication example,
not a native test of this arbitrary-region/interleaving theorem. No native or
guest test was run; the counterexample and theorems are Lean-checked.

Premises: normal coherent aligned atomic TSO locations and FIFO buffers;
faithful stable native address embeddings/selectors and value decoding when
instantiated on machine addresses; no tearing/wrap/MMIO/non-temporal effects.
Sum-region partition correctness is derived for that model address type, not
for Linux's actual code/data addresses. No fairness or eventual flush is assumed
or proved. Native alias/lifetime/participant and instruction-fetch correspondence
remain named obligations. Original X86TSO/RuleTSO/X86Switch theorems are unchanged.

Focused validation: `lake build Core.TSORegions --wfail` PASS on will,
Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1111/trial1795283315813626208, returncode0.
Log: `/workspaces/store/queue/job-1111/trials/1795283315813626208/worker.log`;
Replacement and transitive imports built successfully before push.
No image/kernel build or audit was started.

All names below have prefix `Replacement.TSORegions`; implementation is the
Core file above, checked by the focused and full Replacement targets. Native
code/test correspondence and remaining premises are described above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `select_embed` | Each embedded local address selects itself. | Exact mathematical region lens. |
| `embed_injective` | Distinct local addresses cannot share the same global embedding. | Native embedding correspondence. |
| `embed_eq` | Global embedded equality is precisely local address equality. | Same correspondence. |
| `outside_address` | An unselected global address aliases no address of this region. | Exact selector, not a runtime lookup. |
| `writes_append` | Projected write buffers preserve append/FIFO order. | Existing FIFO TSO semantics. |
| `memory_inside` | An inside raw write projects to its exact decoded local write. | Value decoding fidelity for native claims. |
| `memory_outside` | An outside raw write changes no local memory cell. | Native region disjointness. |
| `pending_project` | Newest pending matching write commutes with projection. | Actual global buffer contents/order. |
| `read_project` | Forwarded or committed global load gives the exact projected result. | Existing coherent atomic read semantics. |
| `buffers_put` | Per-CPU queue update commutes with projection. | CPU index correspondence. |
| `enqueue_inside` | Inside store enqueues the exact local write. | Actual global store. |
| `enqueue_outside` | Outside store leaves the entire projected state unchanged. | Stable disjoint region. |
| `project_step` | Each global TSO transition projects to TSO or an outside idle. | Original global fence/exchange drain retained. |
| `trace_append` | Projected event traces preserve concatenation/decoded results. | Only outside-region events erased. |
| `project_execution` | Finite global execution projects with explicit idles. | No independent-machine assumption. |
| `erase_idles` | Finite unchanged silent steps can be removed. | Does not establish infinite progress. |
| `project_execution_exact` | The projected finite trace is an actual original TSO execution. | Same global execution witness. |
| `project_run` | Infinite global run projects with its real idle positions. | No fairness claim. |
| `drained_projects` | Global CPU buffer empty implies local projected buffer empty. | Actual global drain. |
| `simultaneous_regions` | Complementary region projections share one global interleaving. | Native partition/encoding bridge open. |
| `both_regions_drained` | Both complementary Sum queues empty imply global queue empty. | Complete Sum partition; not one-region drain. |
| `one_region_is_not_global_drain` | Concrete other-region pending-write counterexample. | Prevents replacing global acknowledgment with local emptiness. |


## Proof increment: publisher and data work on one TSO memory (2026-11-21)

`formal/Core/ConcurrentPublication.lean` now instantiates the region projection
with actual coupled steps. One global TSO memory carries the remaining local
publication-write program. The publisher consumes its actual head, encoding
the value and storing at the embedded code address. Other CPUs, including the
publisher CPU between its code stores, may load anywhere, enqueue unrelated
data writes, exchange unrelated data, fence, and naturally flush. Every coupled
step is proved to be an EXISTING global `X86TSO.Step`, retaining the full trace.
Outside-region evidence is a semantic footprint premise, not a runtime check.

The code projection is derived constructor by constructor as the EXISTING
`TSOPublication.Step` or a silent unchanged state. It is not assumed as a
simulation premise. Projected code queues of non-publisher CPUs stay empty;
that invariant identifies every code-selected FIFO flush as the publisher's.
Their GLOBAL data queues can remain nonempty, and data CPUs need not be parked.
Finite code idles erase to an actual original publication execution. A separate
projection gives an actual TSO data-region execution of the SAME global run.
Infinite runs preserve code invariants/idles without claiming eventual progress.

`completion` reuses the unique-last-marker proof. An observed globally encoded
marker, fresh private flag, initially drained CODE queues and drained reader
CODE queue yield an empty remaining program/leader code queue and the exact
decoded payload writes. `completion_after_fence` derives that reader premise
from an ACTUAL GLOBAL TSO fence; it does not substitute code emptiness for full
CPU acknowledgment. `bindings_completion` instantiates Option-Key/Provider
code slots and reuses `X86Switch.apply_code`, deriving the requested `applyPatch`
result rather than assuming it. Codec injectivity follows from decode/encode,
and `sumCodec` supplies a proved code/data tagged-value instance.

Native navigation at kernel `c6426300d8`:
`arch/x86/kernel/text-poke-epoch.c:21-47` runs the update/undo, text_poke loop,
release/acquire completion and sync_core; `:50-59` invokes stop_machine on
online CPUs. That CURRENT native implementation still parks non-leaders.
This stronger model interleaving result does not change the native algorithm
or remove its stop condition. `function_entries.c:268-318` (M18) remains the
publication/retirement navigation. Removed preflights/stopped-frame adapters
(M13/M18, kernel.csv33-36,288-293) stay absent. No new runtime gate/selector,
verifier path, stop rule or producer is added. The only implementing changes
are Lean definitions/proofs; production loads/stores remain original primitives.

Remaining premises: exact stable native code/data address lens and value codec;
initial code queues drained; only the publisher writes the code region and
other writers have disjoint footprints; fresh flag outside the payload; actual
marker observation and reader drain; normal aligned coherent atomic TSO cells,
FIFO and source/store-order correspondence. Sum lens/codec laws are proved for
the model, not for actual Linux addresses/instruction bytes. Variable-length
text_poke atomicity, instruction fetch/cache synchronization, native stop/CPU
participants and callback failure/undo correspondence remain open. Existing
stop_machine source is not weakened by this model's additional interleavings.

The joint result gives code publication integrity and a valid data TSO trace;
it does NOT make a multi-word code+data migration atomic to running observers,
nor supply a shared functional invariant for arbitrary data writers. Those
retain the earlier typed/all-writer/protocol premises. Captured configuration,
actual CALL/EXIT frames and native/compiler/JIT correspondence still require
their remaining joint bridges. No full Linux concurrency closure is claimed.
Existing `formal/Instances/Examples/x86_publication.c` and kernel-rule/owned-epoch
tests are limited examples, not tests of this theorem; none was run this step.

Focused validation: `lake build Core.ConcurrentPublication --wfail` PASS on
will, Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1112/trial1795284043667570531, returncode0. Log:
`/workspaces/store/queue/job-1112/trials/1795284043667570531/worker.log`.
Replacement and transitive imports built successfully before push.
No image/kernel build, guest run or audit was started.

All names below have prefix `Replacement.ConcurrentPublication`; implementation
is the Core file above, checked by focused and full Replacement targets. Native
source/test correspondence and all open premises are given above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `global_step` | Every coupled operation executes an original global TSO transition. | Native instruction/footprint correspondence. |
| `view_issue` | Consumed code head enqueues the exact encoded/decoded local write. | Exact address/value lens. |
| `view_data_store` | Unrelated data store leaves the entire code view unchanged. | Outside-code write footprint. |
| `view_flush_inside` | Code-selected global FIFO head commits the exact code write. | Original global FIFO order. |
| `view_flush_outside` | Data FIFO flush leaves the code view unchanged. | Exact selector/disjointness. |
| `view_data_exchange` | Unrelated atomic exchange changes no code cell/queue. | Global atomic exchange/drain and disjoint target. |
| `simulation` | Coupled step derives original publication step or code idle. | Nonleader CODE queues empty; global data queues unrestricted. |
| `initial` | Initially drained code queues establish the original publication invariant. | Code drain, not inferred full global drain. |
| `preservation` | Arbitrary coupled steps preserve code program/queue/memory invariant. | Actual coupled execution. |
| `history` | Finite global interleavings preserve that invariant. | Same initial premise. |
| `trace_append` | Code-event projection preserves concatenation and observations. | Only outside events/fences erased in publication view. |
| `global_execution` | All original global events, including data and fences, are retained. | Native global trace bridge. |
| `code_execution` | Finite code projection is original publication with explicit idles. | Code-writer ownership invariant. |
| `code_execution_exact` | Erasing finite idles yields an actual original publication run. | No source parked-CPU condition is removed. |
| `other_execution` | Any other-region projection is a real TSO execution of the same run. | Data typing/functional contracts separate. |
| `completion` | Last marker yields exact payload writes and finished code program. | Fresh/private flag, code/reader drain, observed encoded marker. |
| `codec_injective` | Decode-after-encode law entails injective code encoding. | Native codec implementation correspondence. |
| `global_run` | Infinite coupled state/event stream is the same global TSO run. | No progress bound. |
| `invariant_run` | Every infinite-run position preserves publication invariant. | Initial invariant, no fairness claim. |
| `code_run` | Infinite code projection preserves actual idle positions. | Does not invent infinite local progress. |
| `completion_after_fence` | Actual global fence discharges projected reader drain. | Global fence evidence, not local emptiness alone. |
| `bindings_completion` | Completed code slots equal requested applyPatch. | Native binding/instruction-fetch interpretation still open. |
| `joint_execution` | One run jointly has global TSO, original code publication, data TSO and final invariant. | Not atomic code+data migration or complete native refinement. |


## Proof increment: CALL/EXIT frames under interleaved field execution (2026-11-21)

`formal/Core/InterleavedCalls.lean` composes the EXISTING TypedCalls ABI effects
with EXISTING ConcurrentFields issue/TSO semantics. CALL and EXIT are separate
steps; callee field instructions execute individually while other CPUs and
natural flushes interleave. No atomic whole-callee `invoke` is used. Each CPU
has actual remaining mixed field/CALL/EXIT code, PC, private modeled stack and
saved continuations. Its ConcurrentFields code is proved to be precisely the
current field prefix. A call consumes the actual CALL head and looks up its
actual target body/interface; an EXIT consumes its head and pops an actual frame.

CodeTyped checks field types/authority and call interfaces. Certified supplies
body certificates for the modeled component table under each root CPU authority.
Recursive calls use declared interfaces; one-step preservation proves safety
for arbitrary finite stacks/interleavings without assuming that recursion or
any call terminates. At actual EXIT, the CURRENT register typing is derived to
equal the declared callee output. Saved caller register types and return-code
certificates justify the resumed continuation; no callee postcondition is
assumed as an execution-bridge axiom. Certified is NOT instantiated for Linux
by this increment; native/trusted bodies require their own stated evidence.

TypedCalls.enter/leave are reused for local ABI effects, with exact projection
lemmas. R0 is the actual current callee result; R6-R10 restore saved bits/types,
R1-R5 retain their actual clobbered bits with scalar type. PC, caller stack and
continuation are restored. Other CPUs' registers/types/code/control are unchanged
by this CPU's CALL/EXIT. Shared memory AND every pending TSO write remain intact;
return never overwrites peer writes with a saved heap or drains buffers implicitly.
The shared-memory trace projects to an actual existing finite TSO execution;
infinite projections retain local-control idles without inventing progress.
All-writer delayed-write guarantees still govern shared functional invariants.

`formal/Instances/EBPFOS/InterleavedCalls.lean` connects actual signed 0x85
pseudo-call decoding and 0x95 EXIT to those separate transitions using the
existing TypedCalls decoder. Target/body lookup remains part of execution, so
a certificate for an unrelated callee cannot establish that call transition.
The `native` projection name refers to the EXISTING ABI MODEL, not executed x86
code. No LLVM/JIT or source extraction correctness is silently assumed proved.

Native source at kernel `c6426300d8`: `kernel/bpf/core.c:2182-2195` documents
R1-R5 clobbers, R6-R9 preservation, R0 result and relative CALL_ARGS target;
`arch/x86/net/bpf_jit_comp.c:2980,3331` emits CALL/EXIT. Existing limited field/
entry tests and prior TypedCalls examples are not native tests of this arbitrary
interleaving theorem; none was run this step. Removed verifier authority
adapter (M16, kernel.csv215-216) remains absent. No runtime type/authority gate,
decoder check, stack-depth limit, producer or native mechanism is added.

Remaining premises: static schema/live relation and immutable modeled code/
interfaces; initially typed all-thread registers/memory/buffers/frames and
correct code-prefix bindings; Certified body proofs under the stated root
authority; typed external writes; live callee FP and ordinary coherent aligned
TSO cells. Calls must match declared entry register types. Real stack allocation,
disjointness, spills, escape/deallocation/lifetime, byte-address/PC/ABI encoding,
instruction fetch and native caller/root EXIT/helper/tail-call semantics remain
open. Private stacks are mathematical local arrays, not proved partitions of
actual native memory. The constant live relation is not a no-use-after-free
proof for a popped real stack. No fairness, return or time bound is claimed.
Execution streams are indexed by CPU; scheduler migration, IRQ/preemption and
logical-thread/context-save correspondence are not derived.
Version-choice/CPU/provider binding, publication and native/compiler/JIT coupling
still need their joint bridge; RuleTSO.BodyBridge cannot simply be assumed for
these local register/frame-changing control steps. No full Linux closure claimed.

Focused validation: `lake build Core.InterleavedCalls Instances.EBPFOS.InterleavedCalls --wfail`
PASS on will, Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1113/trial1795285065695555362, returncode0. Log:
`/workspaces/store/queue/job-1113/trials/1795285065695555362/worker.log`.
Replacement and transitive imports built successfully before push.
No image/kernel build, guest run or audit.

Core rows have prefix `Replacement.InterleavedCalls` and implementation in the
Core file above. The last two rows have prefix `Replacement.EBPFOS.InterleavedCalls`
and implementation in the Instances file. Each is checked by focused and full
Replacement targets; native code/test correspondence and premises are above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `prefix_certificate` | Mixed-code certificate yields existing field-prefix certificate. | Static declared program/interface. |
| `install_typed` | Installing typed local registers/code retains all-CPU typing. | Typed supplied registers and code, shared state unchanged. |
| `field_preservation` | One actual field head preserves control/code/frame invariant. | Initial WellFormed state. |
| `enter_preservation` | Actual target lookup/call interface saves typed caller and installs typed callee. | Certified body and live frame pointer. |
| `leave_preservation` | Actual EXIT/output typing restores a certified caller continuation. | Saved typed frames and actual EXIT head. |
| `preservation` | All interleaved field/CALL/EXIT/environment steps preserve typing. | Certified components and typed environment rely. |
| `execution_typed` | Arbitrary finite recursive/interleaved execution remains well formed. | Same initial premises, no termination claim. |
| `enter_native` | CALL local effects equal existing TypedCalls.enter. | ABI model, not native instruction fetch. |
| `leave_native` | EXIT local effects equal existing TypedCalls.leave. | Actual saved frame, native stack correspondence open. |
| `run_typed` | Every position of an infinite interleaving remains well formed. | No fairness/return conclusion. |
| `enter_shared` | CALL leaves committed memory and all pending writes intact. | Private modeled local stack. |
| `leave_shared` | EXIT leaves current shared memory/buffers intact. | No saved-heap rollback or implicit drain. |
| `enter_other_cpu` | CALL changes no other CPU's registers/types/code/control. | Native private-stack/disjointness bridge open. |
| `leave_other_cpu` | EXIT changes no other CPU's registers/types/code/control. | Same native gap. |
| `leave_result` | Returned R0 is the actual current callee R0. | Source functional correctness separate. |
| `leave_saved_register` | R6-R10 bits come from the actual saved frame. | Saved native frame correspondence. |
| `leave_continuation` | Return PC/stack/code/output/remaining frames come from saved continuation. | Actual native root/helper/tail-call cases not modeled. |
| `memory_step` | Control steps idle in shared memory; data steps retain original TSO effects. | Stack spills not hidden as proved native idles. |
| `memory_trace_append` | Projection preserves exact data observations/concatenation. | Only local-control events erased. |
| `memory_execution` | Finite interleaving projects to TSO with explicit control idles. | Existing TSO premises. |
| `memory_execution_exact` | Erasing finite idles gives an actual original TSO execution. | No independent-machine assumption. |
| `memory_run` | Infinite shared-state stream retains real idle positions. | No local progress conclusion. |
| `joint_execution` | Same execution has typed frames/control and exact shared TSO trace. | Native/captured-configuration bridge still open. |
| `invariant_step` | One stable-write/control step preserves common shared invariant. | Initial buffered guarantees and all-writer stability. |
| `invariant_execution` | Finite recursive/interleaved execution preserves shared invariant. | Includes native/trusted/environment writers. |
| `invariant_run` | Every infinite-run position preserves shared invariant. | Same all-writer premise, not serializability. |
| `decoded_call_transition` | Signed pseudo-call plus actual target lookup matches new CALL and existing ABI step. | Native instruction/program extraction and interfaces. |
| `decoded_exit_transition` | Actual EXIT/saved frame matches new return and existing EXIT decoder. | Root/native/helper/tail-call correspondence open. |


## Proof increment: logical threads migrate without moving CPU buffers (2026-11-21)

`formal/Core/ThreadScheduling.lean` separates one canonical saved context per
logical thread from the PHYSICAL CPU-indexed existing TSO machine. Running
assignment is injective, so a context is not executed on two CPUs. Contexts own
registers, types, mixed code, PC, private stack and saved call frames. Projection
onto the running CPU reuses the existing InterleavedCalls model; root authority
is indexed by logical thread and follows it to the new CPU. This is a fixed
proof grant during the analyzed operation interval, not a permanent scope or
version attached to an owner. Version choices remain in original RuleSelection
operation records, not new fields of the thread context.

An actual existing instruction transition determines its actor CPU. Locality
is DERIVED from that transition. Commit changes only that CPU's logical owner
context, and `commit_simulation` derives the EXACT original next projected state;
no arbitrary scheduler/body simulation is assumed. Calls, returns and field
steps therefore retain the previous typing/frame proofs. Switching to a saved
non-running context or exchanging CPU assignments preserves all thread proofs,
running uniqueness and logical-thread authority. The availability condition
states non-duplicated scheduling, not a new native runtime test.

Neither switch nor migration changes shared memory or ANY physical CPU FIFO.
`pending_write_after_migration` derives an actual flush from the ORIGINAL CPU
queue, committing its ORIGINAL value after its thread moved away. A new context
does not supply or reinterpret it. All finite data traces are original TSO
executions; infinite traces keep scheduling idles. Functional invariants retain
the all-writer delayed-commit guarantees for old/new/native/trusted writes.

Resource-only scheduling reuses original RuleSelection metadata. A selected
operation's origin/scope/provider and residency follow its logical identity
to the destination CPU. Preemption leaves its saved context AND active operation
lease intact, so the original `Unreferenced` condition still excludes retiring
that provider. This does NOT prove actual CALL-target/provider binding, native
reference accounting or complete callback/queued-work hooks. No selector or
retirement scan is reimplemented or restored.

Native navigation at kernel `c6426300d8`: `kernel/sched/core.c:5337`
context_switch; `arch/x86/entry/entry_64.S:177-217` __switch_to_asm;
`arch/x86/include/asm/switch_to.h:9-51` saved-frame/assembly interface. These
source paths exist; their native implementation correspondence is not proved
here and no matching removal in the earlier kernel.csv index is asserted for
them. Choice/task navigation remains kernel_rule.c298-305/345-352 and
rule_tasks.c38/105 (M20/M22). Removed authority/stopped-frame adapters
(kernel.csv215-216,288-293) stay absent; no new gate/check is added. Existing
kernel-rule/owned-epoch tests are limited tests, not native migration proofs;
none was run in this increment.

Remaining premises: initially typed saved/running contexts and physical buffers;
injective running assignment; stable schema/live relation/component table and
per-logical-thread body certificates; typed external writes; coherent aligned
TSO cells and all-writer stability for functional claims. The earlier Certified
table assumption remains strong (every modeled target under each supplied root
grant); it is NOT discharged for Linux or silently replaced by universal grants.
Thread creation/destruction/root-grant changes, native registers/spills/stack
partitions/lifetime, IRQ/NMI/per-CPU resources and preemption/context-save bytes
are not derived. Modeled migration transfers complete contexts as a metadata
step. Native finer-grained handoff/source extraction still needs refinement.

Raw scheduling here permits pending old-CPU stores. It proves typing/common
invariant safety and an actual GLOBAL TSO trace, NOT native per-thread migration
ordering or read-your-writes across CPUs without the real handoff protocol.
Actual scheduler release/acquire/locks/fences remain explicit source obligations.
Buffers are never renamed to manufacture that ordering. No fairness, eventual
resumption/drain, atomic code+data migration, CALL/provider binding or full Linux
concurrency/native/compiler/JIT closure is claimed.

Focused validation: `lake build Core.ThreadScheduling --wfail` PASS on will,
Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation: **PASS**,
`lake build --wfail`, job1114/trial1795286371993765302, returncode0. Log:
`/workspaces/store/queue/job-1114/trials/1795286371993765302/worker.log`.
Replacement and transitive imports built successfully before push.
No image/kernel build, guest run or audit was started.

All names below have prefix `Replacement.ThreadScheduling`; implementation is
the Core file above, checked by focused/full Replacement targets. Native code/
test correspondence and all remaining premises are stated above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `take_view` | Running CPU projection reads its unique logical context. | Native logical identity/context representation. |
| `view_typed` | Thread-indexed certificates imply the existing call-machine invariant. | Initial context/shared typing. |
| `view_certified` | Root body certificates follow logical owner onto the CPU. | Supplied strong component-table evidence. |
| `program_locality` | Existing actual instruction changes no other CPU context. | Existing modeled transition, not native save/restore. |
| `context_commit` | Committing one actor updates the correct logical context only. | Injective running assignment and derived locality. |
| `commit_simulation` | Reprojected committed state is EXACTLY the original instruction result. | Correct code-prefix/type invariant. |
| `commit_typed` | Updating the owner preserves all saved/running thread proofs. | Typed actual next instruction state. |
| `swap_twice` | CPU permutation is invertible and cannot clone a context. | Mathematical CPU indices. |
| `switch_typed` | Switching to a saved available context preserves typing/uniqueness. | Context not running on another CPU. |
| `migrate_typed` | Exchanging assignments preserves all logical-context invariants. | Complete-context abstract transfer. |
| `preservation` | Program/switch/migration/background flush preserve state typing. | Body certificates and typed external rely. |
| `execution_typed` | Finite migrating-thread interleavings remain well formed. | Same initial premises. |
| `run_typed` | Every infinite-run position preserves typing/uniqueness. | No fairness or progress conclusion. |
| `switch_storage` | Switching leaves all contexts and physical shared/buffer state intact. | Actual native save/restore bridge open. |
| `migrate_storage` | Migration never moves buffers or rewrites saved contexts. | Physical CPU FIFO model. |
| `migrate_owners` | Destination CPU receives the original logical thread identity. | Not a permanent version/owner assignment. |
| `pending_write_after_migration` | Old queued value flushes from old physical CPU after relocation. | Existing FIFO head, no new-context lookup. |
| `program_thread` | Each program event names its actual logical owner and changes no other context. | Native event/task binding still open. |
| `memory_step` | Execution/flush is TSO; scheduling is an unchanged shared-state idle. | Native bookkeeping shared accesses require their own refinement. |
| `trace_append` | Data projection retains values/order through concatenation. | Only scheduling/control labels erased. |
| `memory_execution` | Finite scheduled execution projects to original TSO with idles. | No independent-machine assumption. |
| `memory_execution_exact` | Removing finite idles gives actual original TSO execution. | Not per-thread migration-ordering proof. |
| `memory_run` | Infinite shared stream keeps actual scheduling idle positions. | No invented local progress. |
| `joint_execution` | Same execution has thread typing and exact physical TSO data trace. | Native/component/provider bridges remain. |
| `invariant_step` | Delayed-write guarantees survive program/schedule/flush steps. | Every writer preserves the common invariant. |
| `invariant_execution` | Finite migration interleavings preserve common invariant. | Initial pending-write guarantees. |
| `invariant_run` | Every infinite position preserves common invariant. | Same stability, not serializability. |
| `rule_resource_wellformed` | Scheduling resource changes preserve original choice metadata invariant. | Original selector WellFormed premise. |
| `migration_captured_choice` | Existing selected scope/provider/origin survives logical-thread migration. | Selected original operation, native CALL-target binding open. |
| `preemption_retains_lease` | Switched-out active operation retains provider/retirement exclusion. | Complete logical in-flight accounting; no native drain assertion. |


## Proof increment: captured configuration and scheduled CALLs share one trace (2026-11-21)

`formal/Core/ScheduledSelection.lean` composes the ORIGINAL RuleSelection state
and transitions with the ORIGINAL ThreadScheduling resource. It introduces no
second selector, memory semantics, call implementation or runtime mechanism.
`dispatchBody` requires an actual scheduler CALL to `address provider entry`;
`ActionOwner` states that the selector action and the running saved context name
the SAME logical operation. These are formal correspondence premises, not new
checks, gates or refusals in the system. `selected_call_step` constructs the
combined step from an existing selected operation and that actual CALL.

Fields, returns, native/trusted modeled memory events, preemption, migration and
physical-buffer flushes remain INDIVIDUAL existing scheduler steps between
dispatch actions. Queued/resumed/cancelled/finished operations, cache changes,
rule updates and residency changes reuse existing selector constructors. All
modeled CALLs in this fragment are provider/entry-indexed selected actions;
background steps do not smuggle unbound CALLs into the correspondence. This is
an explicitly restricted instruction/dispatch fragment, NOT a proof that every
Linux direct/internal/helper/tail CALL already has that representation.

Finite and infinite live runs have the EXACT SAME combined trace and states
under fixed captured-origin dispatch. Data values, CALL targets, logical IDs,
returns, switches and migrations are retained in that combined trace; they are
not erased as selector stutters. Projecting metadata yields the actual existing
scheduler trace, and then the actual physical-CPU TSO data trace with identical
load/store values/order. Finite metadata idles erase; infinite runs retain idle
positions and imply no fairness or progress. Shared functional invariants reuse
the existing all-writer delayed-commit guarantees, including initial pending
writes and native/trusted/environment effects.

`dispatch_configuration` binds a selected CALL, after arbitrary history, to its
original scope, provider, resident lease and running logical thread. Crucially,
`call_component` and `dispatch_entered` additionally derive lookup of the ACTUAL
target component and the ACTUAL resulting saved callee code/PC from the original
instruction constructor; an unrelated callee body cannot satisfy that result.
`queued_configuration` and `active_configuration` retain the same origin after
arbitrary queue/resume, migration, preemption and rule-update history. Existing
active leases exclude retirement even when the operation is not scheduled.

Source navigation uses kernel `c6426300d8` as in the preceding increments:
kernel_rule.c298-305/345-352 and rule_tasks.c38/105 (M20/M22) for selection and
task lineage; kernel/bpf/core.c2170-2198 for CALL/EXIT and
arch/x86/net/bpf_jit_comp.c2980/3331 (M14) for JIT navigation;
kernel/sched/core.c5337 and arch/x86/entry/entry_64.S177-217 for context switches.
Existing tests `runtime/tests/test_kernel_rule_kvm.py`,
`runtime/tests/test_owned_epoch_kvm.py`, and
`formal/Instances/EBPFOS/InterleavedCalls.lean` concern only their documented
fragments; none is a native scheduler/dispatch/compiler equivalence proof and
no guest test was run here. Removed scope-authority and stopped-frame adapters
(kernel.csv215-216/288-293) remain absent. Source address-table extraction,
cached native target binding, native boundary/callback lifetime coupling and
complete queued-hook coverage are NOT derived by this composition.

Remaining premises are explicit: actual scheduler/selector transitions and
logical-operation identity correspondence; supplied provider/entry address
table; initially coherent selector caches/tasks and typed saved/running
contexts/physical buffers; injective CPU assignment; fixed schema/live relation,
component interfaces/table and logical root grants during the interval;
the prior strong all-modeled-target/per-root body certificates; typed external
writes and all-writer stability for functional claims; coherent aligned TSO.
No universal root grants are invented to satisfy distinct scopes. Native stack
allocation/spills/partition/escape/free/lifetime, fine-grained handoff ordering,
IRQ/NMI/per-CPU resources, thread creation/destruction, root initialization,
native save/restore/fetch, compiler/JIT refinement and atomic code+data migration
remain open. No full Linux concurrency correspondence is claimed.

Focused `lake build Core.ScheduledSelection --wfail` passed on will using
Lean4.19.0, ELAN_HOME=/workspaces/elan. Full validation on committed source
`e7c7fc19f1`: **PASS**, `lake build --wfail`, job1115/trial1795287299637890841,
returncode0, 149 targets. Log:
`/workspaces/store/queue/job-1115/trials/1795287299637890841/worker.log`.
Replacement and its transitive imports completed before push.
No image/kernel build, production check, native execution, guest run or audit.

All names below have prefix `Replacement.ScheduledSelection`; code is the Core
file above. Each is checked by the focused module and full Replacement build;
source/test correspondence and remaining native premises are given above.

| Theorem | Proved connection | Remaining premise |
|---|---|---|
| `selected_call_step` | Construct a joint selector action from an actual selected scheduler CALL. | Address table and logical operation identity match native dispatch. |
| `selection_preservation` | Both selector and scheduler constructors preserve selector metadata. | Initial selector well-formedness. |
| `reference_step` | Live joint step is the SAME fixed-origin step with SAME observation/state. | Captured-choice coherence. |
| `consistency` | Entire finite joint trace equals fixed-origin execution. | Initial selector invariant and actual joint run. |
| `infinite_consistency` | Every live infinite position retains the identical fixed-origin trace. | No fairness or eventual completion conclusion. |
| `scheduler_step` | Selector action is actual scheduler CALL; bookkeeping preserves resource exactly. | Actual body transition, not arbitrary simulation law. |
| `scheduler_trace_append` | Projection retains scheduling/control observation order. | Only selector bookkeeping erased from this projection. |
| `scheduler_execution` | Finite projection is an actual existing scheduler execution. | Finite idle erasure only. |
| `scheduler_run` | Infinite projection retains exact scheduler steps/idles at each position. | No conversion of idles into progress. |
| `typed_step` | Joint step preserves saved/running contexts, buffers and assignment typing. | Prior strong body certificates and typed writers. |
| `typed_execution` | Entire finite combined execution preserves scheduler invariant. | Initial typed state; fixed schema/live/interfaces/root grants. |
| `typed_run` | Every infinite joint position preserves scheduler typing. | Same initial and body premises. |
| `memory_step` | Combined step projects to actual physical TSO step or unchanged idle. | Modeled coherent TSO cells. |
| `memory_execution` | Finite combined trace gives exact actual TSO values/order. | No native per-thread migration-order proof. |
| `memory_run` | Infinite data projection keeps physical memory and idle positions. | No fairness or serializability. |
| `joint_execution` | One run proves selector coherence, thread typing, fixed trace and scheduler/TSO executions. | All named joint/model premises; native/compiler bridges open. |
| `joint_run` | Same guarantees at every infinite position with same full combined observations. | No progress assumption introduced. |
| `origin_step` | Scheduler effects and selector steps cannot rewrite recorded origin. | Initial recorded origin. |
| `origin_history` | Recorded capture survives arbitrary combined execution history. | Ghost history does not itself retain native code. |
| `queued_configuration` | Any surviving queued descendant keeps original configuration/residency after history. | Complete source queue lineage/reference accounting still open. |
| `active_configuration` | In-flight descendant keeps capture/residency and blocks retirement while descheduled. | Native logical-operation lease coupling still open. |
| `call_component` | Actual CALL enters actual looked-up callee code and target PC in canonical context. | Existing abstract call/stack transition, not native bytes. |
| `dispatch_configuration` | Actual dispatch belongs to running logical owner and original selected scope/provider. | Supplied provider/entry map and ActionOwner relation. |
| `dispatch_entered` | Same selected CALL actually enters that address's component code/PC. | Native cached target/code-table extraction and JIT correspondence open. |
| `invariant_step` | Joint step preserves common invariant plus delayed-write guarantees. | Every writer's declared guarantee, including old pending buffers. |
| `invariant_execution` | Arbitrary finite queue/call/migration interleavings preserve common invariant. | Initial committed and buffered guarantees. |
| `invariant_run` | Every infinite combined position preserves common invariant. | Same stability, not termination or race freedom. |

## Proof increment: finite native/eBPF retirement and KOperation word effects (2026-11-21)

`formal/Core/Transfer.lean` extends the EXISTING bridge module with
`RetirementBridge`. A native step may correspond to a FINITE model execution
whose observable trace is exactly `event.toList`. This accommodates x86
instruction expansion and silent bookkeeping without requiring every x86
microstep to execute a full eBPF instruction. Decode must still explain all
intermediate memory/register states; the interface does not erase an observable
load/store/CALL or give a stutter a false memory effect. A bridge may assume a
restricted reachable/subtype domain, which must be supplied honestly.

`ExecutionBridge.retirement` embeds the old one-step interface without changing
it. `RetirementBridge.compose` composes native -> compiled -> source/model
witnesses, retaining BOTH safety contracts at the endpoints. Finite trace
transport is proved, not assumed as an entire-run hypothesis. No infinite-run
progress follows: infinitely many silent microsteps need not retire anything.
The existing generic append implementation is moved from EvolutionEpisodes into
`Execution.append` in Calculus; the old `Evolution.execution_append` statement
remains an alias, so there is one implementation and existing clients keep their
original theorem. No existing theorem statement is weakened.

`formal/Instances/EBPFOS/NativeRefinement.lean` gives a conditional native-to-
ScheduledSelection endpoint with these separately named premises:

- `jitRetirement`: actual native/x86 steps refine the actual emitted eBPF
  program. This still needs fetched bytes/code residency, instruction boundaries,
  PC/register correspondence, flags/clobbers, stack/ABI, memory/TSO ordering,
  exceptions and any JIT temporary state. It is NOT supplied by load success.
- `compilerRetirement`: actual compiled eBPF effects refine the source-bound
  selector/scheduler instruction model. This still needs LLVM lowering/source
  effects, raw instruction/target decoding, provider/entry table extraction,
  saved-context/operation identity and retained metadata/refcount correspondence.
- `nativeSafe` and `compiledSafe`: the supplied safety predicates initially
  hold. Both predicates must actually describe the claimed concrete memory/
  address/frame safety; the theorem does not give an arbitrary predicate native
  meaning. Each supplied bridge proves preservation of its OWN predicate.
- `certified`, `selector`, `typed`: the earlier component-body certificates,
  coherent captured-operation metadata and saved/running context/physical-buffer
  typing. Their strong root-authority, live/schema, external-writer, native stack
  and scheduling limitations remain exactly those stated in the preceding row.
- `run`: an actual FINITE execution of the supplied native relation. Neither its
  existence nor a real machine/JIT instance is manufactured by this statement.

The conditional result retains the SAME native observable trace in fixed-origin
execution and derives actual scheduler and physical TSO projections, plus both
preserved safety predicates. It is a precise refinement STATEMENT, not a proof
that the actual LLVM/kernel/JIT satisfy its two still-uninstantiated contracts.

For the existing bounded MOV32/MOV64+EXIT fragment, `native_scalar_execution`
uses the ALREADY PROVED `Scalar.bridge` for the compiled-to-source half rather
than assuming that half again. Its JIT retirement contract decodes into the
existing invariant subtype; deriving this native reachable-state representation
is still required. Scalar certificates/termination proofs remain unchanged.

For the verifier/KOperation data fragment, `locked_rmw` proves that the existing
finite `BitVec 64` atomic ADD/AND/OR/XOR/exchange specification's MEMORY effect
and old-word result agree with one indivisible existing TSO exchange. Outside
cells are unchanged. `locked_rmw_projection` derives an actual Nat-valued TSO
step through the existing TSORegions projection, preserving finite word values
and actual buffer contents. `locked_rmw_typed` reuses shared typing with an
explicit result-type proof; arithmetic does not fabricate pointer liveness.
This is a memory-effect refinement, NOT a whole RMW instruction/register/flags
bridge. Empty local buffer is the existing locked-TSO semantic premise, never a
new runtime check. Addresses remain mathematical cells; valid aligned normal
coherent RAM, finite reachable addresses and native byte/word correspondence
remain source obligations. There is no injection of all Nat IDs into64-bit
machine addresses, no byte alias/overlap theorem and no MMIO/NT-store claim.

Source navigation inspected through kernel `c6426300d8` Git objects:
`arch/x86/net/bpf_jit_comp.c:1655-1687` emit_atomic_rmw and `:2868-2935` atomic
dispatch (M14). In particular fetch AND/OR/XOR use a CMPXCHG LOOP; the memory-
effect lemma does not claim this whole sequence is one native instruction or
prove its retry/flags/register/linearization behavior. Ordinary raw scalar
opcodes remain0xb4/0xb7/0x95 in Scalar. Existing native-sequence comparisons in
`tools/componentizer/whole_kernel/native_sequence_kvm.py` and scalar/field tests
listed above are limited empirical controls, NOT these bridge certificates;
none was run here. KOperation descriptor/proof-verifier correspondence remains
open, and disconnected verifier checks remain disconnected. No checker, gate,
refusal, descriptor change, image/kernel build, native/guest execution or audit.

Focused validation: `lake build Core.Transfer Core.EvolutionEpisodes
Instances.EBPFOS.NativeRefinement --wfail` PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source validation on `9dd5a84b16`:
**PASS**, `lake build --wfail`, job1116/trial1795287675091095065, returncode0,
150 targets. Log:
`/workspaces/store/queue/job-1116/trials/1795287675091095065/worker.log`.
Replacement and its transitive imports completed before push.

| Lean name | Code | Proved connection | Remaining premise/test |
|---|---|---|---|
| `Replacement.Execution.append` | `Core/Calculus.lean` | One generic implementation concatenates actual execution witnesses. | Both finite executions share their intermediate state; focused transitive build and full Replacement. |
| `Replacement.retirement_trace` | `Core/Transfer.lean` | Local finite retirement witnesses transport the EXACT full finite trace. | Supplied per-native-step witnesses; focused Transfer/full Replacement. |
| `Replacement.retirement_execution` | `Core/Transfer.lean` | Same transport also preserves the supplied concrete safety predicate. | Initial predicate and its real semantic meaning; focused Transfer/full Replacement. |
| `Replacement.EBPFOS.NativeRefinement.locked_rmw` | `Instances/EBPFOS/NativeRefinement.lean` | Finite-word atomic result/memory/frame agrees with indivisible TSO effect. | Locked/empty-buffer/aligned coherent-cell semantics, not emitted bytes or registers; focused instance/full Replacement. |
| `Replacement.EBPFOS.NativeRefinement.locked_rmw_projection` | same instance | Existing region lens gives an ACTUAL Nat-valued TSO step with exact word values. | Native address/byte-cell correspondence remains open; focused instance/full Replacement. |
| `Replacement.EBPFOS.NativeRefinement.locked_rmw_typed` | same instance | Actual projected atomic effect preserves existing shared/buffer typing. | Explicit typed computed result; no pointer-liveness inference from arithmetic; focused instance/full Replacement. |
| `Replacement.EBPFOS.NativeRefinement.native_scalar_execution` | same instance | Supplied native retirement plus PROVED compiled scalar bridge yields source trace and unchanged heap. | Real JIT/bytes/reachable-invariant contract supplied, MOV/EXIT bounds as existing certificate; focused instance/full Replacement. |
| `Replacement.EBPFOS.NativeRefinement.native_scheduled_execution` | same instance | Two local bridge contracts derive identical captured trace, scheduler/TSO execution and both safety predicates. | Actual LLVM/JIT/native contracts remain uninstantiated as explicitly listed above; focused instance/full Replacement. |

## Proof increment: fetched x86 immediate bytes, registers and flags (2026-11-21)

`formal/Core/X86Immediate.lean` supplies a small, INDEPENDENT fetched-byte x86
semantic fragment for MOV r32,imm32; REX.W MOV r64,sign-extended imm32; and XOR
r32,r32. All16 general registers are supported, including the distinct REX.B
MOV and REX.R+B XOR prefixes. Decoder reads are selected by the fetched opcode;
it does not require an artificial seven-byte prefetch for a two-byte XOR. The
four-byte little-endian immediate uses EXISTING Bytes.read/byte/word_bytes.
`decode_encoded` PROVES the emitted byte sequence decodes to its instruction
and exact length. This is not a premise asserting the desired final state.

Machine PC and register values are finite BitVec64. A 32-bit register write
zero-extends, including on high registers; the REX.W/C7 form sign-extends.
`execute_effects` retains EVERY other physical register and ALL bytes of memory.
`execute_flags` preserves MOV flags and models XOR CF/OF/SF=0, PF/ZF=1, AF an
arbitrary supplied bit, with other flag fields unchanged. AF is NOT assigned a
false defined value. These are explicit fragment ISA semantics, not a proof
that a physical CPU or a complete Intel/x86 model implements this definition.
No concrete RFLAGS packing, exceptions or instruction-cache synchronization is
derived. The byte memory is total; native readable/executable mappings and
fault-free fetch/retirement remain obligations. PC addition wraps modulo2^64;
strict forward progress is proved only under the named no-wrap premise.

`Fetched` states equality with ACTUAL memory bytes at the current wrapped PC,
for the instruction's own length only. It is proof evidence, not a runtime
check. `fetched_tick` and `fetched_result` derive the instruction execution and
unique result from those bytes. `encoded_execution` additionally constructs
a concrete model byte memory for EVERY instruction and arbitrary registers/
flags, so the semantics and fetch premise are not vacuous. It is not a hardware
run, image byte extraction or executable-page ownership witness.

`formal/Instances/EBPFOS/ImmediateJIT.lean` transcribes the ordinary
emit_mov_imm32 branches at kernel `c6426300d8`:

1. sign-propagating negative32 -> REX.W C7 /0 with signed immediate;
2. zero -> XOR r32,r32 (changes flags);
3. remaining values -> MOV r32,imm32 (zero-extends and preserves flags).

The supplied actual-byte evidence is still needed to bind this transcription
to a loaded image. The signed criterion uses finite-word msb (the pinned Lean
BitVec.msb_eq_toInt connects it to toInt<0). The source JIT's ordinary R0..R10
map is finite and proved injective: RAX,RDI,RSI,RDX,RCX,R8,RBX,R13,R14,R15,RBP.
Native argument aliases and temporaries are outside that BPF map, while Core
retains all16 physical registers. No universal unbounded-ID encoding is used.

`emitted_effects` proves the intended value plus other BPF registers, byte
memory and actual encoded PC advance for ANY tick with those fetched bytes.
`emitted_flags` exposes the zero-optimization effect rather than assuming the
JIT preserves flags. `bounded_immediate` links finite native values to the
EXISTING Scalar certificate bounds (MOV64 nonnegative31, MOV32 unsigned32).
`scalar_move_refines` constructs an ACTUAL model native tick and its compiled
Scalar MOV step; `scalar_move_actual` covers ANY actual tick result. The heap
projection can be arbitrary because no byte changes. This discharges a local
MOV substep without assuming a whole jitRetirement record. It does NOT supply
the whole Scalar MOV+EXIT JIT contract or native_scheduled_execution premises.

Source navigation inspected through c642 Git objects:
arch/x86/net/bpf_jit_comp.c189-208 register map,275-297 encoding helpers,
1110-1148 emit_mov_imm32,2354-2374 ordinary MOV dispatch (M14). Sidecar MOVs,
AOT symbolic-operand substitution, constant blinding and special emit_aot_imm64
paths are NOT this ordinary fragment. This source transcription is not a
mechanized C compiler/JIT-emitter correctness proof. Actual code bytes/bounds,
instruction boundaries, residency/publication and executable permissions remain
named image/source obligations. Ordinary raw BPF0xb4/0xb7 scalar semantics are
the existing Scalar.tick; they are not a theorem about all LLVM emissions.

EXIT is deliberately NOT identified with a raw RET: c6423331-3370 performs
callee restoration, LEAVE and emit_return_ctx, with native-frame and return-
thunk variants. Real stack memory, ABI, return code and exceptions are still
open. So are memory/atomic/CALL instructions, IRQ/scheduler interleavings, native
TSO execution, raw eBPF/LLVM source extraction and the full five-gap closure.
Existing kernel/JIT/native-sequence tests named in prior increments remain
empirical controls, not these certificates; no guest/native test was run here.
No new production decoder/check/gate/refusal, image/kernel build or audit, and
formal/design.md is unchanged.

Focused validation: `lake build Core.X86Immediate Instances.EBPFOS.ImmediateJIT
--wfail` **PASS** with existing Lean4.19.0/ELAN_HOME=/workspaces/elan. Full
committed-source validation on `d720ad593d`: **PASS**, `lake build --wfail`,
job1117/trial1795288372804408954, returncode0, 152targets. Log:
`/workspaces/store/queue/job-1117/trials/1795288372804408954/worker.log`.
Replacement and its transitive imports completed before push.

All Core names below have prefix `Replacement.X86Immediate`; instance names
have prefix `Replacement.EBPFOS.ImmediateJIT`. Every row is checked by the
focused module and full Replacement build. Native source/tests and remaining
concrete obligations are listed above, rather than inferred from Lean success.

| Theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `register_parts` | `Core/X86Immediate.lean` | Low register bits and high extension reconstruct every Fin16 index. | Source/physical register interpretation. |
| `immediate_read` | same Core | Existing four little-endian bytes reconstruct exact32-bit immediate. | Actual executable-byte binding. |
| `encoding_length` | same Core | Every modeled instruction occupies2..7bytes. | This finite fragment only. |
| `decode_encoded` | same Core | ACTUAL matching bytes decode to exact instruction and length, across all16registers. | Fetched-byte equality and fragment ISA interpretation. |
| `fetched_tick` | same Core | Fetched bytes produce the concrete register instruction transition. | Fault-free native fetch/retirement still open. |
| `fetched_result` | same Core | Any tick result equals that decoded instruction's exact next state. | Same bytes and chosen undefined AF. |
| `encoded_execution` | same Core | Each instruction has a concrete nonempty model execution for arbitrary initial registers/flags. | Not an execution of a physical image. |
| `execute_effects` | same Core | Actual destination/PC effects; every other register and all memory retained. | Explicit register ISA semantic model. |
| `execute_flags` | same Core | MOV preserves all flag fields; XOR exposes defined flags and arbitrary AF. | Native flag packing/CPU implementation remains external. |
| `pc_no_wrap` | same Core | Finite PC addition equals mathematical byte advance under stated extent. | pc+length<2^64. |
| `encoded_pc_forward` | same Core | Encoded instructions move PC strictly forward when no wrap occurs. | Same finite extent, no infinite-run progress claim. |
| `register_map_injective` | `Instances/EBPFOS/ImmediateJIT.lean` | Ordinary BPF R0..R10 occupy distinct physical registers. | Source map transcription/image register conventions. |
| `emitted_destination` | same instance | Every ordinary JIT immediate branch changes its intended destination. | Ordinary branch classification, no sidecar/symbolic path. |
| `emitted_value` | same instance | All32-bit values preserve correct signed64/unsigned32 register meaning. | Finite word/JIT branch correspondence. |
| `emitted_tick` | same instance | Existing fetched x86 decoder executes every ordinary emitted branch. | Actual bytes equal the transcribed source output. |
| `emitted_effects` | same instance | Any native-fragment result has exact value, PC, memory and other-BPF-register frame. | Native executable/fault/CPU semantics and byte binding. |
| `emitted_flags` | same instance | Zero MOV optimization changes exactly modeled XOR flags, including undefined AF. | Source code must not depend on erased/undefined flags. |
| `bounded_immediate` | same instance | Existing Scalar bounds agree with finite native extension semantics. | Existing certificate bounds unchanged. |
| `scalar_move_refines` | same instance | Actual fetched native model MOV realizes the original Scalar MOV substep. | Only MOV, arbitrary heap projection; EXIT still open. |
| `scalar_move_actual` | same instance | Every actual tick under that fetch evidence refines the Scalar MOV step. | Same local fragment; not the whole retirement bridge. |

## Proof increment: fetched stack restore, EXIT and ordinary scalar return (2026-11-21)

`formal/Core/X86Control.lean` EXTENDS the previous x86 fragment by reusing its
EXACT Machine, physical registers, flags, PC, code fetch and byte memory. The
new instruction class covers all16 POP registers, LEAVE, near RET, and near
relative32 JMP. It does not replace the previous immediate decoder or create a
production interpreter. `NativeStep` is the union of those existing immediate
and control transitions on the same state. It is a proof semantics only.

Control encodings and raw-byte decoding are separate; `decode_encoded` derives
the exact opcode/register/displacement and1..5byte length. Fetch covers only
that instruction's bytes. `step_tick` connects every control transition to its
actual fetched decoder tick; `step_deterministic` derives the unique next state
AND logical observation from those bytes. Frame words use two EXISTING
Bytes.read four-byte little-endian reads, zero-extension and high-half shift;
addresses and register values remain finite BitVec64 with modular arithmetic.

The stack effects are explicit. POP reads the original stack memory, advances
RSP and writes the destination LAST; POP RSP therefore ends with the loaded
word, not oldRSP+8. LEAVE reads the OLD RBP's memory, restores RBP and sets
RSP=oldRBP+8. RET reads its actual return PC from memory at current RSP and
advances RSP. All flags and every memory byte remain unchanged. The generic
`restore_registers` theorem handles ANY list of non-RSP register destinations
using `Saved`, an initial relation to ACTUAL stack-word reads. It derives
restored values, exact finite stack advance and all outside-register frames;
it does not assume the desired restored post-state or a stack of ghost frames.
Duplicate destinations need no invented prohibition: their supplied saved words
must satisfy the same expected-register relation. No runtime check is added.

`ProgramFetched` requires actual instruction bytes at EACH evolving PC after
the preceding decoded transition. `fetched_execution` derives a finite actual
control-model execution from these local facts, rather than assuming an entire
simulation law. Logical labels are function-return values. Physical private-
stack reads are NOT represented as a global TSO data trace by this local ABI
model; privacy, lifetime, source observation projection and physical ordering
remain obligations. It must not substitute for the existing shared TSO proofs.

`formal/Instances/EBPFOS/ExitJIT.lean` transcribes c642's ordinary first EXIT:
optional R15,R14,R13,RBX pops, optional arena R12 pop, then LEAVE and direct RET.
The finite used-register selection is generic; it excludes RAX/RSP/RBP by proof,
not a new admission gate. From actual saved words, `epilogue_effects` derives
caller PC, caller RBP, RSP=originalRBP+16, every selected saved register, the
unchanged RAX result, all other outside registers, flags and byte memory.
`epilogue_execution` retains the actual decoded instruction sequence and its
one return-value observation. `scalar_exit_refines` realizes the EXISTING Scalar
EXIT step, rather than treating EXIT as a single raw RET.

`scalar_program_returns` composes the previous fetched MOV/XOR step with this
whole epilogue, for ALL permitted MOV32/MOV64 immediate values and selections.
It constructs a finite NativeStep execution and a finite original Scalar
execution with the SAME `[value]` logical return trace, and derives the actual
restored native frame and return target. The window starts AFTER the prologue:
actual saved stack words/frame and code bytes are named inputs. This is a
completed ORDINARY DIRECT-RETURN ISA-MODEL FRAGMENT, not a full Linux/JIT proof,
an arbitrary whole native-run refinement, or a replacement for the still-
uninstantiated general native_scheduled_execution contracts.

The rethunk path stays distinct. `relative_target` and `return_thunk_handoff`
derive a fetched E9+signed32 transfer to its LINKED target, preserving registers,
RSP, memory and flags, with EMPTY logical return trace. They do NOT execute the
thunk, pop a return address, fabricate a returned state or prove mitigation/
speculation behavior. The actual configured image may use this path; a proof
of the direct RET variant is no evidence that its rethunk image has returned.

Source navigation read from kernel `c6426300d8` Git objects:
`arch/x86/net/bpf_jit_comp.c:363-407` callee push/pop/R12 order;
`:867-881` emit_return_ctx RET vs linked thunk (and post-RET INT3 padding);
`:1567-1583` native-frame LOAD restores, which are NOT this pop fragment;
`:3331-3363` first EXIT dispatch/LEAVE/return. Source transcription is not a
mechanized C correctness proof. Later EXITs may jump to shared cleanup, including
short jumps/padding; native-frame/realignment, exception protocols, classic BHB
barriers, return-thunk bodies and relocation/publication are not derived here.
`arch/x86/lib/retpoline.S:443-471` additionally states that return sites are
rewritten by apply_returns(), and its __x86_return_thunk template can be changed
by ALTERNATIVE to a warning thunk. A source RET in this template is NOT evidence
of the actual boot-patched/runtime-selected thunk bytes or its return behavior.
Existing kernel-rule/native-sequence tests retain their earlier limited status;
no guest/native execution test was run in this increment. The new code is Lean
only, with no production decoder/check/gate/refusal or image/kernel build.

Remaining concrete premises: correct actual byte/image binding and instruction
boundaries, stable executable code and stable saved stack during this fragment,
valid readable/executable and canonical native addresses, original prologue/
callee-save/stack layout and lifetime, proper ownership/alias/escape properties,
fault-free long-mode near POP/LEAVE/RET/JMP semantics, external CPU/CET/shadow-stack
and exception semantics, source/LLVM/ABI register and observable-return binding.
The byte memory is total and snapshot-like; it is NOT a proof of these native
properties or a stack allocation/free/concurrency theorem. No full-x86/physical
CPU semantics, full TSO instruction interleavings, arbitrary callback/context-
switch correctness or five-gap closure follows. Formal design/paper unchanged;
six-hour audits and the other will lane remain off.

Focused validation: `lake build Core.X86Control Instances.EBPFOS.ExitJIT
--wfail` **PASS** on existing Lean4.19.0/ELAN_HOME=/workspaces/elan. Full
committed-source validation on `1295ee7048`: **PASS**, `lake build --wfail`,
job1118/trial1795289218800971923, returncode0, 154targets. Log:
`/workspaces/store/queue/job-1118/trials/1795289218800971923/worker.log`.
Replacement and its transitive imports completed before push.

Core names have prefix `Replacement.X86Control`; instance names have prefix
`Replacement.EBPFOS.ExitJIT`. Every row is checked by the focused module and full
Replacement build, with source/tests and remaining native obligations above.

| Theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `encoding_length` | `Core/X86Control.lean` | Every modeled POP/LEAVE/RET/JMP has1..5byte encoding. | This near long-mode fragment. |
| `decode_encoded` | same Core | Exact fetched bytes derive opcode/register/relative displacement and length. | Real image/fetch/CPU interpretation. |
| `fetched_tick` | same Core | Matching bytes execute the exact modeled control instruction. | Fault-free native retirement still external. |
| `fetched_result` | same Core | Any tick under that byte evidence has the exact decoded next state. | Same native semantic model. |
| `memory_flags` | same Core | Control instructions retain all byte memory and flag fields. | No faults/CET/privilege side effects modeled. |
| `pop_effects` | same Core | Non-RSP POP loads original memory, advances RSP and frames other registers. | Valid stable original stack word. |
| `pop_rsp` | same Core | POP RSP ends with loaded word, preserving special architectural update order. | Same near64-bit stack semantics. |
| `leave_effects` | same Core | LEAVE restores saved RBP and advances from OLD RBP. | Actual original frame bytes/readability. |
| `ret_effects` | same Core | RET target is the actual loaded stack word; RSP advances and others frame. | Valid caller/return target and native exceptions remain open. |
| `leave_ret` | same Core | Combined LEAVE+RET yields exact old-frame/caller-PC/stack effects. | Initial frame memory, not whole EXIT implementation. |
| `step_tick` | same Core | Every decoded control Step is an actual fetched tick. | Local ISA model, not physical execution receipt. |
| `step_deterministic` | same Core | Same bytes imply same control next state and logical observation. | Fixed snapshot byte memory. |
| `fetched_execution` | same Core | Local fetch evidence at each evolving PC constructs the actual finite execution. | Code/stack native binding, no unmodeled environment changes. |
| `run_memory_flags` | same Core | Every finite control sequence preserves bytes and flag fields. | Snapshot/fault-free instruction model. |
| `run_append` | same Core | Composed instruction lists have exact intermediate native state. | Finite program list. |
| `trace_append` | same Core | Composition retains exact state-dependent logical return observations. | Logical-return projection, not global physical read trace. |
| `restore_registers` | same Core | Actual saved words imply exact generic register restore, stack advance and outside frame. | Supplied Saved initial memory relation and non-RSP list. |
| `restore_trace` | same Core | POP restoration has no logical function-return event. | Private-stack observation projection remains external. |
| `relative_target` | same Core | Actual fetched rel32 JMP reaches linked target with machine frame intact. | Resolved target equation, no thunk-body semantics. |
| `native_execution` | same Core | Existing control execution lifts to union with existing immediate class. | Same single state/memory, no new interpreter. |
| `selected_domain` | `Instances/EBPFOS/ExitJIT.lean` | Source callee selection never overwrites RAX/RSP/RBP. | Ordinary c642 pop-branch source binding. |
| `selected_preserves_frame` | same instance | Selected pops retain original RBP and RAX result. | Initial Saved words. |
| `epilogue_effects` | same instance | Exact callee restore, caller PC/RBP/RSP, RAX, flags and memory after whole ordinary cleanup. | Actual code bytes, stable saved frame and direct RET path. |
| `epilogue_trace` | same instance | Cleanup has exactly its retained RAX logical return event. | Source observation/ABI binding. |
| `epilogue_execution` | same instance | Local fetch/stack facts give actual decoded ordinary EXIT execution. | No rethunk/native-frame/classic-barrier claim. |
| `scalar_exit_refines` | same instance | Actual pop/LEAVE/RET realizes original Scalar EXIT and caller frame. | Direct RET ordinary epilogue only; original native facts explicit. |
| `return_thunk_handoff` | same instance | Actual linked E9 reaches thunk with empty return trace and unchanged frame. | Thunk body/mitigation/ultimate return still open. |
| `scalar_program_returns` | same instance | Fetched MOV plus whole ordinary epilogue gives SAME native-model/Scalar `[value]` trace and restored caller frame. | Starts after original prologue; direct RET only, byte/stack/CPU/LLVM bindings remain. |

## Proof increment: fetched signed LOAD, native-frame restore and pointer field bridge (2026-11-21)

`formal/Core/X86Load.lean` adds the 64-bit base+signed-displacement LOAD class
on the EXACT existing X86Immediate.Machine, flags, registers, finite PC and byte
memory. It reuses X86Control.readWord (itself built from existing Bytes.read),
not another memory implementation. Encoder and independent raw-byte decoder
support EVERY16x16 physical target/base pair, both disp8/disp32 formats, all
positive/negative displacement bits, and RSP/R12's0x24 no-index SIB. REX.R/B and
ModR/M register bits are proved to reconstruct their finite register indices.
Instruction length is4..8bytes; fetch requires only the selected form's bytes.

`decode_encoded`, `fetched_tick` and `fetched_result` derive exact instruction
and result from actual matching bytes. `execute_effects` derives the memory
read, PC advance, ALL outside-register frames and unchanged byte memory/flags.
`aliased_base` proves a destination equal to the base still reads the PRE-state
base. This is fault-free SNAPSHOT byte-word ISA semantics; no proof of actual
CPU, memory atomicity, physical TSO interleavings, permissions or page faults is
inferred. Logical local LOAD steps carry no function-return event. Their private
reads are not a global physical memory trace. The new Step union lifts existing
immediate/control execution on the SAME state, with no product interpreter,
production checker, gate or refusal.

`restore_registers` derives generic fixed-frame LOAD restoration from INITIAL
Saved byte-word relations. All loads share the actual stable base register;
destinations do not overwrite that base. Values, unchanged base and all outside
registers are derived, not given as a desired restored post-state. The finite
register/offset slot list may include repeated targets when its supplied saved
words agree; no extra uniqueness restriction is invented.

`formal/Instances/EBPFOS/NativeFrameJIT.lean` transcribes c642's native-frame
restore order R6..R9 -> RBX,R13,R14,R15, ascending and only when used. Slot offsets
advance COMPACTLY for selected registers, rather than using the original BPF
register number as the slot index. In the realigned path the incoming save-area
parameter is8 and the extra R12 comes from RBP-8 AFTER the callee loads; otherwise
the supplied native local-depth parameter is rounded to8. Both paths use the
incoming physical RBP. The separate aligned local/outgoing R12 base is NOT
silently treated as the incoming frame.

Displacements are supplied on Fin(selected-count), with explicit equations to
the mathematical negative source offsets. There is no impossible injection of
all Nat offsets into machine words. Source rounding/width/no-overflow, correct
native stack-depth input, selection of short/long encoding and actual image
bytes remain concrete obligations. This is a source transcription and finite
encoding/meaning contract, not a mechanized proof of the JIT C implementation.
`slots_saved` converts actual original source-frame words into the generic
Saved relation. `native_frame_execution` and `source_frame_execution` then derive
actual LOAD-model execution followed by the PREVIOUSLY PROVED LEAVE/direct-RET
cleanup, restored caller PC/RBP/RSP and callee words, retained RAX, flags and byte
memory. The trace contains exactly the retained RAX logical return value.
No prologue execution, stack allocation/lifetime/ownership or thunk body is
assumed solved by these initial frame-word facts.

The EXISTING `Instances/EBPFOS/TypedFields.lean` is extended with a finite BPF
register and snapshot heap view; its earlier certificates/theorem statements
are unchanged. R0..R10 use the existing proved injective physical register map;
indices beyond11 are mathematical padding0, NOT invented values of real CPU
registers. The heap view reads an eight-byte word at the64-bit image of a Nat
address. This view is NOT injective on all Nat addresses and proves no address-
space partition, nonaliasing or layout/lifetime property. All existing global
HeapTyped/RegistersTyped premises remain explicit for THAT snapshot view.

`native_load_step` proves EXACT equality of the actual native result's view
with the existing resolved TypedFields LOAD step. `native_load_address` derives
the actual finite address from the ORIGINAL aligned raw BPF0x79 certificate and
the supplied native displacement meaning, using its existing extent/no-wrap
facts. `certified_native_pointer_load` combines these with the existing pointer
load safety proof: raw opcode, readable authority, heap/register typing and the
ACTUAL loaded physical destination's live pointer tag follow. It does not assume
an arbitrary entire machine simulation or infer liveness from pointer bits.
The earlier certificate still covers nonnegative16-bit offsets (<32768); the
generic native decoder's negative offsets do not extend that BPF certificate
silently. Native byte-word snapshot correspondence is now supplied locally;
physical TSO, trusted/native writers and general source/LLVM/verifier soundness
remain the earlier separate obligations.

Source navigation inspected through kernel `c6426300d8` Git objects:
arch/x86/net/bpf_jit_comp.c73-76 is_imm8;251-274 REX bits;1362-1375 ModR/M and
RSP/R12 SIB;1419-1449 ordinary DW LOAD;1567-1583 native-frame loop;
2097-2158 native stack-depth/realignment/prologue saves;3344-3350 restore branch.
M14/M16/M20/M22 and the previous source/tests index retain their limitations.
Removed authority adapter kernel.csv215-216 is NOT reintroduced or proved by
this conditional pointer certificate. Existing native-sequence/field controls
are limited empirical tests, not these certificates; none was run here.

Remaining premises: real fetched/emitted byte identity, source register/offset/
context binding and original native frame, stable readable/executable code and
data, actual addresses/canonicality/page permissions and fault-free x86 near
semantics, initial saved/live/typed words and authority, ABI/prologue/stack
extent/escape/free/ownership, all-writer/concurrency and physical ordering.
Direct RET does NOT establish the configured rethunk path: apply_returns and
alternatives still require real selected runtime-byte correspondence and thunk
semantics. No general LLVM/JIT or arbitrary whole native-run refinement, full
kernel concurrency, changed data/code migration or five-gap closure is claimed.
No production change, image/kernel build, native/guest run, audit, extra lane,
formal/design.md change or paper edit.

Focused validation: `lake build Core.X86Load Instances.EBPFOS.NativeFrameJIT
Instances.EBPFOS.TypedFields --wfail` PASS with existing Lean4.19.0 and
ELAN_HOME=/workspaces/elan. Full committed-source validation on `b95dd2a3c1`:
**PASS**, `lake build --wfail`, job1119/trial1795290067815999892, returncode0,
156targets. Log:
`/workspaces/store/queue/job-1119/trials/1795290067815999892/worker.log`.
Replacement and its transitive imports completed before push.

Core names below have prefix `Replacement.X86Load`, frame-instance names have
prefix `Replacement.EBPFOS.NativeFrameJIT`, and field-instance names have prefix
`Replacement.EBPFOS.TypedFields`. Each row is checked by the focused modules
and full Replacement build; source/tests and native premises are stated above.

| Theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `encoding_length` | `Core/X86Load.lean` | Every supported LOAD occupies4..8bytes. | This base+disp64-bit operand class. |
| `register_encoding` | same Core | REX.B/R and low bits reconstruct all16physical registers. | Physical/source register interpretation. |
| `modrm_encoding` | same Core | ModR/M mode/reg/base bits round trip for both displacement widths. | No scaled-index/RIP-relative/probe/address-override claim. |
| `decode_encoded` | same Core | Actual matching bytes derive exact LOAD across all256register pairs, SIB forms and signed offsets. | Real executable-byte binding and CPU semantic correspondence. |
| `fetched_tick` | same Core | Fetched opcode/displacement bytes produce actual modeled LOAD transition. | Fault-free stable snapshot memory. |
| `fetched_result` | same Core | Any matching tick result is that exact LOAD next state. | Same byte evidence, no arbitrary post-state assumption. |
| `execute_effects` | same Core | Exact read/PC and all other-register/memory/flag frames. | Snapshot eight-byte read, not physical TSO/permission proof. |
| `aliased_base` | same Core | Destination/base alias reads the original base before writeback. | Same native semantic model. |
| `previous_execution` | same Core | Existing immediate/control execution lifts to union with LOAD on same state. | Logical ABI labels, no physical whole-system trace claim. |
| `fetched_execution` | same Core | Local fetch facts construct actual finite LOAD-model execution. | Snapshot/private-read projection; native environment effects open. |
| `run_memory_flags` | same Core | Arbitrary finite LOAD sequence retains byte memory and all modeled flags. | No native fault/CET/CPU exception modeling. |
| `restore_registers` | same Core | Initial saved words imply exact fixed-frame register restore and outside frames. | Non-overwritten base and actual initial saved-word relation. |
| `callee_domain` | `Instances/EBPFOS/NativeFrameJIT.lean` | Native ascending callee list excludes RBP/RSP/RAX. | Source used-register selection binding. |
| `callee_slot_targets` | same frame instance | Finite displacement slots retain exactly selected ascending targets. | Finite actual encoding inputs. |
| `slot_domain` | same frame instance | Optional realignment R12 restore still excludes frame/stack/result registers. | Correct native-frame/realignment branch. |
| `slots_saved` | same frame instance | Compact source offsets and actual frame reads supply generic Saved relation. | Signed displacement equations, rounded local-depth/width and stable frame. |
| `restore_effects` | same frame instance | LOAD restore keeps incoming RBP/RSP/RAX and derives selected caller values/frames. | Initial actual saved memory and base authority/lifetime. |
| `native_frame_execution` | same frame instance | Actual LOADs plus old LEAVE/RET proof return exact caller frame and RAX trace. | Direct RET, original prologue/frame/code facts. |
| `source_frame_execution` | same frame instance | Realigned incoming area8/R12-8 or ordinary rounded depth connects source slots to actual return. | Source width/no-overflow and finite chosen displacement/image-byte evidence. |
| `native_load_step` | `Instances/EBPFOS/TypedFields.lean` | Native LOAD next snapshot equals original resolved TypedFields LOAD next state EXACTLY. | Finite BPF register map and snapshot byte-word/alias limits. |
| `native_load_address` | same field instance | Original BPF certificate/extent and native displacement meaning derive exact effective address. | Existing nonnegative offset and no-wrap range unchanged. |
| `certified_native_pointer_load` | same field instance | Actual decoded physical pointer result has certified type/live tag and preserves typing. | Original authority, initially typed/live snapshot, real source/CPU/verifier/TSO correspondence remain explicit. |

## Proof increment: finite aligned bytes, original TSO queues and fetched STORE (2026-11-21)

`Core/NativeCells.lean` gives an ACTUALLY FINITE domain, Fin(2^61), for aligned
eight-byte addresses in64-bit space. Address injection, alignment, extent,
completeness for aligned64-bit pointers and nonwrapping within-word bytes are
proved. This domain does not assert RAM/page permissions or canonicality.
The existing `Bytes.byte` extractor is generalized over word width with the
IDENTICAL arithmetic; old32-bit callers/theorems remain unchanged. No second
byte extractor or native eight-byte reader is installed. The old32-bit complete
packing inverse and X86Control.readWord are reused to prove BOTH64-bit directions:
reading packed cells yields the word, and packing arbitrary native bytes read
back into cells preserves EVERY byte below2^64. Infinite Nat padding is explicitly
outside that inverse, so no all-Nat-to-machine bijection is invented.

`pack_update` proves a COMMITTED word update changes exactly its eight-byte
interval, and all other bytes frame. Thus disjoint aligned cells really are
byte-disjoint. It does NOT assert a STORE has committed at issue. Physical state
is the EXISTING generic X86TSO.Machine Cell Word, with its ORIGINAL CPU FIFOs;
the code adds no queue, ordering rule or execution pipeline. Generic new lemmas
in existing X86TSO derive newest pending-write composition, immediate own-CPU
forwarding, other-CPU independence and equality of FIFO application with pending
read. `cpuBytes` is a DERIVED per-CPU data view applying those same pending writes,
not a second physical memory. `forwarded_bytes` proves its eight-byte read is
exactly existing TSO.read. `store_pending`/`store_forwarding` distinguish own
forwarded value, other CPU's view and still-unchanged committed bytes;
`flush_commits` derives actual original FIFO flush and precise byte frame.
`locked_exchange` reuses existing drained-local-buffer semantics, never a new
runtime drain/check, and is not an emitted XCHG/register/flags correctness proof.

Finite Window regions are instantiated through the EXISTING TSORegions lens.
Actual finite physical traces project to actual finite window TSO traces with
exact retained values. Infinite projections keep unrelated idle positions and
give no progress/fairness. Only aligned whole-word modeled accesses are covered:
arbitrary unaligned/partial/MMIO/non-temporal writers and overlapping hardware
accesses still need correspondence. There is no physical instruction/CPU proof
or automatic bridge into all Nat-indexed selector/typing states.

`Core/X86Load.lean` factors its existing encoder/decoder over an opcode, keeping
old LOAD definitions and theorem statements unchanged. `Core/X86Store.lean`
reuses that SAME REX/ModR/M/SIB/signed-disp8/disp32 implementation for opcode89;
there is no copied addressing parser. Its reg field is the STORE source.
Fetched bytes derive the exact instruction. The STORE fragment issues the
original source word to the original CPU FIFO, preserves registers/flags,
advances PC and derives the post-store CPU data view, while committed memory
remains unchanged. Existing TSO environment events permit arbitrary modeled
CPU interleavings/flushes/loads/stores/fences/exchanges; same full memory trace
and window projection are derived for finite/infinite runs. The local context
is the issuing context only, not a proof of native migration/scheduler binding.
`forwarded_native_load` connects the PREVIOUS fetched LOAD decoder to an actual
physical aligned-cell TSO LOAD and its newest pending value.

IMPORTANT: derived cpuBytes is a DATA view, NOT an instruction-cache model.
Using its bytes as fetch evidence still needs the real immutable-code/residency/
cache/publication correspondence. Pending code stores are not claimed to be
forwarded by instruction fetch. Cell address equations in constructors are
semantic proof premises for the modeled fragment, not production refusals.
The prior overlapping every-byte-address native snapshot view is UNCHANGED;
no false global TypedFields point-store theorem is asserted for that view.

`Instances/EBPFOS/TypedFields.lean` extracts shared finite effective-address
arithmetic into native_effective_address; old native_load_address statement is
an unchanged wrapper. `Instances/EBPFOS/BufferedStores.lean` connects original
aligned raw BPF0x7b StoreCertificate, finite source/base register map, native
displacement meaning, ACTUAL fetched89 bytes and typed source registers to a
physical STORE step and typed queued word. It derives finite cell/address,
writable authority, opcode and exact source-value append, plus unchanged
committed memory. It does not infer authority from verifier acceptance or
pointer bits. Pointer lifetime, initially typed committed/buffered state and
all other writers' guarantees remain explicit for later safety/retirement.
No removed authority adapter or runtime permission test is restored.

Source navigation through c642 Git objects: JIT1362-1375 common suffix/SIB;
1419-1449 LOAD;1530-1563 DW STORE encoder;2660-2665 ordinary STX dispatch;
1655-1687 locked/RMW encoder. Actual compiler/JIT emitted bytes and CPU behavior
are still contracts. Real runtime thunk/alternatives/apply_returns bytes, LLVM
source extraction, exceptions/page mappings/CET, ownership/layout/lifetime,
native context/root/refcount binding, partial writes and full kernel concurrency
remain open. No STORE byte instruction is connected to the product by this Lean
development. Existing KVM tests remain empirical controls; no native/guest run,
image/kernel build, production check/gate/refusal, audit or design/paper edit.

Focused validation: Core.X86TSO/Core.NativeCells/Core.X86Store and
Instances.EBPFOS.BufferedStores --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source build on 9d39c7c4d6:
job1120/trial1795291222388625149, returncode0,159 targets, --wfail PASS.
This increment adds45 theorem/lemma declarations; total157 Lean files and1260
declarations. Standard Lean bit-extensional proofs
are used; no new third-party library, project axiom or sorry.

Each exact Lean name below is checked by those focused targets and the full
Replacement build. Code paths, source/tests and remaining concrete obligations
are stated here; a proof's success is not a hardware execution receipt.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86TSO.pending_append` | `Core/X86TSO.lean` | Newest pending tail value wins over earlier queue writes. | Original FIFO semantics. |
| `X86TSO.read_enqueue_same` | same | Newly issued word forwards on its CPU without committing. | Original aligned-cell TSO semantics. |
| `X86TSO.read_enqueue_other` | same | Another CPU's read/queue view is unchanged by issue. | Distinct CPUs. |
| `X86TSO.applyWrites_at` | same | Applying original FIFO equals newest-pending-or-memory read. | Finite original queue. |
| `NativeCells.address_bits` | `Core/NativeCells.lean` | Exact64-bit address of a finite aligned cell. | Fin(2^61), not all Nat IDs. |
| `NativeCells.address_aligned` | same | All cell pointers align and have full8-byte extent. | Mathematical address space, not mapped RAM. |
| `NativeCells.address_injective` | same | Distinct finite cells cannot alias native pointer bits. | Aligned finite domain. |
| `NativeCells.address_complete` | same | Every aligned64-bit pointer has a finite cell witness. | No permission/canonicality conclusion. |
| `NativeCells.address_offset` | same | Every within-cell byte has exact nonwrapping address. | Offset<8. |
| `NativeCells.pack_byte` | same | Each packed byte is the original word's byte. | Finite physical address domain. |
| `NativeCells.low_high` | same | Two32-bit halves exactly reconstruct a64-bit word. | Existing finite bit semantics. |
| `NativeCells.byte_read_low` | same | Existing reader recovers low32 bits. | Same little-endian byte extractor. |
| `NativeCells.byte_read_high` | same | Existing reader recovers high32 bits. | Same little-endian byte extractor. |
| `NativeCells.read_pack` | same | Existing native8-byte reader returns exact packed word. | Mathematical byte-word representation. |
| `NativeCells.byte_as_shift` | same | One generic byte extractor agrees with finite bit extraction. | Arbitrary existing word width. |
| `NativeCells.joined_byte` | same | Every reconstructed64-bit byte comes from correct half. | Index<8. |
| `NativeCells.read32_byte` | same | Reuse old32-bit packing inverse at any four-byte window. | Original byte reader. |
| `NativeCells.read_word_byte` | same | Every native8-byte read byte equals actual source byte. | Existing wrapped-address semantics, no fault proof. |
| `NativeCells.unpack_pack` | same | Word-to-byte representation has exact word inverse. | Finite aligned cells. |
| `NativeCells.pack_unpack` | same | Reverse preserves EVERY byte below2^64. | Outside Nat padding excluded explicitly. |
| `NativeCells.pack_injective` | same | Whole finite word memory is identified by packed bytes. | No claim about real allocations. |
| `NativeCells.pack_update` | same | Committed update changes precisely its8-byte interval. | Not STORE issue or arbitrary partial hardware write. |
| `NativeCells.read_pack_update` | same | Exactly target aligned word changes; all other cells frame. | Disjoint finite cells. |
| `NativeCells.project_read` | same | Window reads retain exact physical latest forwarded value. | Existing finite region selection. |
| `NativeCells.project_execution` | same | Actual physical finite trace yields actual window TSO trace. | Finite idle erasure only. |
| `NativeCells.project_run` | same | Infinite window trace retains physical steps and idle positions. | No fairness/local progress. |
| `NativeCells.store_pending` | same | STORE is actual enqueue; committed byte heap unchanged. | Existing TSO store primitive. |
| `NativeCells.flush_commits` | same | Actual FIFO head flush commits original word and frames other bytes. | Actual queue head, not later configuration lookup. |
| `NativeCells.forwarded_load` | same | Existing pending value is read exactly. | Original newest-pending result. |
| `NativeCells.forwarded_bytes` | same | Derived CPU byte read equals actual physical TSO forwarding. | Normal aligned whole-word stores. |
| `NativeCells.store_forwarding` | same | Own/other CPU views and committed bytes remain distinguished. | Distinct CPUs and original queues. |
| `NativeCells.locked_exchange` | same | Existing drained exchange changes exact word and retains old result. | Emitted atomic opcode/register/flags correspondence still open. |
| `X86Load.opcode_length` | `Core/X86Load.lean` | Shared addressing encoding length is independent of opcode byte. | Same addressed64-bit instruction shape. |
| `X86Load.decode_opcode_encoded` | same | One generic addressing roundtrip covers LOAD/STORE opcodes. | Explicit opcode byte, existing finite REX/ModR/M/SIB limits. |
| `X86Store.decode_encoded` | `Core/X86Store.lean` | Fetched89 STORE uses that exact shared decoder. | Actual native byte/image binding. |
| `X86Store.store_decoded` | same | Issuing context's fetched bytes identify exact source/base/offset. | Data/code fetch correspondence remains external. |
| `X86Store.issue_effects` | same | STORE preserves regs/flags, advances PC, appends original word and forwards it. | Aligned word/native source binding. |
| `X86Store.memory_step` | same | Every STORE/environment step is the actual original physical TSO step. | Other CPU instruction/context binding still external. |
| `X86Store.memory_execution` | same | Full finite memory trace is identical original TSO execution. | Only modeled word memory effects. |
| `X86Store.memory_run` | same | Same infinite physical trace without invented sequential consistency. | No scheduling/fairness conclusion. |
| `X86Store.window_execution` | same | Same execution yields actual finite-window values/order. | Existing finite lens, unrelated effects projected. |
| `X86Store.forwarded_native_load` | same | Old fetched LOAD agrees with original physical buffered LOAD value. | Derived data byte view, not instruction-cache forwarding. |
| `EBPFOS.TypedFields.native_effective_address` | `Instances/EBPFOS/TypedFields.lean` | One shared finite address proof serves existing LOAD and new STORE certificate. | Explicit range/no-wrap/displacement facts. |
| `EBPFOS.BufferedStores.native_store_address` | `Instances/EBPFOS/BufferedStores.lean` | Original raw STX certificate determines actual finite STORE address. | Nonnegative original certificate bounds unchanged. |
| `EBPFOS.BufferedStores.certified_buffered_store` | same | Actual fetched STORE queues original typed source word and keeps committed memory. | Provided authority/register/live evidence, future/all-writer/lifetime proofs remain. |

## Proof increment: finite native TSO into typed cells and selected STORE actions (2026-11-21)

The finite physical domain now embeds into the EXISTING Nat-indexed
ConcurrentFields.Shared machine. `TSORegions.extend` reuses the existing Region
lens: local addresses embed injectively, local CPU FIFO entries map in their
original order, values decode, and outside memory has explicit fixed padding.
Exact pending/read/enqueue/update and ALL original TSO transitions are proved,
including flushes, fences and exchanges. Finite and infinite executions retain
every mapped event and silent step. This direction constructs a logical run
from an actual local run; it does not claim a converse for arbitrary global
writes or that all Nat addresses inject into native pointers.

`NativeCells.indexRegion` embeds Fin(2^61) as its natural WORD INDEX. Native
byte address remains8*index, proved earlier. `logical` uses zero padding;
`indexedSchema` uses the original byte-address schema at8*index inside the
finite domain and scalar types outside. Padded Nat cells are mathematical
bookkeeping, not mapped RAM, allocation or new run-time validation. Existing
all-Nat overlapping-byte nativeHeap statements remain unchanged.

`NativeCells.Typed` quantifies actual finite committed cells AND EVERY pending
word of EVERY CPU against the original byte-address schema and fixed live
relation. It is proved equivalent to original ConcurrentFields.SharedTyped on
the logical embedding. Thus original typed_shared_step/read_typed are reused
without a duplicate preservation argument or a whole desired simulation premise.
Finite/infinite type preservation states every writer's schema/live guarantee,
including environment stores and exchanges. Existing queue contents must
already be typed. Liveness of pointed-to objects remains a fixed supplied
relation: reclamation or a changing layout/live relation needs its own argument.

The existing source instance now proves raw7b-certified fetched STORE preserves
the ENTIRE finite committed/buffered typed state. A raw79-certified fetched
pointer LOAD reads the actual original TSO forwarding value and satisfies the
supplied live relation. It needs finite shared typing, not the earlier typing
assumption on overlapping eight-byte words at every Nat byte address. Source
register mapping, displacement meaning, original range/alignment/authority,
actual fetched bytes and source-use type/lifetime facts remain explicit.
Source navigation is the same c642 JIT/common suffix/DW LOAD/STORE dispatch
recorded in the preceding increment; no mechanized C/verifier/compiler proof
or new hardware execution is inferred from those source locations.

`store_issue_refinement` connects the native queued state to the shared state
of ORIGINAL ConcurrentFields.issue. `store_model_step` derives its original
instruction transition from actual abstract code head, physical register value
and shared-state binding. `selected_store_action` then constructs the EXISTING
provider/entry/offset-bound RuleTSO.fieldBody action, derives BOTH live and
captured/fixed selector steps, selector well-formedness, model typing and native
finite typing, all sharing that same native FIFO state. It reuses the proved
field-body bridge and selector reference theorem; it does not assume an arbitrary
BodyBridge for native code. Logical-thread/physical-CPU ownership, multi-instruction
PC-to-code position, call/return/context saving and emitted-image/cache bindings
still need correspondence. A single selected action is not an arbitrary native
whole-kernel rule trace. The native fragment's finite/infinite results include
all existing TSO environment events with explicitly quantified writer evidence.

Focused check: Core.TSORegions, Core.NativeCells,
Instances.EBPFOS.BufferedStores --wfail PASS, existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source validation on cc8fdb98b8:
job1123/trial1795292150543837994,159 targets,returncode0,--wfail PASS before
push. This increment adds30 theorem/lemma declarations:8 TSORegions,
15 NativeCells,7 EBPFOS.BufferedStores; total157 Lean files/1290 declarations.
No new module/library/project axiom/sorry, production check/gate/refusal,
native/guest experiment, kernel/image compilation or paper/design change.

Each theorem below uses those focused targets and the full Replacement build.
Tests are Lean proof checks only; the preceding census is empirical context.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `TSORegions.extend_memory_at` | `Core/TSORegions.lean` | Embedded cell reads the original decoded committed value. | Existing exact Region lens; explicit padding. |
| `TSORegions.extend_memory_put` | same | Local committed update equals embedded point update, preserving outside padding. | Injective lens, no native allocation claim. |
| `TSORegions.extend_pending` | same | Newest pending FIFO value maps exactly. | Original finite queue, not mere write membership. |
| `TSORegions.extend_read` | same | Original forwarded read equals decoded local read. | Same queue/committed memory, arbitrary value decoder. |
| `TSORegions.extend_enqueue` | same | Original enqueue commutes with embedding. | No writes introduced at padded addresses. |
| `TSORegions.extend_step` | same | Every actual local load/store/flush/fence/exchange maps to original TSO step. | One-way embedding; no arbitrary outside global writer converse. |
| `TSORegions.extend_execution` | same | Full finite event trace maps with same order and silent effects. | Actual local execution. |
| `TSORegions.extend_run` | same | Full infinite trace maps at every turn. | No idle erasure or fairness inference. |
| `NativeCells.logical_memory` | `Core/NativeCells.lean` | Nat word index retains actual finite committed value. | Word index is not native byte address. |
| `NativeCells.logical_padding` | same | Every outside logical cell has explicit zero value. | Mathematical padding, not RAM. |
| `NativeCells.logical_read` | same | Nat-indexed read equals original physical forwarded word's bits. | Finite aligned normal-word TSO semantics. |
| `NativeCells.logical_enqueue` | same | Finite physical enqueue equals existing Nat TSO enqueue. | Finite cell/index and original value. |
| `NativeCells.logical_step` | same | Actual finite memory transition produces original Nat TSO transition. | Real ISA/CPU correspondence still separate. |
| `NativeCells.logical_execution` | same | Same finite physical trace has exact Nat-indexed trace. | Mathematical embedding direction only. |
| `NativeCells.logical_run` | same | Infinite physical trace has same-turn logical trace. | No scheduling/progress claim. |
| `NativeCells.indexed_schema_at` | same | Logical schema equals original byte-address schema at each finite cell. | Explicit8*index scale, outside scalar padding. |
| `NativeCells.logical_typed` | same | Finite committed/all-buffer typing implies original SharedTyped. | Initial typing, fixed schema/live relation. |
| `NativeCells.typed_of_logical` | same | Original SharedTyped implies finite committed/all-buffer typing. | Proved embedding, no verifier-to-lifetime inference. |
| `NativeCells.typed_step` | same | Every actual TSO step preserves finite typing. | Initial buffers typed and EVERY event's new written value typed. |
| `NativeCells.typed_run` | same | All turns of an actual infinite interleaving remain typed. | Writer evidence at every turn; fixed live relation. |
| `NativeCells.typed_execution` | same | Final finite state remains typed across arbitrary original TSO events. | Writer evidence for every event, including environment. |
| `NativeCells.typed_read` | same | Original newest-pending-or-committed value has original cell type. | Entire finite committed/buffered state typed. |
| `NativeCells.typed_bytes` | same | Actual derived forwarded8-byte data read has original cell type. | Data view, not instruction-cache proof. |
| `EBPFOS.BufferedStores.certified_buffered_store_preserves` | `Instances/EBPFOS/BufferedStores.lean` | Raw7b/fetched89 STORE preserves entire finite shared typing. | Original static authority/register certificate, initial shared typing, fetched bytes. |
| `EBPFOS.BufferedStores.certified_forwarded_pointer_load` | same | Raw79/fetched8b LOAD obtains live pointer from actual forwarding value. | Original address/read authority, finite shared typing, fixed live/field facts. |
| `EBPFOS.BufferedStores.store_issue_refinement` | same | Native queued state equals original abstract instruction's shared state. | Explicit source-register and shared-state binding. |
| `EBPFOS.BufferedStores.store_model_step` | same | Bound source STORE has actual original ConcurrentFields instruction transition. | Actual abstract code head/rest; control mapping still separate. |
| `EBPFOS.BufferedStores.selected_store_action` | same | Actual fetched STORE has live/fixed selected actions with same FIFO and both typed states. | Well-formed selector, typed model program, provider/entry/offset/code/register/shared binding, fetch/address evidence. |
| `EBPFOS.BufferedStores.typed_native_execution` | same | Actual finite native-fragment trace preserves typing and gives exact logical TSO trace. | All environment writers satisfy named fixed schema/live rely. |
| `EBPFOS.BufferedStores.typed_native_run` | same | Same infinite fragment interleaving remains typed and maps at every turn. | Same all-writer rely; no multi-load snapshot/fairness claim. |

## Proof increment: fetched LOAD registers, saved contexts and captured migration (2026-11-21)

The EXISTING `X86Store.Step` physical fragment now includes a fetched LOAD
constructor. It executes the SAME X86Load interpreter on the SAME derived
per-CPU data bytes, preserves the entire physical memory/CPU FIFO state, and
labels the original TSO forwarding read. The existing memory_step proof gains
this case; its finite/infinite memory and typed_native trace results therefore
cover mixed native LOAD/STORE instructions with all existing TSO environment
events. No second byte interpreter, physical memory or buffer is introduced.
`load_effects` retains exact native PC advance, flags, byte data view and all
16 physical register effects, including a destination that aliases its base.

`load_registers_refinement` REUSES the earlier native_load_step proof for the
R0..R10 physical register map. The entire resulting source-register function
is the original function updated at the destination with ACTUAL physical
forwarded bits. Registers beyond that source map remain explicit mathematical
padding. Heap correspondence uses finite logical_read, not typing overlapping
eight-byte reads at every Nat byte address. Native byte pointer8*cell.val and
logical cell index remain separate. `load_issue_refinement`/`load_model_step`
connect that exact update/read to ORIGINAL ConcurrentFields.issue/Step, with
source-register/shared-state/code-head bindings stated individually.

A shared `RuleTSO.selected_field_action` now constructs original provider/entry/
offset-bound actions for both LOAD and STORE. The existing selected_store_action
proof reuses it with unchanged statement. `selected_load_action` derives the
native step/tick, live/fixed selector steps, same logical shared state, exact
full source-register function, selector well-formedness, model typing and native
register typing under the ORIGINAL computed nextTypes. Source code position,
fetched bytes/address, shared data, whole current source-register view and typed
model program are named premises. It does not assume a native BodyBridge or an
already matching desired final state.

`EBPFOS.InterleavedCalls.native_load_transition` connects the same native LOAD
to the ORIGINAL interleaved call machine's field step and control-list advance.
`scheduled_native_load` saves the result in the original scheduler's unique
logical owner, frames other saved threads, preserves typing and running owners,
then derives a migration to any destination with that saved result intact.
The SAME physical memory and CPU FIFO state remains bound throughout. In
particular it does not forward the old CPU's pending writes on a new CPU or
rename its queues. `captured_native_load` lifts these ACTUAL steps into existing
ScheduledSelection background transitions in live AND fixed modes, retaining
all active/queued tasks, root records and resident providers exactly. Thus any
already present captured choices and queued/in-flight leases survive these
steps; a native task/queue record representation is still an external obligation.

These are conditional source-fragment correspondences. Native code/image/cache
bindings, actual ISA faults/permissions/CET, running-context save/restore on real
hardware, general PC-to-source-code positions, compiler/JIT C emission and whole
kernel/all-writer/lifetime/layout correspondence remain open. The native source
head/register bindings and typed component bodies are supplied facts. Abstract
control PC advances by1; native PC advances by encoded length; no equality of
these unrelated counters is claimed. Source navigation remains the preceding
c642 JIT DW LOAD/shared suffix/register map; no new guest execution follows
from symbol presence. Partial/unaligned/MMIO/NT writers and changing live/layout
relations are not covered. Earlier raw79 certificates are not silently widened
by the native signed displacement fragment.

Focused checks: Core.RuleTSO, Core.X86Store, Instances.EBPFOS.BufferedStores,
Instances.EBPFOS.InterleavedCalls --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source validation on32a81868ef:
job1124/trial1795292744206030550,159 targets,returncode0,--wfail PASS before
push. This increment adds10 theorems:1 RuleTSO,2 X86Store,4 BufferedStores,
3 EBPFOS.InterleavedCalls; total157 Lean files/1300 theorem/lemma declarations.
No new module, third-party library, project axiom or sorry. No production check,
gate/refusal, image/kernel build, native/guest run, census rerun, paper/design
change, six-hour audit or additional lane. Existing KVM results are empirical
controls, not proofs of these new native-to-model premises.

Each theorem below is checked by those focused targets and the full Replacement
build. Code/tests and concrete gaps are recorded here; the checks are Lean proofs.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `RuleTSO.selected_field_action` | `Core/RuleTSO.lean` | One shared original field-body construction gives live/fixed actions and well-formed selector. | Active task/provider selection, actual provider/entry/offset code head and CPU code binding. |
| `X86Store.load_step` | `Core/X86Store.lean` | Fetched8b LOAD executes in the same fragment, same tick and actual forwarded value. | Actual code fetch/image/cache and finite aligned effective address. |
| `X86Store.load_effects` | same | Exact native PC/flags/data-memory and full physical register update. | Existing fault-free LOAD interpreter and original TSO data view. |
| `EBPFOS.BufferedStores.load_registers_refinement` | `Instances/EBPFOS/BufferedStores.lean` | Entire R0..R10 source-register view equals point update with actual forwarded bits. | Proved register map, fetched bytes/address; beyond-map Nat padding only. |
| `EBPFOS.BufferedStores.load_issue_refinement` | same | Original ConcurrentFields.issue has same shared state and exact native source-register view. | Explicit initial shared and whole CPU source-register binding. |
| `EBPFOS.BufferedStores.load_model_step` | same | Original abstract instruction step reads exact physical forwarded value at finite index. | Original code head/rest and shared-state binding. |
| `EBPFOS.BufferedStores.selected_load_action` | same | Native LOAD has live/fixed selected steps, exact post-registers and both model/native typing. | Well-formed selector, typed program, active/selected provider, code-position/register/shared/fetch/address bindings. |
| `EBPFOS.InterleavedCalls.native_load_transition` | `Instances/EBPFOS/InterleavedCalls.lean` | Same native LOAD becomes original interleaved field step, exact source-registers and control-list advance. | Actual control head, whole CPU register/shared binding; native/abstract PC mapping separate. |
| `EBPFOS.InterleavedCalls.scheduled_native_load` | same | Actual loaded registers save under unique thread owner and survive migration to any CPU; other contexts frame. | Original typed/certified components and scheduler ownership, code/register/shared/fetch/address binding; real context switch unproved. |
| `EBPFOS.InterleavedCalls.captured_native_load` | same | Same LOAD/migration are live/fixed captured scheduler steps; active/queued/root/residency records stay identical. | Original selector/scheduler well-formedness and source-fragment bindings; native task record/queue representation still open. |

## Proof increment: native STORE scheduling, migration and original-CPU FIFO flush (2026-11-21)

The existing generic X86TSO FIFO now has constructive finite-execution results
for flushing a prefix, an entire queue, and a newly enqueued word after ALL old
pending writes. These use only the ORIGINAL silent flush constructor and
applyWrites; no drain/fence instruction, fairness assumption or production test
is added. Repeated addresses and any finite old queue are allowed. These results
construct ONE legal schedule. They do not show that every arbitrary concurrent
run eventually drains, nor remove the need for fairness/termination assumptions
in a progress theorem. Other CPUs' queued writes remain untouched by this schedule.

`NativeCells.flush_enqueued_word` uses that same finite physical execution and
the existing byte packing inverse. At its end the original issuing CPU's queue
is empty and the committed8-byte read equals the exact issued word. Earlier
queued stores execute first, including earlier writes to the same cell. There
is no initially-empty-buffer premise and no false immediate-commit assertion.
No partial/unaligned/MMIO/NT writer or arbitrary intervening mutation is covered
by the selected quiet flush schedule.

Two general lifting results extend the EXISTING scheduler modules:
ThreadScheduling.flush_execution lifts actual silent TSO executions while
framing saved contexts/owners; ScheduledSelection.background_execution lifts
ordinary scheduler traces while retaining captured metadata. The latter reuses
the ORIGINAL Background predicate and introduces no classification or refusal.
Native source instances then lift ACTUAL finite physical executions through the
proved finite-to-Nat logical embedding, preserving both scheduler typing and
finite committed/all-buffer typing. The final logical memory is derived from
the actual physical final state, not supplied as an unrelated matching result.

`EBPFOS.InterleavedCalls.native_store_transition` reuses the prior
store_issue_refinement and R0..R10 register map to derive the original
interleaved STORE step and full unchanged source-register view, with control-list
advance. `scheduled_native_store` saves that context under the original unique
logical owner and derives migration to any CPU without moving physical FIFO
entries. It also derives finite physical typing from the original typed
model program. Initial registers/shared state, source code head, typed component
bodies and ACTUAL native fetched89/address binding remain named inputs. It does
not infer write authority, lifetime or compiler correctness from a tier label.

`captured_store_migration_flush` composes the actual fetched STORE, thread
migration and original-CPU physical FIFO flush execution. Its original captured
scheduler trace has exactly two visible events (STORE and migration); the
remaining flushes are silent original transitions. BOTH live and fixed traces
are proved. The committed native word is the ORIGINAL source register value,
even though another logical thread may now occupy its issuing CPU. The saved
register view follows the original thread to its destination, while physical
queues do not. The final selector's active/queued/root/residency functions
equal their initial functions; selector/scheduler typing and finite memory typing
hold. No fresh task lookup, configuration lookup or register read supplies the
delayed value at flush time.

The scope remains conditional normal aligned-word semantics. Fixed schema/live
and initially typed pending words, typed model bodies, source-register/shared/
code-position/fetch/address bindings are explicit. Native CPU/context-switch
implementation, arbitrary whole-kernel instruction traces, compiler/JIT emission,
code/cache residency, native task record representation, changing layouts/live
relations and arbitrary interfering writers remain open. Abstract PC+1 and
native PC+encoded length stay distinct. This chosen finite trace proves safety
and existence, not real hardware execution, benchmark results or unconditional
drain progress. Source navigation remains the preceding c642 DW STORE/common
address codec and established register map; no source emission theorem is added.

Focused checks: Core.X86TSO, Core.NativeCells, Core.ThreadScheduling,
Core.ScheduledSelection, Instances.EBPFOS.InterleavedCalls --wfail PASS using
existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source validation
on d2f7865ffa:job1125/trial1795293240423986835,159 targets,returncode0,
--wfail PASS before push. This increment adds11 theorems:3 X86TSO,1 NativeCells,
1 ThreadScheduling,1 ScheduledSelection,5 EBPFOS.InterleavedCalls; total157 Lean
files/1311 theorem/lemma declarations. No new module/library/project axiom/sorry,
production check/gate/refusal, image/kernel build, native/guest run, census rerun,
paper/design edit, audit or additional lane. No new case5 inputs were supplied.

All rows use those focused targets and the full Replacement proof build.
The source paths are navigation evidence; no KVM execution is claimed here.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86TSO.flush_prefix` | `Core/X86TSO.lean` | Actual original silent steps commit any finite FIFO prefix in order. | Exact current queue decomposition; one constructed schedule, no universal progress. |
| `X86TSO.flush_all` | same | The whole original finite queue has a flush execution. | Existing normal-word TSO semantics; no fairness conclusion. |
| `X86TSO.flush_after_enqueue` | same | Newly issued word commits after every older write, preserving other CPU queues. | Selected flush-only schedule; repeated addresses allowed. |
| `NativeCells.flush_enqueued_word` | `Core/NativeCells.lean` | Actual finite physical flush yields exact committed8-byte word and empty original CPU queue. | Finite aligned byte packing; no initial-empty-buffer premise or hardware permission claim. |
| `ThreadScheduling.flush_execution` | `Core/ThreadScheduling.lean` | Actual silent shared execution lifts through original scheduler flushes with fixed contexts/owners. | Actual original silent TSO execution, not guessed final memory. |
| `ScheduledSelection.background_execution` | `Core/ScheduledSelection.lean` | Ordinary original scheduler traces lift with identical captured metadata. | Every visible event satisfies ORIGINAL Background; new dispatch CALLs excluded by its existing definition. |
| `EBPFOS.InterleavedCalls.native_store_transition` | `Instances/EBPFOS/InterleavedCalls.lean` | Fetched source STORE has original interleaved field step, exact enqueued shared state and unchanged source registers. | Source code head, whole register/shared binding, fetched89 and finite resolved address. |
| `EBPFOS.InterleavedCalls.scheduled_native_store` | same | Native STORE saves original owner context, preserves typing and supports migration without moving CPU FIFOs. | Typed/certified source bodies and unique scheduler owner; native hardware save/restore still open. |
| `EBPFOS.InterleavedCalls.scheduled_physical_flushes` | same | Actual finite physical flushes give typed original scheduler execution and finite physical typing. | Initial typed scheduler/shared binding and actual physical execution. |
| `EBPFOS.InterleavedCalls.captured_physical_flushes` | same | Same physical flushes have live/fixed captured executions, preserving saved contexts, owners and all capture metadata. | Initial selector/scheduler well-formedness; native task record correspondence remains open. |
| `EBPFOS.InterleavedCalls.captured_store_migration_flush` | same | Fetched STORE, migration and arbitrary old FIFO prefix flush compose; exact old value commits with retained captures and typing. | Named source/model/physical bindings; selected quiet schedule, no unconditional eventual drain or arbitrary interfering-run conclusion. |

## Proof increment: contiguous field programs, native byte offsets and source continuations (2026-11-21)

`Core/X86Program.lean` composes the EXISTING X86Load/X86Store interpreters and
X86Store.Step over straight-line mixed LOAD/STORE lists on one CPU. Each element
has an existing native instruction and a finite resolved-cell annotation. The
annotation is not emitted in the bytes. Existing codecs supply all bytes; no
decoder, register/memory primitive, FIFO or production compiler is duplicated.
The only new per-instruction composition is selecting the existing operation.

ONE initial contiguous byte image, whole-fragment no-wrap, static STORE/code
separation and dynamic effective-address resolution suffice to construct the
entire fetched native execution. Individual Fetched premises and successive
native PC positions are derived. The initial Image concerns the existing CPU
DATA view; real instruction-cache/image correspondence remains external. The
new NativeCells.enqueue_bytes theorem derives the exact own-CPU byte interval
affected by original FIFO enqueue/forwarding. Thus separated STOREs preserve
remaining encoded bytes, while LOADs preserve physical memory. Initial pending
buffers need not be empty: the initial Image already describes their actual
forwarded data view. No new address/permission/code-integrity check runs.

Fits requires both instruction bytes AND final one-past PC to fit below2^64.
Every actual encoding has4..8 bytes (REX/ModR/M, optional SIB, signed disp8/32),
so abstract instruction count is not substituted for native length. Final
native PC is proved equal to initial PC plus total encoded bytes, including an
exact nonwrapping Nat version. Prefix offsets, flag frames and append laws
are proved on the same program execution/trace. No all-Nat native address
bijection, branch layout, trampoline or runtime patch correspondence is assumed.

`Instances/EBPFOS/FieldProgram.lean` supplies the R0..R10 source map and resolved
logical cell index for this fragment. Native byte address remains8*index.
Its source fold invokes ONLY ORIGINAL InterleavedCalls.fieldStep; a supplied
continuation (including later calls/returns) and existing frames remain in that
machine. instruction_refinement reuses the already proved native LOAD/STORE
transitions. program_refinement derives every successive source code head and
every native fetch from a SINGLE initial source control-list binding and Image,
with initial register/shared relation. It does not take a desired final relation
or an arbitrary BodyBridge as a premise. The final whole register/shared relation
and mapped field-event execution are proved together by induction.

Source PC advances by the number of source instructions; native PC advances by
the exact concatenated byte lengths. source_continuation derives the final
control list, source_position preserves existing call frames, and prefix_counters
relates every source split to the actual encoded-prefix byte offset. Append laws
compose both programs and native observations. Typed refinement reuses ORIGINAL
InterleavedCalls.execution_typed and the proved finite logical embedding, giving
source-model well-formedness and finite committed/all-buffer typing at the end.

This result constructs a fixed-CPU straight-line execution. It does NOT cover
arbitrary intervening environment/scheduler steps between these instructions.
Existing concurrent models remain unchanged; stability of the code image under
such interleavings must still be connected. Dynamic address resolution is an
explicit recursive predicate on the computed PRE-states, and static code/data
separation is supplied. These are mathematical assumptions, not production
filters. Typed source bodies/initial model, fixed schema/live relation and real
LLVM/JIT emitted-image/CPU/cache/task/context representation remain obligations.
The source map is a resolved field fragment, not a proof that raw BPF decoding
or the actual C compiler generated this whole program. Earlier raw79/7b
certificates are not silently generalized to arbitrary signed source offsets.
The preceding c642 DW LOAD/STORE/register-map navigation still applies, without
asserting mechanized C/JIT correctness. No actual native execution is claimed.

Focused checks Core.NativeCells, Core.X86Program,
Instances.EBPFOS.FieldProgram --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source validation on76fe449a8d:
job1126/trial1795293846749654681,161 targets,returncode0,--wfail PASS before
push. This increment adds30 theorems:1 NativeCells,20 X86Program,9 FieldProgram;
total159 Lean files/1341 theorem/lemma declarations. Both new modules are in
the existing root imports and code map. No third-party library/project axiom/
sorry, production check/gate/refusal, image/kernel build, native/guest run,
census rerun, paper/design edit, audit or additional lane. No new case5 inputs.

Each row uses the focused targets and full Replacement proof build; these
checks are Lean proofs rather than native KVM execution evidence.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `NativeCells.enqueue_bytes` | `Core/NativeCells.lean` | Own-CPU FIFO issue changes derived bytes precisely in its8-byte word interval. | Existing finite aligned words; DATA forwarding, not committed write or I-cache. |
| `X86Program.bytes_cons` | `Core/X86Program.lean` | Concatenated bytes begin with the actual existing first-instruction encoding. | Only existing LOAD/STORE codecs. |
| `X86Program.bytes_append` | same | Fragment byte layouts concatenate exactly. | Straight-line lists, no branches/patches. |
| `X86Program.encoding_length` | same | Every selected encoding has4..8 actual bytes. | Existing disp8/disp32/base/SIB fragment. |
| `X86Program.byte_length` | same | Whole byte size lies between4 and8 times source element count. | Does not substitute count for exact byte offset. |
| `X86Program.next_pc` | same | One reused native operation advances PC by its actual encoded length. | Existing interpreters, wrapped Word64 equality. |
| `X86Program.next_flags` | same | Both native field operations preserve flags. | LOAD/STORE fragment only. |
| `X86Program.next_pc_bits` | same | One PC advance has exact nonwrapping natural value. | Whole remaining fragment Fits. |
| `X86Program.head_fetched` | same | First actual Fetched fact follows from one contiguous Image. | Initial derived DATA byte image and no-wrap; I-cache correspondence separate. |
| `X86Program.instruction_step` | same | That fetched instruction has ORIGINAL native physical Step. | Resolved finite effective address. |
| `X86Program.image_frame` | same | Issued STORE/LOAD preserves all remaining code-window bytes. | Static whole-word STORE/code separation. |
| `X86Program.tail_image` | same | Same code image yields next instruction suffix at derived next PC. | Separated STORE and whole no-wrap. |
| `X86Program.tail_fits` | same | Remaining suffix still fits at derived next PC. | Initial whole fragment Fits. |
| `X86Program.tail_separated` | same | Static code/data separation descends to suffix. | Initial separation for all fragment stores. |
| `X86Program.program_execution` | same | SINGLE initial image constructs full mixed fetched native execution/trace. | Fits, separation, dynamic Resolved; fixed CPU, no inserted environment steps. |
| `X86Program.program_pc` | same | Final native PC equals initial plus exact total byte length. | Bit-vector equality, possibly wrapped without Fits. |
| `X86Program.program_pc_bits` | same | Final natural PC equals nonwrapping actual byte offset. | Explicit Fits including one-past end. |
| `X86Program.earlier_pc` | same | Every program split has actual encoded earlier-fragment offset. | Whole concatenation Fits. |
| `X86Program.program_flags` | same | Entire native field fragment preserves flags. | Original LOAD/STORE effects. |
| `X86Program.run_append` | same | Program execution composes at its actual intermediate state. | Same reused physical instruction fold. |
| `X86Program.trace_append` | same | Observations concatenate with later trace evaluated at actual intermediate state. | No separately guessed observations. |
| `EBPFOS.FieldProgram.code_append` | `Instances/EBPFOS/FieldProgram.lean` | Source fragments retain exact later code/continuation. | Resolved source-field list. |
| `EBPFOS.FieldProgram.instruction_refinement` | same | Existing native/source transitions have same event, shared state and whole source registers. | Initial relation, source head, fetched bytes and finite address binding. |
| `EBPFOS.FieldProgram.program_refinement` | same | Derives full source execution/final relation without per-step source-head/Fetched premises. | ONE initial source code/image/relation plus no-wrap/separation/Resolved. |
| `EBPFOS.FieldProgram.source_position` | same | Original source PC advances by list length and call frames remain identical. | Original interleaved fieldStep, not native PC equality. |
| `EBPFOS.FieldProgram.source_continuation` | same | Source execution ends at the given continuation. | Initial full source control-list binding. |
| `EBPFOS.FieldProgram.program_counters` | same | Source and native counters have their respective exact increments. | No-wrap for native byte offsets; no equality of unrelated counters. |
| `EBPFOS.FieldProgram.run_append` | same | Source folds compose while retaining the actual later continuation. | Same source interpreter and resolved program. |
| `EBPFOS.FieldProgram.prefix_counters` | same | At EVERY source split, derived continuation/count correspond to actual native byte offset. | Initial whole source code binding and native Fits. |
| `EBPFOS.FieldProgram.typed_program_refinement` | same | Same native/source traces and final relation yield model well-formedness and finite shared typing. | Original certified/typed model plus named fragment image/address/separation assumptions; real compiler/CPU still open. |

## Proof increment: protected code bytes and finite/infinite interleaved native field refinement (2026-11-21)

The preceding fixed-CPU field fragment now allows ALL original TSO environment
events between instructions, retaining their actual labels and every silent
step. `NativeCells.Protected` reuses ORIGINAL ConcurrentFields.Buffered on the
proved logical finite-cell embedding; Away states that a pending/new write
does not target a given code cell. It is proof evidence, not a production
permission test or code-integrity gate. protected_step reuses the existing
shared_step/protected_cell_step invariants rather than installing another memory
model. protected_pending/read/bytes show the protected DATA view is exactly the
committed word/bytes for every CPU; protected_byte_step preserves them under
original loads/stores/flushes/fences/exchanges. All initial pending buffers and
every new store/exchange must satisfy the stated avoidance premise.

`X86Program.codeCells` includes each WHOLE finite word overlapping a code byte,
including unaligned code-window edges. Existing static Outside proves every
fragment STORE avoids these words. Remaining code cells form a subset after
the proved native PC advance. Environment image preservation therefore derives
from one initial image plus initial buffered-write avoidance and per-environment
writer evidence; it does not assume per-step Fetched facts or desired code-byte
equality. ready_of_buffers exposes all four initial premises: Image, Fits,
Separated and initial buffers avoiding code. No initially empty-buffer premise.

InterleavedStep is an annotation of the existing instruction/TSO composition
with remaining source items. An instruction constructor consumes its source
head and invokes the existing next function with an explicit resolved-address
fact; it does NOT take Fetched or a matching abstract transition. An environment
constructor invokes an original TSO step, retains source items and PC/registers,
and refreshes only the derived DATA view. Its code-writer rely is explicitly
stated. Ready preservation derives each actual X86Store.Step for both cases.
Finite and infinite results retain SAME physical event stream, order and silent
positions. Native PC plus remaining encoded-byte length is invariant at every
step/finite prefix/infinite turn, without wrapping or identifying byte lengths
with source instruction count. No progress/fairness/local-step assumption is added.

The source instance derives ORIGINAL InterleavedCalls steps: source fields use
the proved native transition; environment events use the exact logical TSO step
and ORIGINAL typed-writer rely. A SINGLE initial source code/continuation binding
and shared/register relation suffice; subsequent source heads, final relation,
continuation and consumed-source position are derived. Finite typed refinement
reuses existing execution_typed and finite SharedTyped equivalence. Infinite
refinement constructs ONE coherent source-state stream, choosing already proved
successor witnesses using standard Lean logical choice and Nat recursion. No
new project axiom or per-turn simulation premise is supplied. Existing run_typed
gives source/finite physical typing at EVERY turn. Source PC plus remaining
instruction count and native PC plus remaining byte count are both preserved.

Scope: one issuing native context with arbitrary original shared-memory TSO
environment interleavings. Other CPUs' register/control execution, real hardware
context switches, CALL/return/branch opcodes, code publication/repatching, real
I-cache/image/LLVM/JIT emission, native task/queue representation and changing
schema/live relations remain open. Dynamic effective-address resolution is still
an explicit instruction premise. Environment stores/exchanges carry both code
avoidance and fixed-schema/live value guarantees; these are semantic assumptions,
not new runtime checks. This fragment forbids no product action and adds no tool
refusal. After a fragment ends, no later continuation CALL is claimed executed
by this LOAD/STORE result. An infinite annotated run can contain only environment
events indefinitely; no termination, response or fairness conclusion follows.
Existing c642 source navigation remains historical context, not C/JIT correctness.

Focused Core.X86TSO, Core.ConcurrentFields, Core.NativeCells, Core.X86Program,
Instances.EBPFOS.FieldProgram --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source validation on d453543513:
job1127/trial1795294555148170381,161 targets,returncode0,--wfail PASS before push.
This increment adds26 theorems:1 X86TSO,2 ConcurrentFields,7 NativeCells,
11 X86Program,5 FieldProgram; total159 Lean files/1367 theorem/lemma declarations.
No new module/library/project axiom/sorry, production check/gate/refusal,
image/kernel build, native/guest run, census rerun, paper/design edit, audit or
additional lane. No new case5 inputs supplied.

All rows use those focused targets and full Replacement proof build. No real
CPU/KVM execution is inferred from a Lean proof check or prior source locations.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86TSO.pending_avoids` | `Core/X86TSO.lean` | No queued write to a cell implies no pending forwarded value there. | Original finite FIFO membership. |
| `ConcurrentFields.buffered_mono` | `Core/ConcurrentFields.lean` | Reuse buffered guarantees under implication. | Explicit logical implication, not new admission logic. |
| `ConcurrentFields.written_mono` | same | Reuse original event-write guarantees under implication. | All stores/exchanges included. |
| `NativeCells.protected_of_buffers` | `Core/NativeCells.lean` | Actual finite queued-write avoidance yields original Buffered guarantee. | ALL initial CPU queues avoid code cells. |
| `NativeCells.protected_mono` | same | A smaller protected cell set retains avoidance. | Explicit subset proof. |
| `NativeCells.protected_pending` | same | Protected finite cell has no pending write on any CPU. | Original Buffered avoidance, not an empty queue. |
| `NativeCells.protected_read` | same | Protected cell forwarding read equals committed word. | Same finite-cell avoidance. |
| `NativeCells.protected_step` | same | Every original TSO step preserves protected committed words and buffered avoidance. | Initial buffers and new event's code-writer rely. |
| `NativeCells.protected_bytes` | same | Protected derived DATA byte equals committed packed byte. | Finite byte range and containing word protected. |
| `NativeCells.protected_byte_step` | same | Actual TSO step preserves that DATA byte for every CPU. | Initial buffered/new write avoidance; no I-cache claim. |
| `X86Program.outside_written` | `Core/X86Program.lean` | Static STORE/code separation supplies original code-writer guarantee. | Existing whole-word access and code-window extent. |
| `X86Program.code_cells_tail` | same | Next-PC suffix code cells belong to original code window. | Proved nonwrapping native encoded-length advance. |
| `X86Program.next_protected` | same | Actual fragment instruction retains suffix code protection. | Initial Ready components and effective-address binding. |
| `X86Program.environment_image` | same | Actual environment step preserves the encoded image at unchanged PC. | Initial image/no-wrap, original buffered/new writer code avoidance. |
| `X86Program.interleaved_step` | same | Ready is preserved and actual ORIGINAL native Step derived for either kind of annotated step. | Resolved instruction address or original environment TSO/code-writer evidence. |
| `X86Program.interleaved_execution` | same | Arbitrary finite annotated interleaving has same actual native event trace. | Initial Ready; no per-instruction fetch premise. |
| `X86Program.interleaved_run` | same | Infinite interleaving yields Ready at every turn and same actual native run. | No idle erasure/progress inference. |
| `X86Program.ready_of_buffers` | same | Construct Ready from explicit single initial image/no-wrap/separation/buffer facts. | ALL four stated mathematical premises. |
| `X86Program.interleaved_position_step` | same | Native PC plus remaining byte length is invariant through instructions/environment. | Ready no-wrap and source-item annotation. |
| `X86Program.interleaved_position` | same | Same byte-position invariant holds over any finite interleaving. | Actual annotated execution, no all-Nat pointer bijection. |
| `X86Program.interleaved_run_position` | same | Same byte-position invariant holds at EVERY infinite turn. | Initial Ready and actual run; no eventual completion. |
| `EBPFOS.FieldProgram.interleaved_step_refinement` | `Instances/EBPFOS/FieldProgram.lean` | Actual annotated step yields original source step, derived next code/relation and source position. | Initial relation/code/Ready and ORIGINAL environment typed-writer guarantee. |
| `EBPFOS.FieldProgram.interleaved_refinement` | same | Same finite interleaving has derived native/source traces, final relation/continuation and counters. | Single initial code/relation/Ready, all typed writers; dynamic addresses and code avoidance explicit. |
| `EBPFOS.FieldProgram.typed_interleaved_refinement` | same | Finite same-trace correspondence preserves both model and finite physical typing and counters. | Original typed/certified source model, fixed schema/live, all named relies. |
| `EBPFOS.FieldProgram.interleaved_run_refinement` | same | Construct ONE infinite source stream matching every actual native label with code/relation/source-position invariants. | Standard logical choice of proved successors; initial Ready/code/relation, all typed writers. |
| `EBPFOS.FieldProgram.typed_interleaved_run` | same | EVERY infinite turn has original source/finite physical typing and both position invariants. | Original model certificates/fixed schema/live and stated memory/code-writer assumptions; real CPU/compiler still open. |

## Proof increment: all-CPU native contexts on one physical TSO machine (2026-11-21)

`X86Program.Global` pairs ONE existing NativeCells.Machine with CPU-indexed
remaining source lists and existing native contexts. No physical memory, FIFO,
decoder or register operation is copied. cpuView refreshes the context's DATA
memory field from that same physical machine and its original CPU queue; a
stored context memory field is not interpreted as another physical heap.
consume calls ONLY the preceding next composition and updates only its issuing
CPU's source list/context, keeping other CPU contexts exactly unchanged.

GlobalStep allows ANY CPU to execute its next native LOAD/STORE. Its head and
effective-address facts are explicit, while Fetched is derived from initial
GlobalReady preservation. Its code-write guarantee covers the UNION of ALL
remaining code windows, including those on other CPUs. Additional original TSO
environment events remain available. These are mathematical source/memory rely
facts, not runtime permission checks, new scheduling policy or product refusals.
global_ready_of_buffers exposes per-CPU Image/Fits/Separated and ALL initial
queued writes avoiding that union; buffers need not be empty.

global_project_step derives a preceding indexed one-CPU step for EVERY observer:
the issuing CPU gets its real instruction/register/control update; other CPUs
retain their contexts and observe that SAME physical memory event. This reuses
the earlier code-byte stability and forwarding machinery. Consequently every
CPU's image/no-wrap/code-separation/protection invariant is preserved, and one
finite/infinite global event stream is an actual ORIGINAL TSO execution. All
CPU projections retain identical labels and silent positions. Native PC plus
remaining actual encoded bytes is invariant separately for EVERY CPU. This
does not merge independently chosen local executions or discard cross-CPU FIFO
ordering. No CPU count, fairness or eventual fragment-completion assertion.

`FieldProgram.AllRelated` binds ALL CPU source-register functions and source
control continuations to the SAME original InterleavedCalls.State, with ONE
shared-state relation. global_step_refinement derives each original source field
step for the selected CPU, reusing instruction_refinement; original
ThreadScheduling.program_locality frames the other source contexts. Environment
steps reuse original source environment/typed-writer semantics. Finite
refinement derives the final all-CPU relation and identical source/physical
event traces. Infinite refinement constructs ONE coherent whole source-state
stream using standard choice of already proved successors and Nat recursion;
it does not assume per-turn matching source states. Original execution_typed /
run_typed and finite logical embedding give source well-formedness and finite
physical committed/all-buffer typing at the end / EVERY infinite turn.

Source program/continuation/register bindings, per-CPU initial images/no-wrap/
separation/protection, effective-address resolution and every writer's union-code
avoidance / fixed-schema-live guarantee remain named premises. The source map
still covers resolved LOAD/STORE fragments; it proves neither raw BPF/LLVM/JIT
C emission nor real CPU/cache behavior. GlobalStep has no context migration or
saved-thread owner change yet: those must be connected to the EXISTING
ThreadScheduling/ScheduledSelection models. CALL/branch/return, runtime code
patching/retirement, native task/queue representation and changing layout/live
relations remain open. Additional memory-only environment events do not assert
unmodeled native register/control effects. No claim that the five gaps are closed.

Focused Core.X86Program and Instances.EBPFOS.FieldProgram --wfail PASS with
existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source validation
on b766587897:job1128/trial1795295124605205107,161 targets,returncode0,
--wfail PASS before push. This increment adds17 theorems:12 X86Program,5 FieldProgram;
total159 Lean files/1384 theorem/lemma declarations. No new module/library/
project axiom/sorry, production check/gate/refusal, image/kernel build,
native/guest run, census rerun, paper/design edit, audit or additional lane.
No new case5 inputs supplied. Existing c642 navigation remains historical
source context, not mechanized compiler correctness or native execution evidence.

Each row uses those focused targets and full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Program.next_view` | `Core/X86Program.lean` | Existing next instruction's DATA view already agrees with its actual resulting physical state. | Existing LOAD/STORE primitives, not I-cache coherence. |
| `X86Program.consume_local` | same | Issuing CPU's global projection equals actual existing instruction next state and source tail. | Same one physical machine and CPU-indexed context. |
| `X86Program.consume_other` | same | Every other stored CPU context is unchanged. | Distinct CPU indices; shared memory effects remain global. |
| `X86Program.global_written_local` | same | Global union-code writer evidence supplies each CPU's original code-writer guarantee. | Explicit union of ALL remaining code windows. |
| `X86Program.global_project_step` | same | Every global instruction/environment event projects to an actual preceding indexed step for EVERY CPU. | Initial GlobalReady; source head/address and union-code writer rely. |
| `X86Program.global_step` | same | ALL CPU invariants preserved and same original physical TSO step derived. | Initial GlobalReady, actual annotated global step. |
| `X86Program.global_execution` | same | Actual finite all-CPU interleaving yields same original physical execution. | No independently merged local traces. |
| `X86Program.global_run` | same | Infinite global run retains ALL CPU invariants and exact physical labels/none steps. | No fairness/progress conclusion. |
| `X86Program.global_cpu_run` | same | EACH CPU projects the SAME infinite run, retaining other CPU memory effects. | Actual global run and initial per-CPU invariants. |
| `X86Program.global_ready_of_buffers` | same | GlobalReady follows from explicit per-CPU images/layouts and all queued writes avoiding code union. | No initially-empty-buffer premise. |
| `X86Program.global_position` | same | Per-CPU PC plus remaining encoded-byte length survives any finite global interleaving. | Per-CPU no-wrap, source-item annotations. |
| `X86Program.global_run_position` | same | Same invariant holds for EVERY CPU at EVERY infinite turn. | No eventual execution of that CPU required. |
| `EBPFOS.FieldProgram.global_step_refinement` | `Instances/EBPFOS/FieldProgram.lean` | Actual selected CPU updates original source field context; ALL other CPU contexts frame; all-CPU relation derived. | Initial all-CPU code/register/shared binding and GlobalReady, explicit source typed-writer rely. |
| `EBPFOS.FieldProgram.global_refinement` | same | Finite all-CPU native interleaving has same original source/physical traces and derived final all-CPU state relation. | Single initial all-CPU relation, GlobalReady and all writers; no desired final simulation premise. |
| `EBPFOS.FieldProgram.typed_global_refinement` | same | Same finite trace preserves whole original source typing and finite physical shared typing. | Original typed/certified source model and stated image/address/code/type relies. |
| `EBPFOS.FieldProgram.global_run_refinement` | same | Construct ONE infinite whole source-state stream matching actual ALL CPU register/control and shared-memory behavior. | Standard logical choice of proved successors; initial whole relation/GlobalReady and writer evidence. |
| `EBPFOS.FieldProgram.typed_global_run` | same | EVERY turn of same global/source runs has source well-formedness and finite physical shared typing. | Fixed schema/live, original component certificates; migration/hardware/compiler bridges still open. |

## Proof increment: all-CPU context migration and captured scheduler refinement (2026-11-21)

The global native field context now composes with migration using the EXACT
existing ThreadScheduling.swap permutation. Only CPU contexts move: the ONE
physical memory and ALL original CPU FIFOs remain identical. migrate_twice
restores the original context placement and migrate_code preserves the union
of remaining code windows. protected_bytes_cpu/image_cpu prove code DATA bytes
agree between old/new CPUs under original ALL-buffer code protection; hence
migrate_ready derives all initial-code invariants after moving contexts. It
does NOT forward the previous CPU's pending DATA stores on the new CPU or
assert actual instruction-cache/context-switch assembly correctness.

ScheduledStep composes preceding GlobalStep with that model permutation; it
implements no new scheduler, native instruction or production check. Its
physical projection is an original TSO step or an unchanged-memory migration
idle. Finite executions retain the actual memory trace and erase only finite
unchanged idles via the existing erase_idles theorem. Infinite projection keeps
every migration idle at its actual turn; no infinite-idle erasure or eventual
progress/fairness inference is made.

Source continuations are now keyed by LOGICAL thread and composed with the
ORIGINAL scheduler running-owner map. scheduler_migration_related derives the
post-migration ALL-CPU relation from the pre-relation. Native data steps reuse
the proved whole InterleavedCalls refinement and the existing program/commit /
commit_simulation machinery, with original unique-owner/type/component facts.
Silent physical flushes reuse original scheduler.flush. A thread-labelled
source observation is derived from the actual current scheduler owner map;
no new thread/configuration lookup supplies a delayed buffered value.

Finite scheduled_refinement constructs an actual original scheduler execution
and a TraceMatches proof relating every visible native memory/CPU-pair event
to its thread-labelled source observation. Original Step fixes the logical
thread identities; the relation does not guess them. Source/physical typing,
the full logical-owner/register/continuation relation and GlobalReady hold at
the end. Infinite scheduled_run_refinement constructs ONE coherent scheduler
state stream using standard choice of proved successors and Nat recursion;
all those invariants hold at EVERY turn, with the SAME physical TSO projection.

captured_scheduled_refinement/run lift these actual scheduler executions through
ORIGINAL ScheduledSelection.background, deriving BOTH live and fixed captured
runs. Their admissible background shape is PROVED for every generated event,
not assumed or implemented as a new refusal. All active/queued tasks, origin
records and resident-provider predicates stay exactly equal to their initial
values while arbitrary native field instructions, memory events and migrations
interleave. Existing selector/scheduler well-formedness and finite physical
typing are retained. The configuration proof concerns captures ALREADY present
in the initial model; no new dispatch CALL or native task representation is
proved by this result.

Remaining assumptions: per-CPU initial code images/no-wrap/separation/protected
buffers, all live-code-union writer guarantees, dynamic resolved field addresses,
original certified/typed logical-thread contexts, fixed schema/live relation,
and initial ALL-CPU source/context relation. Native context save/restore assembly,
I-cache/CPU faults, compiler/JIT emission, CALL/branch/return, code publication /
retirement/repatching, native capture/queue records and changing layouts/live
relations remain open. Migration here is a proved MODEL context permutation,
not evidence that the machine ran context-switch assembly. No five-gap closure.

Focused Core.NativeCells, Core.X86Program, Instances.EBPFOS.FieldProgram --wfail
PASS with existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source
validation on ee356efa74:job1129/trial1795295819390020534,161 targets,
returncode0,--wfail PASS before push. This increment adds22 theorems:1 NativeCells,
10 X86Program,11 FieldProgram; total159 Lean files/1406 theorem/lemma declarations.
No new module/library/project axiom/sorry, product check/gate/refusal,
image/kernel build, native/guest run, census rerun, paper/design edit, audit or
additional lane. No new case5 inputs supplied. Tests below are Lean proof builds;
prior c642 source navigation is not native execution or a C compiler proof.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `NativeCells.protected_bytes_cpu` | `Core/NativeCells.lean` | Protected code DATA byte agrees for ANY two CPU views. | Initial original queued-write protection; no I-cache claim. |
| `X86Program.image_cpu` | `Core/X86Program.lean` | One protected encoded image transfers between CPU DATA views. | Fits and ALL-buffer code protection. |
| `X86Program.migrate_storage` | same | Context migration leaves actual physical memory and CPU FIFOs identical. | Model permutation only; hardware switching external. |
| `X86Program.migrate_twice` | same | Existing swap permutation is involutive on all stored contexts. | Same existing scheduler swap, no new policy. |
| `X86Program.migrate_code` | same | Union of remaining code windows is unchanged by context migration. | Complete context permutation, not native code publication. |
| `X86Program.migrate_ready` | same | EVERY CPU's derived code image/layout/protection survives migration. | Initial GlobalReady; no old-CPU DATA forwarding on destination. |
| `X86Program.scheduled_step` | same | Native data/migration composition preserves Ready and gives original physical step or migration idle. | Actual preceding global step / model swap. |
| `X86Program.scheduled_trace_append` | same | Memory erasure retains exact data labels through trace concatenation. | Migration metadata erases only from memory view. |
| `X86Program.scheduled_execution` | same | Finite composed execution retains full physical data trace and actual unchanged migration idles. | Initial GlobalReady, no independently guessed trace. |
| `X86Program.scheduled_memory_execution` | same | Finite unchanged idles erase to actual original TSO execution. | Finite-only erasure; not infinite progress. |
| `X86Program.scheduled_run` | same | Infinite data/migration run preserves Ready with same-turn physical/idling projection. | No fairness or termination guarantee. |
| `EBPFOS.FieldProgram.scheduler_migration_related` | `Instances/EBPFOS/FieldProgram.lean` | Thread-owned continuations and ALL-CPU native/source relation move with original running-owner map. | Initial relation, model context permutation. |
| `EBPFOS.FieldProgram.scheduler_data_step` | same | Actual all-CPU native data step derives original saved-thread program/commit or flush step. | Original typed/certified unique-owner scheduler, GlobalReady/relation and typed-writer rely. |
| `EBPFOS.FieldProgram.scheduled_step_refinement` | same | Data/migration step has original scheduler transition, derived relation/typing/Ready and finite physical typing. | Named initial source/image/address/writer facts; no desired post-simulation assumption. |
| `EBPFOS.FieldProgram.observation_matches` | same | Current-owner-derived source observation matches native memory/CPU-pair event. | Logical thread identities supplied by actual source Step. |
| `EBPFOS.FieldProgram.matches_background` | same | Matching field/migration observation has ORIGINAL ordinary-background shape. | No dispatch CALL claimed in this fragment. |
| `EBPFOS.FieldProgram.trace_matches_background` | same | Every matched finite source event has that proven original shape. | TraceMatches proof, not a runtime classifier. |
| `EBPFOS.FieldProgram.scheduled_refinement` | same | Finite native instruction/memory/migration execution has matching original scheduler trace and typed final states. | Initial scheduler/native relation/Ready, component certificates and all writers. |
| `EBPFOS.FieldProgram.captured_scheduled_refinement` | same | Same finite execution yields live/fixed captured traces with unchanged active/queued/root/residency. | Initial selector well-formedness and all scheduled-refinement premises; native record representation still open. |
| `EBPFOS.FieldProgram.scheduled_background` | same | Every current-model-derived optional observation has original background shape. | Field/memory/migration constructors only. |
| `EBPFOS.FieldProgram.scheduled_run_refinement` | same | Construct ONE infinite original scheduler stream with exact current-owner labels and all relation/type/code invariants. | Standard choice of proved successors; named initial source/image/address/writer facts. |
| `EBPFOS.FieldProgram.captured_scheduled_run` | same | EVERY turn has BOTH live/fixed captured steps, retained metadata, typed scheduler/native states and physical projection. | Initial captures/source typing and relies; actual hardware/compiler/task bindings remain open. |

## Proof increment: raw field certificates, JIT displacement selection and global captured executions (2026-11-21)

`Instances/EBPFOS/FieldJIT.lean` models c642's ordinary DW LOAD/STORE emission
using the EXISTING R0..R10 map and shared X86Load.encodeOpcode. No REX/ModR/M/SIB
parser/emitter or execution primitive is copied. is_imm8's signed -128..127
selection chooses disp8, otherwise signed disp32; even offset0 emits disp8.
Displacement meaning is proved for EVERY signed16-bit offset. Bytes, exact
length (including optional RSP/R12 SIB), and fetched decoding reuse existing
codec theorems. Ordinary raw79/7b certificate scope remains NONNEGATIVE
offset<32768: its signed16 representation/value and short-form threshold are
derived without silently widening the old certificates to negative offsets.

Source read via Git object c6426300d8, arch/x86/net/bpf_jit_comp.c:
is_imm8:73-76; emit_insn_suffix:1362-1375; DW emit_ldx:1419-1449;
DW emit_stx:1530-1563; ordinary STX dispatch:2660-2665. The short/long branch
matches that source transcription. This is source navigation/manual extraction
evidence, NOT mechanized C correctness, a compiler execution, or an assertion
that the currently running will image is c642. Real emitted-image binding and
LLVM/JIT C semantics remain explicit obligations.

certified_load_resolved/store_resolved reuse ORIGINAL LoadCertificate /
StoreCertificate address/range/alignment/source facts and existing native
address arithmetic. The chosen displacement's meaning is derived, so no
separate displacement-meaning or desired effective-address premise is given.
load_global_step/store_global_step then construct the existing all-CPU global
native step from the canonical source head and raw certificate. Actual Fetched
facts still derive from initial code image/GlobalReady by the preceding proof.
Core.TypedFields.store_value_typed factors the original source-value argument;
the existing pointer_store statement is unchanged and reuses that helper.
store_written_typed derives the original indexed-schema writer guarantee from
the raw STORE certificate and source register typing, with no heap-typing or
verifier-acceptance-to-lifetime claim.

CertifiedStep is proof annotation of that SAME global machine with original
raw certificates and chosen field encoding, plus existing environment/migration
effects. Field constructors take neither Resolved, Fetched nor displacement
meaning. Authority/types/register evidence are supplied source facts for EACH
step; no artificial fixed CPU metadata map is required across migration.
Environment stores/exchanges still supply the original code/type relies.
erase_step/execution/run remove certificate annotations and derive the prior
ScheduledStep plus all typed-writer evidence with IDENTICAL labels and states.
This adds no validator, pipeline, runtime code check, admission gate or refusal.

captured_execution/run instantiate the PRECEDING global migration/captured
theorems directly. They derive original live AND fixed captured histories,
whole logical-owner/context/continuation relation, source/native typing and
unchanged active/queued/root/residency metadata. The infinite result constructs
the same coherent source state stream as before; no new per-turn simulation or
writer-type premise is given for certified field instructions. Native migration
remains a model permutation with fixed physical CPU FIFOs, not verified
context-switch assembly. The safety of queued pointers still uses a FIXED
supplied live relation and original typed source/component assumptions.

Remaining concrete obligations include actual ELF/raw-program instruction
identity, canonical native field-code heads, initial per-CPU emitted code images,
code/data separation and all-code-union write avoidance, source component /
context/authority binding, real verifier/source-use invariants, LLVM/JIT emission,
I-cache/CPU faults, native task/capture/queue representation, CALL/return/branch /
runtime code publication and changing layouts/lifetimes. Ordinary DW R0..R10
mapping excludes native-argument aliases and probe/indexed forms. This result
does not claim negative offsets satisfy the earlier nonnegative certificates,
that product functions are rejected outside the proof fragment, or that all
five native correspondence gaps are closed.

Focused Core.TypedFields and Instances.EBPFOS.FieldJIT --wfail PASS using
existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source validation
job1130/trial1795296533924107162 on d09430c8cb PASS:162 targets, returncode0,
before push. This increment adds22 theorems:1 TypedFields,21 FieldJIT;
total160 Lean files/1428 theorem/lemma declarations. New source module is in
existing root imports/code-map. No third-party library/project axiom/sorry,
product check/gate/refusal, image/kernel build, native/guest run, census rerun,
paper/design edit, audit or additional lane. No new case5 inputs supplied.

All rows use the focused targets and full Replacement proof build. Source
locations below support the transcription only; no native execution is claimed.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `TypedFields.store_value_typed` | `Core/TypedFields.lean` | Original STORE certificate/register typing imply actual source value has field type. | Supplied source authority/types/live relation; no verifier inference. |
| `EBPFOS.FieldJIT.short_form` | `Instances/EBPFOS/FieldJIT.lean` | Signed16 offset in is_imm8 range selects disp8. | Transcribed C branch; actual emitted image still unbound. |
| `EBPFOS.FieldJIT.long_form` | same | Outside that range selects signed disp32. | Same ordinary suffix source fragment. |
| `EBPFOS.FieldJIT.displacement_value` | same | Chosen displacement equals full signed16 value at64 bits. | ALL signed16 offsets, independent of old nonnegative certificates. |
| `EBPFOS.FieldJIT.nonnegative_offset` | same | Old certificate's offset has exact signed16 representation. | Original offset<32768 unchanged. |
| `EBPFOS.FieldJIT.nonnegative_value` | same | Chosen native displacement equals original nonnegative source offset. | Original certificate bound. |
| `EBPFOS.FieldJIT.nonnegative_short` | same | On that source subset disp8 is selected exactly below128. | No widening of raw negative-offset certificate scope. |
| `EBPFOS.FieldJIT.displacement_bytes` | same | Chosen suffix has exact existing low byte or signed32 bytes. | Shared byte extractor/emitter, not a second codec. |
| `EBPFOS.FieldJIT.emitted_length` | same | Exact REX/opcode/ModR/M/SIB/disp8-or32 length. | Ordinary DW base/displacement addressing only. |
| `EBPFOS.FieldJIT.emitted_decode` | same | Actual fetched selected bytes decode to exact mapped operand and length. | Fetched/image binding; real C/JIT emission still open. |
| `EBPFOS.FieldJIT.load_bytes` | same | Canonical field program LOAD bytes equal selected emitter model. | Established R0..R10 map; no native aliases/probe form. |
| `EBPFOS.FieldJIT.store_bytes` | same | Canonical field program STORE bytes equal selected emitter model. | Source/base order preserved; same register map/codec. |
| `EBPFOS.FieldJIT.certified_load_resolved` | same | Raw79 certificate derives finite native effective address with chosen displacement. | Original provided source address/authority/bounds evidence. |
| `EBPFOS.FieldJIT.certified_store_resolved` | same | Raw7b certificate derives finite native effective address with chosen displacement. | Same original certificate premises; no standalone meaning/Resolved input. |
| `EBPFOS.FieldJIT.load_global_step` | same | Canonical raw-certified LOAD constructs prior all-CPU native global step. | Canonical source head/raw certificate; initial byte-image facts supplied elsewhere. |
| `EBPFOS.FieldJIT.store_global_step` | same | Canonical raw-certified STORE constructs that exact global step. | Original source head/certificate plus ALL-code-union write avoidance. |
| `EBPFOS.FieldJIT.store_written_typed` | same | Raw STORE/register evidence derives prior typed-writer guarantee. | Fixed live relation and source register typing, not verifier tier. |
| `EBPFOS.FieldJIT.erase_step` | same | Raw certificate annotation erases to ORIGINAL ScheduledStep and derived writer fact. | Environment code/type relies explicit; migration original model swap. |
| `EBPFOS.FieldJIT.erase_execution` | same | Full finite annotated run erases with same states/labels and all writer facts. | Actual certificate-carrying execution, no guessed post-state. |
| `EBPFOS.FieldJIT.erase_run` | same | Same infinite run erases at EVERY turn. | No progress/fairness conclusion. |
| `EBPFOS.FieldJIT.captured_execution` | same | Raw-certified finite global/migration run has original live/fixed captured traces and retained typing/metadata. | Initial source/selector/byte-image binding and explicit raw/environment evidence. |
| `EBPFOS.FieldJIT.captured_run` | same | EVERY infinite turn has matching live/fixed captures, logical-owner contexts, typing and same physical projection. | Same named premises; real LLVM/JIT/CPU/task/context correspondence remains open. |

## Proof increment: bpfel source bytes, migrating cursors and actual logical-thread PCs (2026-11-21)

The EXISTING `EBPFOS.Scalar.Instruction` now has instructionBytes/instructionAt:
the eight-byte bpfel layout, opcode byte, destination LOW nibble/source HIGH
nibble, signed16 offset and unsigned32 immediate BIT PATTERN. The immediate's
bits retain the existing Scalar convention; its signed meaning is instruction
specific, not changed here. Bytes.byte and Bytes.read/word_bytes are reused;
there is no second field representation or product parser. Encodable states
the representation bounds for round-trip equality, not admission or a new
runtime check. instructionAt is TOTAL on every byte string; its result always
satisfies those bounds and re-encodes to the SAME eight fetched bytes, including
negative offsets and all immediate bits. R0..R15 nibble representation does not
expand FieldJIT's existing R0..R10 native register-map scope.

Source navigation: Git object c6426300d8, include/uapi/linux/bpf.h:84-90,
struct bpf_insn. The bpfel nibble/endian ABI interpretation is transcribed, not
a mechanized C ABI or ELF parser proof. programBytes/Image additionally bind
ONE immutable source byte image to an entire original raw instruction list.
Length, head, tail and arbitrary source splits derive each instruction read at
pc+8*prefix.length from that one image. Source instruction width is eight;
native instruction widths remain the previous VARIABLE byte lengths. Actual
LLVM/ELF extraction and association with a running native image remain inputs.

FieldJIT.Located adds ONLY proof byte cursors beside the SAME previous Global
machine. ByteStep field certificates read Scalar.instructionAt at that CPU's
CURRENT cursor in ONE FIXED memory function; no unrelated raw instruction can
be supplied per step. Actual raw79/7b bytes follow from the original certificate
shape and the total codec inverse. Advance updates only the issuing cursor by8
and invokes OLD consume; environment invokes OLD TSO effects; relocate invokes
OLD migrate and moves cursors with its saved-context permutation. Physical
memory and ALL physical CPU FIFOs are still those original effects. byte_step/
execution/run erase instrumentation to the preceding CertifiedStep with SAME
states' physical projections, events and derived field address/type evidence.

The PC connection is DERIVED. Core.InterleavedCalls.data_position and
ThreadScheduling.data_position preserve pc+remaining source code length for
ordinary data effects and every saved logical thread. ByteStep similarly
preserves byteCursor+8*remaining native FIELD INSTRUCTION COUNT, modulo the
original context permutation. SchedulerRelated already fixes source field-code
length plus the logical-thread continuation. scheduler_position includes both
original scheduler steps and its existing unchanged idle case. Combining these
identities derives Positioned: cursor(cpu)=origin(runningOwner)+8*ACTUAL saved
source PC. Only its INITIAL binding and per-thread origins are supplied; no
per-turn PC alignment or successor relation is assumed. byte_run_positions
applies to the SAME supplied source stream, and byte_captured_run constructs
the original live/fixed captured stream THEN derives this position relation at
EVERY turn via its original scheduler projection, including idle positions.
The finite captured theorem retains the prior final typing/context/metadata
result; byte_position separately proves position preservation for each paired
native/source transition. No finite test is promoted to an infinite proof.

All existing authority/register/live/component/source-head evidence,
initial per-CPU native code images/Fits/Separated/buffer protection and original
environment code/type relies remain. Source image/cursor origins must actually
name the relevant compiled component, and native canonical heads must come
from the real JIT. Raw source bytes are an IMMUTABLE proof input; this does not
prove native patching, dispatch, code publication or I-cache synchronization.
Native context migration is still a model permutation, not context-switch
assembly. LLVM/JIT C correctness, real verifier/source invariants, native task/
capture/queue/allocator representation, CALL/return/branch/locked-register
effects and changing layout/lifetime correspondence remain open. No new
product parser/check/gate/refusal, ABI, ISA effect or scheduler is installed;
none of the five full concrete gaps is claimed closed.

Focused Core.InterleavedCalls, Core.ThreadScheduling, Instances.EBPFOS.Scalar
and Instances.EBPFOS.FieldJIT --wfail PASS on existing Lean4.19.0 with
ELAN_HOME=/workspaces/elan. Full committed-source job1131/trial
1795298048395922081 on 87ec48c9d7 PASS162targets, returncode0 before push.
Adds31theorems:2Core,14Scalar,15FieldJIT; total160Leanfiles/1459theorem/
lemma declarations. No new module/library/project axiom/sorry, image/kernel
build, native/guest/census rerun, paper/design edit, audit or additional lane.
No case5 inputs were supplied in this step.

All rows below use those focused targets and the full Replacement proof build;
the source line citation supports transcription only, not native execution.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `InterleavedCalls.data_position` | `Core/InterleavedCalls.lean` | Every ordinary data step preserves PC+remaining code length for every CPU context. | Original field/environment effects; no CALL/return claim. |
| `ThreadScheduling.data_position` | `Core/ThreadScheduling.lean` | The same endpoint is preserved for EVERY saved logical thread. | Original commit/owner projection and data step. |
| `EBPFOS.Scalar.instruction_bytes_length` | `Instances/EBPFOS/Scalar.lean` | Exactly eight bpfel bytes per original instruction. | Supplied source ABI interpretation. |
| `EBPFOS.Scalar.half_bytes` | same | Two existing byte extractions reconstruct the entire unsigned16 value. | Bitvector arithmetic, independent of execution. |
| `EBPFOS.Scalar.fetched_instruction` | same | Fetched encoded bytes decode to the SAME original fields, including signed offset. | Representation bounds; not verifier admission. |
| `EBPFOS.Scalar.instruction_at_encodable` | same | Every total decoded byte string has representable fields. | Every byte pattern; no rejection/check added. |
| `EBPFOS.Scalar.instruction_at_fetched` | same | Every decoded instruction re-encodes to exactly its eight original bytes. | Fixed source byte memory, all bit patterns. |
| `EBPFOS.Scalar.fetched_iff` | same | Exact byte fetch and field equality are equivalent for representable raw instructions. | Bounds and same cursor/image. |
| `EBPFOS.Scalar.fetched_unique` | same | One fetched byte window identifies only one representable original instruction. | No actual ELF/native-image identity inferred. |
| `EBPFOS.Scalar.fetched_frame` | same | Retaining the eight bytes retains the instruction fetch. | Explicit byte equality, not code patching safety. |
| `EBPFOS.Scalar.program_bytes_cons` | same | Existing list head encoding composes with its tail. | Source list/byte layout only. |
| `EBPFOS.Scalar.program_bytes_length` | same | Full raw image length is8*instruction count. | Native length remains variable. |
| `EBPFOS.Scalar.image_head` | same | One whole source image derives its head fetch. | Original supplied immutable Image. |
| `EBPFOS.Scalar.image_tail` | same | Tail image follows at current source PC+8. | Same whole image, no re-parsing/external oracle. |
| `EBPFOS.Scalar.image_suffix` | same | Every source split has image at pc+8*prefix length. | Original source list and image binding. |
| `EBPFOS.Scalar.image_instruction` | same | Any representable instruction at any source split decodes from the initial image. | ELF extraction and native association remain external. |
| `EBPFOS.FieldJIT.advance_position` | `Instances/EBPFOS/FieldJIT.lean` | Field issue advances its actual raw byte cursor by8. | Proof instrumentation invokes OLD consume. |
| `EBPFOS.FieldJIT.advance_other` | same | Every other source cursor is retained by that issue. | CPU identities unchanged by issue. |
| `EBPFOS.FieldJIT.relocate_twice` | same | Original context swap moves cursors involutively with saved contexts. | Model migration, not context-save assembly. |
| `EBPFOS.FieldJIT.load_fetched` | same | Certificate on current decoded instruction derives its exact original79 bytes. | Same original authority/address/range certificate. |
| `EBPFOS.FieldJIT.store_fetched` | same | Current decoded STORE certificate derives exact7b operand bytes. | Original certificate and unsigned immediate-bit convention. |
| `EBPFOS.FieldJIT.byte_step` | same | Actual cursor-indexed field step erases to OLD CertifiedStep. | Fixed source image/current cursor, original source/environment evidence. |
| `EBPFOS.FieldJIT.byte_execution` | same | Finite instrumentation erasure preserves the entire event trace and physical endpoints. | Actual byte-indexed execution. |
| `EBPFOS.FieldJIT.byte_run` | same | Infinite erasure retains every physical state/event at every turn. | No fairness/termination inferred. |
| `EBPFOS.FieldJIT.byte_extent` | same | Byte cursor+8*remaining FIELD count follows actual context permutation. | Native FIELD count, not native byte length. |
| `EBPFOS.FieldJIT.scheduler_position` | same | Matching scheduler steps/idles derive owner permutation and per-thread source endpoint preservation. | Actual original scheduler step/unchanged idle. |
| `EBPFOS.FieldJIT.scheduler_code_length` | same | Existing full relation fixes actual saved source length to native field count+logical continuation length. | SchedulerRelated and actual owner, no independent guessed PC. |
| `EBPFOS.FieldJIT.byte_position` | same | Native/source transition and previous relations derive next raw cursor=origin+8*actual saved PC. | INITIAL position relation, same actual source transition and context relations. |
| `EBPFOS.FieldJIT.byte_run_positions` | same | Same coherent source/native runs retain actual logical PC binding at EVERY turn. | Initial origins/position relation, actual related runs. |
| `EBPFOS.FieldJIT.byte_captured_execution` | same | Fixed raw-image finite execution has old live/fixed captured traces, typing and unchanged metadata. | Named initial source/native image and environment relies. |
| `EBPFOS.FieldJIT.byte_captured_run` | same | Constructs original live/fixed infinite stream and derives byte/logical-PC correspondence on that SAME stream. | Only initial cursor origins/binding added; real compiler/CPU/runtime bridges still open. |

## Proof increment: decoded direct CALL/RET, original physical FIFO and saved source frames (2026-11-21)

Core.X86Control.callBytes/decodeCall/FetchedCall reuse the original imm32
extractor and byte reader for ordinary e8rel32. The existing memory-preserving
snapshot control Instruction class and its statements are unchanged. The
implicit CALL store belongs instead to the EXISTING X86Store.Step: callIssue
uses original X86TSO.enqueue on the SAME physical memory/CPU FIFOs, enqueues
oldPC+5, decrements actual RSP by8, and sets PC=oldPC+5+signExtend(offset).
Its new ret case invokes OLD X86Control.execute .ret on the OLD physical CPU's
forwarded byte view and emits the original physical load event. No parallel
machine, FIFO, store/read implementation or runtime call path is added.
memory_step handles these cases, so all existing finite/infinite physical
projections now include them. This extends the proof ISA relation, not the
product or an admission rule.

call_stack_cell DERIVES the aligned finite return slot from sufficient aligned
RSP; modular pointer arithmetic remains exact in callIssue. call_effects proves
the real callee PC, stack update, flag preservation, unchanged committed memory,
actual append after ALL old pending writes and newest-own-store forwarding.
Other physical CPUs keep their buffers and prior reads. Return's PC is the
actual stack word read, not an arbitrary supplied logical return target.
call_return proves a fetched CALL followed by fetched RET returns to oldPC+5
and restores ALL native registers, even with arbitrary old nonempty queues and
the new return address still uncommitted. call_flushes/call_flushed_return
add the chosen finite old-FIFO flush BEFORE return, with exact old write order,
same visible store/load trace, committed return value and empty issuing FIFO.
Existence of this flush execution asserts neither fairness nor eventual drain
of every schedule. These are immediate-return fragments; they do not prove an
arbitrary callee preserves the return slot or its register/stack conventions.

The existing registerMap excludes RSP for EVERY R0..R10, so native CALL/RET
preserve the entire original mapped BPF register snapshot before any prologue/
epilogue body effects. TypedCalls.fetched_call_executes decodes the actual
raw eight-byte source CALL and uses the PREVIOUS signed pseudo-call decoder.
InterleavedCalls.native_call_frame pairs that actual source fetch and ORIGINAL
typed source call/frame transition with the real fetched native CALL store.
It derives source well-formedness from original certificates, proves native PC
names the supplied source target, and derives the pushed/forwarded word equals
codeAddress of the ACTUAL newly saved source return PC. The saved source
registers equal the original native mapped snapshot, and old local stack is
retained in that source frame. Source raw PC is origin+8*actual source PC;
both signed BPF target and native rel32 target/return-site bindings are named.
Native immediate and BPF immediate are NOT equated: variable-length JIT code
requires the supplied codeAddress mapping.

Source navigation through Git object c6426300d8: arch/x86/net/bpf_jit_comp.c
emit_patch:573-585 (func-(ip+X86_PATCH_SIZE), signed32 branch, EMIT1_off32),
emit_call:588-591 (opcode e8). This is manual source correspondence, not a
mechanized C/LLVM/JIT execution proof. The proof models ordinary fault-free
near CALL/RET with an aligned normal stack word. Real executable code bytes,
target mapping, stack allocation/ownership, architectural mapping/fault and
cache correspondence remain supplied; shadow-stack/alternate return thunks,
native aliases, indirect calls and emitted prologue/epilogue variants are not
asserted by this fragment. No product function is refused outside this scope.

The source call frame lives in a separate modeled local stack, whereas
the native return word is a real buffered memory write. call_private_window
proves exact physical projection equality ONLY for a window excluding that
private slot. The preceding full AllRelated includes ALL physical cells, so
it has NOT been silently extended to CALL: a private-frame representation lens
and its ownership/typing remain concrete obligations. native_call_frame is a
paired pre-prologue boundary theorem, NOT a complete post-enter heap/register
simulation. It does not claim direct CALL alone establishes the new BPF R10
or fresh native frame; frame-pointer allocation/prologue and its typed source
binding remain explicit. Arbitrary intervening body/environment writes, return
slot protection, migration across physical CPU FIFOs, call/return integration
with global FieldProgram/ByteStep captures and publication/retirement remain
open. The prior field/global migration theorems retain their statements/scope.
No new system check, gate, refusal, compiler pipeline or runtime test is added.

Focused Core.X86Control/Core.X86Store/Instances.EBPFOS.ImmediateJIT/
TypedCalls/InterleavedCalls --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source job1132/trial
1795298737829666618 on 4e689c5415 PASS162targets, returncode0 before push.
Adds18theorems:2X86Control/11X86Store/1ImmediateJIT/1TypedCalls/
3InterleavedCalls; total160Leanfiles/1477theorem/lemma declarations. No new
module/library/project axiom/sorry, image/kernel build, native/guest/census run,
paper/design edit, audit or additional lane. No new case5 inputs supplied.

All rows use those focused targets and full Replacement proof build; source
citations support the transcription only, not a native execution claim.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Control.call_length` | `Core/X86Control.lean` | Ordinary e8rel32 encoding has five bytes. | Transcribed ISA/JIT fragment. |
| `X86Control.call_decoded` | same | Actual fetched e8/immediate bytes decode to exact rel32 bits. | Original code byte fetch, actual image/CPU correspondence. |
| `X86Store.call_stack_cell` | `Core/X86Store.lean` | Sufficient aligned RSP derives nonwrapping finite aligned return cell. | Stack mapping, lifetime/ownership and fault freedom remain external. |
| `X86Store.call_effects` | same | CALL updates actual PC/RSP, preserves flags, appends PC+5 to SAME FIFO and forwards it. | Supplied displacement and resolved stack slot. |
| `X86Store.call_other_cpu` | same | CALL leaves every other CPU's queue and prior read intact. | No false global publication or SC claim. |
| `X86Store.call_private_window` | same | Excluding the private return slot gives exact unchanged source-window projection. | Explicit slot exclusion, not a full ALL-cell/source-heap bridge. |
| `X86Store.call_instruction` | same | Fetched native CALL gives actual decoded rel32 and original physical-step store. | Aligned resolved slot and fetch/ISA assumptions. |
| `X86Store.return_effects` | same | RET target equals actual physical FIFO-forwarded stack read, RSP advances8 and other effects match old execute. | Actual RSP points to supplied cell. |
| `X86Store.return_instruction` | same | Fetched RET has old snapshot tick and the SAME physical read step. | Supplied RET byte image and aligned stack binding. |
| `X86Store.call_return` | same | Fetched CALL/RET derives entire two-event execution, exact return PC and all registers restored before store commits. | Immediate return, same CPU, fetched target RET; arbitrary body excluded. |
| `X86Store.environment_execution` | same | Lifts an original full physical TSO history with refreshed old CPU byte views. | Exact provided TSO history; no independent environment executor. |
| `X86Store.call_flushes` | same | Actual finite old-FIFO flush commits CALL's word last and retains its read. | Chosen finite schedule, no liveness assertion. |
| `X86Store.call_flushed_return` | same | Full fetched CALL/flush/RET execution has same store/load trace, exact return and committed slot. | Same CPU and fetched RET; no arbitrary callee preservation claim. |
| `EBPFOS.ImmediateJIT.register_map_not_rsp` | `Instances/EBPFOS/ImmediateJIT.lean` | Every original R0..R10 mapping excludes native RSP. | Existing map scope, no native argument aliases. |
| `EBPFOS.TypedCalls.fetched_call_executes` | `Instances/EBPFOS/TypedCalls.lean` | Actual bpfel CALL bytes decode/execute through OLD signed pseudo-call decoder and enter. | Source width/relative target, fresh modeled stack allocation. |
| `EBPFOS.InterleavedCalls.native_call_registers` | `Instances/EBPFOS/InterleavedCalls.lean` | CALL's actual RSP update preserves entire old BPF mapped register snapshot. | Pre-prologue effect only; no new R10 frame inferred. |
| `EBPFOS.InterleavedCalls.native_return_registers` | same | RET preserves that same full mapped BPF snapshot. | Callee restore/prologue effects outside this primitive. |
| `EBPFOS.InterleavedCalls.native_call_frame` | same | Actual raw CALL, old typed source call/frame and fetched native push share target, saved snapshot and physical return word naming actual saved source return PC. | Named source/native codeAddress/return-site binding, live stack, source typing and pre-prologue scope; private-frame/full global simulation remains open. |

## Proof increment: concurrent return-slot protection and existing synchronization publication (2026-11-21)

The return word is now derived through ARBITRARY original physical TSO body
histories, rather than assumed after the body. X86TSO.own_flush_read proves
flushing a CPU's oldest FIFO entry preserves that CPU's forwarded read at EVERY
address, even with repeated old values in the same slot. read_enqueue_away
handles arbitrary writer/reader CPU pairs using the same original pending/read/
enqueue definitions. No FIFO, memory effect or scheduling implementation is
replaced, and no sequential-consistency or empty-owner-buffer assumption is
used for these preservation results.

NativeCells.OtherProtected is a proof-only ownership rely: OTHER physical CPUs
have no pending write into the protected region; the OWNER'S old FIFO may
contain arbitrary old writes there. Subsequent writes reuse ORIGINAL
ConcurrentFields.Written/Away and must avoid the region. This is not a new
runtime predicate, static admission gate or product restriction. Enqueue and
flush preserve the rely; the ORIGINAL load/store/flush/fence/exchange cases
derive owner-read stability. In particular an owner's own flush is allowed to
change committed bytes, while its forwarded read remains exactly the same.
Other CPUs' flushes cannot clobber the region because their pending writes are
covered by the explicit initial ownership rely. Finite and infinite proofs
quantify over ALL those original events; no desired next/final read is supplied.
These are conditional memory/ownership theorems, not a proof that real Linux
allocation or scheduling automatically establishes their premises.

call_protected derives the initial return-word value from OLD callIssue's real
FIFO append. call_body_slot applies the finite preservation theorem to the
actual old X86Store.Step history and its existing physical projection.
call_body_return composes the fetched original CALL, that ENTIRE body history,
and fetched RET; its final PC is oldPC+5, with the actual full physical trace
including the body's events and any silent flushes. RSP restored to the actual
return slot and RET fetch remain explicit premises. No callee-saved register
or stack restoration is inferred from memory preservation. call_body_run keeps
the same return word at EVERY turn of the SAME infinite native/physical run;
call_run_return derives the target of any fetched RET at a turn where its
actual RSP names that slot. No eventual RET, drain, fairness or termination is
asserted, and no proof replaces the supplied run by a preferred schedule.

Cross-CPU forwarding is not assumed. other_protected_drained derives the OLD
ALL-CPU Protected property only once the owner FIFO is ACTUALLY empty.
other_protected_fence obtains that fact from an ACTUAL ORIGINAL fence event;
other_protected_exchange does the same for an ACTUAL ORIGINAL owner locked
exchange whose write avoids the region. Both derive the committed protected
word is visible on EVERY physical CPU. No fence, locked instruction or drain
is inserted or requested in the product. The locked-exchange theorem is at
the existing TSO primitive level; LOCK opcode/register/flag and real scheduler
synchronization correspondence are separate obligations.

call_body_published_return uses an actual old fence after the protected body,
then arbitrary additional old TSO history with the original all-writer rely.
protected_execution derives OLD all-buffer protection and unchanged committed
region bytes across that entire suffix. RET on ANY destination physical CPU
then reads the original CALL's return address. The destination's actual restored
context/RSP, fetched RET bytes and the publication fence's implementation are
named inputs; this is the memory side of migration, not context-switch assembly
or a complete global scheduling proof. Unlike the same-owner theorem it does
not carry an uncommitted old CPU queue to a new CPU.

EBPFOS.InterleavedCalls.protected_native_exit connects the actual fetched source
EXIT and OLD typed source leave/frame transition with the full fetched native
CALL/body/RET history. Original source certificates derive source return typing;
the saved source frame's codeAddress interpretation names the DERIVED native
return target. That explicit representation premise has the form established
at the preceding call-frame boundary; its preservation through a real body is
not asserted here. No desired post-body physical read is supplied. Source body/code/
register/heap/frame representation and actual native epilogue remain open; this
is a paired exit boundary, not complete body simulation. The preceding ALL-cell
AllRelated still has no private-frame lens for native stack metadata. Whole
global/captured call integration, source/native stack allocation and lifetime,
actual synchronization/context migration, compiler/LLVM/JIT bytes, I-cache/
faults and thunk/indirect-call variants remain named concrete gaps. None of the
five full concrete correspondence gaps is claimed closed.

Focused Core.X86TSO/Core.NativeCells/Core.X86Store and
Instances.EBPFOS.InterleavedCalls --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source job1133/trial
1795299332167328159 on 8e6a386ad6 PASS162targets, returncode0 before push.
Adds18theorems:2X86TSO/9NativeCells/6X86Store/1EBPFOS.InterleavedCalls;
total160Leanfiles/1495theorem/lemma declarations. No new module/library/project
axiom/sorry, product check/gate/refusal or synchronization, image/kernel build,
native/guest/census rerun, paper/design edit, audit or additional lane. No case5
inputs supplied. This step executes only Lean proof builds, not a native run.

All rows use those focused targets and the full Replacement proof build. The
code is the existing TSO/physical instruction/source call model; no new C/JIT
implementation correspondence is inferred from these memory proofs.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86TSO.read_enqueue_away` | `Core/X86TSO.lean` | Arbitrary writer enqueue away from an address retains ANY reader CPU's value. | Original FIFO/read and distinct target. |
| `X86TSO.own_flush_read` | same | Any own head flush preserves owner's read at every address despite repeated same-slot old writes. | Actual original FIFO head; no empty-buffer or SC premise. |
| `NativeCells.protected_execution` | `Core/NativeCells.lean` | Full finite original TSO history retains old all-buffer protection and committed region words. | Old initial Protected and all original writer relies. |
| `NativeCells.other_protected_enqueue` | same | Owner enqueue or outside-region enqueue retains other-CPU buffer isolation. | Explicit original OtherProtected ownership rely. |
| `NativeCells.other_protected_flush` | same | Arbitrary original head flush retains that other-CPU buffer isolation. | Actual head and prior isolation. |
| `NativeCells.other_protected_step` | same | ALL original physical TSO effects preserve owner read and other-buffer isolation. | New writers avoid region; other old pending writers avoid region, owner's old writes unrestricted. |
| `NativeCells.other_protected_execution` | same | Same owner-read preservation over an arbitrary full finite physical trace. | Actual trace and all visible-event writer relies; silent flushes included. |
| `NativeCells.other_protected_run` | same | EVERY turn of the SAME infinite original run keeps owner read/other-buffer isolation. | Actual infinite run, initial rely and all-turn writer relies; no fairness claim. |
| `NativeCells.other_protected_drained` | same | Actual empty owner FIFO upgrades other-CPU isolation to old ALL-CPU Protected. | Owner emptiness is a supplied state fact here. |
| `NativeCells.other_protected_fence` | same | Actual original fence DERIVES emptiness and all-CPU visibility of owner's prior read. | Real fence/event correspondence and ownership rely. |
| `NativeCells.other_protected_exchange` | same | Original owner locked exchange away from region gives the same publication to every CPU. | Actual old TSO exchange, writer rely; fetched LOCK/flags/register refinement still open. |
| `X86Store.call_protected` | `Core/X86Store.lean` | Real CALL FIFO append establishes actual PC+5 read and other-buffer isolation. | Other old CPU writers avoid slot; owner old FIFO arbitrary. |
| `X86Store.call_body_slot` | same | Original native/physical body history DERIVES retained return word. | Slot ownership and original body writers; no final-word premise. |
| `X86Store.call_body_return` | same | Fetched CALL + actual full body + fetched RET return to derived PC+5 with exact physical trace. | Actual RSP restored to slot, RET image and memory writer/ownership relies; no register restoration inferred. |
| `X86Store.call_body_run` | same | Same infinite native history retains real return word at EVERY turn. | Initial CALL state and all-turn writer/ownership relies. |
| `X86Store.call_run_return` | same | RET at any turn of that actual run has derived original return target. | That turn actually fetches RET and RSP names slot; no eventual return asserted. |
| `X86Store.call_body_published_return` | same | Actual fence and arbitrary protected suffix allow actual RET on ANY destination physical CPU to read original return PC. | Existing fence/event implementation, restored destination context and fetched code; real migration still open. |
| `EBPFOS.InterleavedCalls.protected_native_exit` | `Instances/EBPFOS/InterleavedCalls.lean` | Actual raw source EXIT, original typed saved-frame leave and full native CALL/body/RET agree on derived mapped return PC. | Source frame/codeAddress invariant, source typing, body writer/slot ownership, actual RSP/RET; private-frame/body/global simulation still open. |

## Proof increment: physical frame header and original source metadata/CALL entry (2026-11-21)

The ordinary frame header now has a fetched physical execution and a typed
source-entry correspondence. Core.X86Control adds register-to-register COPY
to its EXISTING Instruction/encode/decode/execute. It is the ordinary64-bit
REX.W/89/register-ModR/M form, with all sixteen destination/source registers,
including aliases and self-copy. The existing decode_encoded theorem now
covers this case and retains its statement; memory_flags and prior control
results also retain their statements. Complete finite register-domain lemmas
are proved inside Lean with decide, not by an external bounded test/axiom.
PUSH uses the old high/low/register helpers and exact50..57/optional41 encoding;
the original physical X86Store.Step pushes the ORIGINAL source-register word
into the SAME CPU FIFO, then decrements RSP. In particular PUSH RSP stores OLD
RSP, not its decremented value. Flags and committed memory remain unchanged.
No second machine, FIFO, register map or product execution path is installed.

X86Store.NativeStep composes that ORIGINAL physical memory Step with the
EXISTING fetched COPY control effect. A register-only COPY emits no memory
event and leaves physical memory/ALL CPU FIFOs identical. Finite memory
projection uses original TSORegions.erase_idles to remove only unchanged
register-effect idles; infinite projection retains every actual idle position.
Original X86Store.memory_step/execution/run statements and semantics for
memory-bearing effects remain intact. This is a proof relation composing the
same instruction effects, not another native interpreter or scheduler.

frameHeader is original PUSH RBP followed by original COPY RBP,RSP. Its derived
bytes are55/48/89/e5, actual PC advances4, actual RBP=RSP=oldRSP-8, and the real
old RBP is queued and forwarded from the resolved frame slot. frame_header_fetched
derives BOTH changing-PC fetches from ONE initial four-byte image plus ordinary
code/stack separation: OLD NativeCells.enqueue_bytes proves PUSH does not alter
the following COPY bytes. No desired post-PUSH code image is supplied, and
64-bit PC arithmetic stays modular rather than assuming an unstated no-wrap
bound. frame_header_image_execution supplies the complete existing-effect trace.

Source navigation: Git object c6426300d8, arch/x86/net/bpf_jit_comp.c:558-559,
ordinary non-exception emit_prologue branch PUSH RBP/MOV RBP,RSP. This is the
INNER four-byte header only. The preceding emit_cfi, patch NOPs and optional
RAX initialization, following ENDBR/local-depth subtraction/tailcall setup,
exception callback branch and native-argument/realignment entry variants are
NOT claimed covered. Source extraction/ABI/real JIT output/CPU fetch and fault
correspondence remain external. No image or compiler/guest execution is run.

The previous ALL-cell memory gap is addressed without adding a source memory
model or hiding physical writes. withMemory refreshes the original source
InterleavedCalls.shared through OLD NativeCells.logical. metadata_store uses
the ORIGINAL source environment store and original typed-writer evidence to
derive the changed ALL-cell logical FIFO/shared state and its source typing.
native_call_metadata pairs actual decoded native CALL's return-address store
with that actual source environment write, retaining source control and the
entire mapped source-register snapshot for the still-pending source CALL.
The metadata's actual type/lifetime witness remains an explicit premise; no
scalar typing is guessed from a stack address or from verifier acceptance.

frame_header_call then pairs the fetched ordinary header with ORIGINAL source
metadata store followed by ORIGINAL source CALL. It derives a two-observation
source execution [actual metadata store, actual source CALL] and the real
one-memory-event native header execution, rather than asserting one-to-one
trace equality. The callee gets the actual native frame-slot address as new
R10; frame_header_registers proves the ENTIRE current-CPU mapped register
function, not just R10, agrees after entry. ALL-cell shared state agrees with
the actual physical FIFO, source well-formedness follows from old certificates,
source target/body PC matches the named codeAddress, and the new saved frame
retains the exact original native mapped registers and source return PC.
The physical saved old RBP is read from its actual forwarded stack word.

This proves the inner-header entry relation under its named initial source/
native shared/register binding, source CALL head/component lookup, old typed
metadata-writer premise, supplied live frame slot, source certificates,
initial byte image/separation, resolved RSP slot and body-site address mapping.
It does NOT yet compose the entire native CALL/CFI/header/local-allocation
sequence, prove the freshStack function is represented by actual native local
stack memory, or maintain a native/source frame stack through arbitrary
callee bodies. Global native code lists still contain the previous field
fragment; global/captured CALL/RET integration, source/native trace erasure,
real synchronization/context migration, code publication and actual compiler/
LLVM/JIT/ABI/fault/cache correspondence remain open. No full concrete gap is
claimed closed and no private heap lens is silently assumed. No product
check/gate/refusal or source language/runtime behavior is added.

Focused Core.X86Control/Core.X86Store and Instances.EBPFOS.InterleavedCalls
--wfail PASS using existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full
committed-source job1134/trial1795301557889928725 on fc7abe7d53 PASS162targets,
returncode0 before push. Adds18theorems:3X86Control/
11X86Store/4EBPFOS.InterleavedCalls; total160Leanfiles/1513theorem/lemma
declarations. No new module/library/project axiom/sorry, image/kernel build,
native/guest/census rerun, paper/design edit, audit or additional lane. No new
case5 inputs supplied. Build checks are proofs, not a native execution claim.

All rows use those focused targets and full Replacement proof build. The source
line citation supports inner-header transcription only, not verified JIT C.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Control.copy_effects` | `Core/X86Control.lean` | Existing COPY execute updates only target/PC, preserving all memory/flags. | Actual fetched form follows extended old decode_encoded; same finite register domain. |
| `X86Control.push_length` | same | Exact one/two-byte PUSH length including high-register prefix. | Ordinary64-bit PUSH register form. |
| `X86Control.push_decoded` | same | Actual fetched PUSH bytes decode to the original source register. | Same code fetch/ISA contract as existing control forms. |
| `X86Store.push_effects` | `Core/X86Store.lean` | Actual old source word is appended to original FIFO; RSP/PC/flags/forwarding follow original effects. | Resolved stack word supplied to its step; PUSH RSP uses old value. |
| `X86Store.push_instruction` | same | Fetched PUSH has actual decoder result and original physical store step. | Aligned resolved stack slot and image binding. |
| `X86Store.copy_instruction` | same | Existing fetched COPY tick supplies register-only native step. | Original code bytes; no memory action invented. |
| `X86Store.native_memory_step` | same | Physical effect or unchanged COPY projects to original TSO WithIdle. | Actual composed instruction effect. |
| `X86Store.native_memory_execution` | same | Full finite native execution erases only register idles to original TSO history. | Actual finite history; same memory trace. |
| `X86Store.native_memory_run` | same | Infinite projection retains every original physical/idle position. | Same supplied run, no fairness/progress conclusion. |
| `X86Store.frame_header_effects` | same | PUSH RBP/COPY derives PC+4, real RBP/RSP, original FIFO and saved old RBP word. | Physical slot annotation and actual instruction effects. |
| `X86Store.frame_header_execution` | same | Two fetched actual instruction effects derive full native header trace. | Individual fetches/resolved slot, then discharged by initial-image theorem. |
| `X86Store.frame_header_bytes` | same | Existing generic encoders derive literal55/48/89/e5 source header. | c642 ordinary inner-header transcription, not full JIT entry. |
| `X86Store.frame_header_fetched` | same | ONE initial image/separation derives BOTH fetches despite real buffered stack write. | Static code/stack separation and original data-byte fetch/CPU correspondence. |
| `X86Store.frame_header_image_execution` | same | Initial image and ordinary separation give whole native header execution. | Resolved RSP slot; no arbitrary post-PUSH image. |
| `EBPFOS.InterleavedCalls.metadata_store` | `Instances/EBPFOS/InterleavedCalls.lean` | Actual original source environment store represents changed ALL-cell physical FIFO and retains source typing. | Initial shared relation and original typed metadata-value witness. |
| `EBPFOS.InterleavedCalls.native_call_metadata` | same | Actual native CALL push pairs with old source metadata store while source CALL remains pending. | Actual CALL fetch/slot, source shared/register relation and typed return word. |
| `EBPFOS.InterleavedCalls.frame_header_registers` | same | Actual header's ENTIRE mapped register function equals old registers with new real R10. | Original R0..R10 map; native aliases outside this instance. |
| `EBPFOS.InterleavedCalls.frame_header_call` | same | Whole header pairs with original metadata-store/CALL source execution; ALL shared cells/registers, typed source entry and saved frame agree. | Explicit source/native prefix binding, metadata type/live slot, certificates, image/separation/body-site; full prelude/local stack/global capture still open. |

## Proof increment: actual frame header, logical-thread dispatch and historical captured provider (2026-11-21)

The preceding fetched ordinary frame header now enters through ORIGINAL
ThreadScheduling and ScheduledSelection transitions. No native/source scheduler
or capture model is added. ThreadScheduling.commit_memory proves the original
commit of a pure shared-memory refresh leaves EVERY saved context unchanged.
lift_program derives a scheduler step, complete view equality and typing from
an actual ORIGINAL interleaved step using existing locality/commit_simulation;
no desired committed view is a premise. program_running derives the unchanged
CPU-owner map for any actual program observation.

ScheduledSelection.background_selected_call composes an actual original data
step with an actual original selected CALL. The data update is BACKGROUND;
CALL is the existing RuleSelection action, using the actual task/entry/provider
and scheduler resource transition. Original consistency/joint_execution derive
IDENTICAL live and fixed histories, selector/resource well-formedness and exact
retained queued/origin/residency maps. Only the logical owner's actual task
localState increments once. Its origin and choice remain those of the supplied
active task; other active tasks remain unchanged. No CALL is incorrectly put
in background and no fixed-mode target is independently assumed.

scheduled_metadata_store lifts the physical metadata's original source
environment store to the scheduler: shared memory follows the real FIFO,
while all threads/running owners stay unchanged. scheduled_frame_header_call
then derives the real native header execution AND both original scheduler
steps. Existing component certificates and actual call lookup derive typed
saved-thread entry. The SAME logical owner gets all mapped native registers,
new real R10, actual source target PC, the looked-up function's actual code and
the new saved source frame. The source/native ALL-cell shared relation is kept;
no scalar private heap or memory footprint is guessed. Other saved threads and
running map remain exactly unchanged. Initial metadata typing/live slot,
source/native register/shared binding, image/separation/RSP and codeAddress
body-site premises remain the preceding explicit concrete interfaces.

captured_frame_header_call instantiates the existing action with target=
address(provider,entry), where provider is selected by the ORIGINAL captured
task. It derives live/fixed two-observation source histories, complete final
thread/frame typing and shared/register/body-code agreement with the physical
header. The native memory trace contains its actual PUSH store; source history
contains background metadata plus the logical selected CALL. Both traces are
stated explicitly rather than asserted one-to-one. The original task receives
localState+1, while queued tasks, root records, residency, other active tasks
and other saved logical contexts retain their exact records.

historical_frame_header_call goes further: it starts from an existing captured
origin and an ARBITRARY ORIGINAL combined modeled history ending with that
root's active descendant. Existing active_configuration/origin_history and
joint_execution derive the current captured choice, live selection and provider
residency; no fresh current-rule/cold-cache selection or desired live provider
is supplied. Thus rules, queue/resume and logical migration steps in that
history cannot redirect this root's actual subsequent header to a new provider.
The actual native body PC and actual source function code are bound to that
captured provider by the named address/component/image premises. Both complete
SOURCE histories (prefix ++ header dispatch) share the SAME endpoint, root
record, actual saved frame, new R10, queued map and incremented task. This
reuses the existing stronger configuration theorem, not a duplicate history
implementation or a new origin/identity check.

Only this header's native execution is established. The historical prefix in
the last theorem is an ORIGINAL MODELED source history, not an asserted actual
compiled/native prefix; current physical shared/register/image binding still
has to come from its real compiler/runtime correspondence. Native CALL/CFI/NOP/
RAX prelude and local stack allocation are not proved by these scheduler lifts.
FreshStack remains modeled storage, not a proved native stack-memory layout.
Real source/native frame stacks through arbitrary bodies/epilogues, physical
context switching/publication, LLVM/JIT/ABI/fault/cache correspondence and full
global native CALL/RET traces remain open. Native global code lists still
contain the preceding field fragment; inactive caller images and return-code
protection are not silently inferred from its current-code union. No full
concrete gap is claimed closed; no check, gate, refusal or runtime selection/
synchronization operation is added.

Focused Core.ThreadScheduling/Core.ScheduledSelection and
Instances.EBPFOS.InterleavedCalls --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source job1135/trial
1795302482263122217 on f5e82cc7db PASS162targets, returncode0 before push.
Publication rebase moved the source commit to 9f894c0d42 with IDENTICAL formal
files. Both incoming USECASE and KOPS coordination appends were preserved.
Post-rebase full-root --wfail job1136/trial1795302668303764132 on 83060bc207
PASS, returncode0 using the existing incremental build before push.
Adds8theorems:3ThreadScheduling/1ScheduledSelection/
4EBPFOS.InterleavedCalls; total160Leanfiles/1521theorem/lemma declarations.
No new module/library/project axiom/sorry, image/kernel build, native/guest/
census rerun, paper/design edit, audit or additional lane. Incoming USECASE
40b1b89ea8's case5 manifest supplies semantic-arm names and an old plan, but
explicitly no real case5 native/verified-view/trusted-service argv; no new
case5 guest input/run is inferred from generic performance commands.

All rows use those focused targets and full Replacement proof build; the
native instruction evidence remains the preceding four-byte header theorem.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `ThreadScheduling.commit_memory` | `Core/ThreadScheduling.lean` | Original commit of shared-only refresh retains every saved thread and running owner. | Original view/commit definitions, no modeled context replacement oracle. |
| `ThreadScheduling.lift_program` | same | Actual original interleaved step DERIVES scheduler program step, exact committed view and saved-thread typing. | Original source certificate/well-formedness and actual step/locality. |
| `ThreadScheduling.program_running` | same | An actual original program step keeps the physical-CPU owner map. | Actual program observation; migration remains its separate old step. |
| `ScheduledSelection.background_selected_call` | `Core/ScheduledSelection.lean` | Actual data step then selected CALL derive same live/fixed histories, exact retained captures/queues and localState+1 once. | Original active task/selection, actual scheduler steps and source typing; no native body premise inferred. |
| `EBPFOS.InterleavedCalls.scheduled_metadata_store` | `Instances/EBPFOS/InterleavedCalls.lean` | Real original metadata store updates ALL-cell scheduler memory without altering any saved context. | Physical/shared binding and original typed metadata value. |
| `EBPFOS.InterleavedCalls.scheduled_frame_header_call` | same | Fetched header derives actual metadata/CALL scheduler steps and same owner's typed native-register/body-code/saved-frame entry. | Preceding initial source/native/image/RSP/live/metadata/body-site interfaces and component lookup. |
| `EBPFOS.InterleavedCalls.captured_frame_header_call` | same | Actual header enters the selected provider through original capture action, same live/fixed histories and exact queue/root/task records. | Original captured active choice plus actual address/component/image binding; full native prelude/global execution open. |
| `EBPFOS.InterleavedCalls.historical_frame_header_call` | same | Arbitrary original modeled prefix derives frozen root selection; actual subsequent header and both full SOURCE histories agree on captured provider/body/frame/new R10. | Actual native prefix is NOT assumed proved; current physical binding, live frame and source/native code/address interfaces remain explicit. |

## Proof increment: concrete global frame entry, arbitrary body interleavings and dormant code images (2026-11-21)

The actual fetched frame header is now connected to the ORIGINAL all-CPU
X86Program.Global and its finite/infinite field/TSO/migration executions.
The new source instance FrameGlobal imports existing FieldProgram and reuses
the already-proved InterleavedCalls captured header. It adds no machine, native
interpreter, scheduler, memory model or product path. headerState installs the
ACTUAL old frameHeader endpoint into the existing Global CPU context and sets
that context's proved callee field-segment annotation. Physical memory/FIFOs
are the SAME actual header endpoint; all other raw CPU contexts are retained.
This is a representation update at a proved instruction boundary, not an
invented ISA transition or a claim the field-only GlobalStep now executes CALL.

boundary_empty derives an empty native field segment at the source CALL head
from the old code relation itself. entry_related then DERIVES the complete
old SchedulerRelated relation after concrete entry: initial owner uniqueness,
actual saved-thread entry effects and unchanged other threads fix ALL CPU
register/control/continuation relations and ALL-cell shared memory. The logical
callee continuation replaces only the running logical thread's continuation.
The source component's actual code must equal the annotated callee field code
plus that continuation. This compiler/annotation binding is explicit, not an
assumed post-entry simulation relation.

GlobalReady at this join is also DERIVED. protected_image transfers an initial
image between physical states/CPU DATA views using original buffer protection
and committed code equality. replace_ready proves every CPU's image/Fits/
Separated/Protected tuple from initial images and covered code cells.
frame_header_ready uses the ORIGINAL physical PUSH store, stack slot outside
the fixed code region and real PC+4/register effects. Its callee image is read
from PRE-header memory at the predicted PC, not supplied after execution.
No desired post-header GlobalReady, Fetched body head or context relation is
passed into captured_header. Header byte fetch, pre-header code/data binding,
typed live frame metadata and actual source/provider/codeAddress contracts
remain the preceding named interfaces.

The fixed protected code region is deliberately INDEPENDENT of the active
remaining-program union. It can include inactive caller/return/epilogue windows.
It initially contains all active code and the new callee; each additional
dormant caller window still needs its explicit region-coverage/image contract.
All subsequent writers must satisfy the ORIGINAL Written/Away rely for that
FIXED region. scheduled_protected_step/execution/run derive original readiness,
all-buffer protection and unchanged committed words through every original
field/environment/migration step. NativeCells.protected_idle_step handles old
unchanged migration idles; infinite proofs retain their actual positions.
This does not impose a new product readonly rule or check: it is an explicit
conditional code-ownership premise. Code patch/publication writing that region
is outside this preservation interval, not silently claimed safe by the proof.

protected_byte_frame derives identical code DATA bytes on ANY CPU, not merely
the current issuing CPU. scheduled_saved_bytes/run additionally preserve ANY
raw encoded byte list at any covered dormant code window. They do not require
those bytes to be representable by field-only X86Program.Instruction: CALL,
RET, epilogue and thunk bytes can be retained as raw windows. The window may
end exactly at2^64; all actual byte addresses remain in range. Coverage of the
whole word containing each byte and all writer/buffer relies remain explicit.
These results preserve bytes; they do not prove real I-cache coherence, opcode
semantics of unmodeled thunks or discovery of every saved return image.

FrameGlobal.captured_header instantiates concrete captured entry, complete
SchedulerRelated reconstruction and all-CPU readiness reconstruction together.
It returns actual native header execution, identical live/fixed dispatch
histories, typing, original GlobalReady/relatedness and fixed-code protection
at the EXACT existing global endpoint. Queued/root/residency records retain
their values and only the original owner's task.localState advances once.
The callee field body can now use the preceding global proof directly.

captured_body composes that fetched header with ANY actual original all-CPU
ScheduledStep execution beginning at that endpoint. It derives the full physical
TSO store/body trace, live AND fixed source dispatch/body histories, original
TraceMatches for the body, whole-machine relatedness, source/native typing,
readiness and fixed-region protection at the end. Active/queued/root/residency
maps keep the dispatch result; no second logical operation is captured. The
initial typed-writer rely and the additional FIXED-code writer rely are both
stated for every actual body event. They are not inferred from compiler tiers.
captured_body_run does the same for ONE coherent source stream over the SAME
infinite native body run, joined to the concrete finite header. Every turn
retains relatedness/typing/readiness/code words/leases and the original physical
WithIdle projection. There is no fairness, eventual return/drain or preferred
schedule assumption.

Scope remains the fetched ordinary INNER header then an annotated field
segment plus arbitrary old TSO/environment/migration interleavings. This is
not yet a unified native CALL/CFI/header/stack-allocation/body/RET run. Initial
source/native prefix binding, component-to-field annotation, ALL compiled byte
images/coverage/Fits/Separated, codeAddress/return-site binding, live typed frame
slots and real writer isolation remain compiler/runtime obligations. Abstract
freshStack storage is still not represented as actual native local stack.
Continuation recovery/RET context installation, actual saved-frame epilogues,
LLVM/JIT C correctness, real native context switching/publication, I-cache/
mapping/faults and whole-image native prefix correspondence remain open. No
fixed region is asserted to automatically contain all real dormant callers.
No full concrete gap is claimed closed and no runtime check/gate/refusal,
extra synchronization or code-cache/provenance mechanism is added.

Focused Core.NativeCells/Core.X86Program/Instances.EBPFOS.FrameGlobal --wfail
PASS on existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source
job1137/trial1795303781032583157 on 04e7150bfc PASS163targets, returncode0,
before push. Adds17theorems:2NativeCells/10X86Program/
5FrameGlobal; total161Leanfiles/1538theorem/lemma declarations. New focused
source module is in root imports/code-map; no third-party library/project
axiom/sorry, image/kernel build, native/guest/census rerun, paper/design edit,
audit or additional lane. No new case5 guest inputs supplied.

All rows use those focused targets and full Replacement proof build. The native
header is the preceding fetched opcode proof, not an executed compiler claim.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `NativeCells.protected_idle_step` | `Core/NativeCells.lean` | Old TSO effect or actual unchanged idle preserves fixed-region protection/committed words. | Original protection and writer rely; no new idle/fence primitive. |
| `NativeCells.protected_byte_frame` | same | Fixed protected committed words give same covered code byte on ANY before/after CPU data view. | Both actual buffer protections, region equality and in-range covered byte. |
| `X86Program.replace_context` | `Core/X86Program.lean` | Existing Global annotation receives exact actual instruction endpoint at issuing CPU. | Actual boundary endpoint supplied by fetched header theorem. |
| `X86Program.replace_other` | same | That representation update retains every other raw CPU context. | No actual native context-switch claim. |
| `X86Program.protected_image` | same | Initial covered program image transfers to another CPU/physical state with fixed code. | Initial image/Fits/coverage and both buffer protections/committed equality. |
| `X86Program.replace_ready` | same | ALL CPU Ready tuples derive from initial images and actual endpoint. | Source code annotations and initial/new code coverage/Fits/Separated. |
| `X86Program.frame_header_ready` | same | Actual PUSH/COPY endpoint has derived global readiness and fixed-code protection. | PRE-header callee image, initial protection/coverage and frame slot outside fixed code. |
| `X86Program.scheduled_protected_step` | same | Every original all-CPU field/TSO/migration step preserves fixed dormant/active code. | Original actual step/Ready and fixed-region all-writer rely. |
| `X86Program.scheduled_protected_execution` | same | Full arbitrary finite global body retains code region even when images become inactive. | Initial fixed-region buffer protection and every visible writer. |
| `X86Program.scheduled_protected_run` | same | EVERY turn of same infinite global run retains fixed code/readiness. | Actual infinite run and all-turn writer rely; no liveness assertion. |
| `X86Program.scheduled_saved_bytes` | same | Arbitrary covered dormant machine-code bytes survive finite body on any reader CPU. | Supplied raw byte image/coverage/range; no field-only encoding restriction. |
| `X86Program.scheduled_saved_bytes_run` | same | Same arbitrary dormant raw window survives at EVERY infinite turn on EVERY CPU. | Same fixed region/initial image and writer/buffer relies. |
| `EBPFOS.FrameGlobal.boundary_empty` | `Instances/EBPFOS/FrameGlobal.lean` | Original source CALL head plus code relation derives empty current native field segment. | Source/native code relation and actual CALL head. |
| `EBPFOS.FrameGlobal.entry_related` | same | Actual entry effects DERIVE old ALL-CPU/source SchedulerRelated with only owner's continuation updated. | Initial relatedness, unique owners, actual shared/register/code effects and other-thread frame. |
| `EBPFOS.FrameGlobal.captured_header` | same | Concrete fetched captured header joins ORIGINAL global with derived Ready/relatedness/code protection. | Explicit initial code/source/provider/type/live/image contracts, not post-join oracle. |
| `EBPFOS.FrameGlobal.captured_body` | same | Same actual header/global finite body gives full physical trace, both captured source histories and retained type/code/leases. | Actual old body trace plus typed-writer and fixed-code writer relies. |
| `EBPFOS.FrameGlobal.captured_body_run` | same | Concrete finite header joins ONE coherent live/fixed source stream over same infinite global body. | Actual same-start native run and all named initial/per-event contracts; full CALL/RET/native prefix still open. |

## Proof increment: physical LEAVE/RET and two saved words (2026-11-21)

The existing X86Store.Step now contains LEAVE's actual load at the old RBP,
reusing X86Control.execute and the original physical CPU-forwarded byte view.
It changes no physical memory, preserves flags and projects to the same old
TSO load. The earlier Step memory/execution/run/window proofs therefore cover
this instruction as well. No second machine, decoder or product path is added.

One two-byte image `[0xc9, 0xc3]` derives both LEAVE and the changing-PC RET
fetches. The two actual reads use the saved-RBP cell and its adjacent return-PC
cell; their effects derive caller RBP/RSP/PC and retain every other body
register, including RAX. This does not silently restore R6..R9: their values
remain the actual body values until actual save/restore instructions are proved.

CALL and the existing fetched PUSH RBP/COPY RBP,RSP header establish both saved
values in the original owner FIFO. Resolved stack decrements derive cell
adjacency, distinctness and the caller's original RSP. This arithmetic is modular
and adds no no-wrap, admission or runtime check. The composed prefix takes the
actual CALL fetch and post-CALL header image/separation explicitly; it does not
prove the unmodeled CFI/NOP/RAX prelude or a real JIT chooses this whole prefix.

The protection region is exactly the two saved cells. Other CPUs' initial
pending writes avoid them, the owner's old FIFO may contain arbitrary values,
and every newly issued body writer must avoid both. NativeStep permits every
old physical environment event and fetched register COPY. Finite histories
reuse native_memory_execution; infinite histories keep COPY idles in place via
other_protected_idle_step/run. Own flushes can commit the just-issued saved
values without changing the owner's forwarded reads. No empty initial/final
FIFO, sequential-consistency, fairness or eventual exit premise is introduced.

call_frame_body_return composes the actual fetched CALL/header, arbitrary
protected finite NativeStep body and fetched LEAVE/RET into one execution with
the two real stores, actual body trace and two real loads. call_frame_run_return
derives the same epilogue result at any supplied turn of an infinite body; it
does not force an exit turn. Both saved values are derived from the prefix and
body, not passed as desired post-body saved words. The exit RBP must still name
this frame and the actual epilogue image must be supplied. Initial fixed-code
preservation from the preceding increment can support that image; this step
does not claim it automatically discovers every caller or epilogue window.

call_frame_published_return reuses an ACTUAL old completed owner fence, then
arbitrary original protected physical history, to make both words available
on any destination CPU. It derives actual fetched LEAVE/RET reads and caller
RBP/RSP/PC there. It inserts no fence and proves no context-switch or fence
implementation: the actual event and restored destination RBP/image remain
explicit. RAX and all other non-RBP/RSP registers retain that destination
context's values, not arbitrarily assumed caller values.

Focused Core.NativeCells/Core.X86Store --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Full committed-source job1138 /
trial1795304487160831804 on 12f28da32b PASS: 163 targets, returncode 0,
before push. Adds 15 theorems (2 NativeCells, 13 X86Store),
total 161 Lean files / 1553 theorem and lemma declarations. No third-party
libraries, project axioms or sorry; no image/kernel/guest/census run, product
checks/gates/refusals, design/paper changes, audits or extra lanes. Full concrete
native correspondence remains open: global caller code/continuation installation,
actual remaining callee saves/restores, local-stack representation, compiler/JIT
C correctness, real synchronization/context switch, faults and I-cache bindings.

All rows use the focused targets above and the full Replacement proof build.
These are mathematical executions of the stated fragment, not guest execution
or validation of real LLVM/JIT output.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `NativeCells.other_protected_idle_step` | `Core/NativeCells.lean` | Original physical step or unchanged idle retains owner-forwarded saved words. | Initial other-CPU pending-writer isolation and actual writer rely. |
| `NativeCells.other_protected_idle_run` | same | Every turn of the same infinite physical run retains owner-forwarded region values. | Actual WithIdle run, initial isolation and all-turn writer rely; no liveness. |
| `X86Store.leave_effects` | `Core/X86Store.lean` | Actual LEAVE reads saved RBP through original FIFO and sets RSP from old RBP. | Resolved aligned saved cell; fault-free original fragment semantics. |
| `X86Store.leave_instruction` | same | Existing opcode decoder/tick and physical TSO load agree for fetched LEAVE. | Actual LEAVE image and RBP address binding. |
| `X86Store.frame_return_effects` | same | LEAVE/RET read both real words, restore frame/stack/PC, preserve flags and other body registers. | Actual adjacent resolved cells, not desired saved values. |
| `X86Store.frame_return_fetched` | same | One initial two-byte image derives both changing-PC epilogue fetches. | Actual initial DATA-view opcode image; real I-cache remains external. |
| `X86Store.frame_return_execution` | same | Both fetched physical loads form one original NativeStep execution. | Epilogue image, frame pointer binding and adjacent cells. |
| `X86Store.call_frame_slots` | same | Resolved CALL/header decrements derive distinct adjacent slots and original caller RSP. | Actual stack address equations; arithmetic is modular. |
| `X86Store.call_frame_execution` | same | Fetched CALL/PUSH/COPY produce two actual FIFO stores in one execution. | CALL image/address and post-CALL header image/separation/address. |
| `X86Store.call_frame_protected` | same | Prefix establishes both protected original saved words, even with old owner writes. | Distinct slots and initial other-CPU isolation; no empty queue. |
| `X86Store.call_frame_body_slots` | same | Arbitrary finite actual body retains both prefix-derived saved values. | NativeStep body and every actual writer avoiding the two cells. |
| `X86Store.call_frame_body_run` | same | Every infinite NativeStep turn retains both saved values and owner protection, including COPY idles. | Same-start actual run, distinct slots and all-turn writer rely. |
| `X86Store.call_frame_body_return` | same | Full actual finite CALL/header/body/LEAVE/RET trace restores caller RBP/RSP/PC. | Explicit prefix/body contracts, actual exit RBP and epilogue image; other saves remain open. |
| `X86Store.call_frame_run_return` | same | At any supplied infinite-body exit turn, actual epilogue derives caller values. | Actual exit image/frame binding; no promise the run exits. |
| `X86Store.call_frame_published_return` | same | Existing fence and protected suffix expose both words to actual epilogue on any destination CPU. | Actual publication event and restored destination context/image; real native switch remains open. |

## Proof increment: same-global caller continuation and captured return (2026-11-21)

The caller segment and continuation can now be installed in the ORIGINAL
X86Program.Global at the actual physical LEAVE/RET endpoint. returnState reuses
replaceContext with that exact endpoint; it adds no ISA step or controller.
exit_boundary_empty derives the empty current field segment from the source
EXIT head and old code relation. The saved source frame's actual code must
equal the caller's field segment plus its continuation; that compiler binding
chooses the resumed code, not an arbitrary post-return code oracle.

X86Program.frame_return_ready derives all CPU Ready tuples from PRE-return
caller bytes at the proved return site, fixed-region protection, initial
readiness, coverage/Fits/Separated and the actual return word. Since the actual
epilogue leaves the physical memory unchanged, original replace_ready handles
every other CPU's image as well. The caller image is not required to be in the
old active-code union; explicit coverage in the fixed region suffices.

FrameGlobal.native_return_registers derives the whole mapped source return
register function, with one precisely limited ABI interface left: the four
native registers corresponding to R6..R9 must already contain their saved
caller bits at epilogue entry. R10/RBP is derived from the actual saved-RBP
read. R0..R5 retain the actual body's bits, as do the existing source return
semantics; out-of-domain source registers remain the original nativeRegisters
zero padding. The four-register premise is an explicit post-body ABI condition,
NOT a proof of callee save/restore instructions, their stores, or their slots.
It is not a desired full-register or whole-machine relatedness premise.

scheduled_return uses the ORIGINAL source EXIT and ThreadScheduling.commit/
lift_program. It derives the complete old SchedulerRelated relation, source
typing and native global readiness after return, updating only the issuing
logical thread's continuation. Actual source PC, caller code, popped frame
stack, unchanged running map and other saved threads are returned. The two
physical epilogue loads are separately explicit; a source EXIT is coarser than
these loads and no one-native-instruction/one-source-observation claim is made.
This boundary helper still accepts saved-word and pre-return-image facts.

captured_memory_return DISCHARGES those saved-word and final-image facts from
earlier evidence. call_frame_memory_slots generalizes the preceding physical
slot proof to ANY actual original physical TSO execution after CALL/header;
the old local NativeStep wrapper now delegates to it. This history can be
obtained from the preceding all-CPU scheduled_memory_execution proof, with
every context, environment and migration already represented there. The owner
CPU here is the original physical CPU: arbitrary migration does not silently
rename its FIFO or make unflushed words readable at another destination.

The actual fetched CALL/header prefix establishes both words, including old
pending owner writes. The original other-CPU/writer relies retain their owner
forwarded values. call_frame_code derives fixed-code protection after those
two stores when both saved cells lie outside the fixed region. The actual body
and all fixed-region writer relies then derive final protection and equality
with INITIAL committed code words. protected_return_image transfers the two
initial epilogue bytes at the real modular PC to the current CPU DATA view.
The caller field image likewise transfers from INITIAL memory. Neither final
epilogue fetch nor final caller image is a premise of captured_memory_return.

The result includes the fetched prefix, actual full physical store/store/body/
load/load history, actual fetched epilogue, both live/fixed source background
EXIT steps, derived whole relatedness/typing/readiness/code protection, caller
PC/RBP/RSP, saved-frame code/pop and exact active/queued/origin/resident maps.
There is no second captured action or task.localState increment at return.
The source selector supplied to this theorem is the state AT EXIT, related
to the actual body endpoint; the preceding body refinement supplies that
state. This theorem alone does not join the original source CALL/dispatch and
all intervening source events into a recursive global CALL/RET controller.

Still explicit: actual source EXIT/frame/current relatedness and typing,
component-to-caller code annotation, caller source/native return-site table,
initial fixed code protection and both stack cells outside it, all slot/code
writers, original physical body, exit RBP binding, initial caller and epilogue
images/coverage/Fits/Separated, post-CALL header image/separation, and the FOUR
R6..R9 ABI bits. Real CFI/NOP/RAX prelude, remaining saves/restores, local-stack
RAM, compiler/JIT C correctness, actual context-switch/publication, fault and
I-cache bindings remain open. The prior actual-publication return proof is
still needed to transfer pending saved words to a different physical CPU.
No full concrete gap closure or verified real compiler execution is claimed.

Focused Core.X86Store/Core.X86Program/Instances.EBPFOS.FrameGlobal --wfail
PASS on existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full committed-source
job1139 / trial1795305084888312004 on bc6f8d691f PASS: 163 targets,
returncode 0, before push. A concurrent coordination append was retained on
both sides during rebase; source is now 8d309f74db with identical Lean files.
Full confirmation job1140 / trial1795305164611098768 on 8f070a1c0d also PASS,
returncode 0, using the same incremental tree before push. Adds 8 theorems (3 X86Store,
1 X86Program, 4 FrameGlobal), total 161 Lean files / 1561 theorem and lemma
declarations. No project axioms, sorry or third-party libraries; no product
check/gate/refusal, runtime policy/fence, native/guest/census/image/kernel run
or build, paper/design edit, audit or additional lane.

All rows use those focused targets and the full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Store.call_frame_memory_slots` | `Core/X86Store.lean` | Actual original physical body retains both prefix-established saved words on owner CPU. | Initial other-CPU pending-writer isolation, distinct slots and every body writer. |
| `X86Store.call_frame_code` | same | Actual CALL/header buffered stores retain fixed-code protection and original committed memory. | Initial protection and both saved slots outside fixed code. |
| `X86Store.protected_return_image` | same | Initial two-byte epilogue image survives into final DATA view at actual modular PC. | Initial/final buffer protection, covered bytes and committed code equality. |
| `X86Program.frame_return_ready` | `Core/X86Program.lean` | Actual epilogue endpoint derives all CPU readiness with resumed caller annotation. | PRE-return caller image, return word, coverage/Fits/Separated and original Ready. |
| `EBPFOS.FrameGlobal.exit_boundary_empty` | `Instances/EBPFOS/FrameGlobal.lean` | Source EXIT head and old code relation derive empty current native field segment. | Actual source head/relatedness; no EXIT added to field-only sum. |
| `EBPFOS.FrameGlobal.native_return_registers` | same | Real saved-RBP read derives R10 and complete source return register function. | Explicit FOUR R6..R9 saved-bit conditions, still not proved by native save/restore code. |
| `EBPFOS.FrameGlobal.scheduled_return` | same | Original saved-frame EXIT derives caller continuation, whole relatedness/typing/readiness and frame pop. | Named word/image/ABI interfaces plus original source frame and code/return-site binding. |
| `EBPFOS.FrameGlobal.captured_memory_return` | same | Actual prefix/body derives both saved words and final images, then both captured return modes restore same-global caller with exact metadata. | Initial images and physical body/writer/frame/ABI interfaces; recursive controller and real compiler/switch remain open. |

## Proof increment: physical callee saves, body retention and restore LOADs (2026-11-22)

The new general Core.X86Saved module reuses X86Load.Slot, the existing
X86Program instruction sum, run/trace, physical memory and fetched-step proof.
stores/loads only build annotated old STORE/LOAD lists; they introduce no new
interpreter, memory machine, scheduler or product code path. Core root imports
the module, and the existing NativeFrameJIT instance imports it directly.

stores_registers/resolved/read_away/saved prove the actual save-list effects.
Every saved word is established in the original owner's FIFO. Existing pending
owner writes may be arbitrary; only other CPUs initially avoid the save region.
Aliasing save slots are allowed when the saved values agree; the explicit
address/value consistency premise is proof evidence, not a new uniqueness or
admission test. stores_other_protected then retains original other-CPU isolation.
body_saved and body_saved_run retain every established word across arbitrary
original physical TSO finite histories and infinite WithIdle runs. Owner
flushes, all other physical CPU events and real idles are allowed. Every new
writer avoids the saved region. No empty queue, sequential consistency,
fairness, eventual body completion or drain premise is introduced.

loads_view equates the restored DATA view with the OLD X86Load.restore
snapshot interpreter and proves the physical memory machine is unchanged.
The snapshot reader is refreshed from that same physical CPU FIFO; it is not a
second memory or writer. loads_saved derives the old Saved relation from real
forwarded slot reads and resolved base/displacement addresses. loads_resolved
uses actual frame-register preservation; loads_registers reuses the existing
restore_registers theorem for selected and nonselected register effects.
physical_restore combines actual fetched save instructions, arbitrary physical
body and actual fetched restore instructions. Saved values at restore entry
are DERIVED from the saves/body, not a post-body Saved-word premise. Initial
save and pre-restore code images/Fits/Separated and actual slot meaning remain
explicit compiler/frame interfaces. It does not yet derive all those images
from one complete prologue/body/epilogue image.

Unwritten is a predicate on actual field instruction DESTINATIONS: STORE
changes no register, and LOAD may overwrite its real destination. It is not a
desired before/after register equality. next_unwritten and the finite/infinite
interleaved proofs derive register retention from this initial code property.
Remaining code retains the property as instructions retire. Original physical
environment events may interleave individually; these change no local register.
This describes a local context with arbitrary shared-memory concurrency, not
the implementation of a physical context switch or a logical migration.

NativeFrameJIT.call_frame_callee_registers derives the initial R6..R9 bits
from actual CALL and ordinary PUSH/COPY header effects. The new
physical_callee_execution then covers EVERY used-mask using the EXISTING
compact calleeSlots order. Selected registers restore their actual prefix
values from real saved words. For nonselected registers, the actual body
instruction list must avoid those destinations; interleaved_unwritten_execution
derives unchanged bits. A used-mask alone is never promoted to that fact.
The frame register is likewise preserved from actual body destinations.
Original Ready and the same actual body history derive every body fetch and
physical step. The resulting single physical execution contains the fetched
save STORE list, arbitrary field/TSO body trace and fetched restore LOAD list.
ALL four R6..R9 equal their save-entry bits; physical memory is the actual body
endpoint, flags retain body values, the restore PC advances by real byte length,
and nonselected registers retain their body bits. No four desired post-body
register equalities are supplied to this theorem.

Scope is the ordinary incoming-RBP save area. Exact encoded displacements,
aligned cell annotations, alias/value consistency, code images, initial body
Ready, original pending/writer isolation and unused-register destination facts
remain explicit. Real stack allocation and RSP alignment, realigned R12 save
order/base, compiler used-mask discovery/emission, native faults/I-cache and
local-stack RAM representation remain unproved. The generic module supports
other slot lists but this theorem does not claim the full realignment prefix.

The preceding FrameGlobal captured-return wrapper still names its four-register
ABI interface. This increment proves ordinary physical save/body/restore facts
that can discharge it, but has NOT yet connected that restoration to source
EXIT. The source/native body relation must be taken BEFORE native callee LOADs:
source EXIT restores R6..R10 atomically, whereas native LOADs change those bits
before LEAVE/RET. Assuming the old body relation at that native intermediate
state would hide this mismatch. Next join the whole restore/LEAVE/RET fragment
to the original source EXIT and same-global caller continuation, preserving the
actual body's R0..R5 values. No full concrete correspondence gap is closed.

Focused Core.X86Saved/Instances.EBPFOS.NativeFrameJIT --wfail PASS on existing
Lean4.19.0 with ELAN_HOME=/workspaces/elan. Full committed-source
job1141 / trial1795305814054635947 on 0bdd92a650 PASS: 164 targets,
returncode 0, before push. Adds 18 theorems (16 X86Saved, 2 NativeFrameJIT),
total 162 Lean files / 1579 theorem and lemma declarations. No third-party
libraries, project axioms or sorry; no runtime check/gate/refusal/fence, image/
kernel/native/guest/census build or run, paper/design edit, audit or extra lane.

All rows use those focused targets and the full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Saved.stores_registers` | `Core/X86Saved.lean` | Actual old STORE-list semantics preserve every source register. | Register source reads are architectural old STORE effects. |
| `X86Saved.stores_resolved` | same | Initial slot address meanings derive every save instruction's resolved cell. | Actual frame/base/displacement and aligned cell annotation. |
| `X86Saved.stores_read_away` | same | Owner STORE list leaves any other forwarded word unchanged. | Every save cell differs from that word. |
| `X86Saved.stores_saved` | same | Save list establishes every prefix register value in the actual owner FIFO. | Aliasing cells must save equal bits; no empty owner FIFO. |
| `X86Saved.stores_other_protected` | same | Owner saves retain original other-CPU pending-writer isolation. | Initial isolation; arbitrary old owner writes allowed. |
| `X86Saved.loads_view` | same | Physical LOAD-list view equals old snapshot restore over same FIFO bytes, with unchanged physical memory. | Old fault-free LOAD semantics; no separate memory writer. |
| `X86Saved.loads_saved` | same | Real forwarded slot reads derive old byte-level Saved predicate. | Resolved addresses and actual word-read facts from prefix/body proof. |
| `X86Saved.loads_resolved` | same | Restore base stays fixed and every LOAD cell is resolved. | Frame register is not a restored destination; initial slot meaning. |
| `X86Saved.loads_registers` | same | Actual physical LOAD list restores selected targets and frames all other registers. | Real saved reads, slot meanings and nonoverwritten frame register. |
| `X86Saved.body_saved` | same | Every prefix-established word survives arbitrary original finite physical history. | Initial other-CPU isolation and all actual saved-region writers. |
| `X86Saved.body_saved_run` | same | Every saved word survives at every turn of same infinite physical WithIdle run. | Same-start actual run and all-turn writer rely; no liveness. |
| `X86Saved.next_unwritten` | same | Native field instruction retains a register outside its actual destination. | Destination predicate, not post-state bits. |
| `X86Saved.interleaved_unwritten_step` | same | Real instruction/environment step retains register and remaining-code property. | Initial code destination property; local native context. |
| `X86Saved.interleaved_unwritten_execution` | same | Arbitrary finite field/physical interleavings retain unused register. | Initial code property and same actual local-context history. |
| `X86Saved.interleaved_unwritten_run` | same | Every infinite field/physical turn retains unused register. | Same run and initial destination property; no actual context-switch proof. |
| `X86Saved.physical_restore` | same | Fetched STOREs/body/LOADs derive saved words and physical restore effects. | Named images/addresses/writers/frame contract; no Saved-word postcondition premise. |
| `EBPFOS.NativeFrameJIT.call_frame_callee_registers` | `Instances/EBPFOS/NativeFrameJIT.lean` | Actual CALL/header supply original caller R6..R9 bits at save entry. | Ordinary header endpoint; later real stack-allocation prefix remains separate. |
| `EBPFOS.NativeFrameJIT.physical_callee_execution` | same | Every compact used-mask yields one actual save/body/restore execution and all four initial callee-register bits. | Resolved slot meanings/images, actual body Ready/writers and static unused-destination evidence; source EXIT glue remains open. |

## Proof increment: restore LOADs and LEAVE/RET joined to captured source EXIT (2026-11-22)

The ordinary physical save/body/restore proof now joins the original captured
source EXIT and same-global caller continuation. The new concrete theorem
FrameGlobal.captured_saved_return takes source/native relatedness at the BODY
END, BEFORE restore LOADs. It does not assume relatedness at the intermediate
native state after those LOADs. Source EXIT restores saved registers atomically;
the native LOADs and LEAVE/RET together implement that single source boundary.

NativeFrameJIT.callee_source_domain proves every selected native callee register
maps to source R6..R9 for every used-mask. Thus the preceding physical restore
proof frames the actual body R0..R5 values. FrameGlobal.return_registers_callers
proves source returnRegisters is unchanged by intermediate callee-register
restoration when those real R0..R5 bits are retained. Return R0 is the actual
body result, R1..R5 retain their actual caller-clobbered bits, R6..R10 take saved
caller values, and out-of-domain source registers keep old zero padding.

Core.X86Store.physical_execution lifts an actual old physical Step execution
into NativeStep.physical without changing any state, event or instruction.
It is a relation embedding, not a second executor. return_endpoint reconstructs
the original source EXIT/scheduler commit and all-CPU source/native caller
relation from an actually calculated endpoint. It also derives caller Ready
from pre-return images and original fixed code coverage. Its low-level endpoint
register/memory/PC equalities are discharged by captured_saved_return, not
passed as desired post-return simulation or Ready premises in that theorem.

captured_saved_return starts the actual ordinary callee-save sequence at the
old fetched CALL/PUSH/COPY endpoint. The preceding all-mask physical callee
proof derives real fetched save STOREs, the same actual field/TSO body, restore
LOADs, all R6..R9 save-entry bits, frame preservation and nonselected body bits.
call_frame_callee_registers binds those initial four bits to the caller directly
from the real CALL/header effects. The concrete theorem has NO four expected
post-body register equalities as premises. Unused registers are framed from
actual body destinations, not inferred merely from a compiler used-mask.

The complete original physical save/body/restore execution also derives both
header words through call_frame_memory_slots. The actual CALL return word and
PUSH saved-RBP word survive under original pending/writer isolation, including
arbitrary old owner FIFO entries and own flushes. Resolved stack decrements
derive the initial frame pointer, slot adjacency, distinctness and original
caller RSP. No saved-word postcondition, post-restore frame pointer or desired
RSP restoration is supplied. LOADs leave physical memory unchanged.

The two epilogue fetches derive from bytes in PRE-RESTORE physical memory at
the predicted PC (body PC plus actual restore byte length). Actual restore
PC and unchanged physical memory derive the image at its executed endpoint.
No post-restore ReturnFetched premise is used. Caller field images likewise
refer to pre-restore memory at the proved return site; the actual entire
restore/return endpoint feeds old replace_ready. Fixed-region coverage may
include dormant caller bytes independently of current active field lists.

The result includes one fetched native CALL/header/save/body/restore/LEAVE/RET
execution and the actual restore/LEAVE/RET suffix beginning at the related
body state. It derives identical live/fixed source background EXIT steps,
typing, all-CPU SchedulerRelated and GlobalReady, unchanged fixed-code
protection, caller PC/RBP/RSP, saved frame pop/code and exact active/queued/
origin/resident maps. Only the issuing logical thread's continuation is
replaced from the actual saved frame code. No new dispatch, task.localState
increment or one-native-instruction/one-source-observation claim is introduced.

Still explicit: the actual source selector at body end and its original
relatedness/typing/readiness; actual source EXIT head and saved frame/code/
register/return-site binding; original CALL/header images and resolved stack
addresses; save/restore byte images/Fits/Separated and aligned slot meanings;
alias/value consistency, initial callee/header other-CPU pending-writer
isolation, all actual saved-region writers; actual body Ready/history and
initial destination properties for frame/unused registers; pre-restore
epilogue/caller images and fixed code protection/coverage. These are formal
compiler/frame/runtime interfaces, not product checks or newly enforced gates.

Scope is the ordinary incoming-RBP save area and local context with arbitrary
original physical memory concurrency. Real logical migration/native context
switching/publication to a different physical CPU, stack-allocation prefix,
realigned R12 order/base, CFI/NOP/RAX prelude, raw source EXIT-byte binding,
private local-stack RAM, real LLVM/JIT emission/fault/I-cache and a recursive
global CALL/RET controller remain open. The source selector begins at body end;
this theorem alone does not construct the earlier source dispatch/body history.
No complete concrete gap or actual compiler execution is claimed proved.

Focused Core.X86Store/Instances.EBPFOS.NativeFrameJIT/
Instances.EBPFOS.FrameGlobal --wfail PASS on existing Lean4.19.0 with
ELAN_HOME=/workspaces/elan. Full committed-source job1142 /
trial1795306402873536671 on ffadbc074e PASS: 164 targets, returncode 0,
before push. Adds 5 theorems (1 X86Store, 1 NativeFrameJIT,
3 FrameGlobal), total 162 Lean files / 1584 theorem and lemma declarations.
No project axioms, sorry or third-party libraries; no runtime check/gate/refusal/
fence, native/guest/census/image/kernel build or run, paper/design edit, audit
or extra lane. No new case5 semantic-arm argv supplied.

All rows use those focused targets and the full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Store.physical_execution` | `Core/X86Store.lean` | Same original physical execution embeds in NativeStep with exact states/events. | Actual old physical Step history; no executor is added. |
| `EBPFOS.NativeFrameJIT.callee_source_domain` | `Instances/EBPFOS/NativeFrameJIT.lean` | Every selected callee target maps to source R6..R9 for every used-mask. | Existing finite register map and callee order; actual emitted-mask binding remains external. |
| `EBPFOS.FrameGlobal.return_registers_callers` | `Instances/EBPFOS/FrameGlobal.lean` | Source return function retains actual body R0..R5 despite intermediate callee restoration. | Real caller-register frame, discharged by ordinary LOAD effects. |
| `EBPFOS.FrameGlobal.return_endpoint` | same | Actual endpoint reconstructs original source EXIT, whole caller relatedness/typing/readiness and saved code/pop. | Low-level endpoint effects, discharged by concrete captured_saved_return. |
| `EBPFOS.FrameGlobal.captured_saved_return` | same | Actual ordinary CALL/header/save/body/restore/LEAVE/RET joins both captured source EXIT modes and same-global caller, without four-register/post-LOAD-relatedness premises. | Named initial/source/slot/image/writer/body/compiler contracts; realignment, migration, recursive controller and full compiler/hardware binding remain open. |

## Proof increment: captured prologue and constructed concurrent source body (2026-11-22)

FrameGlobal.captured_prologue now starts BEFORE the native CALL and constructs
the source history through CALL/header/callee-save metadata, the actual captured
source CALL and ANY original all-CPU field/TSO/migration body. No already
completed source body state is supplied. The theorem first returns the derived
entry state, then quantifies over every actual body execution from that same
native global endpoint and constructs its source endpoint and trace.

Core.ThreadScheduling.environmentObservation attributes each physical source
environment event to the logical thread currently owning its CPU. The new
environment_step/execution use the ORIGINAL InterleavedCalls environment and
scheduler constructors. They retain EVERY saved context and running owner,
update the same physical shared state and preserve silent flush positions in
the actual execution. The per-visible-event typed-writer premise is explicit.
These are mathematical lifts of memory effects, not new instruction execution
or metadata runtime code. A raw memory history does not claim to implement
register effects of arbitrary native environment instructions.

InterleavedCalls.scheduled_metadata_execution lifts ANY original finite native
physical memory history through the existing finite-cell logical embedding.
Its final source resource is determined exactly: initial contexts/owners and
the actual final shared memory. Original source preservation derives typing,
and the finite native typing statement follows from that same logical state.
captured_metadata_execution supplies identical live/fixed source background
histories and exact active/queued/origin/resident maps. The old one-store and
silent-flush proofs remain valid special cases; no second store pipeline is
introduced.

The actual prologue uses old call_frame_execution followed by the old fetched
X86Program save STORE execution, and its native_memory_execution is the exact
input to that general metadata lift. Original source contexts and code remain
unchanged while those physical stores occur. The selected source CALL then
sets the actual new R10/frame pointer and enters the actual component code.
CALL/header effects and STORE register preservation derive ALL mapped entry
registers from the original caller; no desired post-prologue register relation
or whole-source simulation is a premise. Actual saved source frame registers,
caller code and return PC follow from the original CALL itself.

Native CALL ENTRY and native FIELD BODY addresses are explicitly separate
tables. callSite binds the actual rel32 CALL target to entryAddress; bodySite
binds the actual header-plus-save endpoint to bodyAddress. The source target
can therefore have a nonempty native prologue. No equality between those two
native PCs or zero-length prologue is silently assumed. Function code equals
the compiled field segment plus its declared source continuation. Initial
field-body bytes and fixed-code protection/writer/coverage/Fits/Separated
derive all CPU readiness after the full actual prologue, including other CPUs'
images. The source entry relation is reconstructed from actual memory/register/
code effects and original unique owners.

Core.InterleavedCalls.data_frames and ThreadScheduling.data_frames derive saved
frame preservation from the actual old data/environment steps. The two new
FieldProgram matched_frames proofs combine those facts with actual native/source
TraceMatches, including original source migrations and silent physical flushes.
All logical threads' saved frames remain unchanged through every finite body;
the result does not guess which physical CPU currently owns a frame. The new
scheduler_machine_trace identity recovers the original scheduler history from
the captured body trace for this proof.

The universal body clause of captured_prologue invokes the EXISTING
captured_scheduled_refinement on the DERIVED entry state. It constructs both
full source histories from the original selector, physical prefix/body memory
history, source body TraceMatches, whole relatedness/typing/readiness, native
typing and fixed-code protection/committed-word equality to original memory.
The actual saved caller frame persists on its logical thread through arbitrary
body migrations. Only the original captured CALL advances task.localState once;
body work retains the exact active/queued/origin/resident records. If a CPU
owns that same logical thread and its native remaining field list is empty,
the source code is DERIVED to be the original callee continuation. Choosing an
EXIT continuation therefore derives the source EXIT head at the body endpoint.
No source-body endpoint, saved-frame postcondition or EXIT-head postcondition
is supplied to this universal body clause.

Scope remains the supplied straight-line fetched CALL/PUSH/COPY/STORE prefix,
then arbitrary original concurrent global body. General metadata lifting allows
all physical memory histories, but this concrete prologue does not yet quantify
over arbitrary instruction-level interleavings within its own prefix. Exact
code images, rel32 target and field-body maps, resolved stack/save cells,
function source-code annotation, allocated frame and typed metadata writers,
initial source/native relation/typing/readiness, fixed code coverage and all
body typed/code writer relies remain named compiler/runtime interfaces.
No runtime check, additional writer policy or dispatch gate is installed.

Next join the resulting constructed source body endpoint and preserved frame
to the preceding actual restore/LEAVE/RET theorem, aligning the all-CPU body
projection with its local native execution. That final composition is NOT
claimed here. Full recursive call control, real native migration/publication
of pending stack words, CFI/NOP/RAX and stack-allocation/realignment prefixes,
raw source EXIT bytes, local-stack RAM, actual LLVM/JIT emission, mappings/
faults and I-cache remain open. No complete concrete correspondence gap closes.

Focused Core.InterleavedCalls/Core.ThreadScheduling/Instances.EBPFOS.
InterleavedCalls/Instances.EBPFOS.FieldProgram/Instances.EBPFOS.FrameGlobal
--wfail PASS on existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Full
committed-source job1143 / trial1795307534684606894 on 9e212ebbb4 PASS:
164 targets, returncode 0, before push. Adds 10
theorems (5 Core, 5 instances), total 162 Lean files / 1594 theorem and lemma
declarations. No project axioms, sorry or third-party libraries; no image/
kernel/native/guest/census build or run, paper/design edit, audit or extra lane.
No new case5 semantic-arm argv or measurement rerun.

All rows use those focused targets and the full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `InterleavedCalls.data_frames` | `Core/InterleavedCalls.lean` | Actual source field/environment step retains every saved frame stack. | Original data-labelled step; no CALL/EXIT is included. |
| `ThreadScheduling.data_frames` | `Core/ThreadScheduling.lean` | Data effects retain every logical thread's saved frames. | Actual original scheduler step and logical owner identity. |
| `ThreadScheduling.environment_step` | same | Original physical source-memory event lifts with exact shared state and unchanged contexts/owners. | Actual TSO event and typed-writer rely; not arbitrary native register semantics. |
| `ThreadScheduling.environment_execution` | same | Entire original memory history lifts to exact source environment history. | Every visible writer; original silent flushes retained as execution steps. |
| `ScheduledSelection.scheduler_machine_trace` | `Core/ScheduledSelection.lean` | Captured machine-labelled history projects to the identical scheduler trace. | Existing trace projection; no new observation mechanism. |
| `EBPFOS.InterleavedCalls.scheduled_metadata_execution` | `Instances/EBPFOS/InterleavedCalls.lean` | Actual finite physical prefix determines typed source metadata history and final memory. | Initial source typing/shared binding and every actual typed writer. |
| `EBPFOS.InterleavedCalls.captured_metadata_execution` | same | Both captured modes lift same full metadata history with exact capture records. | Original selector WF plus scheduled metadata inputs. |
| `EBPFOS.FieldProgram.matched_frames_step` | `Instances/EBPFOS/FieldProgram.lean` | Actual matching data/migration step retains logical saved frames. | Original actual source step and native/source EventMatches. |
| `EBPFOS.FieldProgram.matched_frames_execution` | same | Arbitrary matching finite body, including migrations/flushes, retains every logical saved frame. | Actual scheduler history and original TraceMatches. |
| `EBPFOS.FrameGlobal.captured_prologue` | `Instances/EBPFOS/FrameGlobal.lean` | Actual CALL/header/save prefix constructs captured entry; every actual global concurrent body then constructs both full source histories, final relatedness/typing/readiness, preserved frame and derived continuation head. | Named initial/image/slot/typed-writer/code-writer/address contracts; own-prefix interleavings and final native return composition remain open. |

## Proof increment: constructed ordinary captured call roundtrip (2026-11-22)

The new focused FrameRoundTrip.captured_ordinary_roundtrip composes the
preceding captured prologue, constructed concurrent source body and actual
restore/LEAVE/RET into one ordinary call roundtrip starting BEFORE CALL.
It requires no supplied source body endpoint, saved-frame/EXIT-head
postcondition, four callee-register post-values, post-LOAD source relation or
desired returned whole-machine simulation/readiness. The native body endpoint
comes from its actual execution and an empty remaining segment at the called
CPU; this is a finite completed-fragment statement, not a termination claim.

Every CPU may execute original field instructions and TSO environment events
in that body. This corollary uses GlobalStep rather than ScheduledStep, so the
called context does not migrate during the body. It imposes no runtime
scheduling restriction and inserts no fence. The earlier prologue theorem
continues to cover source bodies with arbitrary modeled migrations; the new
memory-only running-map lemmas derive unchanged owners for this ordinary
corollary from its actual source/native matching history.

Core.X86Program.global_project_execution projects that SAME all-CPU body to
the called CPU's existing InterleavedStep: another CPU's field effect becomes
its actual physical environment event in the projection. All other CPUs'
register/control changes are still retained by the global body and its whole
source relation. interleaved_lower_step/execution erase only instruction
annotations, yielding the old native instruction list with identical physical
states and labels. scheduled_global_execution embeds the same GlobalStep
history in the old scheduled relation for captured source construction.
No preferred second execution, native interpreter or context switch is created.

The raw cached context.memory in a Global may be stale after another CPU's
memory event; cpuView refreshes it from the SAME current physical FIFO.
frame_header_view and stores_view prove the actual prologue endpoint is already
current. The new proof-only refresh reuses replaceContext with the same
instructions, registers, PC, flags, physical machine and refreshed DATA view.
refresh_cpuView proves EVERY CPU observation is identical. refresh_context/
ready/code and FieldProgram.refresh_related preserve the actual context view,
all readiness, active code coverage and the whole source relation. This is a
representation update at an existing boundary, not an ISA instruction, memory
operation or publication event. No equality of stale and current raw byte
functions is assumed.

Remaining active-code coverage is also derived. interleaved_code_step proves
retiring a real field instruction leaves only bytes in the original code
window, under the original Fits premise. global_code_step/execution lift that
fact over all CPUs and the entire actual body. Thus initial fixed coverage of
the old contexts and installed callee code implies final active-code coverage;
no desired post-body coverage oracle is passed into the roundtrip theorem.

FieldProgram.matched_running_step/execution derive that a body containing only
actual memory/data events retains the source running map. captured_prologue's
universal body clause now returns this conditional owner fact too. Together
with the previously derived saved frame and continuation, this yields the real
source EXIT head, saved caller registers/code and original source return PC at
the constructed body endpoint. The raw/native local projection then
instantiates captured_saved_return, whose actual STORE/body/LOAD proofs
derive R6..R9 and both header words. R0..R5 retain actual body values.

The result has one identical live/fixed source history from original selector
through typed native metadata, captured CALL, actual all-CPU body and source
EXIT; an actual full NativeStep prefix/body/restore/LEAVE/RET execution ending
at the same returned global context; source/native typing and whole
SchedulerRelated; ALLCPU GlobalReady and fixed-code protection; native caller
PC+5 and original RBP/RSP; source caller PC+1, original saved frame stack and
caller field code/continuation; unchanged logical CPU owners; and exact captured
records. Only CALL advances task.localState once. return_endpoint/
captured_saved_return were strengthened to expose the already-derived source
return PC and running-map preservation, without adding premises.

All compiler/runtime interfaces remain named in the theorem: initial selector
WF and source/native typing/relation/readiness; active task/provider, component
lookup/source-code annotation and allocated frame; actual CALL/header/save
images, resolved stack/slot addresses, alias-value consistency and slot
pending-writer isolation; typed prefix/body writers and fixed-code writers/
coverage; actual global body completion and frame/unused-register destination
facts; pre-restore LOAD/epilogue/caller images/Fits/Separated; all actual
header/callee slot writers; and separate native entry, field-body and return
address tables. Actual images and writers are proof premises, not installed
product checks, refusal rules or readonly policies.

Scope is a straight-line fetched ordinary CALL/header/save prefix, the completed
field/TSO body with all CPU interleavings and fixed called-context CPU, and
ordinary restore/LEAVE/RET. It does not prove arbitrary instruction-level
prefix interleavings, native migration/publication of pending stack words,
recursive native CALL control, CFI/NOP/RAX/stack-allocation/realignment prefixes,
raw source EXIT-byte binding, private local-stack RAM or correctness of actual
LLVM/JIT C/emitted whole images, faults or I-cache. The full five concrete gaps
remain open; this is a composed conditional instruction-fragment refinement.

Focused Core.X86Store/Core.X86Program/Core.X86Saved/Instances.EBPFOS.
FieldProgram/FrameGlobal/FrameRoundTrip --wfail PASS on existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Initial full committed-source job1144 /
trial1795308566018480910 on 1a0fd5a92d PASS: 165 targets, returncode 0.
The explicit returned-owner conclusion was then added and focused tests passed;
final committed-source job1145 / trial1795308697488251555 on 50f9abf7c8
also PASS: 165 targets, returncode 0, before push.
Publication rebase retained both concurrent coordination entries. The canonical
source commits are fae5cb193b and 0b25383848 with identical Lean files; full
job1146 / trial1795308934757192850 on 93a63d7657 PASS, returncode 0,
using the same incremental tree before push.
Adds 17 theorems (13 Core, 4 instances), total
163 Lean files / 1611 theorem and lemma declarations. New source module is
root-imported and in code-map. No project axioms, sorry or third-party library;
no runtime check/gate/refusal/fence, native/guest/census/image/kernel build or
run, paper/design edit, audit or extra lane. No new case5 semantic-arm argv.

All rows use those focused targets and the full Replacement proof build.

| Prefix / theorem | Code | Proved connection | Remaining premise |
|---|---|---|---|
| `X86Store.frame_header_view` | `Core/X86Store.lean` | Actual PUSH/COPY endpoint already has the current physical FIFO byte view. | Existing header semantics; no extra refresh instruction. |
| `X86Saved.stores_view` | `Core/X86Saved.lean` | Actual save STORE list retains a current physical view. | Current initial header view; same actual FIFO. |
| `X86Program.interleaved_lower_step` | `Core/X86Program.lean` | Instruction annotation erasure retains the identical native step/state/event. | Existing InterleavedStep, including its original writer evidence. |
| `X86Program.interleaved_lower_execution` | same | Entire same physical body erases only annotations. | Actual old body execution; no alternative schedule chosen. |
| `X86Program.interleaved_code_step` | same | Retired instruction leaves remaining code in its original byte window. | Original actual step/Ready/Fits; no code-range gate is installed. |
| `X86Program.refresh_cpuView` | same | Every CPU observer is unchanged by refreshing redundant raw context bytes. | Existing physical machine/view semantics. |
| `X86Program.refresh_context` | same | Refreshed context has exact original program/register/PC/flag state and current physical bytes. | Representation update only; not native execution. |
| `X86Program.refresh_ready` | same | All CPU readiness survives observer-preserving refresh. | Actual initial global Ready. |
| `X86Program.refresh_code` | same | Active native code region is unchanged by that refresh. | Same programs/PCs; actual code images remain separately required. |
| `X86Program.global_code_step` | same | Any CPU field step or physical environment step only shrinks active code. | Original Ready and actual GlobalStep. |
| `X86Program.global_code_execution` | same | Final active code coverage derives from original coverage over the entire body. | Actual same body and original Ready. |
| `X86Program.global_project_execution` | same | Same all-CPU body projects to one CPU with real other-CPU memory effects. | Actual GlobalStep history and initial readiness; no context migration. |
| `X86Program.scheduled_global_execution` | same | Same global history embeds in the old scheduled relation with mapped memory labels. | No new migration or native event introduced. |
| `EBPFOS.FieldProgram.refresh_related` | `Instances/EBPFOS/FieldProgram.lean` | Whole source/native relation survives redundant DATA-view refresh. | Original actual body relation; no post-refresh relation oracle. |
| `EBPFOS.FieldProgram.matched_running_step` | same | Actual matched memory/data step preserves logical CPU owners. | Actual source step and old EventMatches. |
| `EBPFOS.FieldProgram.matched_running_execution` | same | Entire matched memory-only body preserves owner map, including silent flushes. | Same actual scheduler/body trace; migrations are outside this corollary. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` | `Instances/EBPFOS/FrameRoundTrip.lean` | From original pre-CALL state, construct both source histories and actual whole native roundtrip, with returned PC/frames/code/registers and whole relatedness/readiness. | Every named image/slot/type/writer/address/compiler contract; fixed called CPU, ordinary completed fragment; full migration/compiler/hardware bridge remains open. |

## Initial-image return fetches (2026-11-22)

`FrameRoundTrip.captured_ordinary_roundtrip` now takes the restore LOAD image,
the two LEAVE/RET bytes and the caller-continuation image in the original
pre-CALL physical machine. It no longer takes any of those images from the
body endpoint. Restore Fits/Separated are stated at the initial body address
plus the encoded field-body length. New explicit coverage premises include
that inactive restore window and the two modular epilogue byte cells in the
same fixed proof region; the initial no-pending-code-writes and actual
prefix/body writer conditions are retained. These are mathematical proof
premises, with no product check or write policy installed.

The new generic `X86Program.global_completed_pc` converts the old exact
position invariant into a 64-bit endpoint PC equation for a completed field
list. It uses the SAME all-CPU GlobalStep execution and initial readiness,
including the original no-wrap Fits contract; no endpoint PC is assumed.
The roundtrip derives its restore PC from this result and its existing body
entry address binding. The constructed source/body theorem already returns
fixed-code protection and committed word equality to the original machine.
Existing protected_image/protected_return_image then derive all three actual
post-body fetches from the initial images. Arbitrary old physical TSO and
other-CPU field interleavings remain in that body.

This removes three endpoint-image interfaces. The CALL/header/save prefix
still uses its existing phase-specific images; raw source CALL/EXIT binding,
real compiler/JIT emission, migration/publication of buffered save words,
local-stack RAM, real prologue extensions and hardware I-cache/fault behavior
remain open. All five full concrete correspondence gaps remain open.

Focused Core.X86Program and Instances.EBPFOS.FrameRoundTrip --wfail PASS
with the existing Lean4.19.0 and ELAN_HOME=/workspaces/elan. The source adds
one theorem and strengthens the existing roundtrip interface: 163 Lean files
and 1612 theorem/lemma declarations. Full committed-source validation is
recorded below before publication. Full committed-source job1147 /
trial1795309590123567211 on 1f13715b31 PASS: 165 targets, returncode 0,
2026-11-22 01:06:30–01:06:37 UTC, using the same incremental build tree.

| Theorem | Code | Proved connection | Test and remaining gap |
|---|---|---|---|
| `X86Program.global_completed_pc` | `Core/X86Program.lean` | Actual completed CPU PC equals its original PC plus original encoded length through the same global interleavings. | Focused Core.X86Program --wfail PASS; original Ready/Fits and actual completion; no native migration in GlobalStep. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` | `Instances/EBPFOS/FrameRoundTrip.lean` | Restore/LEAVE/RET/caller fetches derive from initial physical images, preserved fixed code, and the derived restore PC. All previous whole-roundtrip conclusions retained. | Focused FrameRoundTrip --wfail PASS; initial images, static inactive-window coverage, writer/slot/type/compiler contracts remain explicit; full compiler/native/hardware bridge open. |

## Migrating contexts and published callee saves (2026-11-22)

The actual old ScheduledStep migration permutes control contexts and leaves
physical memory and CPU FIFOs in place. X86Program.contextCPU/destination now
describe where one original context goes along that same event trace. They
are mathematical trace functions, not another scheduler or runtime lookup.
The initial instruction-destination predicate Unwritten and the exact
remaining-code/PC-length invariant both follow that context through arbitrary
field/environment/migration interleavings. Completion derives the final PC
at the transported CPU without a supplied endpoint address.

X86Saved.published_saved/restore derive save words from actual owner stores,
retain the issuing CPU's forwarded values through an arbitrary original
physical body, and use an ACTUAL original owner fence to expose them to every
CPU. The original fence transition entails that the owner FIFO has drained;
the theorem does not add a fence, assume sequential consistency, rename a
FIFO or demand empty queues at entry. All initial other-CPU pending writers
and new region writers remain explicit. Aliased slots are permitted when
their initial saved values agree. Arbitrary protected physical suffixes retain
the published values; real fetched LOADs at the destination restore them.

NativeFrameJIT.scheduled_callee_execution joins those facts for all selected
R6–R9 masks. It starts from actual save instructions installed as the initial
body context, runs the supplied all-CPU scheduled body, the actual original
issuing-CPU fence, and another supplied all-CPU scheduled suffix. Migrations
are permitted in BOTH histories. Its reader is bound to that context's
trace-derived location. RBP and every unused callee register derive from the
initial body destinations, not from desired post-body register values. Saved
register values derive from original slots/publication. The result contains
the actual issuing-CPU STORE execution and destination-CPU LOAD execution,
unchanged final physical memory, the original frame register, all four callee
register values, exact other body register values, flags and restore-end PC.
It does not invent one fixed-CPU native execution across migration.

FieldProgram.matched_context_step/execution identify the same transported
context with its original source logical thread on the actual matched source
history. matched_destination derives the unique physical CPU for that owner.
The existing captured_prologue universal body clause now exposes BOTH the
transported owner's identity and the inverse destination fact for arbitrary
migration bodies. All prior source histories, frame/code, metadata, typing,
readiness and code-protection conclusions remain; no premises were added.
The ordinary roundtrip simply ignores these extra conclusions.

X86Store.call_frame_memory_published_return generalizes the existing header
publication/LEAVE/RET proof to an arbitrary actual physical TSO body. Such a
body can be the scheduled_memory_execution projection, with migrations erased
only because they leave physical memory unchanged. Both saved RBP and return
PC still derive from original CALL/header stores and the SAME actual owner
publication. The original call_frame_published_return keeps its interface as
a corollary through native_memory_execution, rather than retaining a second
implementation.

These are conditional fragment results. The new migrating callee theorem
still names the actual save/restore byte images/Fits/Separated, resolved slot
addresses, initial pending writers, all slot writers, actual original fence,
actual body histories and static instruction destinations. Its restore image
is at the actual pre-LOAD endpoint. It has not yet been composed with the
published header theorem and captured source EXIT to prove a full migrated
roundtrip. Real native context-switch code/ownership representation, concrete
LLVM/JIT emission, realignment/extended prologue, local-stack RAM and hardware
I-cache/fault behavior remain open. The five full concrete gaps remain open.
No runtime check/gate/refusal/publication operation was introduced.

Focused Core.X86Store/X86Program/X86Saved and Instances.EBPFOS.NativeFrameJIT/
FieldProgram/FrameGlobal/FrameRoundTrip --wfail PASS with existing Lean4.19.0,
ELAN_HOME=/workspaces/elan. Adds 14 theorems (10 Core, 4 instances), total
163 Lean files / 1626 theorem+lemma declarations. Full committed-source
validation follows before publication. All rows use the focused targets above
and the complete Replacement build.

Full committed-source job1148 / trial1795310140089624197 on a5a56b4a55
PASS: 165 targets, returncode 0, 2026-11-22 01:15:40–01:15:47 UTC,
using the same incremental tree. Exact request/receipt/worker confirmed
before publication.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Program.destination_label` | `Core/X86Program.lean` | Optional event prefix transports the same control context. | Trace function only; FIFO owners unchanged. |
| `X86Program.destination_append` | same | Context destinations compose over the same concatenated histories. | Actual migration trace; no scheduler implementation claim. |
| `X86Program.scheduled_position_step` | same | Exact remaining-byte/PC invariant follows one actual migrated context step. | Existing Ready/Fits and actual ScheduledStep. |
| `X86Program.scheduled_position` | same | That invariant follows the complete all-CPU migrating history. | Same actual finite history and initial Ready. |
| `X86Program.scheduled_completed_pc` | same | Actual completion at the transported CPU determines its PC from the initial encoded window. | Actual remaining program empty; native context-switch implementation open. |
| `X86Saved.scheduled_unwritten_step` | `Core/X86Saved.lean` | Actual unwritten register follows one context migration or global data/environment step. | Initial instruction-destination predicate and Ready. |
| `X86Saved.scheduled_unwritten_execution` | same | Register and remaining static destination facts persist along the entire same migrating context. | Actual ScheduledStep history; no post-register oracle. |
| `X86Saved.published_saved` | same | Original save stores and actual owner publication expose every saved value to every CPU through the protected suffix. | Named pending/writer relies, actual fence, alias-value consistency. |
| `X86Saved.published_restore` | same | Fetched issuing-CPU saves and arbitrary-destination restores use those derived words. | Actual images/address meanings/frame binding and physical histories. |
| `X86Store.call_frame_memory_published_return` | `Core/X86Store.lean` | Projected migrating physical body and actual publication derive header words for fetched destination LEAVE/RET. | Actual CALL/header slot meanings, writers, fence, destination frame/image. |
| `EBPFOS.FieldProgram.matched_context_step` | `Instances/EBPFOS/FieldProgram.lean` | Matched memory/migration event transports the original source owner. | Actual matching source step. |
| `EBPFOS.FieldProgram.matched_context_execution` | same | The same trace destination holds the original logical thread after all matched steps. | Actual source history and TraceMatches, including silent flushes. |
| `EBPFOS.FieldProgram.matched_destination` | same | The source owner's unique destination equals the native trace destination. | Existing source unique-running invariant and actual matched history. |
| `EBPFOS.NativeFrameJIT.scheduled_callee_execution` | `Instances/EBPFOS/NativeFrameJIT.lean` | Actual migrating body/publication/suffix derives all four callee values and frame at the fetched destination restore. | Named initial slot/image/type-independent destination/writer contracts; full captured migrated EXIT composition open. |
| `EBPFOS.FrameGlobal.captured_prologue` (extended) | `Instances/EBPFOS/FrameGlobal.lean` | Existing captured body now exposes the original owner's route and unique destination, with no new premise. | Original captured prologue/body contracts; real native migration remains external. |

## Complete captured migrating roundtrip fragment (2026-11-22)

FrameRoundTrip.captured_migrating_roundtrip now constructs both captured-mode
source histories from the original pre-CALL selector. The actual issuing CPU
executes fetched CALL/header/callee-save instructions. Two actual all-CPU
ScheduledStep histories, with arbitrary model migrations in either, surround
one ACTUAL original issuing-CPU fence. The trace destination binds the reader
to the transported context; the constructed source body derives its original
logical owner, saved source frame and EXIT head. The destination CPU executes
actual fetched restore LOAD/LEAVE/RET. Physical FIFOs stay with their CPUs.
The theorem does not insert a fence or invent one fixed-CPU native history
across migration.

Both header words and every selected callee word use that SAME actual owner
publication. New Core.X86Store.call_frame_memory_published_slots factors the
existing publication proof into the original CALL/header stores, arbitrary
physical prefix, actual fence and protected suffix. It derives saved RBP and
return-PC values for EVERY reader. call_frame_memory_published_return now
reuses this result without changing its interface. No desired saved values or
post-body callee register values are supplied. The existing scheduled callee
proof derives RBP and unused callee values from initial instruction targets;
selected values derive from original stores/publication. Caller-clobbered
R0–R5, including the actual R0 result, retain the actual body values.

FrameGlobal.captured_migrating_return joins those native effects to one
original source EXIT from whole relatedness BEFORE restoration. It constructs
the returned source state/typing, whole source/native relation and ALL-CPU
readiness at the exact returned global endpoint, and preserves active/queued/
origin/resident records and owners. It takes an explicit body-end source model
as a reusable boundary theorem. The full FrameRoundTrip theorem supplies that
model, original saved frame/code/registers/PC, EXIT head and continuation from
captured_prologue and its actual universal body clause; these are not endpoint
oracles in the full roundtrip.

New X86Program.scheduled_code_step/execution derive remaining active-code
coverage from the initial code union through fields, environment events and
context migration. Existing scheduled_completed_pc derives the actual restore
start from original body PC plus original encoded length at the transported
CPU. Fixed-code committed equality/protection then transfers the initial
restore/caller images to the destination CPU and the two initial epilogue
bytes to the actual return boundary. The full roundtrip takes NO body-end
restore, epilogue or caller image, supplied end PC or final active-code cover.
Initial body/restore/caller windows, the two modular epilogue bytes and their
static coverage/Fits/Separated contracts remain explicit. The initial epilogue
image is stated in the reader's initial DATA view; initial code protection
excludes pending code writers on every CPU.

The full result includes identical live/fixed source histories; the exact
issuing-CPU native prefix and destination-CPU native suffix; one physical TSO
history containing that prefix, the SAME projected scheduled bodies, the SAME
owner fence, and the suffix; whole returned typing/relatedness/ALL-CPU Ready/
code protection; native original caller PC+5, RBP and RSP; source original
caller PC+1, frames, code and continuation; exact capture records with only
CALL advancing task.localState once; and the original logical thread at the
derived destination CPU. Other CPUs retain their actual body contexts.

Remaining premises are individually named: initial source/native relation,
typing/Ready/selector invariants; capture/provider/component/source-code and
entry/body/return-address bindings; live resolved frame/callee slots,
initial other-CPU pending writers and alias-value consistency; fetched
CALL/header/save images, static initial body/restore/caller/epilogue images
and code coverage/Fits/Separated; typed/code/slot writers; actual completed
scheduled histories and actual original owner fence; static frame/unused
instruction destinations; and the trace-derived reader binding. Prefix and
suffix are the ordinary straight-line fetched frame fragments. Native context
migration still uses the existing abstract context permutation, not a proved
real context-switch routine. No recursive native call controller, rule-update
steps inside this field body, raw source CALL/EXIT binding, full CFI/NOP/RAX/
allocation/realignment prefix, local-stack RAM, actual LLVM/JIT emission,
fault or I-cache correctness is claimed. The five full concrete gaps remain
open. No runtime check/gate/refusal or publication event was added.

Focused Core.X86Store/Core.X86Program/Instances.EBPFOS.FrameGlobal/
FrameRoundTrip --wfail PASS with existing Lean4.19.0, ELAN_HOME=/workspaces/elan.
Adds five theorems (three Core, two instances), total 163 Lean files /
1631 theorem+lemma declarations. Full committed-source proof validation is
recorded below before publication. All rows use these focused targets and the
complete Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Store.call_frame_memory_published_slots` | `Core/X86Store.lean` | Actual CALL/header writes and the same original owner publication derive both saved header values for every CPU after the protected suffix. | Actual physical histories/fence, initial pending/writer relies and distinct resolved slots; no native migration routine proved. |
| `X86Program.scheduled_code_step` | `Core/X86Program.lean` | One actual field/environment/migration step retains only original active code. | Existing Ready/Fits and actual ScheduledStep. |
| `X86Program.scheduled_code_execution` | same | Final active code coverage follows from initial coverage through the same migrating history. | Actual original all-CPU scheduled history; no endpoint coverage oracle. |
| `EBPFOS.FrameGlobal.captured_migrating_return` | `Instances/EBPFOS/FrameGlobal.lean` | Actual cross-CPU save/body/publication/restore/LEAVE/RET effects refine one captured source EXIT from pre-LOAD relatedness. | Explicit body-end source boundary, fetched images, slot/type/writer/trace contracts; actual native context-switch implementation external. |
| `EBPFOS.FrameRoundTrip.captured_migrating_roundtrip` | `Instances/EBPFOS/FrameRoundTrip.lean` | From original pre-CALL selector, constructs both whole source histories and exact native prefix/physical history/destination suffix, returned global relation/readiness and captures. | Individually named initial images/coverage/slot/type/writer/address/compiler and actual body/fence contracts; ordinary completed fragment, not full five-gap closure. |

Full committed-source job1149 / trial1795310773533819168 on 5b53b30f68
PASS: 165 targets, returncode 0, 2026-11-22 01:26:13–01:26:20 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

## Raw source CALL/EXIT bound to migrating roundtrip (2026-11-22)

The existing captured_migrating_roundtrip now requires an actual raw source
byte memory, byte base, 32-bit pseudo-CALL immediate, initial CALL image and
resolved signed target, and an EXIT image at base + 8 * (target + field-body
length). It retains the original initial abstract source-head/component/body
binding premises. Raw CALL uses opcode 0x85 with source 1; raw EXIT uses the
canonical 0x95 instruction. Their eight-byte images pass through the original
Scalar.instructionAt/fetched_instruction codec and original callTick/exitTick
semantics. No new interpreter, decoder or product check is introduced.

Source PC is an instruction index; sourceBase + 8 * PC is its byte address.
Neither equals the native byte PC or its separate entry/body/return tables.
FieldProgram.matched_position_step/execution derives every original logical
thread's source PC + remaining abstract code length along the SAME actual
matched data/environment/migration history, including silent flushes. The
captured prologue constructs source entry at the resolved target. Its
universal body clause now returns the separate live/fixed body executions and
that position invariant. Reaching the already-derived EXIT-only continuation
therefore gives source EXIT PC = target + calleeProgram.length. No supplied
body-end source PC or independently chosen EXIT address is used.

Core.ThreadScheduling.commit_native proves the current CPU's ABI projection
of a committed source state is exactly the original interleaved successor.
TypedCalls.fetched_exit_executes and InterleavedCalls.fetched_call_transition/
fetched_exit_transition connect actual fetched instructions to the original
ABI transitions. fetched_thread_exit derives the ABI result of an ACTUAL
source scheduler EXIT directly; it assumes no desired returned registers.
captured_prologue now also returns a universally quantified raw CALL bridge,
without new premises on that generic theorem. The CALL ABI source machine
includes the already-executed original native metadata writes, at the same
unchanged original source PC. Its successor is the exact constructed source
entry, not a separately selected state.

The full migrating roundtrip instantiates that CALL bridge with its required
raw image/target. It instantiates fetched_thread_exit on the exact constructed
captured EXIT action and transfers the static EXIT image to its DERIVED source
PC. In addition to all prior native/global/capture conclusions, it returns
concrete source entry and pre-EXIT states, their live/fixed prefix and body
executions, actual live/fixed EXIT actions to the SAME returned source state,
the exact whole source-trace decomposition, TraceMatches to the SAME native
scheduled bodies/publication, the derived source EXIT PC, and decoded raw
CALL/EXIT ABI effects on those actual source states. The ordinary roundtrip
keeps its existing interface and ignores the generic prologue's extra facts.

Scope remains explicit. Actual raw field-body instructions have not yet been
bound to all annotated field steps; abstract code-head/component/body bindings
remain premises. Image/byte-base/target relationships are named artifact
interfaces, not proof that actual LLVM emits them. Concrete compiler/JIT
emission and relocation, real native context-switch code, extended native
prologue/private-stack RAM, faults and I-cache correctness remain open. This
adds two byte-bound source boundaries to the existing conditional ordinary
frame/migrating body fragment; it does not close the five full concrete gaps.
No runtime check/gate/refusal, image/native/guest/census/kernel build/run,
design/paper edit, audit or extra lane was added.

Focused Core.ThreadScheduling and Instances.EBPFOS.TypedCalls/
InterleavedCalls/FieldProgram/FrameGlobal/FrameRoundTrip --wfail PASS with
existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Adds seven theorems (one Core,
six instances), total 163 Lean files / 1638 theorem+lemma declarations.
Full committed-source validation follows before publication. All rows use
these focused targets and the complete Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `ThreadScheduling.commit_native` | `Core/ThreadScheduling.lean` | Committing the actual current source CPU successor retains exactly its ABI state projection. | Existing source commit/view definitions; real native context switch external. |
| `EBPFOS.TypedCalls.fetched_exit_executes` | `Instances/EBPFOS/TypedCalls.lean` | Actual canonical EXIT bytes decode to the original leave semantics. | Named raw image and byte address; no emitted-image existence claim. |
| `EBPFOS.InterleavedCalls.fetched_call_transition` | `Instances/EBPFOS/InterleavedCalls.lean` | Actual pseudo-CALL bytes with signed resolved target drive the same interleaved CALL/ABI entry. | Initial abstract head, component lookup, allocation, encoded width/target and image remain explicit. |
| `EBPFOS.InterleavedCalls.fetched_exit_transition` | same | Fetched EXIT bytes drive the original interleaved return and ABI leave on the same frame. | Actual EXIT head/frame and byte image. |
| `EBPFOS.InterleavedCalls.fetched_thread_exit` | same | The actual source scheduler EXIT successor equals the fetched instruction's ABI effect. | Actual source action and fetched bytes at base + 8 * actual source PC. |
| `EBPFOS.FieldProgram.matched_position_step` | `Instances/EBPFOS/FieldProgram.lean` | Every logical thread retains PC + remaining length through one matched memory or migration event. | Actual source step/EventMatches; field-body raw byte binding remains separate. |
| `EBPFOS.FieldProgram.matched_position_execution` | same | Same position invariant over the entire matched source/native history, including silent flushes. | Same actual source execution and TraceMatches. |
| `EBPFOS.FrameGlobal.captured_prologue` (extended) | `Instances/EBPFOS/FrameGlobal.lean` | Exposes the decoded CALL bridge, actual source body segments and source position invariant. | No new premises; raw image/width/target supplied only when instantiating its CALL bridge. |
| `EBPFOS.FrameRoundTrip.captured_migrating_roundtrip` (extended) | `Instances/EBPFOS/FrameRoundTrip.lean` | Required raw CALL/EXIT images bind exact constructed source boundaries, derived EXIT PC, trace decomposition and actual matched body segments to the prior complete native fragment. | Named raw boundary images/target and all prior slot/type/image/writer/fence/compiler interfaces; raw body and concrete compiler/native/hardware bridge open. |

Full committed-source job1150 / trial1795311517260730373 on b77b040cd6
PASS: 165 targets, returncode 0, 2026-11-22 01:38:37–01:38:44 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

## Byte-bound field body in the captured migrating roundtrip (2026-11-22)

The repository already had FieldJIT.ByteStep: a proof annotation over the
original physical field/TSO/migration model, using Scalar.instructionAt at a
byte cursor in ONE immutable source artifact. The roundtrip now REUSES this
relation for both actual bodies surrounding the original owner fence. No new
executor, parser, verifier or alternate pipeline was introduced. The same
sourceMemory supplies the CALL, body instructions and EXIT. Explicit initial
cursors are sourceBase + 8 * each source entry PC; the called CPU starts at
the selected function's source target and every other CPU retains its source
PC. The prologue now derives that entry-PC map without new premises.

ByteStep's original load/store certificates name the instruction actually
read at the current cursor, the source register operands and displacement,
resolved aligned word address, authority/types, and the original field
certificate. Existing FieldJIT erasure derives the same ScheduledStep, native
effective address and typed store writer. The old standalone bodyWriters
premise was removed from captured_migrating_roundtrip: it follows from the
supplied byte-bound histories and their original environment relies. Fixed
code/header/callee-slot writer conditions and original native image contracts
remain explicit. The SAME actual original owner fence is embedded as the
existing ByteStep environment step; it does not write a field or move a cursor.

New generic X86Program.contextCPU_twice/destination_reverse establish the
inverse of the actual context route. FieldJIT.byte_context_extent lifts the
old byte_extent over a finite history for the original transported context:
cursor + 8 * remaining field count equals its original value. The new
byte_execution_positions combines that exact history, the SAME matched source
execution, original/final whole relatedness and INITIAL cursor binding. It
derives final Positioned for EVERY CPU using source owner/position invariants
and related code lengths. No final cursor/PC equality is assumed. This lemma
applies to any such finite prefix too; it does not postulate independently
chosen source states or an unrelated schedule. The prior positionCPU name
now aliases the generic context route, removing the duplicate definition.

captured_migrating_roundtrip instantiates those lemmas on its ACTUAL complete
byte-bound body and its already-constructed source body segment. In addition
to the old exact native/source traces, returned global relation/readiness,
capture records and fetched CALL/EXIT effects, it returns all-CPU final
Positioned and target-reader cursor = sourceBase + 8 * (source target + callee
field count). Thus the body's final cursor is the SAME derived source EXIT
location used by the boundary proof. Initial source entry positions and the
byte-indexed field certificates are explicit inputs; no post-body source PC,
frame, register, image or cursor oracle is introduced.

The concrete byte certificate fragment remains the EXISTING one: aligned
64-bit LDX/STX with nonnegative Nat displacement <32768, canonical raw 0x79/
0x7b fields and the old no-wrap extent/type/authority evidence. The generic
JIT displacement encoder still proves all signed-16-bit encodings, but that
fact does not widen these positive-only raw field certificates. Negative
offsets and other raw instruction forms are outside this roundtrip's new
byte-bound body interface; the general native/scheduled models and generic
captured_migrating_return remain available unchanged. No production rule or
admission was tightened. Raw artifact/annotation/initial-image premises are
not a proof of actual verifier acceptance, LLVM/JIT emission or relocation.
Real context-switch implementation, extended frame prefixes/private stack
RAM, faults and I-cache remain open. The five full concrete gaps remain open.

Focused Core.X86Program and Instances.EBPFOS.FieldJIT/FrameGlobal/
FrameRoundTrip --wfail PASS with existing Lean4.19.0, ELAN_HOME=/workspaces/elan.
Adds four theorems (two Core, two instances), total 163 Lean files /
1642 theorem+lemma declarations. Full committed-source validation follows
before publication. All rows use these focused targets and the complete
Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Program.contextCPU_twice` | `Core/X86Program.lean` | Each original event's context permutation is involutive. | Trace math only; physical CPU FIFOs stay fixed. |
| `X86Program.destination_reverse` | same | Reversing the same event list inverts the original context route. | Actual trace permutation, not real context-switch assembly. |
| `EBPFOS.FieldJIT.byte_context_extent` | `Instances/EBPFOS/FieldJIT.lean` | Actual finite byte-bound body retains cursor + eight times remaining fields on the transported original context. | Existing ByteStep certificates and actual same history. |
| `EBPFOS.FieldJIT.byte_execution_positions` | same | Same matched source and byte histories derive all-CPU terminal cursor = origin + eight times actual logical source PC. | Initial Positioned and original/final whole relatedness; actual source trace matches. |
| `EBPFOS.FrameGlobal.captured_prologue` (extended) | `Instances/EBPFOS/FrameGlobal.lean` | Derives the called source entry PC and every other CPU's retained source PC. | No new premises; existing unique source owners and actual captured CALL. |
| `EBPFOS.FrameRoundTrip.captured_migrating_roundtrip` (extended) | `Instances/EBPFOS/FrameRoundTrip.lean` | Reuses byte-bound field bodies in the same raw image as CALL/EXIT, derives store writers and final all-CPU positions, and ties the final cursor to the actual derived EXIT. | Explicit initial cursor/image/certificate/address/type/code/slot/fence interfaces; positive aligned-64 field fragment, concrete compiler/native/hardware bridge open. |

Full committed-source job1151 / trial1795312144644542117 on 6116837fad
PASS: 165 targets, returncode 0, 2026-11-22 01:49:05–01:49:11 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

## Signed-16-bit raw field body, including negative offsets (2026-11-22)

The existing aligned-64 field fragment now covers the full bpf_insn.off range
[-32768,32767]. The old Signed-16 JIT displacement theorem alone was not used
to claim raw negative-offset correspondence. New proof-only SignedLoadCertificate/
SignedStoreCertificate bind canonical raw 0x79/0x7b operands, offset.toInt,
the original 64-bit modular base-plus-signExtend address, and the ORIGINAL
typed-field certificate. The existing finite cell supplies word alignment and
extent via NativeCells.address_aligned. These contracts do not infer pointer
provenance, target lifetime, verifier acceptance, mapped memory or compiler
output from raw bits. No production check or code path was introduced.

signed_load_encodable/signed_store_encodable prove that every BitVec16 offset
and finite BPF register operand fits the original bpfel codec, including the
negative endpoints. FieldJIT.load16/store16 are instruction annotations over
the OLD FieldProgram.Instruction and OLD displacement/operand encoder.
The old Nat load/store helpers specialize those annotations. load16_bytes/
store16_bytes bind their native bytes to the original emittedBytes spelling.
certified_load16_resolved/certified_store16_resolved derive the actual native
effective address from the source certificate and displacement_value, with
no post-address assumption. Global-step and store-writer results then use the
original GlobalStep and typed-store theorem. Source arithmetic is modular
Word64 arithmetic, matching the existing native model; the field still has
the explicitly certified finite aligned address and authority/type evidence.

The original positive certificates and all their public theorem statements
remain available. load_certificate16/store_certificate16 prove they imply
the new signed contracts using their ORIGINAL no-wrap bounds. Old positive
address/global-step/writer helpers now delegate to the common signed proof.
CertifiedStep and ByteStep each still have ONE load and ONE store constructor,
now load16/store16 over BitVec16. Their old .load/.store creation names are
thin specialization theorems with the prior positive arguments. Thus positive
and negative cases share one physical consume/advance implementation and one
erasure path; no separate signed execution model was added.

load16_fetched/store16_fetched derive the canonical actual source bytes from
the signed certificate on Scalar.instructionAt at the SAME actual cursor.
Existing byte erasure, typed writers, cursor extent/positions, finite/infinite
captured refinements and captured_migrating_roundtrip all build for that
widened relation. The roundtrip's premises and results are unchanged, while
its byte-bound body now admits signed negative offsets. The SAME source
artifact, actual original owner publication, source/history matching, exact
native prefix/destination suffix, returned global relation/readiness and
capture records remain. No independent body-writer/address/post-register
oracle was added.

Scope remains aligned 64-bit word fields. This does not establish private
local-stack RAM correspondence merely because a negative displacement is now
supported. Actual verifier-to-certificate extraction, LLVM/JIT C emission and
relocations, real context-switch code, extended frame prefixes, faults and
I-cache remain external obligations. Initial artifact/annotation/image,
authority/type/live-target, code/slot writer and actual original-fence premises
remain explicit. The five full concrete gaps remain open; these certificates
are proof inputs, never new gates or runtime pointer checks.

Focused Instances.EBPFOS.TypedFields/FieldJIT/FrameGlobal/FrameRoundTrip
--wfail PASS with existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Adds 17
instance theorems (including four compatibility creation adapters), total
163 Lean files / 1659 theorem+lemma declarations. Full committed-source
validation follows before publication. All rows use these focused targets and
the complete Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `EBPFOS.TypedFields.signed_load_encodable` | `Instances/EBPFOS/TypedFields.lean` | Every signed16 LOAD offset with finite BPF operands fits the original raw codec. | Codec width property; actual source bytes still required. |
| `EBPFOS.TypedFields.signed_store_encodable` | same | Same for every signed16 STORE offset. | No verifier or compiler acceptance inferred. |
| `EBPFOS.FieldJIT.load16_bytes` | `Instances/EBPFOS/FieldJIT.lean` | Signed LOAD annotation emits the original JIT-fragment bytes. | Transcribed encoder/image binding; actual JIT C correspondence external. |
| `EBPFOS.FieldJIT.store16_bytes` | same | Signed STORE annotation emits the original JIT-fragment bytes. | Same emitted-image obligation. |
| `EBPFOS.FieldJIT.load_certificate16` | same | Original positive LOAD certificate specializes the signed contract. | Original positive no-wrap/address/type evidence retained. |
| `EBPFOS.FieldJIT.store_certificate16` | same | Original positive STORE certificate specializes the signed contract. | Original authority/type/value evidence retained. |
| `EBPFOS.FieldJIT.certified_load16_resolved` | same | Signed source base/displacement binds the actual native LOAD address. | Raw signed certificate, original register map and finite cell meaning. |
| `EBPFOS.FieldJIT.certified_store16_resolved` | same | Same for the actual native STORE address. | No desired native address provided separately. |
| `EBPFOS.FieldJIT.load16_global_step` | same | Signed raw LOAD certificate constructs the original global field step. | Head/annotation and original Ready/native image supplied by caller. |
| `EBPFOS.FieldJIT.store16_global_step` | same | Signed raw STORE certificate constructs the original global field step. | Original active-code writer rely remains explicit. |
| `EBPFOS.FieldJIT.store16_written_typed` | same | Original field/source register types derive the actual signed STORE's typed writer. | Genuine source certificate and register liveness/types, not a tier label. |
| `EBPFOS.FieldJIT.CertifiedStep.load` | same | Prior positive creation API specializes the common signed LOAD step. | Compatibility adapter, not a second implementation. |
| `EBPFOS.FieldJIT.CertifiedStep.store` | same | Prior positive creation API specializes the common signed STORE step. | Same original code/type conditions. |
| `EBPFOS.FieldJIT.load16_fetched` | same | Certificate on the actual decoded cursor instruction derives signed raw LOAD bytes. | Same immutable source image/cursor/certificate. |
| `EBPFOS.FieldJIT.store16_fetched` | same | Same for signed raw STORE bytes. | No independent raw instruction substituted. |
| `EBPFOS.FieldJIT.ByteStep.load` | same | Prior positive byte-step API enters the same signed LOAD relation. | Old source image/address/type evidence preserved. |
| `EBPFOS.FieldJIT.ByteStep.store` | same | Prior positive byte-step API enters the same signed STORE relation. | Original register/code/type relies preserved. |

Full committed-source job1152 / trial1795312851301798730 on 0eaa4d7597
PASS: 165 targets, returncode 0, 2026-11-22 02:00:51–02:00:52 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

## One finite initial source image and bounded field fetches (2026-11-22)

captured_migrating_roundtrip now takes ONE Scalar.Program and initial
Scalar.Image sourceMemory sourceBase sourceProgram, instead of independent
CALL/EXIT Fetched premises. The actual CALL/EXIT source records are named by
getElem? layout facts at the original caller instruction index and the already
derived source target + callee field count. Scalar.image_fetched_index derives
their exact eight bytes from the original image codec; image_decoded_index
also derives the actual instructionAt result for encodable records. Existing
source boundary effects are instantiated with those derived fetches. The
separate CALL immediate-width premise was removed too: it follows from the
valid program records and the actual indexed CALL record.

The finite source program/image, record validity, source-relative CALL target
and indexed boundary layout are explicit artifact interfaces. They do not
establish LLVM/JIT C correctness or ELF extraction/loading identity. No hash,
identity gate, parser, validator or runtime check was introduced. The original
sourceMemory is still the ONE immutable artifact used by every ByteStep body
instruction, the actual CALL and the actual EXIT.

Initial all-CPU field-window coverage is now explicit: each initial source
entry instruction index plus that CPU's installed remaining field count lies
inside sourceProgram.length. The called CPU uses the selected callee target
and field count; other CPUs use their original source PCs and native remaining
field counts. FieldJIT.ImageWindow records a byte cursor = base + 8 * index
and index + remaining count ≤ finite program length. It is proof-only range
evidence, with no test inserted into a step. advance_image_window,
image_window_step and image_window_execution derive its preservation under
the OLD consume/advance, environment and context migration effects. No terminal
or per-step cursor-range predicate is assumed.

image_window_instruction then proves that any remaining field head in such a
state has an IN-BOUNDS program index, the actual indexed record, its original
eight-byte fetch, and instructionAt equal to that record. The record validity
premise matters: Scalar.Instruction uses Nat/Int fields, while the encoded
image uses fixed-width fields. Source code annotation/certificate evidence is
still supplied by the original byte-bound relation; opcode layout alone does
not prove types, lifetime, authority or execution of an actual compiler.

The full roundtrip preserves all previous native/source/capture/owner/position
results and now returns final body ImageWindow plus indexed fetch evidence
for EVERY reachable finite field prefix from the same initial installed body.
This property uses the same actual byte-step relation and source artifact,
not a separately selected execution. It applies only when a field head remains;
no fetch past the image is inferred from a one-past end cursor. The source EXIT
is separately present by its indexed layout fact. The final caller field
continuation's future raw execution and other instruction forms are not added
to the theorem by this body-window result.

All signed16 aligned64 field certificates, native images/code coverage, source
annotations, live/type/authority facts, code/header/callee-slot writer relies,
actual scheduled body histories and SAME original owner publication remain
explicit. Native header/save fetch images are still phase-specific. Real
verifier/LLVM/JIT/relocation/context-switch/private-stack/fault/I-cache bridges
remain open, as do the five full concrete gaps. No image/kernel/native/guest/
census build/run, product check/gate/refusal, paper/design edit or audit.

Focused Instances.EBPFOS.Scalar/FieldJIT/FrameRoundTrip --wfail PASS with
existing Lean4.19.0, ELAN_HOME=/workspaces/elan. Adds six instance theorems,
total 163 Lean files / 1665 theorem+lemma declarations. Full committed-source
validation follows before publication. All rows use these focused targets and
the complete Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `EBPFOS.Scalar.image_fetched_index` | `Instances/EBPFOS/Scalar.lean` | The original finite program image supplies the actual eight bytes at any indexed record. | Initial actual image and record lookup; no extraction/compiler proof. |
| `EBPFOS.Scalar.image_decoded_index` | same | The original decoder returns that exact source record. | The same image/lookup and Encodable record. |
| `EBPFOS.FieldJIT.advance_image_window` | `Instances/EBPFOS/FieldJIT.lean` | One original field retirement preserves initial finite source-image coverage. | Actual initial head/window; proof-only cursor bookkeeping. |
| `EBPFOS.FieldJIT.image_window_step` | same | Field/environment/migration steps preserve that window on every CPU. | The existing ByteStep and initial coverage; no new step premise. |
| `EBPFOS.FieldJIT.image_window_execution` | same | The same finite history retains image coverage at its endpoint and any reachable prefix. | Actual byte-bound history and initial window only. |
| `EBPFOS.FieldJIT.image_window_instruction` | same | Remaining field head has an in-image indexed record, real fetch and exact decoder result. | Initial image, valid records, derived window and nonempty remaining fields. |
| `EBPFOS.FrameRoundTrip.captured_migrating_roundtrip` (extended) | `Instances/EBPFOS/FrameRoundTrip.lean` | One source image derives CALL/EXIT fetches and immediate width; every reachable body prefix has bounded indexed source fetches, with all prior roundtrip results retained. | Named finite image/record/layout/initial field-window interfaces and old certificate/native/TSO/fence assumptions; concrete compiler/hardware bridges open. |

Full committed-source job1153 / trial1795313472027397112 on c900791b5a
PASS: 165 targets, returncode 0, 2026-11-22 02:11:12–02:11:17 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### Initial native prefix images (2026-11-22)

Both `FrameRoundTrip.captured_ordinary_roundtrip` and
`captured_migrating_roundtrip` now take header bytes at the selected native
entry and save bytes at entry+4 from the original pre-CALL physical memory.
The former post-CALL header image and post-header save image inputs are
removed. Save Fits/Separated are stated at that initial known site. Initial
header/save coverage in the existing fixed-code region is explicit.

`FrameGlobal.prologue_initial_images` derives that the return-address and
saved-RBP cells lie outside this region from their actual membership in the
existing prologueTrace and its writer rely. The original physical CALL store
preserves protection and committed bytes. `X86Store.call_frame_code` does the
same for CALL/PUSH together, without requiring instruction-fetch evidence.
`protected_header_image` transfers the initial four header bytes;
`X86Program.protected_image` transfers the initial save program. The actual
CALL displacement binding and header effects derive both phase PCs, so these
images are passed to the original fetched native prefix proofs without a
circular premise. Both whole-roundtrip conclusions are retained.

This is a conditional instruction-fragment proof over the original physical
FIFO DATA view. Initial actual images, finite code coverage, header/save
separation, resolved stack/callee slots, source records/certificates, all old
type/authority/code/slot writer relies and the original owner publication
remain named contracts. It proves no instruction-cache/hardware identity,
ELF extraction/loading, verifier C certificate production, LLVM/JIT C emission
or real context-switch implementation. All five full concrete gaps remain
open. No runtime check, gate, refusal, new executor, inserted fence, native/
kernel/image/guest/census run, paper/design edit or audit was added.

Focused `Core.X86Store`, `Instances.EBPFOS.FrameGlobal` and
`Instances.EBPFOS.FrameRoundTrip` --wfail PASS in the one existing Lean4.19
tree, ELAN_HOME=/workspaces/elan (103 targets). Adds two theorems, one Core and
one instance: 163 Lean files / 1667 theorem+lemma declarations. Full
committed-source validation follows before publication. The rows below use
these focused targets and the complete Replacement build.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Store.protected_header_image` | `Core/X86Store.lean` | Fixed-code protection and equal committed region bytes preserve all four fetched header bytes across physical states. | Initial header image, coverage, original FIFO protection and byte view; I-cache bridge remains open. |
| `EBPFOS.FrameGlobal.prologue_initial_images` | `Instances/EBPFOS/FrameGlobal.lean` | Initial header/save images yield post-CALL header and post-header save images, Fits and Separated at the derived phase PCs. | Initial images/sites/coverage/Fits/Separated, original prefix writer rely and fixed-code protection. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` (extended) | `Instances/EBPFOS/FrameRoundTrip.lean` | Initial native prefix images replace phase-specific image inputs in the complete ordinary roundtrip. | Previous source/native/slot/type/writer/owner-fence contracts; concrete compiler/native/hardware bridge open. |
| `EBPFOS.FrameRoundTrip.captured_migrating_roundtrip` (extended) | same | The same derived prefix fetches compose with actual all-CPU/migration body histories and destination return. | Same finite fragment and all explicitly named original contracts; real context-switch implementation remains open. |

Full committed-source job1154 / trial1795313977717661996 on cb0c382498
PASS: 165 targets, returncode 0, 2026-11-22 02:19:38–02:19:45 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### Prefix separation from existing code coverage and writers (2026-11-22)

Both whole FrameRoundTrip theorems now remove the independent headerSeparate
and initialSaveSeparate inputs. The strengthened prologue_initial_images
derives header separation as well as the same phase images, save Fits and
save separation. Every old source/native/physical/capture/owner/position
conclusion remains unchanged. Initial coverage, images and Fits, resolved
stack/field slots and the original writer/type/publication contracts remain
explicit; this removes duplicate proof assumptions rather than adding a
runtime exclusion rule.

Header byte coverage and the already derived saved-RBP writer exclusion
imply HeaderSeparate: a byte inside the saved word would give the same finite
cell in the protected region. Generic separated_of_code_region treats every
STORE in the native program together. Any overlap of its word and the code
window would give a covered code byte in that store cell. A program containing
a STORE has positive encoded length by the existing byte_length theorem;
this fact handles the otherwise empty-window case. No additional Fits or
address/no-wrap premise is introduced by this separation theorem.

trace_store_event supplies the actual value and occurrence of each program
STORE in the original deterministic physical trace, without assuming fetched
execution. The prologue's existing code-writer rely then supplies exclusion
for all save STORE cells. Header/save separation and both fetched images are
therefore derived before the original fetched native prefix is constructed.

The proof covers the same finite instruction fragment and original FIFO DATA
view. It does not discharge verifier C certificates, compiler/JIT C emission,
ELF/loading identity, real context switching, private-stack or fault/I-cache
correspondence. All five full concrete gaps remain open. No runtime check,
gate, refusal, inserted fence, new executor, image/kernel/native/guest/census
build/run, design/paper edit or audit is part of this increment.

Adds three Core theorems: 163 Lean files / 1670 theorem+lemma declarations.
Focused Core.X86Store/Core.X86Program and Instances.EBPFOS.FrameGlobal/
FrameRoundTrip --wfail PASS,103 targets, existing Lean4.19 tree and
ELAN_HOME=/workspaces/elan. The rows below use these focused targets plus
the complete Replacement build. Committed-source full validation follows
before push.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Store.header_separate_of_code_region` | `Core/X86Store.lean` | Four-byte header coverage and exclusion of the saved word derive byte separation. | Original region coverage and writer exclusion; no cache/hardware bridge. |
| `X86Program.trace_store_event` | `Core/X86Program.lean` | Every annotated STORE occurs with its actual value in the same deterministic physical trace. | The existing finite program and initial state; fetch/execution is proved separately. |
| `X86Program.separated_of_code_region` | same | Whole-code coverage and exclusion of every program STORE cell imply static byte-window separation. | Original coverage and store writer exclusion; no extra Fits/no-wrap assumption. |
| `EBPFOS.FrameGlobal.prologue_initial_images` (strengthened) | `Instances/EBPFOS/FrameGlobal.lean` | Initial images and existing actual prefix writers derive header and save separation with all previous image/PC results. | Initial images/Fits/coverage, original prefix writer rely and fixed-code protection. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` and `captured_migrating_roundtrip` (strengthened) | `Instances/EBPFOS/FrameRoundTrip.lean` | Complete previous roundtrip conclusions without separate header/save separation inputs. | All remaining named fragment/source/native/type/slot/writer/publication contracts; concrete compiler/native/hardware bridges open. |

Full committed-source job1155 / trial1795314300679664773 on f6f7d3cf14
PASS: 165 targets, returncode 0, 2026-11-22 02:25:01–02:25:08 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### One finite initial native artifact (2026-11-22)

Both FrameRoundTrip theorems now take ONE finite nativeArtifact in the
original issuing CPU's pre-CALL physical FIFO byte view. Seven Bytes.Window
facts locate the actual encoded CALL, header, save stores, field body,
restore loads, LEAVE/RET and caller continuation inside that SAME artifact.
Each window is static evidence of artifact = earlier ++ fragment ++ later
and address = base + earlier.length. It is neither a runtime validator nor a
new execution relation.

The previous separate callFetched/initialHeader/initialSave/bodyImage/
restoreImage/epilogueImage/callerImage inputs and four independent native
field Fits inputs are removed from both whole-roundtrip interfaces.
Bytes.image_window derives each contiguous image; window_end and one explicit
nativeBase + nativeArtifact.length < 2^64 derive the individual extents.
X86Immediate.artifact_fetched relates that extent to the existing modular
native PC fetches. X86Program.artifact_image supplies the original field
image and Fits pair. Scalar.Image and X86Program.Image now specialize the
same Bytes.Image predicate, definitionally retaining their existing APIs.

All seven initial fetch windows use the same artifact/image. For the
migrating epilogue, the issuing CPU's derived bytes transfer to the actual
destination CPU via the existing protected_bytes_cpu theorem, initial fixed
code protection and the existing epilogue coverage. No destination image is
supplied independently. The previous prefix-preservation and return proofs
then compose unchanged, retaining every source/native/physical/capture/
owner/position/window/decoded-boundary conclusion.

The finite artifact's non-wrapping extent and seven exact layout/byte
agreements are explicit artifact contracts; this theorem does not cover
an image crossing the 64-bit address boundary. Native CALL target/body-site/
return-site bindings, per-window fixed-code coverage, remaining source
certificates, stack/field resolution, type/authority/writer relies and the
original issuing-CPU publication remain named. Inactive artifact bytes are
not claimed preserved unless covered by the existing code region. Actual
ELF/loading identity, LLVM/JIT C emission/relocation, verifier C certificate
production, real context-switch/private-stack/fault/I-cache correspondence
and other instruction forms remain open. All five full concrete gaps are
still open; this is the same conditional finite instruction fragment.

Four new Core theorems: 163 Lean files / 1674 theorem+lemma declarations.
Focused Core.Bytes/X86Immediate/X86Program/EBPFOS.Scalar/FrameRoundTrip
--wfail PASS (103 targets), same Lean4.19 tree, ELAN_HOME=/workspaces/elan.
The rows below use these focused modules and the complete Replacement build;
full committed-source validation follows before push. No image/kernel/
native/guest/census build/run, runtime check/gate/refusal, new executor,
inserted fence, paper/design edit, audit or new case5 input is part of this
increment.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `Bytes.window_end` | `Core/Bytes.lean` | Exact finite subwindow layout bounds the fragment's endpoint by the artifact's endpoint. | Original static byte-list decomposition and address binding. |
| `Bytes.image_window` | same | One finite memory image supplies every exact contiguous subwindow's bytes. | Same initial image and layout evidence; no loader identity proof. |
| `X86Immediate.artifact_fetched` | `Core/X86Immediate.lean` | The original modular native PC fetch reads the fragment bytes from that finite artifact. | Initial image, exact PC/layout window and explicit non-wrapping whole-artifact extent; instruction-cache bridge open. |
| `X86Program.artifact_image` | `Core/X86Program.lean` | Original native field image and Fits derive together from that artifact/window. | The same image/layout/extent, with unchanged instruction codec and physical memory view. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` and `captured_migrating_roundtrip` (strengthened) | `Instances/EBPFOS/FrameRoundTrip.lean` | Seven fetch windows and four field extents derive from one original native image; all previous complete roundtrip results retained. | Explicit finite layout/site/code/source/certificate/slot/type/writer/publication contracts; actual compiler/native/hardware bridge open. |

Full committed-source job1156 / trial1795314700215943617 on e8270e083c
PASS: 165 targets, returncode 0, 2026-11-22 02:31:40–02:31:47 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### Continuous callee layout and derived prefix PC (2026-11-22)

Both whole-roundtrip interfaces now require only THREE windows in the same
initial native artifact: CALL, one continuous callee, and the caller field
continuation. The five independent header/save/body/restore/epilogue windows
are removed. NativeFrameJIT.frameBytes concatenates the EXISTING header,
save STORE, field-body, restore LOAD and LEAVE/RET encodings. Its exact window
inside the supplied native artifact remains explicit byte-layout evidence;
this constructor does not claim that the C JIT emits that layout generally.

Bytes.window_append_left/right split a layout using original list
decomposition and its exact Nat address. X86Immediate.window_split derives
the suffix's modular native PC from that same layout and the already stated
whole-artifact no-wrap extent. NativeFrameJIT.frame_windows applies that
generic split four times, deriving all five callee windows and their native
addresses. Empty save/body/restore fragments use the same endpoint arithmetic
and do not imply a fetch from an empty fragment. No new Fits/no-wrap premise
is added beyond the existing finite native-artifact contract.

The former actual bodySite premise about prologueNative's resulting PC is
also removed. Its replacement bodyLayout is a STATIC binding between the
selected native entry, header length four, save encoding length and the
existing source-to-native bodyAddress map. FrameGlobal.prologue_pc proves
the corresponding actual PC using the old CALL/header effects and
X86Program.program_pc, without any fetched/resolved/image premise. Both
roundtrip proofs compose that result with the static binding, then reuse
their existing constructed prefix/body/return proofs. Every previous exact
source/native/physical/capture/owner/position/window/boundary result remains.

Adds five theorems (three Core, two instance): 163 Lean files / 1679
theorem+lemma declarations. Focused Core.Bytes/X86Immediate and
EBPFOS.NativeFrameJIT/FrameGlobal/FrameRoundTrip --wfail PASS,103 targets,
same Lean4.19 tree and ELAN_HOME=/workspaces/elan. These focused checks and
the complete Replacement build validate the rows below. Committed-source
full validation follows before push.

The same explicit artifact/image/non-wrap, layout/entry/body/return-map,
fixed-code coverage, source certificates, resolved stack/field slots,
type/authority/writer/publication contracts remain. The continuous fragment
excludes unmodeled JIT frame extensions, stack allocation/realignment, faults
and other native instruction forms. Actual verifier C, LLVM/JIT C emission,
ELF/loading/relocation, context-switch/private-stack/I-cache bridges and all
five full concrete correspondence gaps remain open. No runtime check/gate/
refusal, new executor, inserted fence, image/kernel/native/guest/census
build/run, design/paper edit or audit was added.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `Bytes.window_append_left` | `Core/Bytes.lean` | One exact concatenated layout supplies its prefix at the same address. | Original finite byte-list layout. |
| `Bytes.window_append_right` | same | The same layout supplies its suffix at the original address plus prefix length. | Same layout; empty fragments allowed. |
| `X86Immediate.window_split` | `Core/X86Immediate.lean` | The split suffix's modular native PC has that exact Nat address. | Original whole-artifact non-wrapping extent; no extra address premise. |
| `EBPFOS.NativeFrameJIT.frame_windows` | `Instances/EBPFOS/NativeFrameJIT.lean` | One ordinary callee layout derives all five fragment windows and their PCs. | Exact supplied frameBytes layout and whole-artifact extent; actual C JIT emission/extended frames remain open. |
| `EBPFOS.FrameGlobal.prologue_pc` | `Instances/EBPFOS/FrameGlobal.lean` | Actual CALL/header/save effects derive the post-save PC from entry and encoded length. | Original CALL target binding only; no fetched/resolved/image premise. |
| `EBPFOS.FrameRoundTrip.captured_ordinary_roundtrip` and `captured_migrating_roundtrip` (strengthened) | `Instances/EBPFOS/FrameRoundTrip.lean` | Three initial artifact windows and static body layout derive all former callee windows and the actual body-entry PC. | All remaining explicitly named finite-fragment contracts; concrete compiler/native/hardware bridge open. |

Full committed-source job1157 / trial1795315067637195091 on 3dbbe83c4d
PASS: 165 targets, returncode 0, 2026-11-22 02:37:48–02:37:54 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### Computed compact frame displacements (2026-11-22)

The pinned kernel c6426300d83284b1a41d6fc039ca20944912e017 routine
`arch/x86/net/bpf_jit_comp.c:1567`, emit_native_frame_regs, initializes offset
to negative round_up(local,8), scans R6–R9 in order, skips unused registers,
and subtracts eight only before emitting a selected register's LOAD or STORE.
Its mathematical compact-slot recurrence now has an indexed Lean proof for
arbitrary register lists, then specializes to the existing callee selection
for every used mask. This read-only source association is not a C-semantics
or production-code execution theorem.

X86Load.Displacement.ofInt supplies the common signed imm8/imm32 choice in
the EXISTING displacement codec. ofInt_value proves its exact sign-extended
64-bit value for every mathematical offset in [-2^31,2^31). FieldJIT's signed16
displacement function now delegates to this shared function; its previous
short/long/value/byte/decoder and byte-step interfaces remain proved with
the same source field encodings. No parallel encoder or decoder was added.

NativeFrameJIT.compactSlots starts at the aligned local size and increments
the consumed-byte distance by eight for each selected native register.
compact_slots_indexed derives alignedLocal + 8*(compactIndex+1), so skipped
registers consume no slot. calleeDisplacements computes the original byte/
word displacement from that formula, and compact_callee_slots proves the
whole recurrence equals the existing calleeSlots API with these computed
displacements. callee_displacement_form derives disp8 exactly when the
nonnegative distance is at most 128; otherwise it is disp32, with the same
negative signed offset. aligned_bounds proves the original alignment's
range and divisibility properties.

Under the explicitly named bound alignedLocal + 8*selectedCount <= 2^31,
callee_displacement_value derives each old displacement-meaning equation.
computed_slots_saved then reuses slots_saved to establish the original Saved
relation for these computed slots WITHOUT its former independent meaning
premise. Realigned R12's separate saved word is still supplied to that
compatibility theorem; this does not add realignment execution to frameBytes.
The range bound is mathematical proof evidence and adds no production check.

Actual C integer/round_up execution, emitter call/byte correspondence,
LLVM/JIT C correctness, loader/relocation identity, saved physical memory,
stack/field resolution, verifier certificates, context-switch/private-stack/
fault/I-cache and extended frame instructions remain explicit obligations.
All five full concrete gaps remain open. No native/kernel/image/guest/census
build/run, runtime check/gate/refusal, new executor, inserted fence,
paper/design edit or audit is part of this increment.

Seven new theorems (one Core, six instance): 163 Lean files / 1686
theorem+lemma declarations. The rows below use focused Core.X86Load and
EBPFOS.FieldJIT/NativeFrameJIT/FrameRoundTrip --wfail PASS (103 targets),
same Lean4.19 tree and ELAN_HOME=/workspaces/elan, plus the complete
Replacement build. Committed-source full validation follows before push.

| Theorem | Code | Proved connection | Remaining gap or premise |
|---|---|---|---|
| `X86Load.Displacement.ofInt_value` | `Core/X86Load.lean` | Shared disp8/disp32 encoding has the exact original signed offset as its 64-bit value. | Mathematical signed32 lower/upper bounds; actual C emission separate. |
| `EBPFOS.NativeFrameJIT.aligned_bounds` | `Instances/EBPFOS/NativeFrameJIT.lean` | The existing local-size roundup is aligned and differs by fewer than eight bytes. | Natural-number arithmetic; C integer/round_up bridge separate. |
| `EBPFOS.NativeFrameJIT.compact_slots_indexed` | same | The selected-register decrement recurrence equals the compact indexed offset formula. | Existing register list and mathematical byte distance; no C executor claim. |
| `EBPFOS.NativeFrameJIT.callee_displacement_form` | same | Computed negative save offsets choose disp8 through distance 128, otherwise disp32. | Exact selected index and aligned local size. |
| `EBPFOS.NativeFrameJIT.compact_callee_slots` | same | The whole selected-register recurrence produces the original calleeSlots with computed displacements. | Original used-mask register map and codec. |
| `EBPFOS.NativeFrameJIT.callee_displacement_value` | same | Each computed displacement satisfies the old negative slot-distance meaning equation. | Explicit whole selected-frame signed32 bound. |
| `EBPFOS.NativeFrameJIT.computed_slots_saved` | same | Actual word premises give the original Saved relation for computed slots without a supplied meaning oracle. | Whole-frame signed32 bound, actual saved words and optional realigned R12 word; hardware/C bridges open. |

Full committed-source job1158 / trial1795315514024895348 on ebf7d009ea
PASS: 165 targets, returncode 0, 2026-11-22 02:45:14–02:45:20 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

### Roundup/selected decrement connected to public frame proofs (2026-11-22)

Progress in this and future increments is recorded by supplied premises,
following the coordinator's 2026-11-22 02:45 UTC instruction. The five gap
names below are the original scopes recorded in docs/user-instruction.md
(2026-11-21 16:35 UTC). Different theorems cover incomparable fragments;
the ledger names the strongest composed result and relevant focused result,
and does not present a local premise reduction as a whole-gap closure.

The pinned include/linux/math.h:25 macro round_up(local,8) is now represented
by the actual unsigned32 expression ((local-1) OR 7)+1, not just by a desired
Nat ceiling. round_up_eight proves its toNat equals aligned local.toNat
under the stated nonoverflow bound, with local=0 proved separately. The
eight residue classes discharge the mask arithmetic. emitFrameSlots scans
the register/used pairs, skips false entries without changing offset, and
subtracts eight in BitVec32 only for true entries. emit_frame_slots_loop
proves equivalence to the old compactSlots reference under the signed32
whole-frame bound. negative_offset_int proves the signed value of each
decrement, including the -2^31 endpoint. frame_registers_selected connects
all sixteen masks to the original R6-R9/native-register selection.

emitter_callee_slots and emitted_slots_eq compose that exact roundup and
loop with the prior compact indexed formula. Their output is the existing
calleeDisplacements/slots, so callee_displacement_form derives the actual
disp8/disp32 choice and callee_displacement_value derives its signed meaning.
Realigned saves use the actual local=8 call-site argument and reserved R12
word; ordinary saves use localBytes. No arbitrary displacement function or
meaning equation is supplied to the public source-facing proofs anymore.

Specifically, slots_saved now returns Saved for emittedSlots and takes only
bounded, saved and savedR12 as proof premises. Its former generic proof is
private slots_saved_of_meaning; that private meaning is instantiated with
the derived theorem, not passed by the caller. source_frame_execution now
uses the SAME emittedSlots in its LOAD fetch, epilogue state and conclusion.
It removes displacements and meaning and derives them internally; its
remaining proof premises are exactly bounded, saved, savedR12, frame,
returnAddress, loadFetched, exitFetched. bounded is an explicit replacement
range contract, not a claim that an existing image's stack depth meets it.
This is a source transcription proof, not a verified C frontend: the pinned
C routine/macro's execution and emit_ldx/emit_stx output correspondence are
still outside the theorem. No new runtime check or alternate pipeline exists.

#### Five-gap supplied-premise ledger for this increment

| Original gap / strongest applicable results | Still supplied, by Lean name | Turned into derived facts this turn |
|---|---|---|
| Native/compiler/JIT bridge: FrameRoundTrip.captured_migrating_roundtrip is the broader completed concurrent fragment; NativeFrameJIT.source_frame_execution is this turn's focused frame result. | Full broader-fragment premise inventory is listed immediately below, unchanged this turn. Focused frame result: bounded, saved, savedR12, frame, returnAddress, loadFetched, exitFetched. C/frontend/real emission/loading/I-cache/fault correspondence is not established by either result. | Focused public slots_saved/source_frame_execution: meaning and arbitrary displacements removed. round_up_eight, emit_frame_slots_loop, frame_registers_selected, emitter_callee_slots and emitted_slots_eq derive roundup, selected-index progression, finite-width offset meaning and the old slot representation; existing callee_displacement_form/value then derive the encodings/meaning. No premise removed from the broader roundtrip this turn. |
| Allocator/root discovery: RootDiscovery.allocated_reachable_transfer with owned_discovery_exact. | valid, success, older, types, represented; slots, graph and old remain supplied finite inventory/representation inputs. Native inventory completeness, stability and physical root publication remain unproved. | None this turn. |
| Queued/in-flight work and migration: ScheduledSelection.joint_run plus dispatch_entered; RuleSelection.retirement_requires_drain states retirement safety. | joint_run: certified, wf, typed, run. dispatch_entered: wf, history, recorded, actual. retirement_requires_drain: actual, before, after. Queue hooks/accounting and actual context-switch correspondence remain unproved; no eventual drain/fairness is derived. | None this turn. |
| Full concurrency, including code publication/data: ConcurrentPublication.joint_execution together with ScheduledSelection.joint_run and the broader native roundtrip. | Publisher: inv, run, and region/other embedding laws plus codec.decode_encode supplied in the structures. Selector/scheduler: certified, wf, typed, run. Native roundtrip: complete inventory below, including body/fence/later and writer relies. Source sync/physical TSO/I-cache mapping remains external. | None this turn. |
| Certification beyond scalar fragments, with trusted/native peers: ScheduledSelection.joint_run (also finite joint_execution); TypedFields.program_typed supplies the field fragment. | joint_run/joint_execution: certified, wf, typed, run. program_typed: certificate, heap, registers. certified includes all component CodeTyped proofs; typed/run contain initial and environment typing/liveness obligations. Real verifier C certificates, trusted/native peers' preservation and additional instruction forms remain unproved. | None this turn. |

The broader captured_migrating_roundtrip still receives these proof arguments
by name (model/data parameters such as schema, live, components and address
maps are also supplied):

- Initial/source call: certified, wf, typed, active, selected, related, ready,
  head, found, compiled, allocated.
- Native artifact/layout/slots: nativeImage, nativeFits, callWindow, callStack,
  headerStack, calleeWindow, headerCode, saveResolved, saveCode, prefixWriters,
  callSite, bodyLayout, codeSafe, prefixCodeWriters, oldCode, calleeCode,
  bodySeparate.
- Source positions and actual concurrent history: sourcePositions,
  sourceCoverage, body, fence, later, arrived, done, bodyCodeWriters.
- Frame/callee retention and return: slotSafe, consistent, calleeSafe,
  calleeWriters, frameUntouched, unusedUntouched, restoreSeparate, restoreCode,
  slotWriters, epilogueCode, callerCode, callerWindow, callerSeparate, returnSite.
- Raw source artifact/boundaries: sourceImage, sourceValid, sourceCallAt,
  sourceCallTarget, sourceExitAt.

The publisher and selector/scheduler results in the concurrency row are
separate partial results: this increment does not prove one combined native
execution with code publication, selection and every retained return context.

All five full concrete gaps therefore remain open. This ledger deliberately
keeps the larger theorem's unchanged assumptions visible next to the focused
meaning reduction. No image/kernel/native/guest/census build/run, runtime
check/gate/refusal, inserted fence, paper/design edit, audit or new case5 input.

Focused NativeFrameJIT/FrameGlobal/FrameRoundTrip --wfail PASS (103 targets),
same Lean4.19 tree and ELAN_HOME=/workspaces/elan. Full committed-source
validation follows before push. Inventory: 163 Lean files / 1694 theorem+lemma
declarations, including private support lemmas; the supplied-premise changes
above, not this inventory, are the progress claim.

| Theorem | Code | Proved connection | Test / remaining premise |
|---|---|---|---|
| private or_seven | Instances/EBPFOS/NativeFrameJIT.lean | The low-three-bit OR mask has the exact Nat quotient/remainder formula. | Focused/full Lean; no native execution claim. |
| NativeFrameJIT.round_up_eight | same | Exact unsigned32 round_up macro equals the aligned Nat size, including zero. | Focused/full Lean; bounded aligned extent. |
| private negative_offset_int | same | Negated u32 distance has the intended signed32 offset, including the minimum signed value. | Focused/full Lean; bounded distance <=2^31. |
| NativeFrameJIT.emit_frame_slots_loop | same | The source-style skip/decrement loop yields compact reference slots for any register/used list. | Focused/full Lean; bounded selected-frame extent. |
| NativeFrameJIT.frame_registers_selected | same | All four used bits select exactly the old native callee order. | Focused/full Lean; no supplied mask-specific fact. |
| NativeFrameJIT.emitter_callee_slots | same | Actual mask/roundup/decrement expressions yield the old computed-displacement slot API. | Focused/full Lean; bounded selected-frame extent, actual C/frontend bridge external. |
| NativeFrameJIT.emitted_slots_eq | same | Ordinary or local=8 realigned emitter slots equal the original slot list with derived displacements. | Focused/full Lean; bounded selected-frame extent, realignment instructions not added. |
| private slots_saved_of_meaning (renamed former slots_saved) | same | Retains the old generic proof solely as an internal helper. | Focused/full Lean; internal meaning comes from callee_displacement_value, no public meaning input. |
| NativeFrameJIT.slots_saved (changed interface) | same | Emitted slots satisfy Saved without supplied meaning/displacements. | Focused/full Lean; bounded, saved, savedR12. |
| NativeFrameJIT.source_frame_execution (strengthened) | same | The emitted-slot LOAD/return execution derives restored native state. | Focused/full Lean; bounded, saved, savedR12, frame, returnAddress, loadFetched, exitFetched. |

Full committed-source job1159 / trial1795316095010964622 on 832e8f7b61
PASS: 165 targets, returncode 0, 2026-11-22 02:54:55–02:54:56 UTC,
same incremental tree. Exact own request/receipt/worker confirmed before push.

#### Scope update received while integrating this increment

Remote commits a9cba5da72 and 5083c36565 record the later operator scope
corrections in docs/user-instruction.md (about 02:55/03:05 UTC). The latter
supersedes the former: the proof targets are the paper abstract's FOUR model
claims, with concurrent and deferred work and named premises, plus one paper
mapping table. JIT/compiler/loader/verifier-C/context-switch/cache bridges,
allocator/root discovery and translation validation are outside that task.
Trusted/native peer contracts are the mixed-trust design, not a fifth defect
to eliminate. The five-gap ledger above records this turn's earlier requested
work; its open bridge obligations are not the new task's proof targets.
The already proved roundup/loop results are retained, but this lane will not
continue expanding those bridges. No paper/design text is changed.

For the new top-level model results, the trusted implementation boundary is
recorded here once as a table, separately from model proof premises:

| Trusted dependency outside the model-proof task | What is assumed at the model boundary |
|---|---|
| LLVM/compiler and x86 JIT, including emit_native_frame_regs | The executed implementation has the modeled component effects and ABI. The fragment proofs above do not certify the production C implementation. |
| ELF loading/linking/relocations | Loaded identities, addresses and layouts correspond to the supplied model components. |
| Stock verifier and trusted/native components | The applicable memory-safety and component/environment contracts hold; the model does not prove the verifier C or arbitrary trusted/native bodies. |
| Scheduler/context switch and machine memory/instruction-cache behavior | The actual schedule/publication/memory effects satisfy the named operational-model premises. No separate machine implementation proof is a target. |

Next work is four top-level concurrent/deferred-work model statements for
configuration consistency, per-scope behavior, declared-shared-data
non-interference, and atomic reversible switching, with their actual supplied
premises listed. Existing proof fragments may be composed for those claims;
the abstract and design remain unchanged.

After preserving both instruction-record append blocks and rebasing onto
5083c36565, canonical source is 5f83fcf73f; scope record is 5254c83b95.
Full committed-source job1160 / trial1795316233200023170 on 5254c83b95
PASS: 165 targets, returncode 0, 2026-11-22 02:57:13 UTC. Exact own
request/receipt/worker confirmed; same persistent incremental tree.

## Paper abstract: four claims

This is the single paper-facing table requested by the coordinator's
2026-11-22 03:10 UTC prompt, superseding the older five-gap work list.
The four public theorems are together in
[Core/PaperClaims.lean](Core/PaperClaims.lean) and exported by Core;
[README.md](README.md#paper-abstract-four-concurrent-model-claims) lists them.
They are claims about one operational MODEL. The implementation dependency
boundary is the trusted-dependency table in the preceding scope update;
production JIT/compiler/loader/verifier-C/context-switch/cache correctness,
translation validation and allocator/root discovery are not proof targets.
The paper and formal/design.md are unchanged.

PaperClaims.State has the ORIGINAL ScheduledSelection state/resource and
SwitchMachine controller. There is one shared TSO memory, with its original
per-CPU FIFOs, registers, migrating logical contexts, captured active tasks,
queued/resumed/cancelled descendants and residency. Work delegates to the
existing scheduler steps with unchanged rule; controller metadata delegates
to SwitchStep with unchanged bindings. A prepared commit is the original
SwitchStep.commit plus RuleSelection.update on the SAME new binding table,
in ONE transition. Linked states that exact rule/table equation and is
preserved. These operational conditions are model contracts, not new
production checks. Arbitrary work and switch preparation/commit/rollback
episodes may interleave in the same history.

The work event's scope is DERIVED from the actual pre-step captured logical
owner, or global when outside a captured operation; it is mathematical
observation, not a runtime lookup or supplied attribution function. The scope
view uses the existing TSORegions machine over a subtype of addresses that
are either private to that scope or declared shared. Claim 2 proves an actual
isolated TSO execution, exact forwarded reads, and that projection followed
by re-embedding retains EVERY own-scope memory observation, including LOAD,
STORE and exchange. Foreign visible effects are shared environment effects
under footprint. There is no SC collapse, no copied data state and no claim
that a scope has physically separate memory. Claim 3 proves foreign-visible
writes must be declared shared, and scoped binding edits leave every other
scope's rule choice unchanged. footprint is the explicit static/mixed-trust
access contract for all component and environment effects, not a claimed
production authority check.

Claim 4 preserves switch invocation/response histories in AtomicStep: private
preparation stutters, publication is one commit. A prepared inverse request
undoes the actual own journal while disjoint foreign binding edits remain.
It preserves the CURRENT whole scheduler resource (including memory/FIFOs,
registers and migrated contexts), active and queued work, and origin records.
retained supplies provider availability for the restored rule. No data/I/O
rewind, overlapping-journal rollback, arbitrary-controller termination,
unconditional source compatibility or production execution theorem is claimed.

| Abstract claim | Top-level theorem (prefix Replacement.PaperClaims) | Implementing code / source association | Test | Supplied premises by name |
|---|---|---|---|---|
| Each logical operation runs under one version configuration. | claim_1_configuration | Model: Core/PaperClaims.lean, reusing Core/ScheduledSelection.lean and Core/RuleSelection.lean. Source association: kernel/kernel/ebpfos/kernel_rule.c (ebpfos_rule_resolve), rule_tasks.c (task_rule_resolve/ebpfos_task_rule_decision). | lake build Core.PaperClaims Core --wfail PASS; full Replacement build before publication. | wf: initial RuleSelection.WellFormed; linked: initial rule equals dispatch of the SAME switch bindings; history: actual concurrent Step execution. Configuration consistency and all final active/queued coherence are DERIVED, not supplied. |
| Each scope behaves as if it had its own system. | claim_2_scope_system | Model: same PaperClaims history and Core/TSORegions.lean scope projection; source association: context-dependent rule selection plus the original directly shared kernel memory. | Same focused/full Lean checks; own LOAD/STORE/exchange observations, forwarded values and physical CPU queues are covered by the theorem. No new KVM run. | wf, linked, history, footprint; regions is the declared private/shared address classification. footprint is the per-effect component/environment contract. Fixed whole-history resolution, isolated TSO execution and own-event/read correspondence are DERIVED. |
| A version reaches other scopes only through declared shared data. | claim_3_shared_only | Model: same PaperClaims history, Visible/Regions and existing patch_frame; source association: kernel_rule.c/ebpfos_rule_operations and ordinary direct LOAD/STORE shared-data effects. These paths are not asserted to enforce the supplied footprint contract. | Same focused/full Lean checks; exact foreign-scope binding equality and cross-scope write classification. | wf, linked, history, footprint; declared regions. Static/mixed-trust footprint remains supplied. Shared-only foreign-visible writes and exact framing of OTHER scopes' rule choices are DERIVED. |
| A switch takes effect at one instant and can be undone. | claim_4_atomic_rollback | Model: same PaperClaims history, Core/Linearization.lean, Core/Availability.lean inverse journal and Core/Recovery.lean; source association: kernel/arch/x86/kernel/text-poke-epoch.c publication and runtime/link/component_version.c version update/return. | Same focused/full Lean checks; original atomic history, independent foreign patches, retained inverse and preservation of current data/contexts/queues. | wf, linked, history; disjoint: own/foreign journals; current: actual post-forward/foreign bindings; found, pending, prepared: inverse request state; inverse: that request uses inversePatch own before; retained: restored rules' providers resident. Atomic trace refinement, inverse exactness, rollback-step existence and unchanged current scheduler/active/queued/origin state are DERIVED. |

All structural model inputs are also explicit: context scope mapping scopeOf,
field schema/live relation, component code/address tables, initial states,
traces, regions, and (for rollback) saved bindings/journals/request. Mixed
trusted/native components supply the stated component/environment contracts;
there is no verifier-C or C/JIT simulation premise disguised as a proved
instance. The mathematical region lens is CONSTRUCTED from regions; its
nonaliasing law is proved, not supplied. Scope attribution, fixed-history
simulation and switch/selector linkage preservation are also proved.
The history premise explicitly carries sameRule on scheduler work,
sameBindings on controller metadata, and found/pending/prepared plus the
original request.scopeOk at switch commit. These are the stated operational
protocol contracts, not claims about checks in the evaluated image.

Private composition helpers in the same file are tasks_step, switch_step,
project_history, formed_step, fixed_step and memory_history. They project
the SAME history and actual TSO resource into existing relations, erase only
finite metadata idles, preserve Linked/WellFormed, and reuse the existing
reference-step, TSO-region, switch-linearization and recovery theorems.
They introduce no independent schedule, assumed post-state, source adapter,
runtime check/gate/refusal, proof library or project axiom.

Focused Core.PaperClaims/Core --wfail PASS (93 targets), existing Lean4.19.0
and ELAN_HOME=/workspaces/elan. Inventory is 164 Lean files / 1704
theorem+lemma declarations (four public claims and six private composition
lemmas added). Counts are bookkeeping; the four rows and their named
supplied/derived premises are the paper-facing result. Full committed-source
job1161 / trial1795317396677527570 on canonical source ca27b2b89b PASS:
166 targets, returncode 0, 2026-11-22 03:16:37–03:17:10 UTC. Exact own
request/receipt/worker confirmed; same persistent incremental tree.
Tasks 1 and 2 were pushed in ca27b2b89b/b017015ff4. The four claims and this
table complete the paper-facing formal task under the 03:10 scope. The
completion marker is recorded in coordination.md; implementation-dependency
proofs and the superseded five-gap targets are not resumed.

### Standalone obligation reports (2026-11-22 task 3)

`verifier/tools/componentizer/effects/obligations.py` reports source evidence
only, outside all pipelines. `experiments/obligations/config.json` enumerates
the published M10 four components, UC2 five beneficial versions and UC1 five
generic/specialized pairs. Missing compiled old/new kernel IR remains open;
the E2 behavioral `chain.ll` fixture is not a production version substitute.

| Report obligation | Association with the four claims | Remaining supplied meaning |
| --- | --- | --- |
| shared_effects | claim_2_scope_system.footprint; claim_3_shared_only.footprint | Native/source correspondence, complete actual co-running list, aliases, lifetimes and declared ownership. Restricted complete-graph equality or disjoint scalar global footprints is source evidence, not the full concurrent footprint premise. |
| synchronization | claim_1_configuration.history; claim_4_atomic_rollback.history | Actual model-step correspondence including synchronization. Source graph identity (or no protocol in either complete graph) is a sufficient source case; protocol names or numeric effect containment alone are insufficient. |
| rollback_state | External old-state acceptance/component/environment contract | This is NOT claim_4.retained: retained means restored providers are resident. Declared owned-only writes preserve shared state conditionally; shared writes leave old-state acceptance open. No new acceptance predicate is assumed to have been proved. |
| verified_policy | External component/verifier contract | Published candidate verdict, caller input contracts and trusted extraction. Baseline census or a receipt's tier is not a candidate's actual verification. No stock verifier implementation proof. |

No theorem lands in this increment. Supplied premises remain exactly those
in the four-row claim table: claim1 `(wf,linked,history)`; claim2/claim3
`(wf,linked,history,footprint)` with declared regions; claim4
`(wf,linked,history,disjoint,current,found,pending,prepared,inverse,retained)`.
None of these full premises is turned into a derived theorem by the checker.
The model claims stay complete; this separate implementation task does not
resume the superseded five-gap native/compiler/JIT proof programme.

Validation: 18 host source-pair/report controls PASS, including actual legacy
range containment that remains open here; manual inventory 19 versions / 76
obligations reports five published UC2 verifier rows discharged, 71 open.
All 57 source-pair rows remain open because production compiled old/new IR
was not published. M10 actual trusted/proof-skipped execution overrides the
receipt tier; UC1's normal verdict is trusted. See
`experiments/obligations/analysis.md`, `results.csv` and `report.json` for
per-version reasons. Full `lake build --wfail` job1163 /
trial1795318759774837828 PASS rc0 on integrated source fe11dab65d,
03:39:20–03:39:21 UTC. Inventory remains 164 Lean files / 1704 declarations.
Canonical confirmation after the final rebase: job1164 /
trial1795318882891577704 on 547eda10e3, full --wfail rc0, 03:41:23 UTC.

## Current correspondence (2026-11-21; model statements unchanged)

Historical November09 block was generated by `verifier/correspondence.py`; the November21 source correspondence below was inspected without invoking that command or any build.
Historical November09 parent: `79c0dc8cb7dc31125e8702a734634583b47a3803`; historical pinned kernel: `882409f4309717d8ea96c0d3d4b3daa3a0eadd1c`.
Lean build: **PASS (lake build --wfail)**. Log: `/workspaces/store/queue/job-201/trials/1794232126741351136/worker.log`.
Inventory: 134 Lean source files. Build covers Replacement and its transitive imports; source inventory is broader than a build claim.
Source locations are textual navigation evidence; symbol presence does not establish correspondence.

| Guarantee | Current Lean statement and build | Premises | Current source location | Correspondence gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|------|
| Version consistency | [guarantee_one](Core/RuleSelection.lean#L336): The live rule/queue trace is also a fixed-choice trace, with identical events. PASS (lake build --wfail). | WellFormed initial state; modeled Step enforces inheritance, boundaries and retained providers. | `kernel/kernel/ebpfos/kernel_rule.c:298` | Cache/epoch mechanism exists. All logical operations, escaped callbacks, deferred work and native bodies still need a concrete trace bridge.  Code/test path status: [M20](#M20). Existing theorem premises and gap remain. |
| Per-scope refinement | [per_scope_refinement](Core/Separation.lean#L238): Each scope projects to its isolated execution plus declared shared environment writes. PASS (lake build --wfail). | ScopeCertificate.footprint and ScopeAdmitted at every step; WellFormed initial state. | `kernel/kernel/ebpfos/kernel_rule.c:298` | Scope selection exists; full source footprints and native caller/context obligations remain premises.  Code/test path status: [M20](#M20). Existing theorem premises and gap remain. |
| Cross-scope non-interference | [local_noninterference](Core/Separation.lean#L56): A permitted command gives equal results and visible memory on equal visible input. PASS (lake build --wfail). | Access regions scope command; equal heapView. Declared shared state remains observable. | No production authority adapter; ordinary `kernel/kernel/bpf/verifier.c` remains | The authority adapter was deleted by65e0ecf34 (kernel.csv215-216); the old return-0-stub description is superseded. Type/authority alone proves neither peer invariants nor lifetime.  Code/test path status: [M16](#M16). Existing theorem premises and gap remain. |
| Switch linearizability | [switch_linearizability](Core/X86Switch.lean#L181): Switch invocations/responses and calls refine an atomic specification. PASS (lake build --wfail). | WellFormed modeled Step; drained FIFO stores, complete stopped participants, instruction synchronization and operation boundaries. | `kernel/arch/x86/kernel/text-poke-epoch.c:62` | stop_machine publication exists. IRQ stopping alone does not discharge sleeping/in-flight frames. Native, compiler/JIT and participant bridges remain.  Code/test path status: [M13](#M13). Existing theorem premises and gap remain. |
| Progress and rollback availability | [complete_return](Core/EvolvingByteReturn.lean#L111): A retained return takes inverse-patch length plus 4 scheduled model steps; it preserves current decoded data, objects and tiers. PASS (lake build --wfail). | Captured retained providers; fitting defaults/widths; global quiescence; released dependents; required entries runnable; fresh request. | `runtime/link/component_version.c:653` | No Linux wall-clock bound. Past I/O stays. Controller bounds need scheduling and boundary progress. Other results: Availability.controller_bound/rollback_available.  Code/test path status: [M23](#M23). Existing theorem premises and gap remain. |
| State-transfer correctness | [transfer_preserves_state](Core/Transfer.lean#L16): new.decode(new.encode(old.decode(state))) equals old.decode(state). PASS (lake build --wfail). | Representation.preserves is a supplied left-inverse law. Future behavior needs a separate ForwardSimulation. | `tools/componentizer/migrate/value_relayout.cpp:30` | Finite/in-place/native-pointer extensions exist. Finite allocator-slot root enumeration, cyclic graph discovery and reachable copy are now derived in RootDiscovery (increment above). Native allocator/hidden-root completeness, concurrent lifetimes and generated machine execution remain open.  Code/test path status: [M67](#M67). Existing theorem premises and gap remain. |
| Compositionality | [two_version_composition](Core/TwoVersion.lean#L109): Local own/peer preservation yields a common invariant, version consistency and all scope projections. PASS (lake build --wfail). | Every co-running pair supplies LocalCertificates; initial accepted state, footprints and admissible publication. Effects requires identical bodies OR Independent commands, stronger than field-set inclusion. | `verifier/runtime/link/state_admission.c:5` | Restricted scalar admission moved to verifier and is disconnected. Trusted/native directed writer obligations remain assumptions (LocalTrust).  Code/test path status: [M70](#M70). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| End to end for the verified tier | [verified_tier_end_to_end](Core/Verified.lean#L9): A supplied machine bridge transports safety, consistency, invariant and scope projections. PASS (lake build --wfail). | ExecutionBridge.simulation and safeStep; initial memory safety; mixed evidence; initial invariant and WellFormed state. | `verifier/tools/componentizer/effects/scalar_certificate.h:19` | Restricted scalar/field bridges exist. General Linux, KOperations, compiler/JIT, caller contracts and changed-source refinement remain open.  Code/test path status: [M71](#M71). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |

### What changed after the 2026-11-04 deletion

- The November20 sweep removed check_component_field_authority and its adapters (kernel.csv215-216), as well as other inactive validators. Remaining typed-field classification is not authority enforcement.
- State/context admission, source effects, differential comparison and scalar/field certificate exporters moved under verifier; current pipeline callers do not enforce them.
- Publication, code retention and migration mechanisms survive in places; deleted rejection branches removed admission premises. A surviving API is not a checked refinement.
- The paper safety text still describes typed stores, differential effects and authority as active. That wording is stale; stock admission and historical examples cannot restore these obligations.
- A fault-handled read (option A) proves no live object; B/C/D/E retain source/platform assumptions; F grants type authority, not field invariants.

### Conditions that remain directed obligations

A verified reader depends on every writer preserving its invariant, including trusted/native writers. LocalTrust.Checked (.preserves writer reader) is classified by the writer. A verified body depends on callers satisfying argument, lifetime, ownership and execution-context preconditions; an unverified caller can violate them.
The unchanged-source argument supplies no relative guarantee for a changed version. Preserved synchronization/reference discipline and caller contracts are needed in addition to write footprints. Equal footprints prove neither equal values, functional refinement nor commuting effects.
No standalone report admits a kernel function, changes its tier or supplies ExecutionBridge for Linux. This work stays disconnected.

### Standalone checks and current corpus evidence

The measured per-definition dispositions, paired-module method, unresolved classes and limits are generated in [verifier/analysis.md](../verifier/analysis.md); aggregate data are in [verifier/results.csv](../verifier/results.csv). They do not change admission or instantiate the general Linux ExecutionBridge.
The C++ check algorithms are trusted implementations of partial model obligations; the Lean build does not prove those algorithms sound.

| Local connection | Checked model theorem | Premises still needed for concrete code  2026-11-21 implementation/test correspondence |
|---|---|------|
| Relative writes to scoped access | [relative_writes_give_access](Core/CallerContracts.lean#L58) | Faithful write extraction, original write visibility, and all read accesses visible. Type/field subset alone supplies no full scope certificate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Verified body at a call | [call_rule](Core/CallerContracts.lean#L22) | Body correctness and caller preconditions are independent. Local argument checks leave incoming lifetime, synchronization/reference and context contracts open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Unverified writer beside a verified reader | [reader_promotion_keeps_writer_rely](Core/CallerContracts.lean#L30) | Reader promotion leaves the writer's preservation obligation assumed.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Authority does not imply peer invariants | [permitted_write_can_break_reader](Core/CallerContracts.lean#L73) | A permitted field can receive a value violating the reader invariant.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Atomic data effect | [atomic_frame](Core/DataKOperations.lean#L34) | One indivisible RMW and defined word effects. Exact emitted code, registers, consumed flags and ordering remain open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Compare-exchange data effect | [compare_exchange_frame](Core/DataKOperations.lean#L52) | Success/failure cases and outside-word frame. Actual instruction/proof-sequence decoding and flags remain open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Bit-operation data output | [bit_carry_result](Core/DataKOperations.lean#L75) | Normalized register-form index and defined carry output. Signed memory-bank selection and other consumed flags remain open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Forward bulk-copy simulation | [bulk_copy_refines_snapshot](Core/DataKOperations.lean#L117) | Disjoint source/destination ranges; concrete bounds, address wrap, DF, faults and instruction/loop correspondence remain open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |

### Exact proposed corrections for the coordinator

For the affected design/paper claims: "Typed-store authority, global-function contracts and differential-effects checks are developed only in the disconnected top-level verifier; current pipeline admission does not discharge their obligations."
For formal/design.md: "Each guarantee is proved for the stated operational model under its explicit premises; general Linux implementation correspondence and automatic discharge of all premises remain open."

## Historical correspondence retained below

The following pre-deletion rows are historical navigation/test references. Interpret their enforcement claims through the current table above; old paths and results are not current checks or new runs.
<!-- SAFETY correspondence end -->

## Paper summary: F1-F6 top-level guarantees

Review scope set by the coordinator on 2026-11-03: map the families' proved
**top-level guarantees**, not every supporting lemma. Earlier F1 detail is
retained below. F2-F6 are covered by grouped guarantee rows following this table.
F7/F8 and a complete lemma inventory are outside this review.

This is a theorem-to-mechanism map, not a claim that all native contracts are
closed. `none` and partial coverage are intentional. A Lean build checks proofs;
host illustrations and KVM results are separate evidence.

| guarantee | Lean theorem | implementing code | test | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|------|
| State/version consistency (F1, F3, F6) | [running_system_guarantees](Core/Composition.lean#L119); [RuleSelection.guarantee_one](Core/RuleSelection.lean#L336) | `kernel_rule.c`, `ebpfos_rule_cache_resolve` (partial) | `runtime/tests/test_kernel_rule_kvm.py` (KVM) | General bodies and complete native/queued-work refinement remain open.  Code/test path status: [M20](#M20), [M40](#M40). Existing theorem premises and gap remain. |
| Per-scope refinement (F1, F3) | [per_scope_refinement](Core/Separation.lean#L238); [EBPFOS.certified_entry_guarantees](Instances/EBPFOS/Entry.lean#L98) | `scalar_certificate.h`, `scalarCertificate`; `kernel_rule.c`, `ebpfos_rule_cache_resolve` | `runtime/tests/test_component_cgroup_kvm.py` (KVM) | Scalar fragment; full source footprints and native platform contracts remain.  Code/test path status: [M20](#M20), [M35](#M35), [M59](#M59). Existing theorem premises and gap remain. |
| Cross-scope non-interference (F1) | [local_noninterference](Core/Separation.lean#L56) | Partial authority check: `verifier.c`, `check_component_field_authority` | `tools/componentizer/effects/test_field_certificate.py` | Equal visible input + permitted access; declared shared interactions remain. No blanket isolation theorem.  Code/test path status: [M16](#M16), [M61](#M61). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| Switch linearizability (F1, F5) | [switch_linearizability](Core/Linearization.lean#L106); [X86Switch.switch_linearizability](Core/X86Switch.lean#L181) | `text-poke-epoch.c`, `smp_text_poke_quiescent_transaction` | `runtime/tests/test_mixed_entry_kvm.py` (KVM); `x86_publication.c` | Normal TSO/serialization and complete boundaries/participants; patch/compiler/JIT bridge open.  Code/test path status: [M12](#M12), [M13](#M13), [M41](#M41). Existing theorem premises and gap remain. |
| Rollback of code/current state (F2, F3, F6) | [EvolvingBytes.complete_return](Core/EvolvingByteReturn.lean#L111); [RuleTransfer.retained_graph](Core/RuleTransfer.lean#L151) | `component_version.c`, `rt_component_version_update_epoch` (partial); `native_graph.c`, `native_copy` (example) | `runtime/tests/test_owned_epoch_kvm.py` (KVM); `late_graph.c` | Retained code/storage, boundaries, leases and complete drain required; current data/past I/O kept.  Code/test path status: [M05](#M05), [M07](#M07), [M23](#M23), [M43](#M43). Existing theorem premises and gap remain. |
| State transfer / continuation (F1-F3, F5-F6) | [InPlace.available_future](Core/InPlaceReturn.lean#L48); [PointerTransfer.native_transfer](Core/PointerTransfer.lean#L174) | `inplace_records.c`, `inplace_grow`; `native_graph.c`, `native_prepare` (examples) | `inplace_records_example.c`; `native_graph_example.c` | No arbitrary loop/allocator/root-discovery proof; spare-tail exactness is conditional.  Code/test path status: [M03](#M03), [M04](#M04), [M07](#M07), [M08](#M08). Existing theorem premises and gap remain. |
| Local composition (F1, F3, F6) | [two_version_composition](Core/TwoVersion.lean#L109); [RuleSelection.mixed_composition](Core/RuleSelection.lean#L359) | `state_admission.c`, `rt_state_families` (restricted scalar mechanism) | `runtime/tests/test_state_contract.py`; `rolling.c` | Local certificates and trusted/native peer contracts are premises, not inferred from finite tests.  Code/test path status: [M11](#M11), [M28](#M28), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| Paper correspondence (F4) | none additional; paper cites F1-F3 guarantees | none (paper integration) | none | Theorem/claim correspondence, not a new semantic or implementation theorem.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |

Summary paths are abbreviated; grouped and retained F1 rows give full paths,
line numbers and functions. Examples are under `formal/Instances/Examples/`;
eBPFOS code is under `kernel/kernel/ebpfos/` except `verifier.c`
(`kernel/kernel/bpf/`) and `text-poke-epoch.c` (`kernel/arch/x86/kernel/`).
Certificate exporters are under `tools/componentizer/effects/`; runtime glue
is under `runtime/link/`. KVM paths are existing controls, **not new KVM runs**.

Family labels follow `docs/implementation.md` and their experiment analyses:
F1 covers transfer foundations/ordering and running-system guarantees;
F2 covers return and available continuation; F3 covers eBPFOS, plugin and
rolling instances; F4 integrates those results into the paper; F5 covers
native graph allocation/return and x86 publication; F6 covers late-bound rules,
inherited queued work and graph epochs. This replaces the previous broader
inventory's family descriptions. F4 has no independent theorem family.

## F2-F6: top-level guarantee mapping

Each row groups end guarantees for one mechanism. Statements include material
proof premises; loading, a tier label, an API name or a finite passing example
is never treated as sufficient to discharge those premises.

| theorem / guarantee | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| F2 rollback + availability | After a held-checkpoint history, global operation quiescence, released dependencies, saved required providers and fresh id permit successful return. Current decoded data, objects/references, tiers and admissions survive; touched bindings/format return. Count: inverse edits+4 model transitions. | `Replacement.EvolvingBytes.complete_return`; `formal/Core/EvolvingByteReturn.lean:111` | Partial cold path: `runtime/link/component_version.c:682`, `rt_component_version_update_epoch`; `runtime/link/component_version.c:679`, `rt_component_version_update` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (restricted epochs; KVM) | R1: no general native checkpoint/format/required-entry bridge or Linux latency bound.  Code/test path status: [M23](#M23), [M43](#M43). Existing theorem premises and gap remain. |
| F2 in-place state transfer + continuation | A safe unique-target valid/ready plan with fitting defaults is a joined epoch at global quiescence; accepted counted available continuations have byte realizations after transfer. | `Replacement.InPlace.epoch`; `formal/Core/InPlaceReturn.lean:18`<br>`Replacement.InPlace.available_future`; `formal/Core/InPlaceReturn.lean:48` | none for generic product in-place executor; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`; separate-buffer counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | formal/Instances/Examples/inplace_records_example.c::main | R2: C order exists; generated-plan completeness, capacities and whole-loop/compiler/JIT refinement remain open.  Code/test path status: [M03](#M03), [M04](#M04), [M27](#M27). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| F2 return exactness / private-field independence | Return ignores added words given retained-input and ambient agreement. Unchanged growth/cleared return restores every byte only when the original spare tail was zero. | `Replacement.InPlace.round_trip`; `formal/Core/InPlaceReturn.lean:151`<br>`Replacement.InPlace.return_ignores_added`; `formal/Core/InPlaceReturn.lean:178` | Illustration: `formal/Instances/Examples/inplace_records.c:20`, `inplace_return_clear` | formal/Instances/Examples/inplace_records_example.c::main; tests/test_inplace_records.py | R1, R2: current accepted data and past I/O are not rewound; nonzero spare storage defeats byte exactness.  Code/test path status: [M03](#M03), [M04](#M04), [M49](#M49). Existing theorem premises and gap remain. |
| F2 finite-copy transfer + continuation | A unique valid plan with correct untouched target/defaults preserves projected state; accepted available logical continuations have same-length byte realizations. | `Replacement.FiniteTransfer.preserves_state`; `formal/Core/FiniteReturn.lean:19`<br>`Replacement.FiniteTransfer.available_future`; `formal/Core/FiniteReturn.lean:60` | Partial separate-buffer mechanism: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tests/test_finite_transfer.py; runtime/tests/test_epoch_capture.py | R2: product commit/capture do not export the complete plan/readiness/body-width certificate.  Code/test path status: [M27](#M27), [M39](#M39), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| F3 certified eBPFOS consistency + scope composition | Certified scalar ISA histories preserve heap and derive fixed-version traces, all member representations and isolated scope histories from a resident selected entry and accepted initial state. | `Replacement.EBPFOS.certified_entry_guarantees`; `formal/Instances/EBPFOS/Entry.lean:98` | `tools/componentizer/effects/scalar_certificate.h:19`, `ebpfos::effects::scalarCertificate`; `tools/componentizer/effects/scalar.py:13`, `certify`; `runtime/link/component_version.c:679`, `rt_component_version_update` | runtime/tests/test_component_cgroup_kvm.py::test_component_cgroup_commands (deployment analogue; KVM) | R3: constant-return MOV/EXIT fragment; frontend/extraction, JIT and native cold/lifetime contracts remain trusted.  Code/test path status: [M23](#M23), [M35](#M35), [M58](#M58), [M59](#M59). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| F3 certified original-store transfer bridge | A certified original 32-bit field store with its borrow/authority and resolved destination executes one current-heap plan move and authorizes its four bytes. | `Replacement.EBPFOS.InPlaceCopy.plan_store`; `formal/Instances/EBPFOS/InPlace.lean:8` | `tools/componentizer/effects/field_certificate.h:11`, `ebpfos::effects::fieldCertificate`; `tools/componentizer/effects/scalar.py:13`, `certify` | tools/componentizer/effects/test_store_certificate.py::test_original_store_is_proved | R3: one store, not a whole generated migration loop or borrow/lifetime acquisition proof.  Code/test path status: [M57](#M57), [M58](#M58), [M62](#M62). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_original_store_is_proved`; historical result is not current coverage. |
| F3 plugin per-scope consistency + composition | The tenant model preserves fixed-version traces, member representations and isolated scope traces from its shared invariant and certified steps. | `Replacement.Plugin.tenant_guarantees`; `formal/Instances/PluginHost/Guarantees.lean:70` | Native illustration: `formal/Instances/Examples/plugin.c:4`, `plugin_request` | formal/Instances/Examples/plugin_host.c::main | R3: direct private reads/identical shared stores; no mechanized native C/allocator/concurrency bridge.  Code/test path status: [M09](#M09), [M10](#M10). Existing theorem premises and gap remain. |
| F3 plugin same-buffer transfer + return | Identity/current format, supported finite storage and global quiescence give actual joined growth and cleared-current-data return epochs. | `Replacement.Plugin.InPlaceHost.growth_epoch`; `formal/Instances/PluginHost/InPlace.lean:24`<br>`Replacement.Plugin.InPlaceHost.return_epoch`; `formal/Instances/PluginHost/InPlace.lean:79` | Illustrations: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`; `formal/Instances/Examples/inplace_records.c:20`, `inplace_return_clear` | formal/Instances/Examples/inplace_records_example.c::main | R2, R3: concrete Lean obligations discharged; general product generation/source-loop bridge open.  Code/test path status: [M03](#M03), [M04](#M04). Existing theorem premises and gap remain. |
| F3 rolling local state transfer | Local batch growth preserves retained payload words; cleared return reads current retained words. | `Replacement.Rolling.InPlaceBatch.payload`; `formal/Instances/RollingUpgrade/InPlace.lean:7`<br>`Replacement.Rolling.InPlaceBatch.current_return`; `formal/Instances/RollingUpgrade/InPlace.lean:14` | Local illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`; `formal/Instances/Examples/inplace_records.c:20`, `inplace_return_clear` | formal/Instances/Examples/inplace_records_example.c::main | R3: local conversion only; no atomic remote update, network drain or global distributed quiescence claim.  Code/test path status: [M03](#M03), [M04](#M04). Existing theorem premises and gap remain. |
| F3 rolling composition + state/version consistency | Resource histories preserve acknowledged-state acceptance. Live node requests refine fixed-version traces for finite and explicit infinite histories. | `Replacement.Rolling.rolling_composition`; `formal/Instances/RollingUpgrade/Model.lean:50`<br>`Replacement.Rolling.Versioned.versioned_trace_equivalence`; `formal/Instances/RollingUpgrade/Consistency.lean:65`<br>`Replacement.Rolling.Versioned.infinite_versioned_consistency`; `formal/Instances/RollingUpgrade/Consistency.lean:75` | Illustration: `formal/Instances/Examples/rolling.c:42`, `storage`; `formal/Instances/Examples/rolling.c:68`, `node` | formal/Instances/Examples/rolling.c::main | R3: no serializer/compiler, crash durability, consensus, partition or delivery-time proof.  Code/test path status: [M11](#M11). Existing theorem premises and gap remain. |
| F4 paper correspondence | Paper/positioning cite F1-F3 in-place, return and instance guarantees with their premises. F4 adds no independent semantic theorem. | none (reuses F1-F3 declarations) | none; `formal/paper/main.tex:1096` and `archive/experiments/formal-f4/analysis.md` | none | R4: paper integration is not another proof, priority claim or implementation certificate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| F5 native graph transfer | Valid owned arena reservation and a complete typed source graph/roots give target representation, rewritten roots, initialized unused target cells and an older-memory frame. | `Replacement.PointerTransfer.native_transfer`; `formal/Core/PointerTransfer.lean:174`<br>`Replacement.PointerTransfer.roots_transfer`; `formal/Core/PointerTransfer.lean:151` | Native illustration: `formal/Instances/Examples/native_graph.c:39`, `native_prepare`; `formal/Instances/Examples/native_graph.c:51`, `native_roots`; related generator: `tools/componentizer/migrate/contained_graph.cpp:243`, `main` | formal/Instances/Examples/native_graph_example.c::main | R5: arbitrary allocator/generator/compiler refinement and complete root discovery are not supplied.  Code/test path status: [M07](#M07), [M08](#M08), [M63](#M63). Existing theorem premises and gap remain. |
| F5 allocation-free current graph return | A typed current graph in separated retained storage is represented at its original placement after current-value copy. | `Replacement.PointerTransfer.retained_return`; `formal/Core/PointerTransfer.lean:200` | Illustration: `formal/Instances/Examples/native_graph.c:29`, `native_copy`; `formal/Instances/Examples/native_graph.c:51`, `native_roots` | formal/Instances/Examples/native_graph_example.c::main | R5: retained original storage and complete graph schema required; hidden aliases, early frees and arbitrary address observations excluded.  Code/test path status: [M07](#M07), [M08](#M08). Existing theorem premises and gap remain. |
| F5 x86 stopped publication / visibility | Valid stop acknowledgments and participant coverage plus FIFO publication ending in a marker observed by a drained CPU yield exactly the requested binding patch. | `Replacement.X86Switch.stopped_publication`; `formal/Core/X86Switch.lean:192` | `kernel/arch/x86/kernel/text-poke-epoch.c:80`, `smp_text_poke_quiescent_transaction`; `kernel/arch/x86/kernel/text-poke-epoch.c:21`, `text_poke_quiescent_update` | formal/Instances/Examples/x86_publication.c::main; runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM) | R6: normal coherent aligned TSO + serialization; no full Linux/NMI/MMIO/patch-byte/compiler/JIT proof.  Code/test path status: [M12](#M12), [M13](#M13), [M41](#M41). Existing theorem premises and gap remain. |
| F5 switch linearizability | A well-formed switch-model trace preserves invocation/response and ordinary calls in the atomic specification with fixed operation snapshots. | `Replacement.X86Switch.switch_linearizability`; `formal/Core/X86Switch.lean:181` | `kernel/arch/x86/kernel/text-poke-epoch.c:80`, `smp_text_poke_quiescent_transaction`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply` | formal/Instances/Examples/x86_publication.c::main; runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM) | R6: commit requires every modeled operation idle; stopping CPUs alone is insufficient. Native execution/encoding and JIT refinement remain open.  Code/test path status: [M12](#M12), [M13](#M13), [M18](#M18), [M41](#M41). Existing theorem premises and gap remain. |
| F6 late-bound state/version consistency | Well-formed finite and explicit infinite live rule histories refine fixed-root operation traces, including inner calls and inherited queued descendants. | `Replacement.RuleSelection.guarantee_one`; `formal/Core/RuleSelection.lean:336`<br>`Replacement.RuleSelection.infinite_consistency`; `formal/Core/RuleSelection.lean:254` | `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`; `kernel/kernel/ebpfos/kernel_rule.c:282`, `ebpfos_rule_cache_resolve`; `kernel/kernel/ebpfos/kernel_rule.c:323`, `ebpfos_rule_cache_quiescent_inherit` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions; runtime/tests/test_kernel_rule_kvm.py::test_shared_pointer_operation_consistency (KVM); formal/Instances/Examples/late_rules.c::main | R7: APIs/focused queue controls exist; complete original Linux boundary/callback/queue integration and native refinement are not proved.  Code/test path status: [M06](#M06), [M20](#M20), [M40](#M40). Existing theorem premises and gap remain. |
| F6 selected-scope memory refinement | A body admitted by ScopeCertificate has the same command result and visible post-heap in the selected scope projection. This is one-step, not a new whole-trace non-interference theorem. | `Replacement.RuleSelection.selected_memory_projection`; `formal/Core/RuleSelection.lean:318` | Partial scope/authority counterparts: `kernel/kernel/ebpfos/kernel_rule.c:282`, `ebpfos_rule_cache_resolve`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority` | tools/componentizer/effects/test_field_certificate.py; runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (KVM) | R7: full physical region/footprint certificate remains assumed; field permission/rule selection alone is insufficient.  Code/test path status: [M16](#M16), [M20](#M20), [M40](#M40), [M61](#M61). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| F6 mixed local composition | MixedEvidence, covered resident members and accepted initial envelope preserve invariant and fixed-root trace through checked rule histories. | `Replacement.RuleSelection.mixed_composition`; `formal/Core/RuleSelection.lean:359` | Partial invariant admission: `runtime/link/state_admission.c:5`, `rt_state_families`; `kernel/kernel/ebpfos/kernel_rule.c:282`, `ebpfos_rule_cache_resolve` | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (KVM) | R7: scalar intervals are partial evidence; arbitrary invariants/effects and native peer contracts remain premises.  Code/test path status: [M20](#M20), [M28](#M28), [M40](#M40), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| F6 composition across graph epochs | Finite and explicit infinite histories of inherited work, rule changes, graph movement/failure and retained return refine one fixed-root reference stream. | `Replacement.RuleTransfer.consistency`; `formal/Core/RuleTransfer.lean:109`<br>`Replacement.RuleTransfer.infinite_consistency`; `formal/Core/RuleTransfer.lean:120` | Illustration: `formal/Instances/Examples/late_graph.c:40`, `main`; product invalidation: `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume` | formal/Instances/Examples/late_graph.c::main | R7, R8: no complete product rule/graph bridge. Movement requires active AND queued drain, not an idle cache.  Code/test path status: [M05](#M05), [M22](#M22). Existing theorem premises and gap remain. |
| F6 current graph/roots transfer | Actual valid reservation, old ownership and complete typed current graph/roots derive target representation, root rewrite, defaults and older-memory frame. | `Replacement.RuleTransfer.allocated_graph`; `formal/Core/RuleTransfer.lean:132` | Illustration: `formal/Instances/Examples/native_graph.c:39`, `native_prepare`; `formal/Instances/Examples/native_graph.c:51`, `native_roots` | formal/Instances/Examples/late_graph.c::main | R5, R8: payload theorem; operational publication additionally requires Drained. Linux root discovery/hidden aliases remain open.  Code/test path status: [M05](#M05), [M07](#M07). Existing theorem premises and gap remain. |
| F6 current graph/roots rollback | Current typed graph/roots return to original placement without new allocation; publication advances policy epoch. Old data values are not restored. | `Replacement.RuleTransfer.retained_graph`; `formal/Core/RuleTransfer.lean:151` | Illustration: `formal/Instances/Examples/native_graph.c:29`, `native_copy`; `formal/Instances/Examples/native_graph.c:51`, `native_roots`; related invalidation: `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume` | formal/Instances/Examples/late_graph.c::main | R5, R8: transition needs drained active/queued work, retained storage and matching code/layout contracts.  Code/test path status: [M05](#M05), [M07](#M07), [M22](#M22). Existing theorem premises and gap remain. |

### Remaining implementation obligations

- **R1 - retained return:** saved providers/storage, required-entry coverage,
  affected operation boundaries and released dependency leases are premises.
  Current data, ownership and accumulated proof tiers survive return; past I/O
  is not undone. Failed-transaction backup restoration is distinct from accepted
  current-data rollback. Counted paths do not establish Linux completion times.
- **R2 - migration correspondence:** safe order, complete plan/readiness,
  defaults, widths, capacities, address fit and lifetimes must match the actual
  generated code. Same-buffer C illustrations and separate-buffer product
  capture/commit do not supply a general generated-loop refinement certificate.
  Exact cleared byte return needs an originally zero spare tail; otherwise use
  retained-value/frame results instead of claiming every old byte is restored.
- **R3 - instance boundary:** checked eBPFOS fragments cover exported MOV/EXIT
  bodies and original scalar field stores. General frontend/extractor fidelity,
  x86 JIT, native lifecycle/ownership, borrow acquisition and arbitrary body
  contracts remain explicit. Plugin/TCP examples have no mechanized C bridge.
  Local batch conversion proves no remote atomicity, crash durability, consensus
  or delivery progress. The historical scalar build recipe names
  `runtime/tests/scalar_leaf_check.c`, absent from the current checkout;
  current cgroup controls are deployment analogues, not a fresh run of it.
- **R4 - paper integration:** F4 records theorem references and scope; it adds
  no guarantee or stronger code coverage. This revision changes this mapping,
  not the paper, design or milestone status. It is ready for the coordinator's
  M7 review, not a declaration that all proof-to-native gaps are eliminated.
- **R5 - native graphs:** initial live arena ownership, complete typed graph/
  roots and retained original storage are contracts. Native C illustrates a
  finite three-field instance. The related contained-graph product generator
  uses typed C selectors and has no general refinement proof to this forwarding
  executor. Hidden pointers, arbitrary allocators, early free and arbitrary
  address observations remain outside the proved bridge.
- **R6 - x86 publication:** FIFO stores, locked stop acknowledgments, completion
  visibility and instruction serialization have native stop_machine/release-
  acquire/sync_core counterparts. `X86Switch.Step.commit` additionally requires
  every modeled CPU operation idle. `stop_machine` alone does not establish
  that premise; normal product updates can retain old frames and object maps.
  A bridge distinguishing those retained/affected operations is still missing.
  Complete participants and operation/code boundaries remain required.
  Normal TSO does not cover NMI users, MMIO,
  non-temporal stores, mixed-size tearing, arbitrary patch bytes, compiler/JIT
  correctness or the full Linux memory model.
- **R7 - rules/scopes/composition:** resolution, inherited caches, epoch
  invalidation and references exist, with focused work/timer/NET_RX, cgroup,
  sampling and shared-pointer controls. Complete discovery/integration of all
  original Linux outer/inner/queued boundaries and code lifetimes is not proved.
  Full physical scope/footprint and local effect certificates remain required.
  Scalar intervals alone prove neither arbitrary effect independence nor
  cross-scope non-interference. F6 selected-memory projection is a command
  theorem; its composition result states the separately proved history scope.
- **R8 - rule/graph join:** successful movement/return requires **active and
  queued work drained**; quiet outer caches alone are insufficient. Complete
  current graph/roots and matching method/layout contracts are needed. Model
  publication advances the epoch; task resume/cache quiescence are partial
  concrete counterparts, not complete Linux graph-epoch integration. Infinite
  consistency assumes an explicit allowed stream, not a finite stress result.

### Review validation

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `make formal`: **Build completed successfully**, using the pinned Workspace
  toolchain and `lake build --wfail`.
- Built and ran existing `inplace-records`, `native-graph`, `x86-publication`
  and `late-graph` targets from `formal/Instances/Examples/Makefile`, with
  `clang-18 -O2 -std=c11 -Wall -Wextra -Werror`: **all four passed**.
  Temporary binaries were removed. These are host illustrations, not new KVM
  evidence or source/JIT proofs.
- All 35 selected fully qualified Lean names resolve in a temporary import/
  `#check` probe using `ELAN_HOME=/workspaces/elan`. Complete source signatures,
  line numbers and summary links were checked, including statements containing
  top-level `let` assignments. Exact signatures are retained below.
  Existing KVM paths and historical
  experiment analyses are references, with no new guest execution claimed.
- `git diff --check`: passed for the owned mapping.
- No tests, runtime mechanisms, limits, schedulers, wrappers or proof/design
  edits are added. Only `formal/mapping.md` is committed.

<details>
<summary>Exact signatures of selected top-level guarantees</summary>

`Replacement.EvolvingBytes.complete_return` (`formal/Core/EvolvingByteReturn.lean:111`):

```lean
theorem complete_return {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (widths : WordRunning.Widths body)
    {s current : World} {trace : List RunningObservation} (capability : RollbackCapability)
    (captured : capability.before = s.metadata.bindings) (defaults : DefaultsFit s.format)
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout [capability]) s trace current)
    (quiet : ∀ thread, current.metadata.threads thread = none)
    (ordered : DependentsGone current.metadata.registry capability.transaction.writes)
    (required : List Key)
    (oldProvided : ∀ key ∈ required, touches capability.transaction.writes key → ∃ provider, capability.before key = some provider)
    (runnable : Runnable required current.metadata.resident current.metadata.bindings)
    (id : Nat) (fresh : current.metadata.requests id = none) :
    ∃ final, Evolution.Steps (AvailableStep certificate invariants layout [capability] required)
      ((inversePatch capability.transaction.writes capability.before).length + 4) current
      [.switching (.invoke id capability.transaction.scope), .switching (.response id true)] final ∧
      EvolutionTrust.WellFormed certificate invariants layout (project final) ∧
      final.format = s.format ∧ final.metadata.requests id = none ∧
      final.metadata.tier = current.metadata.tier ∧ final.metadata.admitted = current.metadata.admitted ∧
      final.metadata.objects = current.metadata.objects ∧ final.metadata.references = current.metadata.references ∧
      final.format.decode (WordMemory.view final.bytes) = current.format.decode (WordMemory.view current.bytes) ∧
      (∀ key, touches capability.transaction.writes key → final.metadata.bindings key = capability.before key) ∧
      (∀ key, ¬ touches capability.transaction.writes key → final.metadata.bindings key = current.metadata.bindings key)
```

`Replacement.InPlace.epoch` (`formal/Core/InPlaceReturn.lean:18`):

```lean
theorem epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none (prepared s format plan)
```

`Replacement.InPlace.available_future` (`formal/Core/InPlaceReturn.lean:48`):

```lean
theorem available_future {body certificate invariants layout held required s after trace n}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required)
      n (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (plan : List Move) (safe : Safe plan) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format s.bytes plan) :
    ∃ u, Evolution.Steps (EvolvingBytes.AvailableStep certificate invariants layout held required)
      n (prepared s format plan) trace u ∧ EvolvingBytes.project u = after ∧ u.format = format
```

`Replacement.InPlace.round_trip` (`formal/Core/InPlaceReturn.lean:151`):

```lean
theorem round_trip (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (emptyTail : ∀ cell, base + 2 * count ≤ cell → cell < base + 3 * count → WordMemory.view bytes cell = 0) :
    execute (returnAndClear count base) (execute (grow count base added) bytes) = bytes
```

`Replacement.InPlace.return_ignores_added` (`formal/Core/InPlaceReturn.lean:178`):

```lean
theorem return_ignores_added (one two : Bytes.Memory) (count base : Nat)
    (retained : ∀ record, record < count → ∀ field, field < 2 →
      WordMemory.view one (base + 3 * record + field + 1) = WordMemory.view two (base + 3 * record + field + 1))
    (ambient : ∀ cell, cell < base ∨ base + 3 * count ≤ cell → WordMemory.view one cell = WordMemory.view two cell) :
    execute (returnAndClear count base) one = execute (returnAndClear count base) two
```

`Replacement.FiniteTransfer.preserves_state` (`formal/Core/FiniteReturn.lean:19`):

```lean
theorem preserves_state (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (values : Valid s format plan) (ready : Ready s format target plan) :
    EvolvingBytes.project (prepared s format target plan) = EvolvingBytes.project s
```

`Replacement.FiniteTransfer.available_future` (`formal/Core/FiniteReturn.lean:60`):

```lean
theorem available_future {body certificate invariants layout held required s after trace n}
    (widths : WordRunning.Widths body)
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (EvolvingBytes.project s))
    (run : Evolution.Steps (EvolutionTrust.AvailableStep certificate invariants layout held required)
      n (EvolvingBytes.project s) trace after)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan) :
    ∃ u, Evolution.Steps (EvolvingBytes.AvailableStep certificate invariants layout held required)
      n (prepared s format target plan) trace u ∧ EvolvingBytes.project u = after ∧ u.format = format
```

`Replacement.EBPFOS.certified_entry_guarantees` (`formal/Instances/EBPFOS/Entry.lean:98`):

```lean
theorem certified_entry_guarantees (value : Provider → Entry → Nat) (regions : Regions)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (base : State) (thread : ThreadId) (operation : Operation) (entry : Entry) (provider : Provider)
    (wf : WellFormed base) (active : base.threads thread = some operation)
    (declared : entry ∈ operation.entries) (bound : base.bindings ⟨operation.scope, entry⟩ = some provider)
    (published : ∀ key p, base.bindings key = some p → members p)
    {s u : Scalar.Machine} {trace : List Nat}
    (certificate : Scalar.Certificate code (value provider entry))
    (initial : Scalar.Invariant (value provider entry) s)
    (accepted : allRepresentations members invariants s.heap)
    (run : Execution (Scalar.Step code) s trace u) :
    u.heap = s.heap ∧
    VersionConsistent (leafBody value) (entryView base thread operation (Scalar.decode s))
      (trace.map (entryEvent thread operation entry provider)) ∧
    allRepresentations members invariants (entryView base thread operation (Scalar.decode u)).heap ∧
    ∀ sc, Execution (IsolatedStep (leafBody value) regions sc)
      (scopeView regions sc (entryView base thread operation (Scalar.decode s)))
      ((trace.map (entryEvent thread operation entry provider)).filter (fun event => eventScope event == sc))
      (scopeView regions sc (entryView base thread operation (Scalar.decode u)))
```

`Replacement.EBPFOS.InPlaceCopy.plan_store` (`formal/Instances/EBPFOS/InPlace.lean:8`):

```lean
theorem plan_store {program offset writable authorized}
    (certificate : FieldWriter.Certificate program offset) (bytes : Bytes.Memory)
    (move : FiniteTransfer.Move) (rest : List FiniteTransfer.Move)
    (argument : FieldWriter.Word) (size : Nat)
    (borrow : FieldWriter.Borrow writable authorized argument size offset)
    (resolved : argument.toNat + offset = WordMemory.address move.target) :
    Execution (FieldWriter.Step program)
      ⟨0, argument, BitVec.ofNat 64 (move.input.value bytes).toNat, bytes, false⟩
      [(WordMemory.address move.target, move.input.value bytes)]
      ⟨2, argument, BitVec.ofNat 64 (move.input.value bytes).toNat,
        Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes), true⟩ ∧
    InPlace.Step ⟨move :: rest, bytes⟩ none
      ⟨rest, Bytes.write bytes (WordMemory.address move.target) (move.input.value bytes)⟩ ∧
    ∀ index, index < 4 → authorized (WordMemory.address move.target + index)
```

`Replacement.Plugin.tenant_guarantees` (`formal/Instances/PluginHost/Guarantees.lean:70`):

```lean
theorem tenant_guarantees {s u : State} {trace : List Event}
    (wf : WellFormed s) (initial : s.heap 7 ≤ 1)
    (run : Execution (CertifiedRunningStep tenantScope (representationEnvelope members representation)) s trace u) :
    VersionConsistent tenantBody s trace ∧ allRepresentations members representation u.heap ∧
    ∀ sc, Execution (IsolatedStep tenantBody regions sc) (scopeView regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView regions sc u)
```

`Replacement.Plugin.InPlaceHost.growth_epoch` (`formal/Instances/PluginHost/InPlace.lean:24`):

```lean
theorem growth_epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (count : Nat) (added : Bytes.Word) (original : ∀ cell, s.format.address cell = cell)
    (supported : ∀ cell : Nat, 2 * count ≤ cell → WordMemory.view s.bytes cell = 0)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      (InPlace.prepared s (FiniteCopy.format count added) (InPlace.grow count 0 added))
```

`Replacement.Plugin.InPlaceHost.return_epoch` (`formal/Instances/PluginHost/InPlace.lean:79`):

```lean
theorem return_epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (count : Nat) (added : Bytes.Word) (current : s.format = FiniteCopy.format count added)
    (supported : ∀ cell : Nat, 3 * count ≤ cell → WordMemory.view s.bytes cell = 0)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      (InPlace.prepared s Memory.original (InPlace.returnAndClear count 0))
```

`Replacement.Rolling.InPlaceBatch.payload` (`formal/Instances/RollingUpgrade/InPlace.lean:7`):

```lean
theorem payload (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (record field : Nat) (live : record < count) (retained : field < 2) :
    WordMemory.view (InPlace.execute (InPlace.grow count base added) bytes)
      (base + 3 * record + (field + 1)) = WordMemory.view bytes (base + 2 * record + field)
```

`Replacement.Rolling.InPlaceBatch.current_return` (`formal/Instances/RollingUpgrade/InPlace.lean:14`):

```lean
theorem current_return (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (retained : field < 2) :
    WordMemory.view (InPlace.execute (InPlace.returnAndClear count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1)
```

`Replacement.Rolling.rolling_composition` (`formal/Instances/RollingUpgrade/Model.lean:50`):

```lean
theorem rolling_composition {s u : Network} {trace : List Observation}
    (initial : Accepts s) (run : Execution (ResourceStep protocol) s trace u) : Accepts u
```

`Replacement.Rolling.Versioned.versioned_trace_equivalence` (`formal/Instances/RollingUpgrade/Consistency.lean:65`):

```lean
theorem versioned_trace_equivalence {s u trace} (fixed : FixedRequests s) (accepted : Accepts s.data)
    (run : Execution (Step .live) s trace u) :
    Execution (Step .fixed) s trace u ∧ FixedRequests u ∧ Accepts u.data
```

`Replacement.Rolling.Versioned.infinite_versioned_consistency` (`formal/Instances/RollingUpgrade/Consistency.lean:75`):

```lean
theorem infinite_versioned_consistency (states : Nat → Cluster) (labels : Nat → Option Packet)
    (fixed : FixedRequests (states 0)) (accepted : Accepts (states 0).data)
    (run : Run (Step .live) states labels) :
    Run (Step .fixed) states labels ∧ (∀ n, FixedRequests (states n) ∧ Accepts (states n).data)
```

`Replacement.PointerTransfer.native_transfer` (`formal/Core/PointerTransfer.lean:174`):

```lean
theorem native_transfer {objects fields} (old : Placement objects fields) (arena : Arena) (valid : Valid arena)
    (layout : Layout fields) {next after} (success : @reserve objects fields arena valid layout = some (next, after))
    (older : old.base + (old.layout.capacity + 1) * objects ≤ arena.next)
    (kind : Index objects fields → Kind) (graph : Index objects fields → Value objects fields)
    (memory : Memory) (types : ∀ index, (graph index).kind = kind index) (represented : Represents old graph memory) :
    Valid after ∧
    let initialized := fill next.base ((layout.capacity + 1) * objects) 0 memory
    let final := copy old next kind (indices objects fields) initialized
    Represents next graph final ∧
    (∀ point, point < arena.next → final point = memory point) ∧
    (∀ point, next.base ≤ point → point < next.base + (layout.capacity + 1) * objects →
      (∀ index, point ≠ cell next index) → final point = 0)
```

`Replacement.PointerTransfer.roots_transfer` (`formal/Core/PointerTransfer.lean:151`):

```lean
theorem roots_transfer {objects fields} (old next : Placement objects fields) (roots : List (Reference objects fields)) :
    (roots.map (encode old)).map (rewrite (table old next)) = roots.map (encode next)
```

`Replacement.PointerTransfer.retained_return` (`formal/Core/PointerTransfer.lean:200`):

```lean
theorem retained_return {objects fields} (original current : Placement objects fields) (kind : Index objects fields → Kind)
    (graph : Index objects fields → Value objects fields) (memory : Memory)
    (separate : Separated original current) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents current graph memory) :
    Represents original graph (copy current original kind (indices objects fields) memory)
```

`Replacement.X86Switch.stopped_publication` (`formal/Core/X86Switch.lean:192`):

```lean
theorem stopped_publication (start parked : X86Stop.State Location Value)
    (participants : List Nat) (stopTrace : List Unit)
    (initialInvariant : X86Stop.Invariant start)
    (stopped : Execution X86Stop.Step start stopTrace parked)
    (acknowledged : ∀ cpu ∈ participants, parked.acknowledged cpu = true)
    (outside : ∀ cpu, cpu ∉ participants → parked.machine.buffers cpu = [])
    (leader reader : Nat) (patch : Patch) (final : TSOPublication.State Location Value)
    (publicationTrace : List (X86TSO.Event Location Value))
    (run : Execution (TSOPublication.Step leader)
      ⟨parked.machine, writes patch ++ [(none, done)]⟩ publicationTrace final)
    (fresh : parked.machine.memory none = none)
    (leaderDrain : reader = leader → final.machine.buffers reader = [])
    (observed : read final.machine reader none = done) :
    image final.machine.memory = applyPatch patch (image parked.machine.memory)
```

`Replacement.X86Switch.switch_linearizability` (`formal/Core/X86Switch.lean:181`):

```lean
theorem switch_linearizability {s u trace} (wf : WellFormed s) (run : Execution Step s trace u) :
    WellFormed u ∧ Execution SpecStep (project s) trace (project u)
```

`Replacement.RuleSelection.guarantee_one` (`formal/Core/RuleSelection.lean:336`):

```lean
theorem guarantee_one {Context Resource Observation} {body : Behavior Resource Observation} {s u trace}
    (wf : @WellFormed Context Resource s) (run : Execution (Step body .live) s trace u) :
    VersionConsistent body s trace
```

`Replacement.RuleSelection.infinite_consistency` (`formal/Core/RuleSelection.lean:254`):

```lean
theorem infinite_consistency {Context Resource Observation} {body : Behavior Resource Observation}
    (states : Nat → State Context Resource) (labels : Nat → Option (Event Observation))
    (wf : WellFormed (states 0)) (run : Run (Step body .live) states labels) :
    (∀ n, WellFormed (states n)) ∧ Run (Step body .fixed) states labels
```

`Replacement.RuleSelection.selected_memory_projection` (`formal/Core/RuleSelection.lean:318`):

```lean
theorem selected_memory_projection {body : Body} (cert : ScopeCertificate body)
    (choice : Choice) (provider : Provider) (entry localState : Nat) (heap nextHeap : Heap)
    (observation : Command × Nat) (next : Nat)
    (admitted : cert.admitted choice.scope provider)
    (actual : memoryBody body provider entry localState heap observation nextHeap next) :
    heapView cert.regions choice.scope nextHeap =
      (execute observation.1 (heapView cert.regions choice.scope heap)).1 ∧
    observation.2 = (execute observation.1 (heapView cert.regions choice.scope heap)).2
```

`Replacement.RuleSelection.mixed_composition` (`formal/Core/RuleSelection.lean:359`):

```lean
theorem mixed_composition {Context} {body : Body} {env : Envelope} {s u : State Context Heap} {trace}
    (evidence : MixedEvidence body env) (wf : WellFormed s) (valid : env.invariant s.resource)
    (run : Execution (CheckedStep body env) s trace u) :
    WellFormed u ∧ env.invariant u.resource ∧ Execution (Step (memoryBody body) .fixed) s trace u
```

`Replacement.RuleTransfer.consistency` (`formal/Core/RuleTransfer.lean:109`):

```lean
theorem consistency {Context Observation} {body : Behavior Resource Observation} {s u trace}
    (wf : @RuleSelection.WellFormed Context Resource s) (run : Execution (Step body .live) s trace u) :
    RuleSelection.WellFormed u ∧ Execution (Step body .fixed) s trace u
```

`Replacement.RuleTransfer.infinite_consistency` (`formal/Core/RuleTransfer.lean:120`):

```lean
theorem infinite_consistency {Context Observation} {body : Behavior Resource Observation}
    (states : Nat → RuleSelection.State Context Resource)
    (labels : Nat → Option (RuleSelection.Event Observation))
    (wf : RuleSelection.WellFormed (states 0)) (run : Run (Step body .live) states labels) :
    (∀ n, RuleSelection.WellFormed (states n)) ∧ Run (Step body .fixed) states labels
```

`Replacement.RuleTransfer.allocated_graph` (`formal/Core/RuleTransfer.lean:132`):

```lean
theorem allocated_graph {Context objects fields} (s : RuleSelection.State Context Resource)
    (rule : Context → Choice) (old : Placement objects fields) (layout : Layout fields)
    (next : Placement objects fields) (after : Arena) (kind : Index objects fields → Kind)
    (valid : Valid s.resource.arena) (allocated : reserve s.resource.arena valid layout = some (next, after))
    (owned : old.base + (old.layout.capacity + 1) * objects ≤ s.resource.arena.next)
    (graph : Index objects fields → Value objects fields) (roots : List (Reference objects fields))
    (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents old graph s.resource.memory) (rooted : s.resource.roots = roots.map (encode old)) :
    let result := publish s rule (prepared old next layout after kind s.resource)
    Valid result.resource.arena ∧ Represents next graph result.resource.memory ∧
      result.resource.roots = roots.map (encode next) ∧
      (∀ point, point < s.resource.arena.next → result.resource.memory point = s.resource.memory point) ∧
      (∀ point, next.base ≤ point → point < next.base + (layout.capacity + 1) * objects →
        (∀ index, point ≠ cell next index) → result.resource.memory point = 0)
```

`Replacement.RuleTransfer.retained_graph` (`formal/Core/RuleTransfer.lean:151`):

```lean
theorem retained_graph {Context objects fields} (s : RuleSelection.State Context Resource)
    (rule : Context → Choice) (current original : Placement objects fields) (kind : Index objects fields → Kind)
    (separate : Separated original current) (graph : Index objects fields → Value objects fields)
    (roots : List (Reference objects fields)) (types : ∀ index, (graph index).kind = kind index)
    (represented : Represents current graph s.resource.memory) (rooted : s.resource.roots = roots.map (encode current)) :
    let result := publish s rule (returned current original kind s.resource)
    Represents original graph result.resource.memory ∧ result.resource.roots = roots.map (encode original) ∧
      result.resource.arena = s.resource.arena
```

`Replacement.running_system_guarantees` (`formal/Core/Composition.lean:119`):

```lean
theorem running_system_guarantees {body : Body} (cert : ScopeCertificate body)
    (env : Envelope) (evidence : MixedEvidence body env)
    {s u : State} {trace : List Event} (wf : WellFormed s) (valid : env.invariant s.heap)
    (run : Execution (CertifiedRunningStep cert env) s trace u) :
    VersionConsistent body s trace ∧ env.invariant u.heap ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u)
```

`Replacement.per_scope_refinement` (`formal/Core/Separation.lean:238`):

```lean
theorem per_scope_refinement {body : Body} (cert : ScopeCertificate body) (sc : Scope)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (run : Execution (SeparatedStep cert) s trace u) :
    Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u)
```

`Replacement.local_noninterference` (`formal/Core/Separation.lean:56`):

```lean
theorem local_noninterference (regions : Regions) (sc : Scope) (h k : Heap)
    (c : Command) (access : Access regions sc c)
    (same : heapView regions sc h = heapView regions sc k) :
    (execute c h).2 = (execute c k).2 ∧
    heapView regions sc (execute c h).1 = heapView regions sc (execute c k).1
```

`Replacement.switch_linearizability` (`formal/Core/Linearization.lean:106`):

```lean
theorem switch_linearizability {s u : SwitchMachine} {trace : List SwitchObservation}
    (run : Execution SwitchStep s trace u) : Execution AtomicStep (atomicView s) trace (atomicView u)
```

`Replacement.two_version_composition` (`formal/Core/TwoVersion.lean:109`):

```lean
theorem two_version_composition {body : Body} (scopeCertificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (initial : allRepresentations members invariants s.heap)
    (run : Execution (CertifiedRunningStep scopeCertificate (representationEnvelope members invariants)) s trace u) :
    VersionConsistent body s trace ∧ allRepresentations members invariants u.heap ∧
    ∀ sc, Execution (IsolatedStep body scopeCertificate.regions sc) (scopeView scopeCertificate.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scopeCertificate.regions sc u)
```

</details>

## Earlier F1 supporting detail

The tables and increment validation notes below are retained from the prior
broader inventory. Their then-current partial-mapping statements are historical;
the review scope and summary above are the current handoff. No further F1
lemma inventory is required for this review.

## F1: one-buffer transfer and finite record ordering

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| input_frame | An allowed store leaves a remaining input value unchanged. | `Replacement.InPlace.input_frame`; `formal/Core/InPlaceTransfer.lean:20` | none; the generic input/plan executor has no product counterpart | none | G1: abstract input lemma; the record illustration is not a generic executor.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| refines | Safe order and agreement on remaining inputs imply current-heap execution equals immutable-source copying. | `Replacement.InPlace.refines`; `formal/Core/InPlaceTransfer.lean:35` | none; snapshot counterpart: `runtime/link/epoch_capture.h:67`, `rt_epoch_snapshot_capture_all` | none | G1, G2: no general safe-plan extractor or C-loop refinement certificate.  Code/test path status: [M25](#M25). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| snapshot | A safe plan executed on one heap equals copying from that heap held immutable. | `Replacement.InPlace.snapshot`; `formal/Core/InPlaceTransfer.lean:50` | none; separated-buffer counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none | G1, G2: product capture/commit does not instantiate one-buffer execution.  Code/test path status: [M27](#M27). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| terminates | A plan of length N has a complete execution of exactly N modeled stores. | `Replacement.InPlace.terminates`; `formal/Core/InPlaceTransfer.lean:58` | none; finite record counterpart: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`, and `:13`, `inplace_compact` | none | G3: no native instruction, store-count or termination correspondence.  Code/test path status: [M03](#M03). Existing theorem premises and gap remain. |
| remaining | Each modeled write reduces the pending-plan length by exactly one. | `Replacement.InPlace.remaining`; `formal/Core/InPlaceTransfer.lean:64` | none; the product has no pending `InPlace.Cursor` | none | G3: a C loop index is not a proved model cursor.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| wrong_order_loses_input | Writing constant 7 before reading cell 0 yields 7, whereas the saved-input specification yields 11. | `Replacement.InPlace.wrong_order_loses_input`; `formal/Core/InPlaceTransfer.lean:68` | none; negative fixture only | tests/test_inplace_records.py::test_inplace_records_order_and_frame (bad_input) | G1: checked counterexample, not an implementing production mechanism.  Code/test path status: [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| grow_safe | Reversed growth order satisfies the no-earlier-write/later-read condition for every count/base/default. | `Replacement.InPlace.grow_safe`; `formal/Core/InPlaceRecords.lean:12` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: descending order exists in the illustration; arbitrary C/extracted-plan correspondence is open.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| compact_safe | Forward compaction order satisfies that condition for every count/base. | `Replacement.InPlace.compact_safe`; `formal/Core/InPlaceRecords.lean:21` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: ascending order exists in the illustration; arbitrary C/extracted-plan correspondence is open.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| reverse_copy | Reversing a plan with distinct destinations preserves immutable-source copy results. | `Replacement.InPlace.reverse_copy`; `formal/Core/InPlaceRecords.lean:29` | none; no product snapshot-plan reversal | none | G1: algebraic plan lemma; testing a replacement Python/C model would not exercise product code.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| grow_snapshot | In-place reversed growth equals the forward immutable-source population specification. | `Replacement.InPlace.grow_snapshot`; `formal/Core/InPlaceRecords.lean:42` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow`; snapshot counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: native example checks fields against original bytes; no product in-place refinement.  Code/test path status: [M03](#M03), [M27](#M27), [M49](#M49). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| compact_snapshot | In-place compaction equals copying the current retained fields from an immutable source. | `Replacement.InPlace.compact_snapshot`; `formal/Core/InPlaceRecords.lean:47` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G2: finite example checks current fields; no product in-place refinement.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| grow_word | Every live grown record contains the added default then both original retained words. | `Replacement.InPlace.grow_word`; `formal/Core/InPlaceRecords.lean:51` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 22-29) | G1, G2: arbitrary counts/fields are proved only for the Lean algorithm.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| compact_word | Every compacted retained field equals its current source field at offset 3*r+f+1. | `Replacement.InPlace.compact_word`; `formal/Core/InPlaceRecords.lean:58` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 38-45) | G1, G2: current data is checked; native/compiler correspondence remains open.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| grow_frame | Every byte outside the three-word-per-record growth arena is unchanged. | `Replacement.InPlace.grow_frame`; `formal/Core/InPlaceRecords.lean:65` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (existing example lines 23-24) | G1, G4: example guard comparisons are finite, not all-address ownership proofs.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| compact_frame | Every byte outside the two-word-per-record compaction target is unchanged, including its unused tail. | `Replacement.InPlace.compact_frame`; `formal/Core/InPlaceRecords.lean:71` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact`; different product behavior: `runtime/link/epoch_snapshot.h:57`, `rt_epoch_snapshot_write` | tests/test_inplace_records.py::test_inplace_records_order_and_frame | G1, G5: existing example checks the tail; added host control checks both outer guards. Product commit clears managed tail bytes.  Code/test path status: [M03](#M03), [M27](#M27), [M49](#M49). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| grow_length | The growth plan contains exactly 3*count moves. | `Replacement.InPlace.grow_length`; `formal/Core/InPlaceRecords.lean:77` | none; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` has three C assignments per iteration | none | G3: no actual-store counting or compiler correspondence; functional output cannot establish a store count.  Code/test path status: [M03](#M03). Existing theorem premises and gap remain. |
| compact_length | The compaction plan contains exactly 2*count moves. | `Replacement.InPlace.compact_length`; `formal/Core/InPlaceRecords.lean:80` | none; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` has two C assignments per iteration | none | G3: no actual-store counting or compiler correspondence.  Code/test path status: [M03](#M03). Existing theorem premises and gap remain. |
| forward_order_loses_fields | For one record, unsafe forward order destroys 11/22 into 7/7; reversed growth preserves 11/22. | `Replacement.InPlace.forward_order_loses_fields`; `formal/Core/InPlaceRecords.lean:85` | none in product; correct illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (bad_fields/good_fields) | G1: the negative fixture is deliberately unsafe and is not a product migration.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| grow_bounds | Every growth target lies in [base,base+3*count); each saved source lies in [base,base+2*count). | `Replacement.InPlace.grow_bounds`; `formal/Core/InPlaceRecords.lean:94` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:4`, `inplace_grow` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (finite allocation/guards only) | G4: no native address-fit, capacity, lifetime or all-access instrumentation certificate.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |
| compact_bounds | Every compaction target lies in [base,base+2*count); each saved source lies in [base,base+3*count). | `Replacement.InPlace.compact_bounds`; `formal/Core/InPlaceRecords.lean:109` | none in product; illustration: `formal/Instances/Examples/inplace_records.c:13`, `inplace_compact` | tests/test_inplace_records.py::test_inplace_records_order_and_frame (finite allocation/guards only) | G4: guards cannot establish read bounds; native pointer/capacity/lifetime correspondence is open.  Code/test path status: [M03](#M03), [M49](#M49). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_inplace_records_order_and_frame`; historical result is not current coverage. |

### Gaps

- **G1 ? model/product connection:** the arbitrary `List Move`/`Safe` executor
  and its two-to-three-word record specialization have no identified product
  in-place implementation. The C illustration follows the intended record
  order, but there is no whole-C-function/extracted-loop refinement proof.
  Abstract input/frame/reversal lemmas therefore have no product test to add;
  a surrogate executor would only test a second implementation of the model.
- **G2 ? source and deployment:** no concrete generated plan exports the
  required safe ordering/input-agreement certificate for arbitrary migrations.
  Separate snapshot buffers avoid the ordering hazard by a different mechanism.
  Tests of their capture/commit path cannot close this one-buffer gap.
- **G3 ? work:** lengths and decreasing cursors count Lean word-store steps.
  Existing C loops and a terminating finite test do not establish exact native
  store counts or general source termination. Instrumenting a new model/copy
  would not prove correspondence to compiled code; this remains a gap rather
  than a synthetic counter test.
- **G4 ? native memory:** Nat cell bounds do not supply machine-address fit,
  live reserved capacity, object ownership, complete read bounds or lifetime.
  The existing native illustration has finite guards. These declarations do
  not prove compiler/JIT correctness, arbitrary pointer graphs or weak memory.
- **G5 ? tail semantics:** `inplace_compact` leaves unused tail bytes current;
  `rt_epoch_snapshot_write` explicitly zeroes `[target_bytes, storage_bytes)`.
  Do not map that product function to `compact_frame` without this difference.
  The separate `InPlaceReturn` cleared-return theorems still need mapping.

### Exact declarations

These signatures are transcribed from the two Lean sources (proof bodies
omitted), in their original `namespace Replacement.InPlace` with
`open FiniteTransfer`. The source locations in the table identify each proof.

`formal/Core/InPlaceTransfer.lean`:

```lean
theorem input_frame (bytes : Bytes.Memory) (written : Nat) (value : Bytes.Word) (input : Input)
    (separate : Avoid input written) :
    input.value (Bytes.write bytes (WordMemory.address written) value) = input.value bytes

theorem refines (source current : Bytes.Memory) (plan : List Move) (safe : Safe plan)
    (agree : ∀ move ∈ plan, move.input.value source = move.input.value current) :
    execute plan current = copy source plan current

theorem snapshot (bytes : Bytes.Memory) (plan : List Move) (safe : Safe plan) :
    execute plan bytes = copy bytes plan bytes

theorem terminates (bytes : Bytes.Memory) (plan : List Move) :
    Evolution.Steps Step plan.length ⟨plan, bytes⟩ [] ⟨[], execute plan bytes⟩

theorem remaining {before after event} (step : Step before event after) :
    after.pending.length + 1 = before.pending.length

theorem wrong_order_loses_input :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else 0)
    let plan : List Move := [⟨0, .constant 7⟩, ⟨1, .saved 0⟩]
    WordMemory.view (execute plan bytes) 1 = 7 ∧
    WordMemory.view (copy bytes plan bytes) 1 = 11
```

`formal/Core/InPlaceRecords.lean`:

```lean
theorem grow_safe (count base : Nat) (added : Bytes.Word) : Safe (grow count base added)

theorem compact_safe (count base : Nat) : Safe (compact count base)

theorem reverse_copy (source target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup) :
    copy source plan.reverse target = copy source plan target

theorem grow_snapshot (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) :
    execute (grow count base added) bytes = copy bytes (population count base base added) bytes

theorem compact_snapshot (bytes : Bytes.Memory) (count base : Nat) :
    execute (compact count base) bytes = copy bytes (returnPopulation count base base) bytes

theorem grow_word (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word)
    (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (execute (grow count base added) bytes) (base + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view bytes (base + 2 * record + (field - 1))

theorem compact_word (bytes : Bytes.Memory) (count base record field : Nat)
    (live : record < count) (inside : field < 2) :
    WordMemory.view (execute (compact count base) bytes) (base + 2 * record + field) =
      WordMemory.view bytes (base + 3 * record + field + 1)

theorem grow_frame (bytes : Bytes.Memory) (count base : Nat) (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 3 * count) ≤ point) :
    execute (grow count base added) bytes point = bytes point

theorem compact_frame (bytes : Bytes.Memory) (count base point : Nat)
    (outside : point < WordMemory.address base ∨ WordMemory.address (base + 2 * count) ≤ point) :
    execute (compact count base) bytes point = bytes point

theorem grow_length (count base : Nat) (added : Bytes.Word) : (grow count base added).length = 3 * count

theorem compact_length (count base : Nat) : (compact count base).length = 2 * count

theorem forward_order_loses_fields :
    let bytes := WordMemory.encode (fun cell => if cell = 0 then 11 else if cell = 1 then 22 else 0)
    WordMemory.view (execute (population 1 0 0 7) bytes) 1 = 7 ∧
    WordMemory.view (execute (population 1 0 0 7) bytes) 2 = 7 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 1 = 11 ∧
    WordMemory.view (execute (grow 1 0 7) bytes) 2 = 22

theorem grow_bounds (count base : Nat) (added : Bytes.Word) (move : Move)
    (member : move ∈ grow count base added) :
    base ≤ move.target ∧ move.target < base + 3 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 2 * count

theorem compact_bounds (count base : Nat) (move : Move) (member : move ∈ compact count base) :
    base ≤ move.target ∧ move.target < base + 2 * count ∧
    ∀ cell, move.input = .saved cell → base ≤ cell ∧ cell < base + 3 * count
```

### Validation of this increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-02 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_inplace_records.py`:
  **1 passed**. The 42-line test builds/runs the existing native population
  illustration, both destructive-order fixtures, and compaction outer/tail
  guards. It runs without KVM.
- `make formal`: **Build completed successfully**, using
  `/workspaces/elan/bin/lake build --wfail`.
- Initial `python3 -m pytest` could not start because the default interpreter
  has no pytest. The existing full-test virtual environment above resolved it;
  no package/environment change was made.

No KVM execution, general product migration acceptance or milestone completion
is claimed by this increment. Pure abstract-plan/cursor statements marked
`none` remain proof-only; no surrogate runtime executor was added to test them.

## F1: finite stopped copy plans and record populations

This section inventories every theorem in `Core/FiniteTransfer.lean` and
`Core/FiniteRecords.lean`, under `Replacement.FiniteTransfer`. The source is
an immutable stopped snapshot in a separate buffer. `copy` performs one
four-byte store per `Move`; the record specialization has two retained words
and one added default. Pointer graphs, native allocation and general C/LLVM/JIT
refinement are separate obligations.

The concrete pipeline is `ComponentVersion.build_population_migration`
(`runtime/link/component_version.py:288`), the `RT_EPOCH_ENTRY` source template
(`runtime/link/epoch_population.bpf.c:21`), `VersionMigration::run`
(`tools/componentizer/migrate/version_pass.cpp:208`) and the capture/commit
adapters in `runtime/link/epoch_capture.h` / `epoch_snapshot.h`.
This is a counterpart map, not an extracted implementation proof.
The exact native record illustration is `epoch_forward_population` and
`epoch_return_population` in `formal/Instances/Examples/finite_records.c`.

Source-map discrepancy: `Instances/EBPFOS/README.md` lines 294-295 names
`core_fields.cpp` / `side_fields.cpp` for these copies and the population
converter. Current `tools/componentizer/migrate/core_fields.cpp:29`, `main`,
relocates field accesses and explicitly reports "no side storage or epoch"
at line 109. Its presence does not implement the finite-copy executor. The
converter and population callback above are the actual relevant paths; the
existing source-map/design/proof files are left unchanged.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| unwritten | A cell outside all plan destinations keeps its initial target word. | `Replacement.FiniteTransfer.unwritten`; `formal/Core/FiniteTransfer.lean:28` | `runtime/link/epoch_snapshot.h:42`, `rt_epoch_snapshot_copy_bytes`, and `:141`, `rt_epoch_snapshot_commit` (partial) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (untouched words); runtime/tests/test_epoch_capture.py::test_enumerate_before_capture | FT1: concrete memcpy/clear extents must be included in the plan; whole-record clearing is not an arbitrary unwritten-word frame.  Code/test path status: [M27](#M27), [M39](#M39), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_enumerate_before_capture`, `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| written | With distinct destinations, each planned word equals its saved input or constant. | `Replacement.FiniteTransfer.written`; `formal/Core/FiniteTransfer.lean:39` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT1: arbitrary field widths, padding and preserved ranges have no exported four-byte-plan certificate.  Code/test path status: [M27](#M27), [M48](#M48), [M66](#M66), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| byte_frame | Every byte whose four-byte cell is not a destination remains unchanged. | `Replacement.FiniteTransfer.byte_frame`; `formal/Core/FiniteTransfer.lean:53` | `runtime/link/epoch_snapshot.h:42`, `rt_epoch_snapshot_copy_bytes` (partial); `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` (illustration) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (word guards); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) (outside-target bytes) | FT1: frame applies to enumerated writes, including zeroed padding/tail; finite guards do not cover all byte addresses.  Code/test path status: [M02](#M02), [M27](#M27), [M48](#M48), [M66](#M66). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| append | Copying concatenated plans equals copying the first plan then the second with the same immutable source. | `Replacement.FiniteTransfer.append`; `formal/Core/FiniteTransfer.lean:65` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` (sequential record loop counterpart) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (two prepared one-record publications) | FT2: the test exercises sequential concrete writes; no product List Move concatenation or whole-loop refinement exists.  Code/test path status: [M27](#M27), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| commute | Distinct, disjoint destination plans on immutable sources commute with identical final bytes. | `Replacement.FiniteTransfer.commute`; `formal/Core/FiniteTransfer.lean:73` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit`; `runtime/link/epoch_capture.h:67`, `rt_epoch_snapshot_capture_all` now supplies enumeration/copying only (former disjoint-capture checks deleted) | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (both commit orders, unchanged source frames) | FT2: tested only for prepared one-word disjoint records; complete concrete read/write footprints and ownership still require a bridge.  Code/test path status: [M25](#M25), [M27](#M27), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| terminates | A plan of N moves has a complete execution of exactly N modeled stores. | `Replacement.FiniteTransfer.terminates`; `formal/Core/FiniteTransfer.lean:107` | none for model Cursor/Steps; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` conversion loop | none | FT3: conversion calls, memcpy and clearing need not have one native store per move; no native progress/count proof.  Code/test path status: [M26](#M26). Existing theorem premises and gap remain. |
| exact | Distinct targets, correct planned values and correct untouched target words imply equality of the entire expected byte heap. | `Replacement.FiniteTransfer.exact`; `formal/Core/FiniteTransfer.lean:115` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` (conversion/default counterpart); `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) (finite output bytes); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT1, FT4: no certificate establishes Valid and Ready for the full product heap; padding/tail writes must be represented.  Code/test path status: [M27](#M27), [M48](#M48), [M66](#M66), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| migrated_word | With fitting defaults, each mathematical epoch word equals its retained logical value or declared default. | `Replacement.FiniteTransfer.migrated_word`; `formal/Core/FiniteTransfer.lean:134` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` (retained-field copies/default stores, lines 261-286) | tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT4: BTF offsets/defaults are concrete data, not a checked bridge to the complete Format address/decoded-state map.  Code/test path status: [M66](#M66), [M68](#M68). Existing theorem premises and gap remain. |
| epoch | A distinct valid finite plan, ready untouched storage, fitting defaults and global operation quiescence construct the joined byte epoch. | `Replacement.FiniteTransfer.epoch`; `formal/Core/FiniteTransfer.lean:151` | `kernel/kernel/ebpfos/function_entry_epoch.h:65`, `entry_epoch_update`, and `:79`, `entry_epoch_apply`; `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here) | FT4: affected native stack checks are not the premise that every modeled thread is idle; full metadata, population and compiler correspondence remain open.  Code/test path status: [M19](#M19), [M26](#M26), [M43](#M43). Existing theorem premises and gap remain. |
| remaining | Each modeled copy step reduces the pending-plan length by exactly one. | `Replacement.FiniteTransfer.remaining`; `formal/Core/FiniteTransfer.lean:164` | none for model Cursor; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` loop index | none | FT3: no verified relation equates native loop state with the four-byte-plan cursor.  Code/test path status: [M26](#M26). Existing theorem premises and gap remain. |
| completion_invariant | Taking one modeled step preserves the result of completing the remaining copy. | `Replacement.FiniteTransfer.completion_invariant`; `formal/Core/FiniteTransfer.lean:167` | none for model Step; counterpart: `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none | FT3: no implementation exposes this cursor relation; testing a surrogate interpreter would not test production code.  Code/test path status: [M27](#M27). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| population_targets | Growth targets are exactly the contiguous range [targetBase,targetBase+3*count). | `Replacement.FiniteTransfer.population_targets`; `formal/Core/FiniteRecords.lean:12` | `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` uses contiguous converted workspace records; `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (finite record fields/guards) | FT5: native published object addresses can be scattered; the workspace range and live target population need separate correspondence.  Code/test path status: [M02](#M02), [M26](#M26), [M48](#M48). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| population_unique | Growth has no duplicate destination cells. | `Replacement.FiniteTransfer.population_unique`; `formal/Core/FiniteRecords.lean:17` | `runtime/link/epoch_capture.h:37`, `rt_epoch_snapshot_enumerate_add` now records supplied allocations; former disjointness admission was removed; `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | runtime/tests/test_epoch_capture.py::test_enumerate_before_capture (capture overlap controls); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT5: address disjointness does not prove arbitrary generated field-plan completeness or native ownership/lifetime.  Code/test path status: [M02](#M02), [M25](#M25), [M39](#M39), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_enumerate_before_capture`, `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| population_length | The forward population plan has exactly 3*count moves. | `Replacement.FiniteTransfer.population_length`; `formal/Core/FiniteRecords.lean:22` | none for exact model count; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY` iterates count records | none | FT3: record iteration count is not the exact number of emitted/native four-byte stores.  Code/test path status: [M26](#M26). Existing theorem premises and gap remain. |
| population_word | Every live grown record has the added word and both saved retained words at the specified offsets. | `Replacement.FiniteTransfer.population_word`; `formal/Core/FiniteRecords.lean:25` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY`; exact native illustration: `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 24-32); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT1, FT5: exact two-to-three-word schema is illustrated; arbitrary product schema/loop extraction and JIT are not proved.  Code/test path status: [M02](#M02), [M26](#M26), [M48](#M48), [M66](#M66), [M68](#M68). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| population_frame | Forward copying preserves every byte outside the three-word-per-record target arena. | `Replacement.FiniteTransfer.population_frame`; `formal/Core/FiniteRecords.lean:46` | `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` (per-owned-extent counterpart); `formal/Instances/Examples/finite_records.c:4`, `epoch_forward_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 25-27; source and target guards) | FT5: product frames include owned storage tail clears and possibly scattered objects, not necessarily a single contiguous 3*count arena.  Code/test path status: [M02](#M02), [M27](#M27), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| return_targets | Return targets are exactly [targetBase,targetBase+2*count). | `Replacement.FiniteTransfer.return_targets`; `formal/Core/FiniteRecords.lean:62` | `runtime/link/component_version.py:288`, `ComponentVersion.build_population_migration` sets reverse strides/symbol; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (returned records/guards) | FT5: stride selection alone does not construct the logical contiguous destination range for every live native object.  Code/test path status: [M02](#M02), [M24](#M24), [M48](#M48). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| return_unique | Return has no duplicate destination cells. | `Replacement.FiniteTransfer.return_unique`; `formal/Core/FiniteRecords.lean:67` | `runtime/link/epoch_capture.h:37`, `rt_epoch_snapshot_enumerate_add`; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | runtime/tests/test_epoch_capture.py::test_enumerate_before_capture; tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication | FT5: disjoint supplied targets are now a caller premise, not checked by capture; complete reverse population/field-plan and lifetime certificates remain open.  Code/test path status: [M02](#M02), [M25](#M25), [M39](#M39), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_enumerate_before_capture`, `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| return_length | The return population plan has exactly 2*count moves. | `Replacement.FiniteTransfer.return_length`; `formal/Core/FiniteRecords.lean:72` | none for exact model count; counterpart: `runtime/link/epoch_population.bpf.c:21`, `RT_EPOCH_ENTRY`, with reverse conversion | none | FT3: reverse conversion may also zero padding and managed tail; native stores are not counted by this theorem.  Code/test path status: [M26](#M26). Existing theorem premises and gap remain. |
| return_word | Every returned field equals the current saved new-layout field at sourceBase+3*record+field+1. | `Replacement.FiniteTransfer.return_word`; `formal/Core/FiniteRecords.lean:75` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` reverse generation; `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 35-51); tools/componentizer/migrate/test_version_pass.py::main (standalone converter test) | FT6: accepted return must recapture current data; `rt_epoch_snapshot_restore` uses a transaction backup and is not an implementation of this return theorem.  Code/test path status: [M02](#M02), [M48](#M48), [M66](#M66), [M68](#M68). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| return_frame | Return copying preserves every byte outside the two-word-per-record target arena. | `Replacement.FiniteTransfer.return_frame`; `formal/Core/FiniteRecords.lean:90` | `formal/Instances/Examples/finite_records.c:6`, `epoch_return_population` (illustration); different product extent: `runtime/link/epoch_snapshot.h:57`, `rt_epoch_snapshot_write` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (existing example lines 42-43) | FT5, FT6: product shrink also clears managed storage tail; it cannot inherit this tighter frame without an explicit clear plan.  Code/test path status: [M02](#M02), [M27](#M27), [M48](#M48). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |

### Gaps for finite copying

- **FT1: complete effect extraction.** No exported theorem relates arbitrary
  generated converter instructions, padding initialization, preserved byte
  ranges and tail clearing to the finite four-byte plan. In particular,
  `VersionMigration::run` clears the complete target record before field
  copies/defaults; a plan that lists only named fields cannot claim all other
  bytes remain untouched. The standalone converter test checks finite real
  outputs, not that missing refinement certificate.
- **FT2: composition.** The new short host test exercises the actual commit
  helper in both orders for two prepared disjoint one-word records and checks
  source-frame immutability. Arbitrary plan concatenation/commutation still
  needs sound native footprints, separation and a loop/compiler bridge.
- **FT3: modeled work.** Exact word-store counts, cursor decrease and remaining
  completion are statements about `FiniteTransfer.Step`. No native cursor
  relation or store-count/termination proof is supplied by a record-count loop.
  Adding a replacement interpreter or synthetic counter would not test the
  existing implementation, so these rows remain `none` with a documented gap.
- **FT4: whole epoch.** `Valid`, `Ready`, fitting defaults and global modeled
  quiescence are actual hypotheses. `Ready` concerns every uncovered target
  word; copying does not initialize an infinite exterior. Native boundary/stack
  checks must be connected to modeled operation footprints, and current
  metadata, whole live populations and compiled formats must be related.
  The existing KVM epoch fixture is named as a focused concrete counterpart;
  it was not run in this documentation/host-test increment and is not promoted
  to a general implementation certificate.
- **FT5: record/arena correspondence.** The theorem uses aligned contiguous
  four-byte fields and Nat offsets. Concrete allocation/lifetime, machine
  address fit and completeness of possibly scattered native populations
  remain explicit. The callback fails above its supplied temporary capacity;
  its record bound is not proof that all owned objects were discovered.
  Native guard examples do not prove all read/write bounds or allocator safety.
- **FT6: current-data return.** Reverse generated migration reads a current
  captured source. Failed-transaction backup restoration instead uses saved
  bytes (`runtime/link/epoch_snapshot.h:150`, `rt_epoch_snapshot_restore`).
  These operations cannot be interchanged. Product commit clears managed tail
  bytes, whereas the finite return plan writes only its two retained words;
  its tighter frame is established by the illustration, not that tail-clearing
  helper. A full product plan must include every clear.

### Exact finite-copy declarations

Signatures below retain every premise and omit only the proof bodies. Their
namespace is `Replacement.FiniteTransfer`.

`formal/Core/FiniteTransfer.lean`:

```lean
theorem unwritten (source target : Bytes.Memory) (plan : List Move) (cell : Nat)
    (outside : cell ∉ targets plan) :
    WordMemory.view (copy source plan target) cell = WordMemory.view target cell

theorem written (source target : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup) (move : Move) (member : move ∈ plan) :
    WordMemory.view (copy source plan target) move.target = (move.input.value source).toNat

theorem byte_frame (source target : Bytes.Memory) (plan : List Move) (point : Nat)
    (outside : point / 4 ∉ targets plan) : copy source plan target point = target point

theorem append (source target : Bytes.Memory) (first second : List Move) :
    copy source (first ++ second) target = copy source second (copy source first target)

theorem commute (sourceA sourceB target : Bytes.Memory) (first second : List Move)
    (uniqueA : (targets first).Nodup) (uniqueB : (targets second).Nodup)
    (separate : ∀ cell ∈ targets first, cell ∉ targets second) :
    copy sourceB second (copy sourceA first target) = copy sourceA first (copy sourceB second target)

theorem terminates (source target : Bytes.Memory) (plan : List Move) :
    Evolution.Steps (Step source) plan.length ⟨plan, target⟩ [] ⟨[], copy source plan target⟩

theorem exact (source target expected : Bytes.Memory) (plan : List Move)
    (unique : (targets plan).Nodup)
    (values : ∀ move ∈ plan, (move.input.value source).toNat = WordMemory.view expected move.target)
    (ready : ∀ cell, cell ∉ targets plan → WordMemory.view target cell = WordMemory.view expected cell) :
    copy source plan target = expected

theorem migrated_word (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (cell : Nat) :
    WordMemory.view (EvolvingBytes.migrate s format).bytes cell = required s format cell

theorem epoch {body certificate invariants layout held} (s : EvolvingBytes.World)
    (format : EvolutionMemory.Format) (defaults : EvolvingBytes.DefaultsFit format)
    (target : Bytes.Memory) (plan : List Move) (unique : (targets plan).Nodup)
    (values : Valid s format plan) (ready : Ready s format target plan)
    (quiet : ∀ thread, s.metadata.threads thread = none) :
    @EvolvingBytes.Step body certificate invariants layout held s none
      ⟨format, s.metadata, copy s.bytes plan target⟩

theorem remaining {source before after event} (step : Step source before event after) :
    after.pending.length + 1 = before.pending.length

theorem completion_invariant {source before after event} (step : Step source before event after) :
    copy source before.pending before.bytes = copy source after.pending after.bytes
```

`formal/Core/FiniteRecords.lean`:

```lean
theorem population_targets (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    targets (population count sourceBase targetBase added) = List.range' targetBase (3 * count)

theorem population_unique (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (targets (population count sourceBase targetBase added)).Nodup

theorem population_length (count sourceBase targetBase : Nat) (added : Bytes.Word) :
    (population count sourceBase targetBase added).length = 3 * count

theorem population_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (record field : Nat) (live : record < count) (inside : field < 3) :
    WordMemory.view (copy source (population count sourceBase targetBase added) target)
      (targetBase + 3 * record + field) =
      if field = 0 then added.toNat else WordMemory.view source (sourceBase + 2 * record + (field - 1))

theorem population_frame (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (added : Bytes.Word) (point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 3 * count) ≤ point) :
    copy source (population count sourceBase targetBase added) target point = target point

theorem return_targets (count sourceBase targetBase : Nat) :
    targets (returnPopulation count sourceBase targetBase) = List.range' targetBase (2 * count)

theorem return_unique (count sourceBase targetBase : Nat) :
    (targets (returnPopulation count sourceBase targetBase)).Nodup

theorem return_length (count sourceBase targetBase : Nat) :
    (returnPopulation count sourceBase targetBase).length = 2 * count

theorem return_word (source target : Bytes.Memory) (count sourceBase targetBase : Nat)
    (record field : Nat) (live : record < count) (inside : field < 2) :
    WordMemory.view (copy source (returnPopulation count sourceBase targetBase) target)
      (targetBase + 2 * record + field) = WordMemory.view source (sourceBase + 3 * record + field + 1)

theorem return_frame (source target : Bytes.Memory) (count sourceBase targetBase point : Nat)
    (outside : point < WordMemory.address targetBase ∨ WordMemory.address (targetBase + 2 * count) ≤ point) :
    copy source (returnPopulation count sourceBase targetBase) target point = target point
```

### Validation of the finite-copy increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-02 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_finite_transfer.py runtime/tests/test_epoch_capture.py`:
  **3 passed**. The new 47-line test runs the existing native finite-record
  illustration and the actual snapshot commit helper in both disjoint orders;
  existing capture/overlap controls pass as well. All run without KVM.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.

Existing standalone converter and KVM test paths in the table identify their
scope; they were not rerun here. No new KVM result or M7 closure is claimed.

## F1: byte effects, word memory and packing

This section inventories every theorem in `Bytes.lean`, `ByteEffects.lean`,
`WordMemory.lean` and `WordPacking.lean`. Their namespaces are respectively
`Replacement.Bytes`, `Replacement.ByteEffects` and `Replacement.WordMemory`
(the last two files share that namespace).

The byte semantics use four-byte little-endian reads/writes. Word cells are
at mathematical addresses `4*cell`; source writes require static width facts.
Byte effects include both changed memory and observed values. The value
recorded for a write is the word written, not a C return from the void setter.
The classification `byteRegions` and the total heap `encode/view` are proof
interpretations; they are not installed memory wrappers or runtime tables.

The actual native/BPF leaf source is `formal/Instances/Examples/field_readers.c`
(lines 7-11), included unchanged by `runtime/tests/field_readers.bpf.c:10`.
`fieldCertificate` in `tools/componentizer/effects/field_certificate.h:11`
exports restricted LLVM/ELF field-function certificates; it accepts aligned
ordinary i32 loads/stores and retains original argument/offset facts. Kernel
`check_mem_access` and `check_component_field_authority` supply concrete memory
checks; `__do_jit` emits the LDXW/STXW instructions. None of these alone proves
the general native pointer, scope, compiler or x86 execution bridge.
The instruction-class and generated-certificate theorem families will receive
their own later sections; this section covers only the four Core files.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| Bytes.read_bound | Every four-byte little-endian read is less than 2^32. | `Replacement.Bytes.read_bound`; `formal/Core/Bytes.lean:17` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (unsigned and zero-extended reads) | BW1: this does not prove validity/lifetime of the caller pointer or the JIT.  Code/test path status: [M14](#M14), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.read_toNat | Converting a modeled 32-bit read to Nat yields its mathematical little-endian value. | `Replacement.Bytes.read_toNat`; `formal/Core/Bytes.lean:25` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (same returned value and bytes) | BW1: BitVec.toNat is a proof interpretation, not a runtime conversion wrapper.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.word_bytes | Reassembling the four extracted bytes reconstructs every 32-bit word. | `Replacement.Bytes.word_bytes`; `formal/Core/Bytes.lean:33` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (native object-byte checks) | BW5: finite native representations are checked; no whole-heap encoding/extraction theorem for product code.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.write_read | Reading exactly where a four-byte word was written returns that word. | `Replacement.Bytes.write_read`; `formal/Core/Bytes.lean:40` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples; runtime/tests/field_readers_check.c:30, main (existing KVM controller, not rerun here) | BW1, BW2: supported instruction/source contracts; no arbitrary C/JIT refinement.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M32](#M32), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.write_frame | A four-byte write preserves each byte outside its half-open extent. | `Replacement.Bytes.write_frame`; `formal/Core/Bytes.lean:51` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (record guards and private/retained fields) | BW2: the theorem is byte-exact; finite guard comparisons do not establish all-address framing.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.read_frame | Agreement on all four read bytes implies the same read result. | `Replacement.Bytes.read_frame`; `formal/Core/Bytes.lean:59` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (same key, changed private field) | BW2: real alias/pointer/lifetime and complete four-byte read-footprint facts remain required.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.record_value | Reading the retained word of a retained/private byte record returns its retained value. | `Replacement.Bytes.record_value`; `formal/Core/Bytes.lean:73` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (private writes preserve key) | BW2: exactly this two-word record is illustrated; no arbitrary representation decoder is inferred.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| Bytes.field_extent | offset+4<=size places every accessed byte inside the declared object extent. | `Replacement.Bytes.field_extent`; `formal/Core/Bytes.lean:79` | `kernel/kernel/bpf/verifier.c:7607`, `check_mem_access`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | tools/componentizer/effects/test_field_certificate.py (supported source offset/definition controls) | BW3: size and offset metadata require an original live-object/borrow contract; no general native allocator bridge.  Code/test path status: [M16](#M16), [M57](#M57), [M61](#M61). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| Bytes.address_no_wrap | A bounded 64-bit object and in-range four-byte field make base+offset nonwrapping. | `Replacement.Bytes.address_no_wrap`; `formal/Core/Bytes.lean:86` | none for a general native-object bound proof; counterparts: `kernel/kernel/bpf/verifier.c:7607`, `check_mem_access`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | none | BW3: concrete live native allocation and the mathematical 2^64 bound must be connected; fabricated boundary pointers would not test this premise.  Code/test path status: [M16](#M16), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| Bytes.record_compatible | Every provider decodes the same retained word despite arbitrary version-specific private words. | `Replacement.Bytes.record_compatible`; `formal/Core/Bytes.lean:97` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (private value changed while retained decode agrees) | BW4: no general queue encoder/decoder or all-provider format certificate is exported by a field load.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.disjoint_symm | Complete four-byte range separation is symmetric. | `Replacement.ByteEffects.disjoint_symm`; `formal/Core/ByteEffects.lean:10` | none; this is algebra over static byte extents | none | BW6: no runtime predicate or implementing action to test; Lean checks the helper lemma.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| ByteEffects.write_congr_at | Equal initial bytes at a point remain equal there after the same four-byte store. | `Replacement.ByteEffects.write_congr_at`; `formal/Core/ByteEffects.lean:13` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (same key after private-field differences) | BW2: arbitrary per-point byte equality is not automatically derived for native heaps.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.disjoint_read | A write to a fully separated four-byte field preserves an observed field read. | `Replacement.ByteEffects.disjoint_read`; `formal/Core/ByteEffects.lean:17` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (private write/retained read); runtime/tests/field_readers_check.c:30, main (existing KVM controller, not rerun here) | BW2: complete field separation is required, not just unequal starting addresses.  Code/test path status: [M01](#M01), [M31](#M31), [M32](#M32), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.writes_commute | Separated four-byte stores commute with equality of the complete final byte heap. | `Replacement.ByteEffects.writes_commute`; `formal/Core/ByteEffects.lean:27` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (key/private stores in both orders) | BW2: finite native record equality is checked; overlapping/atomic/volatile effects are outside the certified class.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.independent_symm | Observation-preserving command independence is symmetric. | `Replacement.ByteEffects.independent_symm`; `formal/Core/ByteEffects.lean:59` | none; symmetry of the semantic Independent predicate | none | BW6: an alternative test interpreter would duplicate the semantic model without testing product code.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| ByteEffects.reads_independent | Two reads preserve the heap and each other's original observation. | `Replacement.ByteEffects.reads_independent`; `formal/Core/ByteEffects.lean:65` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (ordinary key/private reads) | BW1, BW2: readable, stable original memory and ordinary nonvolatile access are assumed.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.read_write_independent | A read and a fully separated write preserve both final bytes and original observations. | `Replacement.ByteEffects.read_write_independent`; `formal/Core/ByteEffects.lean:69` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (retained reads across private writes); runtime/tests/field_readers_check.c:30, main (existing KVM controller, not rerun here) | BW2: logical write observations are the stored values, not a return value from the void C setter.  Code/test path status: [M01](#M01), [M31](#M31), [M32](#M32), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.writes_independent | Fully separated writes preserve final bytes and both original command results when swapped. | `Replacement.ByteEffects.writes_independent`; `formal/Core/ByteEffects.lean:74` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (both store orders) | BW2: the model records written values; this is not a claim that C void setters return a value.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.different_same_field_writes_conflict | Writes of 1 and 2 to the same field are not independent. | `Replacement.ByteEffects.different_same_field_writes_conflict`; `formal/Core/ByteEffects.lean:79` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (opposite same-field store orders) | BW2: checked negative illustration; it is not a general deployed coexistence rejection rule.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.write_visible_frame | If all four written bytes are invisible, every visible byte remains unchanged. | `Replacement.ByteEffects.write_visible_frame`; `formal/Core/ByteEffects.lean:89` | `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority`; `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (partial counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (private write/retained read only) | BW4: type/field authority is not the complete per-scope byte Visibility premise.  Code/test path status: [M01](#M01), [M16](#M16), [M31](#M31), [M46](#M46). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.resource_read_preserved | A separated admitted resource action preserves every live peer's retained field. | `Replacement.ByteEffects.resource_read_preserved`; `formal/Core/ByteEffects.lean:119` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (per-field counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (one retained/private record) | BW4: no arbitrary members/allowed/retained family certificate or complete native behavior bridge.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.resource_certificates | Separated resource actions supply own and peer representation-preservation certificates. | `Replacement.ByteEffects.resource_certificates`; `formal/Core/ByteEffects.lean:128` | none for arbitrary ResourceLocalCertificates; primitive counterpart: `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | none | BW4, BW6: individual load/store certificates do not construct the general separated-family evidence; adding a mock checker would not close it.  Code/test path status: [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| ByteEffects.version_composition | Separated admitted resource executions preserve each live provider's initially accepted retained word. | `Replacement.ByteEffects.version_composition`; `formal/Core/ByteEffects.lean:137` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (restricted primitive counterpart) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (finite record histories only) | BW4: all-provider membership, allowed effects, initial invariants and actual execution correspondence remain premises.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.protected_step | One admitted separated store preserves the retained word. | `Replacement.ByteEffects.protected_step`; `formal/Core/ByteEffects.lean:150` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (private-field stores) | BW2: admitted separation is static proof data and is not inferred from a successful arbitrary program load.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.protected_history | Every finite history of admitted separated stores preserves the initial retained word. | `Replacement.ByteEffects.protected_history`; `formal/Core/ByteEffects.lean:155` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (finite sequence); runtime/tests/field_readers_check.c:30, main (existing KVM controller, not rerun here) | BW2, BW4: the native family's full history must contain only the certified separated effects.  Code/test path status: [M01](#M01), [M31](#M31), [M32](#M32), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.protected_infinite | For every position of an infinite separated-store stream, the retained read equals its initial value. | `Replacement.ByteEffects.protected_infinite`; `formal/Core/ByteEffects.lean:161` | none for an infinite native/model execution bridge; primitive counterpart: `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602) | none | BW2, BW4: no finite test establishes infinite native correspondence or absence of unmodeled writers; liveness is not asserted.  Code/test path status: [M14](#M14). Existing theorem premises and gap remain. |
| ByteEffects.unequal_starts_are_insufficient | Four-byte accesses starting at 0 and 1 are not disjoint. | `Replacement.ByteEffects.unequal_starts_are_insufficient`; `formal/Core/ByteEffects.lean:170` | none for a product range theorem; negative fixture uses ordinary byte copying | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (overlap fixture) | BW2: the fixture deliberately overlaps extents; no unaligned typed-pointer dereference is introduced.  Code/test path status: [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| ByteEffects.overlapping_write_changes_read | Writing word 1 at offset 1 changes a zero word read at offset 0. | `Replacement.ByteEffects.overlapping_write_changes_read`; `formal/Core/ByteEffects.lean:173` | none for a product noninterference claim; negative fixture uses ordinary byte copying | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (offset-1 write, offset-0 read equals 256) | BW2: a deliberately invalid separation example, not a certified field operation.  Code/test path status: [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.cells_disjoint | Distinct logical cells at addresses 4*cell have disjoint four-byte extents. | `Replacement.WordMemory.cells_disjoint`; `formal/Core/WordMemory.lean:10` | none; static address-map arithmetic; source-layout counterpart: `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | none | BW3, BW6: arbitrary native aliases/overlaps need an injective address-map certificate; no runtime cell mapper exists.  Code/test path status: [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordMemory.view_write | Writing one aligned four-byte cell updates exactly that logical word in the decoded heap. | `Replacement.WordMemory.view_write`; `formal/Core/WordMemory.lean:15` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (key update and unaffected other field/guards) | BW1, BW3: logical cell coordinates and native pointer arguments still need a matching representation.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.direct_memory | With static Fits, byte-command effects/results refine the logical command on the decoded heap. | `Replacement.WordMemory.direct_memory`; `formal/Core/WordMemory.lean:37` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) (read/write counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples; tools/componentizer/effects/test_field_certificate.py | BW1: Fits is required for writes; pure/emit observations and general source/ISA/JIT bridges are separate contracts.  Code/test path status: [M14](#M14), [M46](#M46), [M57](#M57), [M61](#M61). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.aligned_address | For a four-byte-aligned physical Nat address, 4*(physical/4) is the original address. | `Replacement.WordMemory.aligned_address`; `formal/Core/WordMemory.lean:47` | none; static address arithmetic; counterpart alignment requirement: `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (ordinary i32 read/store class) | none | BW3, BW6: source alignment and original allocation must be supplied; this is not an accessor or dynamic address check.  Code/test path status: [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordMemory.cell_visible | Every byte in a logical word has exactly its cell's scope visibility. | `Replacement.WordMemory.cell_visible`; `formal/Core/WordMemory.lean:56` | none; byteRegions is a ghost classification | none | BW4, BW6: no native regions-to-every-byte correspondence is established by a BTF type or field record.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| WordMemory.physical_noninterference | Access-certified commands on equal visible bytes give equal results and equal visible post-bytes. | `Replacement.WordMemory.physical_noninterference`; `formal/Core/WordMemory.lean:63` | `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority`; `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (partial) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (same key/different private word) | BW4: abstract scope Access/Visible hypotheses and complete native footprints remain open; no timing or scheduler noninterference is claimed.  Code/test path status: [M01](#M01), [M16](#M16), [M31](#M31), [M46](#M46). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.wide_write_is_not_source_write | Truncating 2^32 to a 32-bit cell disagrees with the logical unbounded write. | `Replacement.WordMemory.wide_write_is_not_source_write`; `formal/Core/WordMemory.lean:83` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (truncation illustration) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (wide argument explicitly narrows to zero) | BW1: this counterexample demonstrates the need for static width evidence; it does not prove all source writes satisfy Fits.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.view_bounded | Every decoded byte heap is a word heap bounded by 2^32. | `Replacement.WordMemory.view_bounded`; `formal/Core/WordPacking.lean:12` | `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW at 2691, STXW at 2602); `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (zero-extended reads) | BW5: finite native field reads are a counterpart; the general heap view is mathematical.  Code/test path status: [M01](#M01), [M14](#M14), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.encode_byte | Each byte of encoded cell data is the corresponding low-32-bit word byte. | `Replacement.WordMemory.encode_byte`; `formal/Core/WordPacking.lean:15` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) (native representation illustration) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (per-byte little-endian check) | BW5: whole-heap encode is not a product allocator/serializer; source ABI and extraction remain trusted.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.view_encode_word | Decoding an encoded cell yields that cell's value reduced modulo 2^32. | `Replacement.WordMemory.view_encode_word`; `formal/Core/WordPacking.lean:21` | `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (word round trip and explicit wide truncation) | BW1, BW5: unbounded source integers are not preserved without Bounded; finite checks are not a compiler proof.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.view_encode | Encoding then decoding a statically bounded word heap is exactly the same heap. | `Replacement.WordMemory.view_encode`; `formal/Core/WordPacking.lean:30` | none for whole-heap encode; native finite counterpart: `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (finite word/byte round trip) | BW5: no whole-heap transformer runs in the product, and infinite initialization is not implemented or implied.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordMemory.encode_view | Decoding then encoding any byte heap preserves every individual byte. | `Replacement.WordMemory.encode_view`; `formal/Core/WordPacking.lean:36` | none for whole-heap encode; native finite counterpart: `formal/Instances/Examples/field_readers.c:7`, `field_key32`, `:9`, `field_key64`, `:10`, `field_set_key32`, `:11`, `field_set_private32` (same source included by `runtime/tests/field_readers.bpf.c:10`) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (all eight record bytes compared) | BW5: finite record byte preservation does not certify arbitrary native heap representations, pointers or migration.  Code/test path status: [M01](#M01), [M31](#M31), [M46](#M46). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |

### Gaps for byte/word foundations

- **BW1: scalar/source/ISA correspondence.** The certified field-function
  class is restricted; the JIT and original frontend/ELF extraction are not
  proved here. `WordMemory.Fits` is static: narrowing an unbounded source
  value can change the logical effect. The negative width fixture narrows
  2^32 to zero at an actual C field argument; it does not establish Fits for
  arbitrary source code. Full-width loads can zero-extend a 32-bit result,
  but that does not turn the stored field into a 64-bit field. General
  `pure/emit` observations and native calling/lifetime contracts remain separate.
- **BW2: complete effects and memory model.** Separation covers every byte of
  a four-byte field. Different starting addresses are insufficient; the offset-1
  fixture demonstrates overlap via defined `memcpy`, without manufacturing an
  unaligned typed pointer. Ordinary private-field stores/readers provide finite
  counterparts for framing and observation-preserving independence. Volatile,
  atomic, overlapping/mixed-size effects and Linux weak memory are not covered
  by these sequential-interleaving declarations. No finite run establishes an
  infinite native/model execution bridge or excludes every hidden writer.
- **BW3: native addresses and bounds.** Nat cell arithmetic, field extents and
  no-wrap lemmas require concrete object capacity, alignment, nonaliasing and
  lifetime/borrow correspondence. A pointer value alone is not proof of a live
  allocation. A test with fabricated boundary pointers would not establish the
  native object-bound premise and could introduce undefined C behavior; those
  general mathematical interfaces therefore remain `none` in the test column.
- **BW4: scopes and shared contracts.** Full `Access`, `Visible`, `Separated`,
  membership/allowed behavior and initial resource invariants are hypotheses.
  Current `check_component_field_authority` can admit source type authority
  (lines 7044-7054); even an exact field record is not a proof of the modeled
  byte-region map or every peer's semantic invariant. The general resource
  certificate constructor and channel-format compatibility have no automatic
  native-family bridge here. Timing, scheduler channels and arbitrary message
  encoders are not inferred from unchanged retained-field reads.
- **BW5: total encoding.** `encode/view` reason about complete mathematical
  heaps, including every byte. There is no executing whole-heap packing helper
  or implied infinite initialization. The short native test checks one finite
  two-word record's byte representation and round trip; arbitrary native
  layouts, pointers, aliasing and migration still require explicit bridges.
- **BW6: proof-only helpers.** Symmetry, static cell-address arithmetic and
  ghost visibility are not executable product mechanisms. Lean checks these
  lemmas. A second interpreter, fabricated pointer test or mock region checker
  would not exercise an existing implementation; no such test is added.

### Exact byte/word declarations

The signatures below retain all premises; only proof bodies are omitted.
Each block names its file and namespace, including the shared WordMemory
namespace of the packing extension.

`formal/Core/Bytes.lean` (`Replacement.Bytes`):

```lean
theorem read_bound (memory : Memory) (address : Nat) : readNat memory address < 2^32

theorem read_toNat (memory : Memory) (address : Nat) : (read memory address).toNat = readNat memory address

theorem word_bytes (value : Word) :
    (byte value 0).toNat + 256 * ((byte value 1).toNat +
      256 * ((byte value 2).toNat + 256 * (byte value 3).toNat)) = value.toNat

theorem write_read (memory : Memory) (address : Nat) (value : Word) : read (write memory address value) address = value

theorem write_frame (memory : Memory) (address other : Nat) (value : Word)
    (outside : other < address ∨ address + 4 ≤ other) : write memory address value other = memory other

theorem read_frame (before after : Memory) (address : Nat)
    (same : ∀ index, index < 4 → after (address + index) = before (address + index)) :
    read after address = read before address

theorem record_value (value privateWord : Word) : read (record value privateWord) 0 = value

theorem field_extent (base size offset : Nat) (inside : offset + 4 ≤ size) :
    ∀ index, index < 4 → base ≤ base + offset + index ∧ base + offset + index < base + size

theorem address_no_wrap (base : BitVec 64) (offset size : Nat)
    (objectBound : base.toNat + size ≤ 2^64) (inside : offset + 4 ≤ size) :
    (base + BitVec.ofNat 64 offset).toNat = base.toNat + offset

theorem record_compatible (privateWord : Provider → Word → Word) (writer reader : Provider) :
    Channels.Compatible (recordFormat privateWord) writer reader
```

`formal/Core/ByteEffects.lean` (`Replacement.ByteEffects`):

```lean
theorem disjoint_symm {first second : Nat} (separate : Disjoint first second) : Disjoint second first

theorem write_congr_at (before after : Memory) (address point : Nat) (value : Word)
    (same : before point = after point) : write before address value point = write after address value point

theorem disjoint_read (memory : Memory) (written observed : Nat) (value : Word)
    (separate : Disjoint written observed) : read (write memory written value) observed = read memory observed

theorem writes_commute (memory : Memory) (first second : Nat) (one two : Word)
    (separate : Disjoint first second) :
    write (write memory first one) second two = write (write memory second two) first one

theorem independent_symm {first second : Command} (independent : Independent first second) :
    Independent second first

theorem reads_independent (first second : Nat) : Independent (.read first) (.read second)

theorem read_write_independent (observed written : Nat) (value : Word)
    (separate : Disjoint written observed) : Independent (.read observed) (.write written value)

theorem writes_independent (first second : Nat) (one two : Word)
    (separate : Disjoint first second) : Independent (.write first one) (.write second two)

theorem different_same_field_writes_conflict (address : Nat) :
    ¬ Independent (.write address 1) (.write address 2)

theorem write_visible_frame (visible : Nat → Prop) (memory : Memory) (address : Nat) (value : Word)
    (authority : ∀ index, index < 4 → ¬ visible (address + index)) :
    ∀ point, visible point → write memory address value point = memory point

theorem resource_read_preserved {members allowed retained expected p before event after}
    (separate : Separated members allowed retained) (live : members p)
    (action : (resource members allowed retained expected).behavior p before event after)
    (q : Provider) (peer : members q) : read after (retained q) = read before (retained q)

theorem resource_certificates {members allowed retained expected}
    (separate : Separated members allowed retained) :
    ResourceLocalCertificates (resource members allowed retained expected)

theorem version_composition {members allowed retained expected before after trace}
    (separate : Separated members allowed retained)
    (initial : ResourceAccepted (resource members allowed retained expected) before)
    (run : Execution (ResourceStep (resource members allowed retained expected)) before trace after) :
    ∀ p, members p → read after (retained p) = expected p

theorem protected_step {retained : Nat} {before after : Memory} {event}
    (step : Step retained before event after) : read after retained = read before retained

theorem protected_history {retained : Nat} {before after : Memory} {trace}
    (run : Execution (Step retained) before trace after) : read after retained = read before retained

theorem protected_infinite (retained : Nat) (states : Nat → Memory) (events : Nat → Option (Nat × Word))
    (run : ∀ n, Step retained (states n) (events n) (states (n + 1))) :
    ∀ n, read (states n) retained = read (states 0) retained

theorem unequal_starts_are_insufficient : ¬ Disjoint 0 1

theorem overlapping_write_changes_read :
    read (write (fun _ => 0) 1 1) 0 ≠ read (fun _ => 0) 0
```

`formal/Core/WordMemory.lean` (`Replacement.WordMemory`):

```lean
theorem cells_disjoint {first second : Nat} (different : first ≠ second) :
    ByteEffects.Disjoint (address first) (address second)

theorem view_write (bytes : Bytes.Memory) (cell : Nat) (value : Bytes.Word) :
    view (Bytes.write bytes (address cell) value) = put (view bytes) cell value.toNat

theorem direct_memory (command : Command) (bytes : Bytes.Memory) (fits : Fits command) :
    view (execute command bytes).1 = (Replacement.execute command (view bytes)).1 ∧
    (execute command bytes).2 = (Replacement.execute command (view bytes)).2

theorem aligned_address (physical : Nat) (aligned : physical % 4 = 0) :
    address (physical / 4) = physical

theorem cell_visible (regions : Regions) (scope : Scope) (cell index : Nat) (small : index < 4) :
    Visible (byteRegions regions) scope (address cell + index) ↔ Visible regions scope cell

theorem physical_noninterference (regions : Regions) (scope : Scope) (command : Command)
    (before after : Bytes.Memory) (access : Access regions scope command)
    (same : ∀ point, Visible (byteRegions regions) scope point → before point = after point) :
    (execute command before).2 = (execute command after).2 ∧
    ∀ point, Visible (byteRegions regions) scope point →
      (execute command before).1 point = (execute command after).1 point

theorem wide_write_is_not_source_write :
    view (execute (.write 0 (2^32)) (fun _ => 0)).1 0 ≠
      (Replacement.execute (.write 0 (2^32)) (view (fun _ => 0))).1 0
```

`formal/Core/WordPacking.lean` (`Replacement.WordMemory`):

```lean
theorem view_bounded (bytes : Bytes.Memory) : Bounded (view bytes)

theorem encode_byte (heap : Heap) (cell index : Nat) (small : index < 4) :
    encode heap (address cell + index) = Bytes.byte (BitVec.ofNat 32 (heap cell)) index

theorem view_encode_word (heap : Heap) (cell : Nat) :
    view (encode heap) cell = (BitVec.ofNat 32 (heap cell)).toNat

theorem view_encode (heap : Heap) (bounded : Bounded heap) : view (encode heap) = heap

theorem encode_view (bytes : Bytes.Memory) : encode (view bytes) = bytes
```

### Validation of the byte/word increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-02 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_byte_words.py tools/componentizer/effects/test_field_certificate.py`:
  **5 passed**. The new 57-line host test calls the original native/BPF leaf
  source for word/byte representation, retained/private framing, store-order
  comparisons, same-field conflicts and width/partial-overlap counterexamples.
  The existing source/object field-certificate controls also passed.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.

The existing KVM controller is listed as an execution-test path; it was not
run here. Pure arithmetic/ghost helpers and the infinite native bridge remain
explicit gaps. No new runtime mechanism, KVM result or M7 closure is claimed.

## F1: running byte histories and evolving representations

This section inventories every theorem in `Core/WordRunning.lean` and
`Core/EvolvingBytes.lean`. `WordRunning` keeps one byte heap with bindings,
operations and code residency. `EvolvingBytes` couples bytes to the joined
object/request/registry/admission/trust model and permits stopped format
changes and writes to unmapped implementation fields. These transitions
perform byte updates and derive their projected logical transitions; they do
not take post-state simulation equality as an admission premise.

The concrete counterparts are the original field instructions, static field
relocations, native program references, rule-cache invalidation, entry-generation
publication and stopped snapshot migration. They do not establish a complete
native state/trace refinement by being present. In particular, the old core's
fixed-scope/object-bound policy is a restricted model fragment; the newer
inherited root-decision model is mapped separately under F6. Current task
cache invalidation lives in `rule_tasks.c`, `ebpfos_task_rule_resume`, not the
older `ebpfos_task_view_resume` name still used in parts of the instance map.

Test paths below identify concrete counterparts and their limits. The native
KVM fixtures are not rerun in this increment. The existing short host field
and finite-copy tests already exercise the underlying executable mechanisms;
adding a replacement model, metadata wrapper or tracing gate would not test
the missing native whole-system correspondence.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| WordRunning.project_step | Every admitted byte-state transition projects to an admitted logical transition, with effects/results derived from the actual byte update. | `Replacement.WordRunning.project_step`; `formal/Core/WordRunning.lean:59` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); cold counterparts: `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) | RB1: no complete native-state/body/binding/stack simulation; Fits and admissible publication premises are explicit.  Code/test path status: [M14](#M14), [M18](#M18), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordRunning.preservation | An admitted byte step preserves logical well-formedness from a well-formed initial projection. | `Replacement.WordRunning.preservation`; `formal/Core/WordRunning.lean:74` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here) | RB1, RB2, RB3: native references and stack checks need a complete connection to every bound provider and active operation footprint.  Code/test path status: [M18](#M18), [M23](#M23), [M43](#M43). Existing theorem premises and gap remain. |
| WordRunning.live_step | Every admitted byte step is also a step of the unconstrained live byte machine. | `Replacement.WordRunning.live_step`; `formal/Core/WordRunning.lean:78` | none; structural inclusion of model transition relations | none | RB6: this is a mathematical forgetting lemma, not an executable admission or tracing mechanism.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| WordRunning.fixed_step | From well-formedness, the same admitted byte step also uses the operation's captured configuration. | `Replacement.WordRunning.fixed_step`; `formal/Core/WordRunning.lean:87` | `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM fixture, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_shared_pointer_operation_consistency (existing KVM fixture, not rerun here) | RB2: return-to-user invalidation is a concrete boundary, not proof of every modeled syscall/object/interrupt/deferred footprint.  Code/test path status: [M18](#M18), [M22](#M22), [M40](#M40). Existing theorem premises and gap remain. |
| WordRunning.history | Every finite admitted byte history projects to the same event history in the logical admitted machine. | `Replacement.WordRunning.history`; `formal/Core/WordRunning.lean:98` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM fixture, not rerun here); tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) | RB1, RB2: finite fixture observations do not construct the complete native-to-model event stream.  Code/test path status: [M14](#M14), [M18](#M18), [M40](#M40), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordRunning.byte_trace_equivalence | From initial well-formedness, a finite admitted byte run has a fixed-configuration run on the same byte states and is logically version-consistent. | `Replacement.WordRunning.byte_trace_equivalence`; `formal/Core/WordRunning.lean:104` | `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts) | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM fixture, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_shared_pointer_operation_consistency (existing KVM fixture, not rerun here) | RB1, RB2: exact complete event/state correspondence is open; ordinary memory interleaving is preserved, not reordered into atomic operations.  Code/test path status: [M14](#M14), [M18](#M18), [M22](#M22), [M40](#M40), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordRunning.infinite_byte_consistency | Initially well-formed infinite admitted byte streams retain the same fixed-configuration byte stream and logical consistency. | `Replacement.WordRunning.infinite_byte_consistency`; `formal/Core/WordRunning.lean:112` | none for a complete infinite native bridge; primitive/cold counterparts: `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | none | RB1, RB2, RB6: finite tests cannot supply the infinite execution mapping; the theorem is safety, not scheduling or termination.  Code/test path status: [M14](#M14), [M18](#M18), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| EvolvingBytes.decoded_bounded | Every retained logical word decoded from any current byte world is less than 2^32. | `Replacement.EvolvingBytes.decoded_bounded`; `formal/Core/EvolvingBytes.lean:18` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) | RB1: the full abstract Format address map and native heap correspondence are not inferred from a bounded field load.  Code/test path status: [M14](#M14), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| EvolvingBytes.encoded_bounded | Fitting defaults and bounded current retained words make every word of a new encoded format bounded. | `Replacement.EvolvingBytes.encoded_bounded`; `formal/Core/EvolvingBytes.lean:21` | none for a whole Format encoder; default-store counterpart: `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run` | none | RB4, RB6: generated arbitrary-width defaults are not an exported proof of the whole Format's 32-bit DefaultsFit premise.  Code/test path status: [M68](#M68). Existing theorem premises and gap remain. |
| EvolvingBytes.physical_migrate | With fitting defaults, the byte migration decodes to exactly the corresponding word-level representation migration. | `Replacement.EvolvingBytes.physical_migrate`; `formal/Core/EvolvingBytes.lean:34` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (finite-copy counterpart) | RB4: finite copying is a counterpart; full retained-address embedding, defaults, uncovered storage and format certificates remain required.  Code/test path status: [M27](#M27), [M48](#M48), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| EvolvingBytes.migration_preserves_state | A fitting representation transfer leaves the entire projected logical world unchanged. | `Replacement.EvolvingBytes.migration_preserves_state`; `formal/Core/EvolvingBytes.lean:38` | `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit`; `kernel/kernel/ebpfos/function_entry_epoch.h:65`, `entry_epoch_update`, and `:79`, `entry_epoch_apply` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (finite-copy counterpart) | RB4, RB5: concrete data transfer and entry switching need decomposition into representation-only and logical-switch steps; full metadata identity is not supplied by a copy.  Code/test path status: [M19](#M19), [M27](#M27), [M43](#M43), [M48](#M48), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| EvolvingBytes.physical_next | With a fitting relocated command, its byte update and new metadata agree with the word-level next world. | `Replacement.EvolvingBytes.physical_next`; `formal/Core/EvolvingBytes.lean:48` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `tools/componentizer/migrate/core_fields.cpp:29`, `main` (load/store pointer rewrites at 74-80) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only); runtime/tests/test_core_fields.py::test_static_field_core (relocation IR only) | RB1, RB4: the relocation control uses wider/atomic source operations; it is not a certified 32-bit WordMemory instance.  Code/test path status: [M14](#M14), [M37](#M37), [M46](#M46), [M57](#M57), [M64](#M64). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| EvolvingBytes.project_next | Well-formedness, an actual joined logical step and static relocated width imply the constructed byte next state projects to that step's target. | `Replacement.EvolvingBytes.project_next`; `formal/Core/EvolvingBytes.lean:55` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` (partial counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) | RB1, RB5: no native whole-world transition bridge joins byte effects with all real object/request/registry/tier changes.  Code/test path status: [M14](#M14), [M18](#M18), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| EvolvingBytes.action_result | A joined operation's observed result equals the result of executing its actual relocated byte command. | `Replacement.EvolvingBytes.action_result`; `formal/Core/EvolvingBytes.lean:62` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `tools/componentizer/migrate/core_fields.cpp:29`, `main` (load/store pointer rewrites at 74-80) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) | RB1: logical write observations record stored values; void native C stores do not acquire a return value. General caller/source/JIT correspondence is open.  Code/test path status: [M14](#M14), [M46](#M46), [M57](#M57), [M64](#M64). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| EvolvingBytes.physical_step | Each admitted byte running/epoch/private-write step derives a corresponding word-level physical step. | `Replacement.EvolvingBytes.physical_step`; `formal/Core/EvolvingBytes.lean:88` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/arch/x86/net/bpf_jit_comp.c:2021`, `__do_jit` (LDXW/STXW counterparts); `kernel/kernel/ebpfos/function_entry_epoch.h:65`, `entry_epoch_update`, and `:79`, `entry_epoch_apply`; ordinary private-store source: `formal/Instances/Examples/field_readers.c:11`, `field_set_private32` | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only); tests/test_finite_transfer.py::test_finite_records_and_disjoint_publication (finite-copy counterpart) | RB4, RB5: every private write must really target unmapped storage; hidden steps may not erase source/I/O observations.  Code/test path status: [M01](#M01), [M14](#M14), [M19](#M19), [M46](#M46), [M48](#M48), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`, `test_finite_records_and_disjoint_publication`; historical result is not current coverage. |
| EvolvingBytes.simulation | From joined well-formedness, every admitted byte step projects to an actual EvolutionTrust step. | `Replacement.EvolvingBytes.simulation`; `formal/Core/EvolvingBytes.lean:103` | `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit`; `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here); tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (primitive host checks only) (individual counterparts) | RB1, RB5: the proof derives model projection; it does not assume or establish a general native runtime simulation.  Code/test path status: [M18](#M18), [M23](#M23), [M27](#M27), [M43](#M43), [M46](#M46), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| EvolvingBytes.history | An initially well-formed finite byte run preserves joined well-formedness and projects to the same EvolutionTrust event trace. | `Replacement.EvolvingBytes.history`; `formal/Core/EvolvingBytes.lean:109` | `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit`; `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work` | runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM fixture, not rerun here) (separate fixtures) | RB3, RB5: these are separate concrete checks, not one execution linking all objects, leases, requests, tiers and byte formats.  Code/test path status: [M18](#M18), [M27](#M27), [M40](#M40), [M43](#M43), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| EvolvingBytes.composition | Finite admitted byte histories preserve current joined well-formedness, fixed operation traces, atomic switch histories and every scope's isolated trace. | `Replacement.EvolvingBytes.composition`; `formal/Core/EvolvingBytes.lean:121` | `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume`; `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none for the full joined implementation theorem; counterpart paths: runtime/tests/test_owned_epoch_kvm.py::test_owned_epoch_transactions (existing KVM fixture, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_shared_pointer_operation_consistency (existing KVM fixture, not rerun here) | RB2, RB4, RB5: complete per-component/mixed-trust evidence and a common native state/history bridge remain missing.  Code/test path status: [M18](#M18), [M22](#M22), [M27](#M27), [M40](#M40), [M43](#M43), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |
| EvolvingBytes.infinite_composition | Every position of an infinite admitted byte stream retains joined well-formedness, fixed operation consistency, atomic switching and per-scope runs. | `Replacement.EvolvingBytes.infinite_composition`; `formal/Core/EvolvingBytes.lean:135` | none for the full infinite native bridge; concrete primitive/cold counterparts: `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `tools/componentizer/migrate/version_pass.cpp:208`, `VersionMigration::run`; `runtime/link/epoch_snapshot.h:141`, `rt_epoch_snapshot_commit` | none | RB1-RB6: unbounded safety holds in the admitted model; no native fairness, eventual commit or whole-kernel compiler theorem is inferred.  Code/test path status: [M18](#M18), [M27](#M27), [M68](#M68). Former validity/disjointness checks removed: tools.csv51-66; Valid/Ready/ownership stay assumptions. Existing theorem premises and gap remain. |

### Gaps for running-byte histories

- **RB1: actual native execution.** The model step executes its byte command,
  and the theorem derives the projection. Neither direction supplies a general
  Linux source/LLVM/JIT/native execution bridge. Restricted field certificates
  cover their declared classes; caller pointers, width, metadata and complete
  effects remain explicit. A passing load alone does not discharge them.
- **RB2: selection and boundaries.** WellFormed stability equates a live
  operation's captured bindings with current bindings over its full footprint.
  `ebpfos_task_rule_resume` is a concrete cache invalidation boundary and entry
  publication has its own stack checks. All nested calls, object methods,
  interrupts and queued work still need their exact native footprint/history
  correspondence. The newer rule-selection theory must not be silently treated
  as this older fixed-object fragment.
- **RB3: residency.** Program/map references, inactive-generation retirement
  and native frame scans are existing mechanisms. The proof still needs complete
  coverage of every bound/in-flight/escaped reference and the actual keep/retire
  policy. Stack quiescence alone does not establish retained checkpoint ownership.
- **RB4: physical representations.** The model's injective retained-address map,
  32-bit defaults, correct untouched storage and global operation boundary must
  be related to actual generated code and populations. Generated converters
  support other widths too. The existing core-fields host control uses wider
  atomic operations: it verifies relocation production, not WordMemory's
  four-byte ordinary-memory contract. Pure representation change and logical
  entry-version change need distinct projected effects even when one native
  transaction performs both.
- **RB5: one joined state.** General object/reference/lifetime, lease, controller,
  admission, current proof-tier and scope certificates must describe the same
  native execution. Separate fixtures are not a proof of this combination.
  Unmapped-field writes must not erase ordinary source effects or I/O; a
  version's type/field label alone does not supply that semantic premise.
- **RB6: proof-only and infinite interfaces.** Structural inclusion, whole-format
  boundedness and infinite projection are mathematical statements with no
  separate executing helper. No meaningful sub-80-line native test can supply
  the absent whole-state/infinite bridge. Existing primitive tests are named
  where applicable; no surrogate interpreter or runtime observer is added.
  Infinite statements here are safety, with no scheduler/liveness bound.

### Exact running-byte declarations

Each signature below retains all premises; proof bodies alone are omitted.
Namespaces are `Replacement.WordRunning` and `Replacement.EvolvingBytes`.

`formal/Core/WordRunning.lean` (`Replacement.WordRunning`):

```lean
theorem project_step {body s u event} (step : AdmissibleStep body s event u) :
    Replacement.AdmissibleStep body (project s) event (project u)

theorem preservation {body s u event} (initial : WellFormed (project s))
    (step : AdmissibleStep body s event u) : WellFormed (project u)

theorem live_step {body s u event} (step : AdmissibleStep body s event u) : Step body .live s event u

theorem fixed_step {body s u event} (initial : WellFormed (project s))
    (step : AdmissibleStep body s event u) : Step body .fixed s event u

theorem history {body s u trace} (run : Execution (AdmissibleStep body) s trace u) :
    Execution (Replacement.AdmissibleStep body) (project s) trace (project u)

theorem byte_trace_equivalence {body s u trace} (initial : WellFormed (project s))
    (run : Execution (AdmissibleStep body) s trace u) :
    Execution (Step body .fixed) s trace u ∧ Replacement.VersionConsistent body (project s) trace

theorem infinite_byte_consistency {body} (states : Nat → State) (labels : Nat → Option Event)
    (initial : WellFormed (project (states 0))) (run : Run (AdmissibleStep body) states labels) :
    Run (Step body .fixed) states labels ∧ InfiniteVersionConsistent body (fun n => project (states n)) labels
```

`formal/Core/EvolvingBytes.lean` (`Replacement.EvolvingBytes`):

```lean
theorem decoded_bounded (s : World) : WordMemory.Bounded (s.format.decode (WordMemory.view s.bytes))

theorem encoded_bounded (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    WordMemory.Bounded (format.encode (s.format.decode (WordMemory.view s.bytes)))

theorem physical_migrate (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    physical (migrate s format) = EvolutionMemory.migrate (physical s) format

theorem migration_preserves_state (s : World) (format : EvolutionMemory.Format) (defaults : DefaultsFit format) :
    project (migrate s format) = project s

theorem physical_next (s : World) (event : Option RunningObservation) (u : EvolutionTrust.World)
    (fits : WordMemory.Fits (relocated s event)) :
    physical (next s event u) = EvolutionMemory.next (physical s) event u

theorem project_next {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s) event u)
    (fits : WordMemory.Fits (relocated s event)) : project (next s event u) = u

theorem action_result {body certificate invariants layout held s u thread scope entry provider c result}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : EvolutionTrust.Step certificate invariants layout held (project s)
      (some (.operation (.action thread scope entry provider c result))) u)
    (fits : WordMemory.Fits (EvolutionMemory.relocate s.format c)) :
    result = (WordMemory.execute (EvolutionMemory.relocate s.format c) s.bytes).2

theorem physical_step {body certificate invariants layout held s u event}
    (step : @Step body certificate invariants layout held s event u) :
    EvolutionMemory.Step certificate invariants layout held (physical s) event (physical u)

theorem simulation {body certificate invariants layout held s u event}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (step : Step certificate invariants layout held s event u) :
    EvolutionTrust.Step certificate invariants layout held (project s) event (project u)

theorem history {body certificate invariants layout held s u trace}
    (wf : @EvolutionTrust.WellFormed body certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout held) s trace u) :
    EvolutionTrust.WellFormed certificate invariants layout (project u) ∧
    Execution (EvolutionTrust.Step certificate invariants layout held) (project s) trace (project u)

theorem composition {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    {s u trace} (wf : EvolutionTrust.WellFormed certificate invariants layout (project s))
    (run : Execution (Step certificate invariants layout held) s trace u) :
    EvolutionTrust.WellFormed certificate invariants layout (project u) ∧
    Execution (Replacement.Step body .fixed) (project s).running.system.world.machine
      (trace.filterMap operationObservation) (project u).running.system.world.machine ∧
    Execution Evolution.AtomicStep (Evolution.atomic (project s).running) (trace.filterMap switchObservation) (Evolution.atomic (project u).running) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope (project s).running.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope (project u).running.system.world.machine)

theorem infinite_composition {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (held : List RollbackCapability)
    (states : Nat → World) (labels : Nat → Option RunningObservation)
    (wf : EvolutionTrust.WellFormed certificate invariants layout (project (states 0)))
    (run : Run (Step certificate invariants layout held) states labels) :
    (∀ n, EvolutionTrust.WellFormed certificate invariants layout (project (states n))) ∧
    InfiniteVersionConsistent body (fun n => (project (states n)).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run Evolution.AtomicStep (fun n => Evolution.atomic (project (states n)).running) (fun n => (labels n).bind switchObservation) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (project (states n)).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))
```

### Validation and storage work for this increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC, after the build pause:

- `make formal`: **Build completed successfully**, using
  `/workspaces/elan/bin/lake build --wfail`.
- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_byte_words.py tests/test_finite_transfer.py`:
  **2 passed**. These existing short host checks exercise the named byte-field
  and finite-copy counterparts without KVM.
- Every declaration in the two modules has exactly one row and its complete
  signature. No proof, source implementation or test file was changed.

No new test or KVM run is added for the pure projection/whole-world/infinite
interfaces: their missing native correspondence is recorded above, rather
than tested with a substitute interpreter.

Storage cleanup removed only the superseded initial F6
`/workspaces/formal-inputs/formal-selection-tex-runtime.tar.gz` bundle
(25,094,435 bytes), after confirming no process had it open. The later full
rule-transfer TeX bundle, active linked Lean toolchain and current passing
inputs/records remain. Neither rung-1 nor rung-2 input paths were touched.
The 19:17-23:57 UTC build pause on 2026-11-02 is an operator maintenance window;
no timeout/guest failure is inferred from that interval in this mapping.

## F1: local certificates and certified byte guarantees

This section inventories every theorem in `Core/Composition.lean` and
`Core/TwoVersion.lean`, and the first eight declarations in
`Core/WordGuarantees.lean` through `reify_cold`. The latter file's three
`byte_rollback_*` theorems remain for F2. Composition and TwoVersion use
namespace `Replacement`; the byte extension uses `Replacement.WordRunning`.

The common envelope fixes both admitted membership and an accepted-state
invariant. Full local certificates require own/peer representation preservation
for every relevant pair, plus identical bodies or observation-preserving effect
independence. The scalar C checker and family join implement mutual interval
preservation and initial-state implication for their supported declarations.
They do not by themselves establish that effects commute. The existing effects
comparator is a further source-analysis counterpart, not an automatic export of
arbitrary Lean local certificates.

A new short host control calls the real `rt_state_compatible` and
`rt_state_admit_peer` with two compatible scalar declarations, then invokes the
original native/BPF setter in opposite orders. Both contracts admit, yet the
final keys differ. Its declarations are fixture inputs to the checker, not a
claim that an unrestricted setter has a generated one-value write summary.
This demonstrates the boundary between preservation and independence without
changing either the checker or the proofs.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| extend_covered | An old common-invariant coverage proof plus one new member's preservation proof extends membership without changing the invariant. | `Replacement.extend_covered`; `formal/Core/Composition.lean:26` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer` (scalar-envelope counterparts) | runtime/tests/test_state_contract.py::test_derived_state_admission | LC1, LC2: scalar interval preservation is implemented; generic Respects proofs and exact native behavior correspondence are not exported.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| invariant_step | Every admitted step preserves the common invariant if the selected published provider respects it. | `Replacement.invariant_step`; `formal/Core/Composition.lean:36` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit` | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence | LC1: metadata ranges need faithful source effects and all-writer/lifetime assumptions; a publication check is not an arbitrary body proof.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| system_invariant | Every finite envelope-admitted execution preserves its initially accepted common invariant. | `Replacement.system_invariant`; `formal/Core/Composition.lean:55` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer` | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_state_contract_kvm.py::test_shared_state_contracts (existing KVM test, not rerun here) | LC1, LC3: concrete scalar fixtures exercise the mechanism; no general native EnvelopeStep history bridge is supplied.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M45](#M45). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| backward_acceptance | Any old reader accepting the common envelope accepts the current final data after an envelope-admitted history. | `Replacement.backward_acceptance`; `formal/Core/Composition.lean:64` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit` | runtime/tests/test_state_contract.py::test_derived_state_admission (initial-state and mutual-write controls); runtime/tests/test_state_contract_kvm.py::test_shared_state_contracts (existing KVM test, not rerun here) | LC1: this is current-data acceptance, not residency, successful inverse publication or restoration of past data/I/O.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M45](#M45). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| mixed_covered | Verified proofs and explicit assumptions for all other tiers jointly imply common-invariant coverage. | `Replacement.mixed_covered`; `formal/Core/Composition.lean:83` | none for automatic semantic evidence; classification counterpart: `kernel/kernel/bpf/syscall.c:5305`, `bpf_prog_get_info_by_fd` (tier field at 5357) | none | LC4, LC6: the reported program tier does not supply the required Respects proof or native/trusted behavior contract.  Code/test path status: [M15](#M15). Existing theorem premises and gap remain. |
| promotion_reduces_assumptions | After classifying one provider as verified, any still-unverified provider was already unverified. | `Replacement.promotion_reduces_assumptions`; `formal/Core/Composition.lean:92` | none; proof-tier reclassification is ghost data | none | LC4, LC6: this set-inclusion lemma does not certify the promoted body or require an executable promotion mechanism.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| mixed_system_soundness | An initially well-formed, accepted mixed-trust envelope history is version-consistent and preserves the invariant. | `Replacement.mixed_system_soundness`; `formal/Core/Composition.lean:101` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM test, not rerun here); runtime/tests/test_state_contract.py::test_derived_state_admission | LC1, LC3, LC4: separate tier/publication and scalar tests do not create a common semantic native execution proof.  Code/test path status: [M18](#M18), [M29](#M29), [M41](#M41), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| running_system_guarantees | Certified mixed-trust histories preserve version consistency, the common invariant and each scope's isolated trace. | `Replacement.running_system_guarantees`; `formal/Core/Composition.lean:119` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume` | runtime/tests/test_state_contract_kvm.py::test_shared_state_contracts (existing KVM test, not rerun here) (restricted scalar sharing/scopes) | LC1, LC3, LC4: full ScopeCertificate, initial invariant, mixed evidence and native state/event correspondence remain premises.  Code/test path status: [M18](#M18), [M22](#M22), [M28](#M28), [M30](#M30), [M45](#M45). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| local_pairs_cover | Own and directed peer preservation certificates imply coverage of all admitted representation invariants. | `Replacement.local_pairs_cover`; `formal/Core/TwoVersion.lean:45` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit` | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence | LC2: this derivation uses preservation fields of LocalCertificates; scalar safety alone still does not construct the complete TwoVersionObligations effects field.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| independent_symmetry | Observation-preserving command independence is symmetric. | `Replacement.independent_symmetry`; `formal/Core/TwoVersion.lean:55` | none; symmetry of the semantic Independent predicate | none | LC6: no executing checker/action corresponds to this proof-only lemma; a substitute interpreter would not test native behavior.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| extend_local_certificates | A new own-preservation proof and full local pair obligations with every old member extend the certificate family, reusing old proofs. | `Replacement.extend_local_certificates`; `formal/Core/TwoVersion.lean:76` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `tools/componentizer/effects/contract.h:231`, `ebpfos::effects::compare`; `tools/componentizer/effects/differential.h:520`, `identicalUnit` (partial counterparts) | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence | LC2: anchor-based scalar envelope checks do not export every arbitrary pair's identity/commutation evidence; runtime rechecking is not Lean proof reuse.  Code/test path status: [M28](#M28), [M30](#M30), [M44](#M44), [M50](#M50), [M54](#M54), [M55](#M55). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| extend_accepted_state | An already accepted current heap plus the new member's invariant on that heap admits the enlarged family. | `Replacement.extend_accepted_state`; `formal/Core/TwoVersion.lean:99` | `runtime/link/state_contract.c:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit` | runtime/tests/test_state_contract.py::test_derived_state_admission (readonly original/narrow entrant and reversed baseline controls) | LC1: the concrete implication requires the original invariant to hold on current data; no heap scan is inserted or inferred.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| two_version_composition | Local certificates and certified execution imply fixed-operation consistency, all accepted representations and every scope's reference trace. | `Replacement.two_version_composition`; `formal/Core/TwoVersion.lean:109` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `tools/componentizer/effects/contract.h:231`, `ebpfos::effects::compare`; `tools/componentizer/effects/differential.h:520`, `identicalUnit` | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence; runtime/tests/test_state_contract_kvm.py::test_shared_state_contracts (existing KVM test, not rerun here) | LC2, LC3: all local semantic/effect obligations and a complete native execution bridge remain required; compatible intervals do not imply effect independence.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M45](#M45), [M50](#M50), [M54](#M54), [M55](#M55). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| infinite_two_version_composition | Infinite certified histories retain fixed-operation consistency, every member's invariant at every position and all isolated scope streams. | `Replacement.infinite_two_version_composition`; `formal/Core/TwoVersion.lean:130` | none for an infinite native certificate/history bridge; scalar counterpart: `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit` | none | LC2, LC3, LC6: finite executions do not establish the infinite native relation; no scheduler or termination guarantee is asserted.  Code/test path status: [M28](#M28), [M30](#M30). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordRunning.source_action | A body-wide static width proof turns an active, declared, bound source action into the corresponding admitted byte update. | `Replacement.WordRunning.source_action`; `formal/Core/WordGuarantees.lean:10` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples; tools/componentizer/effects/test_field_certificate.py | LC3: certificates cover restricted field classes; general source Widths, caller/body and binding correspondence remain open.  Code/test path status: [M46](#M46), [M57](#M57), [M61](#M61). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordRunning.certified_step | An admitted byte step with scope and provider-membership evidence projects to a certified logical running step. | `Replacement.WordRunning.certified_step`; `formal/Core/WordGuarantees.lean:24` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (partial admission counterparts) | none for the general native CertifiedStep projection; counterpart: runtime/tests/test_state_contract.py::test_derived_state_admission | LC3, LC6: scope/membership evidence is a model premise; no generic native evidence-exporting wrapper exists.  Code/test path status: [M28](#M28), [M30](#M30), [M44](#M44), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordRunning.certified_history | A finite history of certified byte steps projects to the same certified logical event history. | `Replacement.WordRunning.certified_history`; `formal/Core/WordGuarantees.lean:28` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) (individual counterparts) | LC3: these tests do not produce the complete native-to-model event stream for arbitrary bodies.  Code/test path status: [M18](#M18), [M28](#M28), [M30](#M30), [M38](#M38), [M44](#M44), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordRunning.mixed_guarantees | A certified byte history with mixed evidence has the same fixed byte run, logical consistency, final common invariant and each scope's reference trace. | `Replacement.WordRunning.mixed_guarantees`; `formal/Core/WordGuarantees.lean:37` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_byte_words.py::test_byte_word_effects_and_counterexamples; runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM test, not rerun here) | LC1, LC3, LC4: combined semantic evidence, source widths, initial acceptance and a common native-state bridge are still explicit.  Code/test path status: [M18](#M18), [M28](#M28), [M30](#M30), [M41](#M41), [M44](#M44), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| WordRunning.local_pair_guarantees | Full local pair certificates lift a certified byte history to fixed byte execution, all accepted representations and per-scope refinement. | `Replacement.WordRunning.local_pair_guarantees`; `formal/Core/WordGuarantees.lean:48` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.py:37`, `admit`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` | tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence (state-safety/noncommutation boundary); runtime/tests/test_state_contract.py::test_derived_state_admission | LC2, LC3: the scalar checker provides only part of the full pair contract; no general native lift follows from its success.  Code/test path status: [M28](#M28), [M29](#M29), [M30](#M30), [M44](#M44), [M50](#M50), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| WordRunning.infinite_mixed_guarantees | An infinite certified byte stream retains fixed byte/logical consistency, the common invariant at every state and each scope's isolated stream. | `Replacement.WordRunning.infinite_mixed_guarantees`; `formal/Core/WordGuarantees.lean:60` | none for the complete infinite native bridge; primitive/cold counterparts: `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update` | none | LC3, LC4, LC6: the infinite safety theorem keeps its explicit evidence and trace hypotheses; finite tests do not establish them.  Code/test path status: [M18](#M18), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| WordRunning.project_represent | Recombining source metadata with bytes decoding to its heap projects exactly back to that source state. | `Replacement.WordRunning.project_represent`; `formal/Core/WordGuarantees.lean:89` | none; represent is mathematical metadata reconstruction | none | LC5, LC6: no runtime State constructor or heap-restoration helper is required or added.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| WordRunning.reify_cold | A silent admissible core publish/load/retire step has a byte-state step retaining every current modeled data byte. | `Replacement.WordRunning.reify_cold`; `formal/Core/WordGuarantees.lean:96` | `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch`, and `:785`, `bpf_entry_link_update`; `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`, and `:371`, `entry_retire_work` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) (nonmigration entry behavior) | LC5: migration callbacks can change data and are outside this cold fragment; native allocation/free bookkeeping requires its own projection/frame.  Code/test path status: [M18](#M18), [M23](#M23), [M38](#M38). Existing theorem premises and gap remain. |

### Gaps for local certificates and certified bytes

- **LC1: actual representation contracts.** Scalar layout/meaning/protocol and
  interval checks have executable implementations and focused tests. Faithful
  source summaries, complete writer sets, original locks/lifetimes and an
  initially valid original invariant remain premises. Generic `Respects` for
  arbitrary bodies/heap invariants is not inferred from scalar metadata. The
  initial-state implication is separate from safe future writes; no new live
  data scan or runtime permission check is added.
- **LC2: full pair effects.** `TwoVersionObligations` includes preservation and
  an identity/independence disjunction. The new host counterexample shows why
  successful scalar state admission alone does not prove effect independence.
  The separate identical-body alternative also needs its own witness. The common
  original-envelope checker can establish a stronger scalar preservation rule
  without enumerating every pair, but it does not export arbitrary semantic
  pair witnesses or establish commutation. `local_pairs_cover` consumes only
  preservation fields; this does not remove the full input certificate's
  other obligations. Old proof reuse in Lean is not a requirement for a new
  runtime cache, and runtime rechecking does not count as an extracted proof.
- **LC3: one actual history.** Source width, scope/provider membership, complete
  binding footprints and byte/logical/native execution correspondence must
  describe the same real execution. Separate field, scalar-admission and entry
  tests are concrete counterparts, not that joined proof. Source-effect
  comparisons and verifier admission do not establish arbitrary compiler/JIT,
  native lifetime or scope semantics. The three byte-rollback results are
  deliberately deferred to F2 rather than claimed here.
- **LC4: mixed trust.** A reported verified/trusted/native tier is executable
  metadata. The theorem requires semantic proofs for verified members and
  explicit preservation assumptions for the other members. The promotion
  lemma is inclusion of remaining assumptions, not a proof of the newly
  verified behavior or a request for a new runtime promotion path.
- **LC5: cold steps and current data.** `represent` is ghost reconstruction,
  not a state-copying runtime helper. `reify_cold` preserves the modeled byte
  heap for silent core publication/load/retire steps; a data-migration callback
  is not such a step. Native loading/freeing can change kernel bookkeeping
  outside the modeled program-data heap, so the native projection must frame
  that implementation state separately. Current-data acceptance alone does
  not supply old-code retention or inverse-publication availability.
- **LC6: proof-only/infinite statements.** Semantic symmetry, ghost metadata,
  logical tier inclusion and the full infinite native execution relation have
  no separate implementation to exercise with a meaningful sub-80-line host
  test. A substitute interpreter, observer or wrapper would not prove the
  missing bridge. The infinite results are conditional safety, without a
  scheduler or wall-clock claim.

### Exact local-composition and certified-byte declarations

Signatures below retain all premises and omit proof bodies. In particular,
`source_action` retains its entire target record expression. Only the first
eight WordGuarantees declarations are included; the deferred rollback names
are listed above.

`formal/Core/Composition.lean` (`Replacement`):

```lean
theorem extend_covered (body : Body) (env : Envelope) (p : Provider)
    (old : Covered body env) (new : Respects body env p) :
    Covered body (extendEnvelope env p)

theorem invariant_step {body : Body} {env : Envelope} {s u : State} {a : Option Event}
    (covered : Covered body env)
    (published : ∀ k p, s.bindings k = some p → env.members p)
    (valid : env.invariant s.heap) (step : AdmissibleStep body s a u) :
    env.invariant u.heap

theorem system_invariant {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (covered : Covered body env) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u) : env.invariant u.heap

theorem backward_acceptance {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (covered : Covered body env) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u)
    (accepts : Provider → Heap → Prop)
    (old : Provider) (contract : ∀ h, env.invariant h → accepts old h) : accepts old u.heap

theorem mixed_covered {body : Body} {env : Envelope} (evidence : MixedEvidence body env) :
    Covered body env

theorem promotion_reduces_assumptions (tier : Provider → TrustTier) (p q : Provider)
    (unverified : (fun r => if r = p then TrustTier.verified else tier r) q ≠ .verified) :
    tier q ≠ .verified

theorem mixed_system_soundness {body : Body} {env : Envelope} {s u : State} {trace : List Event}
    (evidence : MixedEvidence body env) (wf : WellFormed s) (valid : env.invariant s.heap)
    (run : Execution (EnvelopeStep body env) s trace u) :
    VersionConsistent body s trace ∧ env.invariant u.heap

theorem running_system_guarantees {body : Body} (cert : ScopeCertificate body)
    (env : Envelope) (evidence : MixedEvidence body env)
    {s u : State} {trace : List Event} (wf : WellFormed s) (valid : env.invariant s.heap)
    (run : Execution (CertifiedRunningStep cert env) s trace u) :
    VersionConsistent body s trace ∧ env.invariant u.heap ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u)
```

`formal/Core/TwoVersion.lean` (`Replacement`):

```lean
theorem local_pairs_cover {body : Body} {invariants : RepresentationInvariants} {members : Provider → Prop}
    (certificates : LocalCertificates body invariants members) :
    Covered body (representationEnvelope members invariants)

theorem independent_symmetry {c d : Command} (independent : Independent c d) : Independent d c

theorem extend_local_certificates {body : Body} {invariants : RepresentationInvariants}
    {members : Provider → Prop} (old : LocalCertificates body invariants members) (new : Provider)
    (own : PreservesOwn body invariants new)
    (beside : ∀ p, members p → p ≠ new → TwoVersionObligations body invariants p new)
    :
    LocalCertificates body invariants (fun p => members p ∨ p = new)

theorem extend_accepted_state {members : Provider → Prop} {invariants : RepresentationInvariants}
    (new : Provider) (h : Heap) (old : allRepresentations members invariants h)
    (initial : invariants new h) : allRepresentations (fun p => members p ∨ p = new) invariants h

theorem two_version_composition {body : Body} (scopeCertificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (initial : allRepresentations members invariants s.heap)
    (run : Execution (CertifiedRunningStep scopeCertificate (representationEnvelope members invariants)) s trace u) :
    VersionConsistent body s trace ∧ allRepresentations members invariants u.heap ∧
    ∀ sc, Execution (IsolatedStep body scopeCertificate.regions sc) (scopeView scopeCertificate.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView scopeCertificate.regions sc u)

theorem infinite_two_version_composition {body : Body} (scopeCertificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    (states : Nat → State) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (initial : allRepresentations members invariants (states 0).heap)
    (run : Run (CertifiedRunningStep scopeCertificate (representationEnvelope members invariants)) states labels) :
    InfiniteVersionConsistent body states labels ∧
    (∀ n, allRepresentations members invariants (states n).heap) ∧
    ∀ sc, Run (IsolatedStep body scopeCertificate.regions sc)
      (fun n => scopeView scopeCertificate.regions sc (states n)) (fun n => scopeLabel sc (labels n))
```

`formal/Core/WordGuarantees.lean` (`Replacement.WordRunning`):

```lean
theorem source_action {body} (widths : Widths body) (s : State) (t : ThreadId) (o : Operation)
    (e : Entry) (p : Provider) (c : Command) (next : Nat)
    (active : s.threads t = some o) (declared : e ∈ o.entries) (bound : s.bindings ⟨o.scope, e⟩ = some p)
    (run : body p e o.localState c (WordMemory.execute c s.bytes).2 next) :
    AdmissibleStep body s (some (.action t o.scope e p c (WordMemory.execute c s.bytes).2))
      {s with bytes := (WordMemory.execute c s.bytes).1, threads := put s.threads t (some {o with localState := next})}

theorem certified_step {body certificate env s u event} (step : @CertifiedStep body certificate env s event u) :
    CertifiedRunningStep certificate env (project s) event (project u)

theorem certified_history {body certificate env s u trace}
    (run : Execution (@CertifiedStep body certificate env) s trace u) :
    Execution (CertifiedRunningStep certificate env) (project s) trace (project u)

theorem mixed_guarantees {body} (certificate : ScopeCertificate body) (env : Envelope)
    (evidence : MixedEvidence body env) {s u trace} (formed : WellFormed (project s))
    (initial : env.invariant (WordMemory.view s.bytes))
    (run : Execution (CertifiedStep certificate env) s trace u) :
    Execution (Step body .fixed) s trace u ∧ VersionConsistent body (project s) trace ∧
    env.invariant (WordMemory.view u.bytes) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope (project s))
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope (project u))

theorem local_pair_guarantees {body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (pairs : LocalCertificates body invariants members) {s u trace} (formed : WellFormed (project s))
    (initial : allRepresentations members invariants (WordMemory.view s.bytes))
    (run : Execution (CertifiedStep certificate (representationEnvelope members invariants)) s trace u) :
    Execution (Step body .fixed) s trace u ∧ VersionConsistent body (project s) trace ∧
    allRepresentations members invariants (WordMemory.view u.bytes) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope (project s))
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope (project u))

theorem infinite_mixed_guarantees {body} (certificate : ScopeCertificate body) (env : Envelope)
    (evidence : MixedEvidence body env) (states : Nat → State) (labels : Nat → Option Event)
    (formed : WellFormed (project (states 0))) (initial : env.invariant (WordMemory.view (states 0).bytes))
    (run : Run (CertifiedStep certificate env) states labels) :
    Run (Step body .fixed) states labels ∧ InfiniteVersionConsistent body (fun n => project (states n)) labels ∧
    (∀ n, env.invariant (WordMemory.view (states n).bytes)) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (project (states n))) (fun n => scopeLabel scope (labels n))

theorem project_represent (source : Replacement.State) (bytes : Bytes.Memory)
    (same : source.heap = WordMemory.view bytes) : project (represent source bytes) = source

theorem reify_cold {body s u} (bytes : Bytes.Memory) (same : s.heap = WordMemory.view bytes)
    (step : Replacement.AdmissibleStep body s none u) :
    AdmissibleStep body (represent s bytes) none (represent u bytes)
```

### Validation of the local-composition increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_local_contract_boundaries.py runtime/tests/test_state_contract.py`:
  **2 passed**. The new 41-line test demonstrates accepted scalar contracts
  with noncommuting writes using the real checker and original native leaf.
  Existing source/BTF derivation, cross-family and initial-state controls passed.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- Every declaration in Composition/TwoVersion and the first eight in
  WordGuarantees has one row and its complete exact signature. The three
  deferred rollback declarations remain named for F2.

Existing KVM paths identify counterpart tests; no new guest result or
whole-system/milestone completion is claimed by this increment.

## F1: soundness, scope/resource projection and live admission

This section inventories every theorem in `Core/Soundness.lean`,
`Core/Separation.lean`, `Core/Resources.lean`, `Core/Admission.lean` and
`Core/System.lean`, all in namespace `Replacement`. This includes the
`[simp]` declarations `put_same`, `put_other` and `select_put`.

Core soundness derives stability/residency and fixed-configuration traces from
admitted transitions. Scope refinement additionally needs a static classification
of every address and each admitted body's complete access footprint. A shared
address remains visible to every scope, so a foreign shared write projects to
an explicit environment write. Neither selecting code for a cgroup nor checking
memory safety alone establishes this scope-memory premise. `IsolatedStep`,
projected thread maps and visible heaps are reference-model data, not new
runtime isolation mechanisms or call-path tables.

Resource composition generalizes own/peer preservation to arbitrary resources;
scalar shared memory is one implemented counterpart. Live admission grows the
family only after establishing the proposed version's invariant on current data
and its full local obligations. The coupled System additionally requires one
binding store shared with a scoped dependency registry; existing dependency
planning and expected entry-target comparisons are partial counterparts only.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| put_same | Updating a functional map at a key returns its new value at that key. | `Replacement.put_same`; `formal/Core/Soundness.lean:5` | none; functional-map reduction | none | SA6: proof-only map algebra, not an executing mutation API.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| put_other | Updating a functional map leaves every distinct key unchanged. | `Replacement.put_other`; `formal/Core/Soundness.lean:8` | none; functional-map reduction | none | SA6: proof-only map algebra; no replacement runtime map is introduced.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| patch_frame | A finite binding patch leaves any untouched key unchanged. | `Replacement.patch_frame`; `formal/Core/Soundness.lean:11` | `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules (host C extraction control) | SA1: concrete physical writes and aliases must be completely represented by logical patch keys.  Code/test path status: [M18](#M18), [M38](#M38), [M40](#M40). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules`; historical result is not current coverage. |
| scope_isolation | A scoped patch cannot change a key belonging to a different scope. | `Replacement.scope_isolation`; `formal/Core/Soundness.lean:25` | `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`, and `:420`, `rule_targets_overlap`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | runtime/tests/test_kernel_rule_kvm.py::test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules (host C extraction control); runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) | SA1, SA2: cgroup overlap/selection checks are concrete counterparts; arbitrary logical/physical scope correspondence is not proved.  Code/test path status: [M18](#M18), [M20](#M20), [M40](#M40). Referenced symbol absent from cited current files: `rule_targets_overlap`, `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Overlap eligibility deleted: kernel.csv95 (5d8800e0b). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules`; historical result is not current coverage. |
| preservation | An admissible step preserves provider residency and active-operation binding stability from initial well-formedness. | `Replacement.preservation`; `formal/Core/Soundness.lean:32` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here); runtime/tests/object_factory_check.c (existing guest controller, not rerun here) | SA1: complete footprints, resident providers and every native in-flight/escaped reference remain instance obligations.  Code/test path status: [M18](#M18), [M23](#M23), [M33](#M33), [M38](#M38). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Existing theorem premises and gap remain. |
| fixed_step | An admissible step from a well-formed state is also a step using each operation's captured configuration. | `Replacement.fixed_step`; `formal/Core/Soundness.lean:77` | `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/rule_tasks.c:103`, `ebpfos_task_rule_resume` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) | SA1: native boundaries, nested calls and deferred work must match the modeled operation footprint.  Code/test path status: [M18](#M18), [M22](#M22), [M40](#M40). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Existing theorem premises and gap remain. |
| live_step | Every admissible step is a step of the unconstrained live machine. | `Replacement.live_step`; `formal/Core/Soundness.lean:89` | none; inclusion of model transition relations | none | SA6: forgetting proof premises has no separate native implementation to exercise.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| execution_preservation | Every finite admitted execution preserves initial well-formedness. | `Replacement.execution_preservation`; `formal/Core/Soundness.lean:100` | `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here); runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) | SA1: finite checks do not supply a complete native-state/history relation.  Code/test path status: [M18](#M18), [M38](#M38), [M40](#M40). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Existing theorem premises and gap remain. |
| core_simulation | A finite admitted execution from a well-formed state has a fixed-configuration execution with the same states and trace. | `Replacement.core_simulation`; `formal/Core/Soundness.lean:106` | `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`, and `:420`, `rule_targets_overlap` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) | SA1: the simulation is derived inside the calculus; source/compiler/JIT/native event correspondence remains open.  Code/test path status: [M18](#M18), [M20](#M20), [M40](#M40). Referenced symbol absent from cited current files: `entry_ownership`, `rule_targets_overlap`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Overlap eligibility deleted: kernel.csv95 (5d8800e0b). Existing theorem premises and gap remain. |
| core_soundness | Every finite admitted execution from a well-formed state is version-consistent with an equal observable trace. | `Replacement.core_soundness`; `formal/Core/Soundness.lean:113` | `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`, and `:420`, `rule_targets_overlap` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) | SA1: concrete selection/publication mechanisms do not alone certify every native execution as AdmissibleStep.  Code/test path status: [M18](#M18), [M20](#M20), [M38](#M38), [M40](#M40). Referenced symbol absent from cited current files: `entry_ownership`, `rule_targets_overlap`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Overlap eligibility deleted: kernel.csv95 (5d8800e0b). Existing theorem premises and gap remain. |
| execution_weaken | Pointwise inclusion of step relations lifts any finite execution to the weaker relation. | `Replacement.execution_weaken`; `formal/Core/Soundness.lean:118` | none; generic trace induction | none | SA6: a surrogate event interpreter would test another model, not production behavior.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| static_soundness | An initially well-formed execution carrying StaticConditions and CheckedStep facts is version-consistent. | `Replacement.static_soundness`; `formal/Core/Soundness.lean:125` | `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | tools/componentizer/effects/test_field_authority_consumer.cpp (existing consumer controls); runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) | SA1, SA2: source authority and load success are partial facts, not generic StaticConditions or complete native admission evidence.  Code/test path status: [M16](#M16), [M18](#M18), [M40](#M40), [M56](#M56), [M57](#M57), [M60](#M60). Referenced symbol absent from cited current files: `check_component_field_authority`, `entry_ownership`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| infinite_soundness | An initially well-formed infinite admissible stream is fixed-configuration consistent at every step. | `Replacement.infinite_soundness`; `formal/Core/Soundness.lean:130` | none for a complete infinite native bridge; cold counterpart: `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | none | SA1, SA6: the checked result is infinite model safety, without a native scheduling/termination theorem.  Code/test path status: [M18](#M18). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Existing theorem premises and gap remain. |
| write_confinement | Every modeled source write has the original provider/entry/address authority carried by StaticConditions. | `Replacement.write_confinement`; `formal/Core/Soundness.lean:143` | `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority` | tools/componentizer/effects/test_field_authority_consumer.cpp (existing source/BTF controls) | SA2: source function identity and native addresses need a bridge; current type-authority policy is not automatically exact per-scope byte authority.  Code/test path status: [M16](#M16), [M56](#M56), [M60](#M60). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| active_code_resident | Every provider captured on an active operation's declared entry remains resident under well-formedness. | `Replacement.active_code_resident`; `formal/Core/Soundness.lean:152` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work`; `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, `:648`, `ebpfos_operations_resolve`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (existing guest controller, not rerun here); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) | SA1: native reference closure, including queued work and retained checkpoints, must cover the model snapshot.  Code/test path status: [M18](#M18), [M21](#M21), [M23](#M23), [M33](#M33), [M38](#M38). Existing theorem premises and gap remain. |
| object_binding_step | Every admissible step leaves each extant object-scope binding unchanged. | `Replacement.object_binding_step`; `formal/Core/Soundness.lean:159` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, `:648`, `ebpfos_operations_resolve`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (existing guest controller, not rerun here) | SA4: this is the creation-pinned core fragment; births/deaths, reuse and newer rule-cache policies need their own model correspondence.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| object_binding_execution | A finite admissible core history preserves every extant object-scope binding. | `Replacement.object_binding_execution`; `formal/Core/Soundness.lean:173` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, `:648`, `ebpfos_operations_resolve`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (existing guest controller, not rerun here) | SA4: the object lifetime model and caller synchronization must justify the fixed logical object identity.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| execute_projection | An access-certified command commutes with visible-heap projection and returns the same result. | `Replacement.execute_projection`; `formal/Core/Separation.lean:36` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority` (memory-effect counterparts) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples (finite retained/private record only) | SA2: general Regions/Visible and command Access must be established statically for actual addresses.  Code/test path status: [M16](#M16), [M46](#M46), [M56](#M56), [M57](#M57). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| local_noninterference | Equal visible heaps yield equal command results and visible post-heaps for an access-certified own command. | `Replacement.local_noninterference`; `formal/Core/Separation.lean:56` | `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate`; `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority` (partial) | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples | SA2: field-memory checks do not provide the complete per-scope visibility certificate; shared effects remain observable.  Code/test path status: [M16](#M16), [M46](#M46), [M56](#M56), [M57](#M57). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| select_put | Projecting operations by scope commutes with updating one thread-map entry. | `Replacement.select_put`; `formal/Core/Separation.lean:121` | none; ghost thread-map projection | none | SA6: no native thread-map update wrapper is implemented or required.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| scopeThreads_put | Updating then scope-projecting a thread map equals updating its projected operation entry. | `Replacement.scopeThreads_put`; `formal/Core/Separation.lean:128` | none; ghost scopeThreads map algebra | none | SA6: this is a derived proof helper over operation histories.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| put_current | Writing a functional-map key's current value leaves the entire map unchanged. | `Replacement.put_current`; `formal/Core/Separation.lean:133` | none; extensional functional-map identity | none | SA6: testing a replacement map implementation would not exercise an eBPFOS mechanism.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| invisible_write | A write to an invisible private address leaves the chosen scope's visible heap unchanged. | `Replacement.invisible_write`; `formal/Core/Separation.lean:138` | `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority`; ordinary private setter source: `formal/Instances/Examples/field_readers.c:11`, `field_set_private32` | tests/test_byte_words.py::test_byte_word_effects_and_counterexamples | SA2: the native field must actually be invisible in the chosen scope's declared Regions; its name/type alone does not prove that.  Code/test path status: [M01](#M01), [M16](#M16), [M46](#M46), [M56](#M56). Referenced symbol absent from cited current files: `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| scope_step | An admitted step projects to an own fixed-view action, a declared shared write or a scope stutter, using initial well-formedness and scope admission. | `Replacement.scope_step`; `formal/Core/Separation.lean:148` | `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`, and `:420`, `rule_targets_overlap`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch`; `tools/componentizer/effects/field_authority.h:21`, `originalFieldAuthority`; `kernel/kernel/bpf/verifier.c:7016`, `check_component_field_authority` | runtime/tests/test_kernel_rule_kvm.py::test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules (host C extraction control); runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here); tests/test_byte_words.py::test_byte_word_effects_and_counterexamples | SA1, SA2: all native events and shared/private footprints must match the chosen projection; no whole-system observation is erased by an implementation shortcut.  Code/test path status: [M16](#M16), [M18](#M18), [M20](#M20), [M40](#M40), [M46](#M46), [M56](#M56). Referenced symbol absent from cited current files: `rule_targets_overlap`, `entry_ownership`, `check_component_field_authority`. Authority adapter deleted: kernel.csv215-216 (65e0ecf34); no enforcing authority bridge. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Overlap eligibility deleted: kernel.csv95 (5d8800e0b). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`, `test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules`; historical result is not current coverage. |
| per_scope_refinement | An initially well-formed separated history projects to an isolated-scope execution with exactly its scope-filtered trace. | `Replacement.per_scope_refinement`; `formal/Core/Separation.lean:238` | `kernel/kernel/ebpfos/kernel_rule.c:115`, `ebpfos_rule_resolve`, and `:420`, `rule_targets_overlap`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families` | runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here); runtime/tests/test_state_contract_kvm.py::test_shared_state_contracts (existing KVM test, not rerun here) | SA1, SA2: IsolatedStep is a mathematical reference system, not a new isolation boundary; shared writes remain its declared environment steps.  Code/test path status: [M20](#M20), [M28](#M28), [M29](#M29), [M40](#M40), [M45](#M45). Referenced symbol absent from cited current files: `rule_targets_overlap`. Overlap eligibility deleted: kernel.csv95 (5d8800e0b). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| resource_step_preserves | One live provider action preserves every live resource invariant given own/peer certificates and initially accepted state. | `Replacement.resource_step_preserves`; `formal/Core/Resources.lean:26` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families` (scalar-memory interpretation) | runtime/tests/test_state_contract.py::test_derived_state_admission | SA3: arbitrary storage/message resources and all actual behaviors still require their own sound certificates.  Code/test path status: [M28](#M28), [M29](#M29), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| resource_composition | Any finite admitted resource history preserves every live provider's representation invariant. | `Replacement.resource_composition`; `formal/Core/Resources.lean:39` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families` (scalar-memory interpretation) | runtime/tests/test_state_contract.py::test_derived_state_admission | SA3: actual resource observations and all provider effects must refine the ResourceSystem relation; scalar tests are one interpretation.  Code/test path status: [M28](#M28), [M29](#M29), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| memory_resource_certificates | Local direct-memory own/peer certificates construct the corresponding ResourceLocalCertificates. | `Replacement.memory_resource_certificates`; `formal/Core/Resources.lean:55` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `tools/componentizer/effects/field_certificate.h:11`, `fieldCertificate` (restricted counterparts) | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_byte_words.py::test_byte_word_effects_and_counterexamples | SA3: this is a model interpretation; arbitrary LocalCertificates are not exported by a successful load or range check.  Code/test path status: [M28](#M28), [M29](#M29), [M44](#M44), [M46](#M46), [M57](#M57). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_byte_word_effects_and_counterexamples`; historical result is not current coverage. |
| admission_actual_step | Every admission-machine transition projects to an actual admissible core step; adding a member projects to load. | `Replacement.admission_actual_step`; `formal/Core/Admission.lean:34` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families` | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_component_entries_kvm.py::test_component_entry_programs (existing KVM test, not rerun here) | SA5: real load, semantic admission and publication are distinct phases; loader success alone is not the full admission certificate.  Code/test path status: [M18](#M18), [M23](#M23), [M28](#M28), [M29](#M29), [M36](#M36), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| admission_preservation | Execution and new-member admission preserve the current family's well-formedness, scope membership, representations and full local certificates. | `Replacement.admission_preservation`; `formal/Core/Admission.lean:41` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | runtime/tests/test_state_contract.py::test_derived_state_admission | SA2, SA5: initial current-data acceptance, complete own/peer effects and native state correspondence remain explicit.  Code/test path status: [M18](#M18), [M23](#M23), [M28](#M28), [M29](#M29), [M44](#M44). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| admission_composition | Finite histories with growing admitted membership retain well-formedness, fixed-operation traces and every scope's isolated trace. | `Replacement.admission_composition`; `formal/Core/Admission.lean:59` | `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families`; `kernel/kernel/ebpfos/function_entries.c:196`, `entry_ownership`, and `:285`, `entry_switch` | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_kernel_rule_kvm.py::test_kernel_rule_decisions (existing KVM test, not rerun here) (separate counterparts) | SA1, SA5: future versions need their invariant only at admission, but one concrete history must discharge the full load/admit/publication relation.  Code/test path status: [M18](#M18), [M23](#M23), [M28](#M28), [M29](#M29), [M40](#M40), [M44](#M44). Referenced symbol absent from cited current files: `entry_ownership`. Ownership adapter deleted: kernel.csv295 (fa8559bb1). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| infinite_admission_composition | An unbounded growing-family stream preserves current admitted invariants, fixed-operation consistency and every scope projection at each position. | `Replacement.infinite_admission_composition`; `formal/Core/Admission.lean:88` | none for a full infinite native admission bridge; finite mechanisms: `runtime/link/component_version.c:435`, `rt_component_version_load`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer`; `runtime/link/state_admission.c:5`, `rt_state_families` | none | SA5, SA6: no initial invariant is required for future unadmitted versions; infinite native correspondence and liveness are not inferred.  Code/test path status: [M18](#M18), [M23](#M23), [M28](#M28), [M29](#M29). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| system_simulation | A jointly well-formed thread/registry history has the same fixed-operation trace and preserves both machine and registry well-formedness. | `Replacement.system_simulation`; `formal/Core/System.lean:31` | `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (partial counterparts) | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) (entry expected-target checks only) | SA7: current planner/expected-target checks do not implement the whole scoped dependency-lease registry or its shared-state simulation.  Code/test path status: [M18](#M18), [M38](#M38), [M53](#M53). Existing theorem premises and gap remain. |
| system_soundness | Every jointly well-formed coupled thread/dependency execution is version-consistent. | `Replacement.system_soundness`; `formal/Core/System.lean:51` | `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (partial counterparts) | none for the full coupled native registry theorem; counterpart: runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM test, not rerun here) | SA1, SA7: dependency-wide captured-resolution, active leases and ordered withdrawal still need an implementation bridge.  Code/test path status: [M18](#M18), [M38](#M38), [M53](#M53). Existing theorem premises and gap remain. |

### Gaps for soundness, scopes, resources and admission

- **SA1: concrete admission/history.** Logical patch keys, complete operation
  footprints, resident providers and actual native events require a common
  source/runtime relation. Entry locking, expected-target comparisons, frame
  scans and code references are concrete mechanisms, not that complete proof.
  Address aliases and every escaped/queued reference must be accounted for.
  The core preserves original interleaving; it does not serialize all memory
  steps or make weak-memory/source/compiler/JIT facts follow automatically.
- **SA2: static visibility and authority.** Regions classifies addresses as
  private to a scope or declared shared. Scope selection, a BTF pointer type
  and even source field authority do not alone prove this classification or
  every read/write footprint. Current verifier type-authority fallback is
  broader than an exact field permission. Concrete supported source effects
  need an appropriate original authority/address/visibility interpretation.
  Scope trace projection intentionally retains only that scope's labels;
  shared writes remain explicit environment transitions. Timing, termination
  and scheduler channels are not established by these observations.
- **SA3: resources.** The finite scalar checker is one memory-invariant
  counterpart. Durable storage, messages, queue ownership and their observations
  need separate sound behavior/certificate interfaces. A memory test cannot be
  treated as execution of an arbitrary ResourceSystem or a distributed protocol.
- **SA4: object policy.** The core fixes bindings of extant logical objects.
  `ebpfos_operations_reserve/resolve` captures selection and retains the resolved
  map, released by final-owner RCU cleanup. Concrete caller publication locking,
  every allocation/free path, reference transfer and identity reuse still need
  correspondence. New object lifetimes and newer inherited-rule/cache policies
  have separate extensions; they are not silently identified with this core.
- **SA5: live admission.** Resident loading, semantic contract admission and
  publishing a binding are distinct concrete phases. Full own/peer preservation
  and identity/independence obligations, scope membership and the current new
  invariant remain required; scalar interval admission covers only its stated
  part. Existing original-state implication does not read/scan live data or
  assume a future version's invariant held before its admission. Native loader
  bookkeeping outside the modeled program heap needs a separate frame/projection.
- **SA6: mathematical helpers and infinity.** Functional-map algebra, ghost
  thread/heap projection, relation inclusion and infinite native/history bridges
  have no separate runtime helper to test. Adding a model interpreter, observer
  or mock region map would not exercise an existing implementation or close the
  missing general bridge in fewer than 80 lines. Existing concrete counterparts
  are named where applicable. Infinite results are conditional model safety,
  not native fairness, scheduling, termination or wall-clock bounds.
- **SA7: coupled registry.** `ComponentPlan::loadOrder/read` constructs static
  dependency plans; `bpf_entry_link_update` privately prepares and checks expected
  entries/tables at publication. This does not establish that every captured
  callee/type dependency remains coherent or implement the model's complete
  active/unloading scoped lease registry and dependent-before-provider removal.
  Full System simulation therefore remains open; a new runtime identity gate
  or controller is not added to substitute for that missing implementation.

### Exact foundation declarations

All signatures below are in namespace `Replacement`; attributes and premises
are retained and proof bodies alone are omitted. The theorem inventory handles
annotated declarations as well as bare `theorem` lines.

`formal/Core/Soundness.lean`:

```lean
@[simp] theorem put_same {α β : Type} [DecidableEq α] (f : α → β) (k : α) (v : β) :
    put f k v k = v

@[simp] theorem put_other {α β : Type} [DecidableEq α] (f : α → β)
    (k a : α) (v : β) (h : a ≠ k) : put f k v a = f a

theorem patch_frame (patch : Patch) (b : Bindings) (k : Key)
    (untouched : ¬ touches patch k) : applyPatch patch b k = b k

theorem scope_isolation (tx : Transaction) (b : Bindings) (k : Key)
    (hs : Scoped tx) (different : k.scope ≠ tx.scope) :
    applyPatch tx.writes b k = b k

theorem preservation {body : Body} {s u : State} {a : Option Event}
    (wf : WellFormed s) (step : AdmissibleStep body s a u) : WellFormed u

theorem fixed_step {body : Body} {s u : State} {a : Option Event}
    (wf : WellFormed s) (step : AdmissibleStep body s a u) : Step body .fixed s a u

theorem live_step {body : Body} {s u : State} {a : Option Event}
    (step : AdmissibleStep body s a u) : Step body .live s a u

theorem execution_preservation {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) : WellFormed u

theorem core_simulation {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) :
    Execution (Step body .fixed) s tr u

theorem core_soundness {body : Body} {s u : State} {tr : List Event}
    (wf : WellFormed s) (run : Execution (AdmissibleStep body) s tr u) :
    VersionConsistent body s tr

theorem execution_weaken {S E : Type} {r q : S → Option E → S → Prop}
    (weaken : ∀ s a u, r s a u → q s a u) {s u tr}
    (run : Execution r s tr u) : Execution q s tr u

theorem static_soundness {body : Body} (checks : StaticConditions body)
    {s u : State} {tr : List Event} (wf : WellFormed s)
    (run : Execution (CheckedStep checks) s tr u) : VersionConsistent body s tr

theorem infinite_soundness {body : Body} {states : Nat → State}
    {labels : Nat → Option Event} (wf : WellFormed (states 0))
    (run : Run (AdmissibleStep body) states labels) :
    InfiniteVersionConsistent body states labels

theorem write_confinement {body : Body} (checks : StaticConditions body)
    {p e l a v r n} (run : body p e l (.write a v) r n) : checks.owns p e a

theorem active_code_resident {s : State} (wf : WellFormed s)
    {t o e p} (active : s.threads t = some o) (declared : e ∈ o.entries)
    (snapshot : o.snapshot ⟨o.scope, e⟩ = some p) : s.resident p

theorem object_binding_step {body : Body} {s u : State} {a : Option Event}
    (step : AdmissibleStep body s a u) (id e : Nat) :
    u.bindings ⟨.object id, e⟩ = s.bindings ⟨.object id, e⟩

theorem object_binding_execution {body : Body} {s u : State} {tr : List Event}
    (run : Execution (AdmissibleStep body) s tr u) (id e : Nat) :
    u.bindings ⟨.object id, e⟩ = s.bindings ⟨.object id, e⟩
```

`formal/Core/Separation.lean`:

```lean
theorem execute_projection (regions : Regions) (sc : Scope) (h : Heap)
    (c : Command) (access : Access regions sc c) :
    heapView regions sc (execute c h).1 = (execute c (heapView regions sc h)).1 ∧
    (execute c h).2 = (execute c (heapView regions sc h)).2

theorem local_noninterference (regions : Regions) (sc : Scope) (h k : Heap)
    (c : Command) (access : Access regions sc c)
    (same : heapView regions sc h = heapView regions sc k) :
    (execute c h).2 = (execute c k).2 ∧
    heapView regions sc (execute c h).1 = heapView regions sc (execute c k).1

@[simp] theorem select_put (sc : Scope) (threads : ThreadId → Option Operation)
    (t : ThreadId) (value : Option Operation) :
    (fun j => selectOperation sc (put threads t value j)) =
      put (fun j => selectOperation sc (threads j)) t (selectOperation sc value)

theorem scopeThreads_put (sc : Scope) (threads : ThreadId → Option Operation)
    (t : ThreadId) (value : Option Operation) :
    scopeThreads sc (put threads t value) = put (scopeThreads sc threads) t (selectOperation sc value)

theorem put_current {A B : Type} [DecidableEq A] (f : A → B) (a : A) (v : B)
    (same : f a = v) : put f a v = f

theorem invisible_write (regions : Regions) (sc : Scope) (h : Heap) (a v : Nat)
    (invisible : ¬ Visible regions sc a) :
    heapView regions sc (put h a v) = heapView regions sc h

theorem scope_step {body : Body} (cert : ScopeCertificate body) (sc : Scope)
    {s u : State} {a : Option Event} (wf : WellFormed s)
    (admitted : ScopeAdmitted cert s) (step : AdmissibleStep body s a u) :
    IsolatedStep body cert.regions sc (scopeView cert.regions sc s) (scopeLabel sc a)
      (scopeView cert.regions sc u)

theorem per_scope_refinement {body : Body} (cert : ScopeCertificate body) (sc : Scope)
    {s u : State} {trace : List Event} (wf : WellFormed s)
    (run : Execution (SeparatedStep cert) s trace u) :
    Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u)
```

`formal/Core/Resources.lean`:

```lean
theorem resource_step_preserves {Resource Observation : Type}
    (system : ResourceSystem Resource Observation) (certificates : ResourceLocalCertificates system)
    {s u : Resource} {event : Option Observation} (initial : ResourceAccepted system s)
    (step : ResourceStep system s event u) : ResourceAccepted system u

theorem resource_composition {Resource Observation : Type}
    (system : ResourceSystem Resource Observation) (certificates : ResourceLocalCertificates system)
    {s u : Resource} {trace : List Observation} (initial : ResourceAccepted system s)
    (run : Execution (ResourceStep system) s trace u) : ResourceAccepted system u

theorem memory_resource_certificates {body : Body} {members : Provider → Prop}
    {invariants : RepresentationInvariants} (certificates : LocalCertificates body invariants members) :
    ResourceLocalCertificates (memoryResource body members invariants)
```

`formal/Core/Admission.lean`:

```lean
theorem admission_actual_step {body : Body} {cert : ScopeCertificate body} {invariants : RepresentationInvariants}
    {s u : AdmissionState} {event : Option Event} (step : AdmissionStep cert invariants s event u) :
    AdmissibleStep body s.machine event u.machine

theorem admission_preservation {body : Body} {cert : ScopeCertificate body} {invariants : RepresentationInvariants}
    {s u : AdmissionState} {event : Option Event} (wf : AdmissionWellFormed cert invariants s)
    (step : AdmissionStep cert invariants s event u) : AdmissionWellFormed cert invariants u

theorem admission_composition {body : Body} (cert : ScopeCertificate body) (invariants : RepresentationInvariants)
    {s u : AdmissionState} {trace : List Event} (wf : AdmissionWellFormed cert invariants s)
    (run : Execution (AdmissionStep cert invariants) s trace u) :
    AdmissionWellFormed cert invariants u ∧
    Execution (Step body .fixed) s.machine trace u.machine ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s.machine)
      (trace.filter (fun e => eventScope e == sc)) (scopeView cert.regions sc u.machine)

theorem infinite_admission_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (states : Nat → AdmissionState) (labels : Nat → Option Event)
    (initial : AdmissionWellFormed cert invariants (states 0))
    (run : Run (AdmissionStep cert invariants) states labels) :
    (∀ n, AdmissionWellFormed cert invariants (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).machine) labels ∧
    ∀ sc, Run (IsolatedStep body cert.regions sc)
      (fun n => scopeView cert.regions sc (states n).machine) (fun n => scopeLabel sc (labels n))
```

`formal/Core/System.lean`:

```lean
theorem system_simulation {body : Body} {s u : SystemState} {tr : List Event}
    (wf : SystemWellFormed s) (run : Execution (SystemStep body) s tr u) :
    Execution (Step body .fixed) s.machine tr u.machine ∧ SystemWellFormed u

theorem system_soundness {body : Body} {s u : SystemState} {tr : List Event}
    (wf : SystemWellFormed s) (run : Execution (SystemStep body) s tr u) :
    VersionConsistent body s.machine tr
```

### Validation of the foundation increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_byte_words.py runtime/tests/test_state_contract.py runtime/tests/test_kernel_rule_kvm.py::test_cgroup_scopes_preserve_binding_conflicts_and_bound_constant_rules`:
  **3 passed**. The selected rule test is a host C extraction control despite
  its file name; no guest was launched. The other controls exercise original
  field byte effects and source/BTF scalar state admission.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 34 theorem declarations, including the three annotated simp helpers,
  have exactly one row and their complete exact statements.

Only the mapping changed. Existing concrete tests already exercise the named
counterparts; no substitute interpreter or new runtime mechanism is added for
proof-only projections or missing native/registry bridges. Existing KVM paths
remain references, with no new KVM result or M7 completion claimed here.

## F1: dependency lifecycles and staged switch composition

This section inventories every theorem in `Core/Lifecycle.lean`,
`Core/Linearization.lean`, `Core/Staged.lean` and `Core/CertifiedStaged.lean`,
all under `Replacement`. The registry describes preparing/active/unloading
leases and captured scoped dependencies. The switch machine exposes invocation
and response while private preparation stutters. The joined staged system
shares one binding table with both operations and dependency lifecycles.

`entry_prepare` builds private candidate generations. `bpf_entry_link_update`
checks expected programs/tables under `entry_lock` and publishes through the
entry/table transaction. These are narrower concrete counterparts than a
complete scoped dependency-lease registry or a general native linearizability
proof. The new host test compiles the actual `entry_switch` source body with
only its generation lookup and patch backend stubbed. It checks success,
stale predecessor refusal, a same-generation no-op, failure without active-state
advance, invalid targets and refusal of an already poisoned set. It executes
no native text patch and asserts no patch atomicity or quiescence theorem.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| registry_put | Updating one lease preserves registry well-formedness when that replacement lease is ready whenever not preparing. | `Replacement.registry_put`; `formal/Core/Lifecycle.lean:79` | none for a native general registry; private-state counterpart: `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare` | none | DS1, DS6: logical lease-map mutation is not implemented by a generic registry update API.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| registry_preservation | Every admitted registry lifecycle step preserves readiness of active/unloading leases. | `Replacement.registry_preservation`; `formal/Core/Lifecycle.lean:89` | none for the complete scoped registry; counterparts: `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) (expected-target checks only) | DS1: source planning and expected targets do not establish all active/unloading dependency leases.  Code/test path status: [M18](#M18), [M41](#M41), [M53](#M53). Existing theorem premises and gap remain. |
| begin_ordering | Beginning preparation captures its exact scope/dependency view and all declared dependencies are provided. | `Replacement.begin_ordering`; `formal/Core/Lifecycle.lean:124` | `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read`; `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM fixture, not rerun here) (load/bind counterpart) | DS1: source import completeness, every native dependency and its captured scoped resolution remain required.  Code/test path status: [M18](#M18), [M38](#M38), [M53](#M53). Existing theorem premises and gap remain. |
| withdrawal_ordering | A withdrawn provider key cannot remain a dependency of any active or unloading consumer. | `Replacement.withdrawal_ordering`; `formal/Core/Lifecycle.lean:134` | `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work`; `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read` (partial ownership/order counterparts) | none for full dependent-before-provider withdrawal; counterpart: runtime/tests/test_entry_link_kvm.py::test_shared_cold_text_ownership (host source-extraction control) | DS1, DS4: retaining a program or reserving text is not the complete scoped callee/type lease graph.  Code/test path status: [M18](#M18), [M38](#M38), [M53](#M53). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_shared_cold_text_ownership`; historical result is not current coverage. |
| view_fixed_step | A continuing lease keeps the same scope, dependency list and captured view across one registry step. | `Replacement.view_fixed_step`; `formal/Core/Lifecycle.lean:149` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) (private immutable-preparation counterparts) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) (finite stale-target controls) | DS1, DS2: no complete native lease ViewIdentity relation is exported.  Code/test path status: [M18](#M18), [M41](#M41). Existing theorem premises and gap remain. |
| resolution_coherence | A history in which the tracked lease never disappears preserves that installation's scope/dependencies/view. | `Replacement.resolution_coherence`; `formal/Core/Lifecycle.lean:195` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) (expected programs/tables only) | DS1, DS2: per-call private state is not proof that all captured native dependencies stay represented/coherent through an episode.  Code/test path status: [M18](#M18), [M41](#M41). Existing theorem premises and gap remain. |
| stale_cannot_activate | A lease with a stale captured dependency view cannot activate. | `Replacement.stale_cannot_activate`; `formal/Core/Lifecycle.lean:211` | `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) (stale_programs/stale_tables controls); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (actual helper, patch backend stubbed) | DS2: expected entry/table or generation checks cover narrower snapshots than arbitrary callee/type dependency resolution.  Code/test path status: [M18](#M18), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| stale_cannot_iterate | A stale captured dependency view cannot take another modeled preparation iteration. | `Replacement.stale_cannot_iterate`; `formal/Core/Lifecycle.lean:221` | none for general per-edit lease coherence; publication counterpart: `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | none | DS2: current expected-target validation happens under the publication lock, not before every private preparation edit; a refinement must account for that distinction.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| prepared_abort_exact | Aborting a private preparing lease leaves bindings and all other lease entries unchanged. | `Replacement.prepared_abort_exact`; `formal/Core/Lifecycle.lean:238` | `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) (prepublication cleanup at 890-899); `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare` | runtime/tests/test_entry_link_kvm.py::test_shared_cold_text_ownership (host source-extraction control) (reservation cleanup counterpart); runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) | DS2, DS3: applies to private cleanup before effects are published, not arbitrary failed inverse/poisoned publication.  Code/test path status: [M18](#M18), [M38](#M38), [M41](#M41). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_shared_cold_text_ownership`; historical result is not current coverage. |
| map_request_put | Projecting the request map to atomic requests commutes with updating one request. | `Replacement.map_request_put`; `formal/Core/Linearization.lean:74` | none; ghost request-map projection | none | DS6: no executing request-map projection helper or identity gate is needed.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| switch_simulation | Each staged invoke/prepare/commit/abort/respond step projects to the same atomic-specification observation, with preparation stuttering. | `Replacement.switch_simulation`; `formal/Core/Linearization.lean:80` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (actual helper, patch backend stubbed); runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) | DS3: the host control stubs entry_apply; native text/table atomicity, failure/poison outcomes and full request-phase mapping remain open.  Code/test path status: [M18](#M18), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| switch_linearizability | Finite staged switch histories refine atomic histories with unchanged invocation/response order and only private preparation stutters. | `Replacement.switch_linearizability`; `formal/Core/Linearization.lean:106` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM fixture, not rerun here) | DS3: the model commit is atomic; no general text-patching/weak-memory/ordinary-operation implementation proof follows from this theorem.  Code/test path status: [M18](#M18), [M38](#M38), [M41](#M41). Existing theorem premises and gap remain. |
| commit_at_most_once | A request already marked successful cannot still have a pending outcome in that same episode. | `Replacement.commit_at_most_once`; `formal/Core/Linearization.lean:113` | `kernel/kernel/ebpfos/function_entries.c:285`, `entry_switch` (active-generation counterpart) | tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (actual helper, patch backend stubbed) | DS3: the test checks stale predecessor/no-op/error behavior; model request outcome/identifier correspondence is separate, and later requests may reuse an identifier.  Code/test path status: [M18](#M18), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| reference_stutter | An empty global patch gives a silent fixed-reference self-step. | `Replacement.reference_stutter`; `formal/Core/Staged.lean:33` | none; mathematical empty-patch witness | none | DS6: this does not prescribe an extra native empty transaction or call-path action.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| admissible_stutter | An initially well-formed core state has a silent admissible self-step using an empty patch. | `Replacement.admissible_stutter`; `formal/Core/Staged.lean:36` | none; mathematical empty-patch witness | none | DS6: no native nop publisher or controller is added.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| system_admissible_projection | Each jointly well-formed thread/registry system step projects to an admissible machine step, with pure lifecycle work stuttering. | `Replacement.system_admissible_projection`; `formal/Core/Staged.lean:42` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861); `tools/componentizer/component_link/link.cpp:369`, `ComponentPlan::loadOrder`, and `:402`, `ComponentPlan::read` (partial counterparts) | none for the complete native coupled-registry projection; counterpart: runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (existing KVM fixture, not rerun here) | DS1, DS5: modeled machine/registry equality still needs a shared concrete state relation.  Code/test path status: [M18](#M18), [M38](#M38), [M53](#M53). Existing theorem premises and gap remain. |
| staged_step_projections | One initially well-formed joined operation/switch step projects to an admissible operation step and atomic switch step, preserving joint well-formedness. | `Replacement.staged_step_projections`; `formal/Core/Staged.lean:50` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (actual helper, patch backend stubbed) | DS1, DS3, DS5: both projections must come from the same actual binding store and compatible native failure model.  Code/test path status: [M18](#M18), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| staged_running_guarantees | Finite joined histories yield fixed-operation execution, atomic switch history and final thread/registry well-formedness. | `Replacement.staged_running_guarantees`; `formal/Core/Staged.lean:71` | `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861); `kernel/kernel/ebpfos/function_entries.c:341`, `entry_quiescent`, and `:371`, `entry_retire_work` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) | DS1, DS3, DS5: separate native publication tests are not the full coupled operation/lease/request history proof.  Code/test path status: [M18](#M18), [M41](#M41). Existing theorem premises and gap remain. |
| staged_certified_execution | A certified staged history projects to a certified running-operation history with the same filtered operation events. | `Replacement.staged_certified_execution`; `formal/Core/CertifiedStaged.lean:13` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_state_contract.py::test_derived_state_admission; runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) (individual counterparts) | DS5: scope, membership, complete effects and native event/state evidence remain hypotheses of one joined run.  Code/test path status: [M18](#M18), [M28](#M28), [M29](#M29), [M41](#M41), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| local_staged_composition | Full local certificates combine atomic switching, fixed-operation consistency, all representations, joint well-formedness and per-scope traces. | `Replacement.local_staged_composition`; `formal/Core/CertifiedStaged.lean:33` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer`; `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` (expected programs/tables at 858-861) | runtime/tests/test_state_contract.py::test_derived_state_admission; tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence; runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (existing KVM fixture, not rerun here) | DS1, DS3, DS5: scalar state admission does not supply full pair effects or a complete native lease/operation/switch simulation.  Code/test path status: [M18](#M18), [M28](#M28), [M29](#M29), [M41](#M41), [M44](#M44), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| infinite_local_staged_composition | An infinite certified joined stream retains atomic switch history, fixed-operation consistency, all current representations and each scope's run. | `Replacement.infinite_local_staged_composition`; `formal/Core/CertifiedStaged.lean:58` | none for the complete infinite native joined bridge; finite counterparts: `kernel/kernel/ebpfos/function_entries.c:240`, `entry_tables_apply`, and `:285`, `entry_switch`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer` | none | DS1, DS3, DS5, DS6: finite tests do not supply the infinite native correspondence or any liveness/scheduler bound.  Code/test path status: [M18](#M18), [M28](#M28), [M29](#M29). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |

### Gaps for dependency lifecycles and staged switches

- **DS1: complete leases and withdrawal.** Dependency SCC/load-order planning,
  held program/map/module references and physical text ownership are present.
  They do not yet establish the full scoped registry over every captured callee
  and type dependency, active/unloading consumers and dependent-before-provider
  withdrawal. Registry preservation and the shared System relation remain
  concrete instance obligations, as recorded in SA7.
- **DS2: preparation coherence and private abort.** Expected programs/tables
  are checked at publication under `entry_lock` (function_entries.c 847-861).
  This is not a general `LeaseReady` check before every private edit. A native
  refinement must account for stale private work, all captured dependencies,
  episode identity and cleanup without claiming these checks already exist.
  `prepared_abort_exact` covers a private journal that has not published data
  or bindings. Applied effects and inverse failures require different results.
- **DS3: actual publication and failures.** Model commit is one atomic binding
  update between invocation/response. Actual text/table publication, original
  operations and native weak memory need their own refinement. Private cleanup,
  successful rollback and poison are distinct: real error paths can retain all
  possible targets when a failed inverse poisons the set. Such a path cannot
  be silently represented as a model abort that changed no visible binding.
  The short host test uses the actual generation-state helper but stubs the
  patch backend; it proves neither patch success nor native atomicity. Model
  request identifiers/outcome fields still need a per-episode native relation.
- **DS4: ownership versus dependency semantics.** The existing host text-owner
  control exercises actual extracted kprobe/ftrace reservation functions with
  shim synchronization. Shared readers can coexist while patch ownership is
  exclusive. This protects concrete text use; it is not a complete abstract
  callee/type dependency lease or a native scheduling/concurrency proof.
- **DS5: one certified running history.** Operations, leases and switches must
  refine one shared binding state; local own/peer effects, scope admission and
  current representation evidence must describe that same execution. Separate
  scalar and transaction tests do not create this bridge. LC2's distinction
  between state preservation and effect independence still applies.
- **DS6: ghost maps, stutters and infinity.** Map projection and empty-patch
  witnesses are mathematical proof steps, not instructions to add native
  wrappers, identity checks, runtime observers or extra publications. Missing
  full-registry/infinite execution interfaces cannot be meaningfully exercised
  by a new sub-80-line surrogate model. Existing concrete counterparts are
  named instead; infinite safety supplies no fairness or wall-clock guarantee.

### Exact lifecycle and staged-switch declarations

Each signature is in namespace `Replacement`. All premises and record
expressions are retained; proof bodies alone are omitted.

`formal/Core/Lifecycle.lean`:

```lean
theorem registry_put (r : Registry) (i : Nat) (next : Option Lease)
    (wf : RegistryWellFormed r)
    (valid : ∀ l, next = some l → l.phase ≠ .preparing → LeaseReady l r.bindings) :
    RegistryWellFormed { r with leases := put r.leases i next }

theorem registry_preservation {r u : Registry} {a : Option LinkEvent}
    (wf : RegistryWellFormed r) (step : RegistryStep r a u) : RegistryWellFormed u

theorem begin_ordering {r u : Registry} {i : Nat}
    (step : RegistryStep r (some (.begin i)) u) :
    ∃ l, u.leases i = some l ∧ l.phase = .preparing ∧ l.view = r.bindings ∧
      ∀ e ∈ l.dependencies, r.bindings ⟨l.scope, e⟩ ≠ none

theorem withdrawal_ordering (r : Registry) (patch : Patch)
    (wf : RegistryWellFormed r) (ordered : DependentsGone r patch)
    (key : Key) (withdrawn : applyPatch patch r.bindings key = none) :
    ∀ i l, r.leases i = some l → l.phase ≠ .preparing →
      ∀ e ∈ l.dependencies, key ≠ ⟨l.scope, e⟩

theorem view_fixed_step {r u : Registry} {a : Option LinkEvent}
    (step : RegistryStep r a u) (i : Nat) (before after : Lease)
    (hb : r.leases i = some before) (ha : u.leases i = some after) :
    ViewIdentity before = ViewIdentity after

theorem resolution_coherence {r u : Registry} {tr : List LinkEvent} (i : Nat)
    (run : Execution (Continuing i) r tr u) (before : Lease)
    (found : r.leases i = some before) :
    ∃ after, u.leases i = some after ∧ ViewIdentity before = ViewIdentity after

theorem stale_cannot_activate {r u : Registry} {i : Nat} {l : Lease}
    (found : r.leases i = some l) (stale : ¬ LeaseReady l r.bindings) :
    ¬ RegistryStep r (some (.activate i)) u

theorem stale_cannot_iterate {r u : Registry} {i : Nat} {l : Lease}
    (found : r.leases i = some l) (stale : ¬ LeaseReady l r.bindings) :
    ¬ RegistryStep r (some (.iterate i)) u

theorem prepared_abort_exact {r u : Registry} {i : Nat}
    (step : RegistryStep r (some (.abort i)) u) :
    u.bindings = r.bindings ∧ ∀ j, j ≠ i → u.leases j = r.leases j
```

`formal/Core/Linearization.lean`:

```lean
theorem map_request_put (requests : Nat → Option SwitchRequest) (id : Nat) (r : Option SwitchRequest) :
    (fun i => (put requests id r i).map atomicRequest) =
      put (fun i => (requests i).map atomicRequest) id (r.map atomicRequest)

theorem switch_simulation {s u : SwitchMachine} {a : Option SwitchObservation}
    (step : SwitchStep s a u) : AtomicStep (atomicView s) a (atomicView u)

theorem switch_linearizability {s u : SwitchMachine} {trace : List SwitchObservation}
    (run : Execution SwitchStep s trace u) : Execution AtomicStep (atomicView s) trace (atomicView u)

theorem commit_at_most_once (s : SwitchMachine) (id : Nat) (r : SwitchRequest)
    (found : s.requests id = some r) (success : r.outcome = some true)
    :
    ¬ (∃ r', s.requests id = some r' ∧ r'.outcome = none)
```

`formal/Core/Staged.lean`:

```lean
theorem reference_stutter (body : Body) (s : State) : Step body .fixed s none s

theorem admissible_stutter (body : Body) (s : State) (wf : WellFormed s) :
    AdmissibleStep body s none s

theorem system_admissible_projection {body : Body} {s u : SystemState} {a : Option Event}
    (wf : SystemWellFormed s) (step : SystemStep body s a u) :
    AdmissibleStep body s.machine a u.machine

theorem staged_step_projections {body : Body} {s u : StagedSystem} {a : Option RunningObservation}
    (wf : SystemWellFormed s.system) (step : StagedStep body s a u) :
    AdmissibleStep body s.system.machine (a.bind operationObservation) u.system.machine ∧
    AtomicStep (atomicView s.switches) (a.bind switchObservation) (atomicView u.switches) ∧
    SystemWellFormed u.system

theorem staged_running_guarantees {body : Body} {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (run : Execution (StagedStep body) s trace u) :
    Execution (Step body .fixed) s.system.machine (trace.filterMap operationObservation) u.system.machine ∧
    Execution AtomicStep (atomicView s.switches) (trace.filterMap switchObservation) (atomicView u.switches) ∧
    SystemWellFormed u.system
```

`formal/Core/CertifiedStaged.lean`:

```lean
theorem staged_certified_execution {body : Body} (cert : ScopeCertificate body) (env : Envelope)
    {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (run : Execution (CertifiedStagedStep cert env) s trace u) :
    Execution (CertifiedRunningStep cert env) s.system.machine
      (trace.filterMap operationObservation) u.system.machine

theorem local_staged_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    {s u : StagedSystem} {trace : List RunningObservation}
    (wf : SystemWellFormed s.system) (valid : allRepresentations members invariants s.system.machine.heap)
    (run : Execution (CertifiedStagedStep cert (representationEnvelope members invariants)) s trace u) :
    Execution AtomicStep (atomicView s.switches) (trace.filterMap switchObservation) (atomicView u.switches) ∧
    VersionConsistent body s.system.machine (trace.filterMap operationObservation) ∧
    allRepresentations members invariants u.system.machine.heap ∧ SystemWellFormed u.system ∧
    ∀ sc, Execution (IsolatedStep body cert.regions sc) (scopeView cert.regions sc s.system.machine)
      ((trace.filterMap operationObservation).filter (fun e => eventScope e == sc))
      (scopeView cert.regions sc u.system.machine)

theorem infinite_local_staged_composition {body : Body} (cert : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (certificates : LocalCertificates body invariants members)
    (states : Nat → StagedSystem) (labels : Nat → Option RunningObservation)
    (wf : SystemWellFormed (states 0).system)
    (valid : allRepresentations members invariants (states 0).system.machine.heap)
    (run : Run (CertifiedStagedStep cert (representationEnvelope members invariants)) states labels) :
    Run AtomicStep (fun n => atomicView (states n).switches) (fun n => (labels n).bind switchObservation) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.machine)
      (fun n => (labels n).bind operationObservation) ∧
    (∀ n, allRepresentations members invariants (states n).system.machine.heap) ∧
    ∀ sc, Run (IsolatedStep body cert.regions sc)
      (fun n => scopeView cert.regions sc (states n).system.machine)
      (fun n => scopeLabel sc ((labels n).bind operationObservation))
```

### Validation of the lifecycle/staged increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_entry_switch_state.py runtime/tests/test_entry_link_kvm.py::test_shared_cold_text_ownership tests/test_local_contract_boundaries.py`:
  **3 passed**. The new 41-line test exercises the actual generation-state
  helper with a stub patch backend. The two existing controls check extracted
  cold text ownership and the scalar-safety/noncommutation boundary. All are
  host tests; the selected test in the `_kvm.py` file launches no guest.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 21 declarations have exactly one row and their complete signatures,
  including record-update expressions inside theorem statements.

Only the mapping and the new focused host test changed. Existing KVM paths
remain test references, with no new guest result, actual patch-atomicity claim
or M7 closure inferred from this increment.

## F1: object lifetimes and coupled dependency leases

This section exhausts `Core/Objects.lean` and `Core/ObjectSystem.lean`.
Names below are in `Replacement.Objects`. The modeled descriptor/reference
maps describe existing native ownership; they are not new per-call tables or
counters. `ordinary_object_frame` applies to the calculus's ordinary step,
which excludes rebinding a live object's methods.

The existing `runtime/tests/object_factory_check.c` controller exercises two
method generations, factory return, `dup`, version-handle close and detach.
No current pytest runner referencing this controller was identified. It is
listed as an existing test source, without a new execution claim. The separate
operations-entry KVM test checks immutable tables/prototypes and a held frame;
it is not a proof of arbitrary object-layout migration.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| patch_at | Equal initial bindings at one key remain equal after the same patch. | `Replacement.Objects.patch_at`; `formal/Core/Objects.lean:36` | none; functional binding-update lemma | none | OL1: no product Patch interpreter or general patch-refinement certificate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| foreign_frame | An object-scoped patch leaves every other scope unchanged. | `Replacement.Objects.foreign_frame`; `formal/Core/Objects.lean:44` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL3: retained object table is local; arbitrary address/scope framing is unproved.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| quiet_object | No active users of an object imply quiescence for its scoped patch. | `Replacement.Objects.quiet_object`; `formal/Core/Objects.lean:51` | none; static lifetime implication | none | OL2: creation derives freshness; this is not a new allocation-time stack scan.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| publication_preserves | Quiescent publication with resident targets preserves machine well-formedness. | `Replacement.Objects.publication_preserves`; `formal/Core/Objects.lean:59` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL2: native initialization and publication synchronization are explicit contracts.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| ordinary_object_frame | An ordinary admissible machine step cannot change any object binding. | `Replacement.Objects.ordinary_object_frame`; `formal/Core/Objects.lean:104` | `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/operations.c:545`, `bpf_operations_global_publish` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL3: factory switches leave retained tables; the model excludes live-object rebinds.  Code/test path status: [M21](#M21), [M23](#M23), [M33](#M33). Existing theorem premises and gap remain. |
| inverse_scoped | The inverse of an object-scoped patch is scoped to the same object. | `Replacement.Objects.inverse_scoped`; `formal/Core/Objects.lean:112` | none; functional inverse-patch lemma | none | OL1: logical removal is not an entry transaction run at object free.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| remove_empty | Removing a coherent descriptor clears all bindings for that object. | `Replacement.Objects.remove_empty`; `formal/Core/Objects.lean:118` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | none | OL4: native free drops ownership; no live logical-key map is cleared by an inverse patch.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| remove_resident | Every binding remaining after object removal still targets resident code. | `Replacement.Objects.remove_resident`; `formal/Core/Objects.lean:128` | `kernel/kernel/ebpfos/operations.c:360`, `operations_release`, and `:372`, `operations_free` | tests/test_operations_retirement.py::test_operations_wait_for_stack_drain (controlled stack backend) | OL4: host control checks release decisions, not complete binding/stack correspondence.  Code/test path status: [M21](#M21), [M52](#M52). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_wait_for_stack_drain`; historical result is not current coverage. |
| preservation | Every allowed lifetime step preserves machine, descriptor and reference well-formedness. | `Replacement.Objects.preservation`; `formal/Core/Objects.lean:139` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL2, OL4: native allocation, borrow, publication and retirement bridge remains assumed.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| fixed_step | Every well-formed object-world step projects to a fixed-configuration machine step. | `Replacement.Objects.fixed_step`; `formal/Core/Objects.lean:216` | none; semantic projection over object lifetimes | none | OL1: no whole native execution-to-Step bridge.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| simulation | A finite lifetime trace preserves well-formedness and simulates fixed configurations. | `Replacement.Objects.simulation`; `formal/Core/Objects.lean:229` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1: finite controller illustration does not certify arbitrary native histories.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| version_consistency | Every finite well-formed object lifetime trace is version consistent. | `Replacement.Objects.version_consistency`; `formal/Core/Objects.lean:238` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL2: every native call/borrow must correspond to the modeled operation boundary.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| descriptor_fixed | A descriptor live before and after one step is unchanged. | `Replacement.Objects.descriptor_fixed`; `formal/Core/Objects.lean:243` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL3: holds for the modeled retained-table lifetime; destruction/reuse is a fresh identity.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| descriptor_history | A descriptor survives unchanged across steps that keep that object live. | `Replacement.Objects.descriptor_history`; `formal/Core/Objects.lean:262` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL3: same-layout kernel example; arbitrary lifetime and address-reuse correspondence open.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| method_resident | A live descriptor method has resident provider code. | `Replacement.Objects.method_resident`; `formal/Core/Objects.lean:275` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL4: operations maps retain programs; complete escaping pointer inventory is assumed.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| retained_reference | A held reference can be copied to a fresh reference without changing descriptors. | `Replacement.Objects.retained_reference`; `formal/Core/Objects.lean:281` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL2: bpf map references retain code; Linux object reference transfer is a separate native contract.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| reference_keeps_object | An existing reference prevents removal in the next lifetime step. | `Replacement.Objects.reference_keeps_object`; `formal/Core/Objects.lean:289` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL2: test duplicates a file reference; no generic reference-map/native ownership proof.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| call_has_owner | An object begin event requires a held reference and live descriptor. | `Replacement.Objects.call_has_owner`; `formal/Core/Objects.lean:309` | none; EntryReference premise of the native borrow contract | none | OL2: no generic lifetime checker exports EntryReference; a stub would assume the claim.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| invariant_step | A covered body preserves the accepted heap invariant across any lifetime step. | `Replacement.Objects.invariant_step`; `formal/Core/Objects.lean:324` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer` | runtime/tests/test_state_contract.py::test_derived_state_admission (restricted scalar contract) | OL5: scalar intervals only; initialization and destruction bookkeeping are abstracted.  Code/test path status: [M29](#M29), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| scope_step | A lifetime step projects to the chosen isolated scope step. | `Replacement.Objects.scope_step`; `formal/Core/Objects.lean:335` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL3, OL5: general region/heap projection and full source effects are not extracted.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| scoped_history | A certified lifetime trace projects to its filtered isolated-scope trace. | `Replacement.Objects.scoped_history`; `formal/Core/Objects.lean:348` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL5: controller observations do not establish all scoped histories.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| accepted_history | A covered certified lifetime trace preserves its accepted heap invariant. | `Replacement.Objects.accepted_history`; `formal/Core/Objects.lean:363` | `runtime/link/state_contract.c:44`, `rt_state_compatible`, and `:65`, `rt_state_admit_peer` | runtime/tests/test_state_contract.py::test_derived_state_admission (restricted scalar contract) | OL5: no universal byte-heap invariant or LocalCertificates exporter.  Code/test path status: [M29](#M29), [M44](#M44). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain. |
| running_system | Local certificates give finite lifetime consistency, all representations and isolated scope histories. | `Replacement.Objects.running_system`; `formal/Core/Objects.lean:373` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL2, OL5: all local effects, borrow and scope premises remain conditional.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| active_keeps_descriptor | An in-flight object operation prevents descriptor removal even without external references. | `Replacement.Objects.active_keeps_descriptor`; `formal/Core/Objects.lean:392` | `kernel/kernel/ebpfos/operations.c:360`, `operations_release`, and `:372`, `operations_free` | tests/test_operations_retirement.py::test_operations_wait_for_stack_drain (controlled stack backend) | OL2, OL4: the helper defers code/table free; native borrow and stack completeness are not proved.  Code/test path status: [M21](#M21), [M52](#M52). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_wait_for_stack_drain`; historical result is not current coverage. |
| action_binding | An admissible action uses the provider currently bound at its scoped entry. | `Replacement.Objects.action_binding`; `formal/Core/Objects.lean:407` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1: action semantics assume the actual stored-table call corresponds to this entry.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| selected_method | An object action selects its live descriptor method, independently of caller view. | `Replacement.Objects.selected_method`; `formal/Core/Objects.lean:415` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL3: resolve runs at installation; later direct calls must use the retained pointer.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| removal_available | With no references or callers, removal is available, clears methods and keeps current heap. | `Replacement.Objects.removal_available`; `formal/Core/Objects.lean:425` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | tests/test_operations_retirement.py::test_operations_wait_for_stack_drain (controlled stack backend) | OL4: release is delayed/RCU; deallocation writes allocator metadata outside modeled current data.  Code/test path status: [M21](#M21), [M52](#M52). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_wait_for_stack_drain`; historical result is not current coverage. |
| infinite_running_system | Every certified infinite lifetime run preserves configurations, representations and scope runs. | `Replacement.Objects.infinite_running_system`; `formal/Core/Objects.lean:440` | none; infinite-run lifting of the certified lifetime calculus | none | OL1, OL5: no infinite native-history bridge; finite stress cannot establish this result.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| object_prevents_retirement | A live method binding makes its provider non-unreferenced. | `Replacement.Objects.object_prevents_retirement`; `formal/Core/Objects.lean:470` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL4: map/code retention implements the intent; all escaped native pointers must be included.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| fresh_has_no_users | CallsLive plus absent descriptor imply no active users of that identity. | `Replacement.Objects.fresh_has_no_users`; `formal/Core/Objects.lean:486` | none; static implication from the existing allocator/borrow contract | none | OL2: no scan is required or added; native freshness/ABA correctness remains assumed.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| machine_calls_preserved | An ordinary step preserves live-call ownership given valid references and entry borrow. | `Replacement.Objects.machine_calls_preserved`; `formal/Core/Objects.lean:493` | none; native ownership premise, not a product dynamic check | none | OL2: no source/verifier proof covers arbitrary allocation, borrow and free paths.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| calls_preserved | Every lifetime step preserves CallsLive from a well-formed CallsLive state. | `Replacement.Objects.calls_preserved`; `formal/Core/Objects.lean:524` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL2: finite file reference transfer does not prove all active borrows.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| lifetime_history | A finite lifetime history preserves well-formedness and CallsLive. | `Replacement.Objects.lifetime_history`; `formal/Core/Objects.lean:543` | `kernel/kernel/ebpfos/operations.c:591`, `ebpfos_operations_get`, `:594`, `ebpfos_operations_put`, and `:669`, `operations_owner_rcu` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL1, OL2: no whole native lifetime execution refinement.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| creation_available | A fresh identity/reference with scoped resident methods has an available safe creation step. | `Replacement.Objects.creation_available`; `formal/Core/Objects.lean:551` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL2: allocator freshness and initialized storage required; no byte allocator correctness proof.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| layouts_preserved | Checking only fresh descriptors preserves method-layout validity in one typed step. | `Replacement.Objects.layouts_preserved`; `formal/Core/Objects.lean:580` | `kernel/kernel/ebpfos/operations.c:254`, `bpf_operations_update`; `kernel/kernel/ebpfos/function_contract.h:245`, `cell_callable` | runtime/tests/test_operations_entry_kvm.py::test_operations_entry_transactions (KVM) | OL6: BTF/prototype checks are partial evidence, not arbitrary object-layout Fits.  Code/test path status: [M17](#M17), [M21](#M21), [M42](#M42). Existing theorem premises and gap remain. |
| layouts_history | Typed lifetime histories preserve every live descriptor method-layout match. | `Replacement.Objects.layouts_history`; `formal/Core/Objects.lean:590` | `kernel/kernel/ebpfos/operations.c:254`, `bpf_operations_update`; `kernel/kernel/ebpfos/function_contract.h:245`, `cell_callable` | runtime/tests/test_operations_entry_kvm.py::test_operations_entry_transactions (KVM) | OL6: kernel controller changes methods at one layout; arbitrary differing layouts open.  Code/test path status: [M17](#M17), [M21](#M21), [M42](#M42). Existing theorem premises and gap remain. |
| method_layout_after_history | A selected method after any typed history expects exactly the retained object layout. | `Replacement.Objects.method_layout_after_history`; `formal/Core/Objects.lean:598` | `kernel/kernel/ebpfos/operations.c:254`, `bpf_operations_update`; `kernel/kernel/ebpfos/function_contract.h:245`, `cell_callable` | runtime/tests/test_operations_entry_kvm.py::test_operations_entry_transactions (KVM) | OL3, OL6: compiled field offsets, owned-storage extent and lifetime must match the retained layout.  Code/test path status: [M17](#M17), [M21](#M21), [M42](#M42). Existing theorem premises and gap remain. |
| system_preservation | A coupled object/lease step preserves both world and registry well-formedness. | `Replacement.Objects.system_preservation`; `formal/Core/ObjectSystem.lean:22` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL7: one semantic table couples both models; no complete native dependency registry bridge.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| stutter | A well-formed world admits a silent step leaving it unchanged. | `Replacement.Objects.stutter`; `formal/Core/ObjectSystem.lean:32` | none; ghost erasure helper | none | OL1: proof stutter requires no product transaction or new runtime operation.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| system_world_step | Every coupled step projects to a world step; lease-only work stutters. | `Replacement.Objects.system_world_step`; `formal/Core/ObjectSystem.lean:37` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL7: native map leases are partial, not RegistryStep correspondence.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| system_simulation | A coupled finite history preserves well-formedness and projects to a world history. | `Replacement.Objects.system_simulation`; `formal/Core/ObjectSystem.lean:43` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL7: no shared native world/registry refinement to test under 80 lines without assumptions.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| object_system_soundness | A well-formed coupled lifetime/lease history is version consistent. | `Replacement.Objects.object_system_soundness`; `formal/Core/ObjectSystem.lean:54` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL1, OL7: full binding-store/lease/operation correspondence missing.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| certified_world_history | A certified coupled history projects to a certified object-world history. | `Replacement.Objects.certified_world_history`; `formal/Core/ObjectSystem.lean:66` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL5, OL7: no general native certificate or coupled trace exporter.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| object_system_guarantees | Local certificates jointly preserve leases, object versions, representations and isolated histories. | `Replacement.Objects.object_system_guarantees`; `formal/Core/ObjectSystem.lean:77` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL5, OL7: individual map ownership and scalar admission do not discharge the conjunction.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |
| fresh_object_no_dependents | Fresh absent object keys have no active or unloading registry dependents. | `Replacement.Objects.fresh_object_no_dependents`; `formal/Core/ObjectSystem.lean:99` | none; static consequence of shared-store well-formedness | none | OL2, OL7: fresh identity and complete native dependency inventory are required.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| system_creation_available | Fresh creation has a coupled well-formed step preserving CallsLive without consumer scans. | `Replacement.Objects.system_creation_available`; `formal/Core/ObjectSystem.lean:114` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `:648`, `ebpfos_operations_resolve` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified) | OL2, OL7: allocation exists; complete shared-registry publication correspondence remains open.  Code/test path status: [M21](#M21), [M33](#M33). Existing theorem premises and gap remain. |
| object_system_call_safety | A coupled finite history preserves well-formedness and live object calls. | `Replacement.Objects.object_system_call_safety`; `formal/Core/ObjectSystem.lean:130` | none for the complete coupled registry; related `kernel/kernel/ebpfos/operations.c:669`, `operations_owner_rcu` | none | OL2, OL7: no arbitrary native borrow/dependency-history proof.  Code/test path status: [M21](#M21). Existing theorem premises and gap remain. |

### Gaps

- **OL1 - semantic bridge:** patch algebra and the fixed-step/trace projections
  are proved in Lean. There is no arbitrary native execution-to-world bridge,
  including publication synchronization, allocation/destruction bookkeeping
  and private-scope heap projection. Those ghost lemmas need no replacement
  interpreter tests. Finite controller observations do not prove arbitrary or
  infinite executions.
- **OL2 - object ownership:** `EntryReference` and `CallsLive` assume the native
  allocator and reference discipline cover all calls, escaped pointers and
  callbacks. Linux reference transfers are not new operations-map call counters.
  Freshness is a logical lifetime identity, including reuse of a byte address;
  the calculus does not recover stale pointers or establish an allocator/ABA
  theorem. Generic source/verifier borrow and final-free correctness is open.
  Testing assumed references in a surrogate map would not close it.
- **OL3 - retained bindings:** reserve captures the creation-time global/rule
  selection; resolve retains the matching operations map and releases selection
  sets. Its `resolved` guard returns the caller's supplied original pointer on
  subsequent calls, so the caller must install the selected table once and use
  that retained table. The model forbids a caller-view switch from mutating an
  extant descriptor. A general correspondence from original object field stores
  and direct calls to that invariant is still required.
- **OL4 - draining:** owner release uses RCU, then map release defers while
  `ebpfos_code_quiescent` reports busy code. The new host control executes the
  actual `operations_free`/`operations_release` bodies with a controlled stack
  backend and resource-release shims. It checks scheduling and release branches;
  it does not execute RCU, scan real stacks, prove pointer-inventory completeness
  or establish a bounded wall-clock drain. Logical key removal and heap equality
  abstract away allocator metadata writes and do not describe a runtime inverse
  transaction at final free. Native concurrency needs KVM and platform proofs,
  not another under-80-line mock.
- **OL5 - local contracts:** accepted-state/scoped composition assumes full
  `LocalCertificates` and `ScopeCertificate` facts for every involved body.
  Scalar state interval checks cover a restricted mechanism. They do not
  generate general byte-heap framing, all shared effect commutations or source
  histories for object constructors, methods and destructors.
- **OL6 - layout typing:** operations-map BTF storage and method prototype
  checks exist (`operations_alloc`, `bpf_operations_update`, `cell_callable`).
  They are not a general proof that every compiled method accesses exactly its
  retained owned-object representation. The kernel factory controller retains
  one object layout; source field offsets, storage extents, fresh initialization
  and coexistence of arbitrary old/new layouts need further correspondence.
- **OL7 - one shared dependency store:** the model couples object bindings and
  a complete scoped active/unloading lease registry by equality. Native map,
  rule and program references implement parts of retention, but no complete
  extraction maps every dependency and object publication/removal to that
  registry's transitions. A short host fixture assuming that coupling would
  not exercise its missing implementation. The coupled `none` entries stay
  gaps; no consumer scan or extra runtime mechanism is added.

### Exact statements checked in this section

All premises and conclusions are reproduced verbatim from their declarations;
namespace: `Replacement.Objects`.

`formal/Core/Objects.lean`:

```lean
theorem patch_at (patch : Patch) (a b : Bindings) (key : Key) (same : a key = b key) :
    applyPatch patch a key = applyPatch patch b key

theorem foreign_frame (patch : Patch) (id : Nat) (scopeOk : ScopedObject patch id)
    (bindings : Bindings) (key : Key) (different : key.scope ≠ .object id) :
    applyPatch patch bindings key = bindings key

theorem quiet_object (s : State) (id : Nat) (patch : Patch)
    (scopeOk : ScopedObject patch id) (quiet : NoUsers s id) : Quiescent s patch

theorem publication_preserves (s : State) (patch : Patch) (wf : Replacement.WellFormed s)
    (quiet : Quiescent s patch)
    (resident : ∀ key provider, applyPatch patch s.bindings key = some provider → s.resident provider) :
    Replacement.WellFormed { s with bindings := applyPatch patch s.bindings }

theorem ordinary_object_frame {body s u event} (actual : AdmissibleStep body s event u) (id entry : Nat) :
    u.bindings ⟨.object id, entry⟩ = s.bindings ⟨.object id, entry⟩

theorem inverse_scoped (patch : Patch) (id : Nat) (scopeOk : ScopedObject patch id) :
    ScopedObject (inversePatch patch empty) id

theorem remove_empty (s : World) (id : Nat) (descriptor : Descriptor)
    (coherent : ∀ entry, s.machine.bindings ⟨.object id, entry⟩ = methods descriptor id entry) :
    ∀ entry, (remove s id descriptor).machine.bindings ⟨.object id, entry⟩ = none

theorem remove_resident (s : World) (id : Nat) (descriptor : Descriptor) (wf : Replacement.WellFormed s.machine) :
    ∀ key provider, (remove s id descriptor).machine.bindings key = some provider → s.machine.resident provider

theorem preservation {body : Body} {s u : World} {event : Option Event}
    (wf : WellFormed s) (step : Step body s event u) : WellFormed u

theorem fixed_step {body s u event} (wf : WellFormed s) (step : Step body s event u) :
    Replacement.Step body .fixed s.machine event u.machine

theorem simulation {body s u trace} (wf : WellFormed s) (run : Execution (Step body) s trace u) :
    WellFormed u ∧ Execution (Replacement.Step body .fixed) s.machine trace u.machine

theorem version_consistency {body s u trace} (wf : WellFormed s) (run : Execution (Step body) s trace u) :
    VersionConsistent body s.machine trace

theorem descriptor_fixed {body s u event} (step : Step body s event u) (id : Nat)
    (before after : Descriptor) (live : s.objects id = some before) (kept : u.objects id = some after) :
    before = after

theorem descriptor_history {body id s u trace} (descriptor : Descriptor)
    (live : s.objects id = some descriptor) (run : Execution (SurvivingStep body id) s trace u) :
    u.objects id = some descriptor

theorem method_resident (s : World) (wf : WellFormed s) (id : Nat) (descriptor : Descriptor)
    (live : s.objects id = some descriptor) (entry : Entry) (provider : Provider)
    (method : methods descriptor id entry = some provider) : s.machine.resident provider

theorem retained_reference (s : World) (old reference id : Nat)
    (found : s.references old = some id) (fresh : s.references reference = none) (body : Body) :
    ∃ u, Step body s none u ∧ u.references reference = some id ∧ u.objects = s.objects

theorem reference_keeps_object {body s u event} (wf : WellFormed s) (step : Step body s event u)
    (reference id : Nat) (held : s.references reference = some id) :
    ∃ descriptor, s.objects id = some descriptor ∧ u.objects id = some descriptor

theorem call_has_owner {body s u thread id kind} (wf : WellFormed s)
    (step : Step body s (some (.begin thread (.object id) kind)) u) :
    ∃ reference descriptor, s.references reference = some id ∧ s.objects id = some descriptor

theorem invariant_step {body s u event} (env : Envelope) (covered : Covered body env)
    (published : ∀ key provider, s.machine.bindings key = some provider → env.members provider)
    (accepted : env.invariant s.machine.heap) (step : Step body s event u) : env.invariant u.machine.heap

theorem scope_step {body s u event} (certificate : ScopeCertificate body) (scope : Scope)
    (wf : WellFormed s) (admitted : ScopeAdmitted certificate s.machine) (step : Step body s event u) :
    IsolatedStep body certificate.regions scope (scopeView certificate.regions scope s.machine)
      (scopeLabel scope event) (scopeView certificate.regions scope u.machine)

theorem scoped_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (wf : WellFormed s) (run : Execution (CertifiedStep certificate env) s trace u) :
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope s.machine)
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope u.machine)

theorem accepted_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (covered : Covered body env) (accepted : env.invariant s.machine.heap)
    (run : Execution (CertifiedStep certificate env) s trace u) : env.invariant u.machine.heap

theorem running_system {body s u trace} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (wf : WellFormed s) (accepted : allRepresentations members invariants s.machine.heap)
    (run : Execution (CertifiedStep certificate (representationEnvelope members invariants)) s trace u) :
    WellFormed u ∧ VersionConsistent body s.machine trace ∧ allRepresentations members invariants u.machine.heap ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope) (scopeView certificate.regions scope s.machine)
      (trace.filter (fun event => eventScope event == scope)) (scopeView certificate.regions scope u.machine)

theorem active_keeps_descriptor {body s u event} (step : Step body s event u) (id thread : Nat)
    (operation : Operation) (descriptor : Descriptor) (active : s.machine.threads thread = some operation)
    (scope : operation.scope = .object id) (live : s.objects id = some descriptor) :
    u.objects id = some descriptor

theorem action_binding {body s u thread scope entry provider command result}
    (actual : AdmissibleStep body s (some (.action thread scope entry provider command result)) u) :
    s.bindings ⟨scope, entry⟩ = some provider

theorem selected_method {body s u thread id entry provider command result}
    (wf : WellFormed s) (descriptor : Descriptor) (live : s.objects id = some descriptor)
    (step : Step body s (some (.action thread (.object id) entry provider command result)) u) :
    methods descriptor id entry = some provider

theorem removal_available (body : Body) (s : World) (id : Nat) (descriptor : Descriptor)
    (wf : WellFormed s) (live : s.objects id = some descriptor)
    (unreferenced : ∀ reference, s.references reference ≠ some id) (quiet : NoUsers s.machine id) :
    ∃ u, Step body s none u ∧ WellFormed u ∧ u.objects id = none ∧ u.machine.heap = s.machine.heap ∧
      ∀ entry, u.machine.bindings ⟨.object id, entry⟩ = none

theorem infinite_running_system {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (states : Nat → World) (labels : Nat → Option Event)
    (wf : WellFormed (states 0)) (accepted : allRepresentations members invariants (states 0).machine.heap)
    (run : Run (CertifiedStep certificate (representationEnvelope members invariants)) states labels) :
    (∀ n, WellFormed (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).machine) labels ∧
    (∀ n, allRepresentations members invariants (states n).machine.heap) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).machine) (fun n => scopeLabel scope (labels n))

theorem object_prevents_retirement (s : World) (wf : WellFormed s) (id : Nat)
    (descriptor : Descriptor) (live : s.objects id = some descriptor) (entry : Entry) (provider : Provider)
    (method : methods descriptor id entry = some provider) : ¬ Unreferenced s.machine provider

theorem fresh_has_no_users (s : World) (calls : CallsLive s) (id : Nat) (fresh : s.objects id = none) :
    NoUsers s.machine id

theorem machine_calls_preserved (objects : Nat → Option Descriptor) (references : Nat → Option Nat)
    (validReferences : ∀ reference id, references reference = some id → ∃ descriptor, objects id = some descriptor)
    {body : Body} {before after : State} {event : Option Event}
    (calls : CallsLive ⟨before, objects, references⟩) (actual : AdmissibleStep body before event after)
    (borrowed : EntryReference ⟨before, objects, references⟩ event) : CallsLive ⟨after, objects, references⟩

theorem calls_preserved {body s u event} (wf : WellFormed s) (calls : CallsLive s)
    (step : Step body s event u) : CallsLive u

theorem lifetime_history {body s u trace} (wf : WellFormed s) (calls : CallsLive s)
    (run : Execution (Step body) s trace u) : WellFormed u ∧ CallsLive u

theorem creation_available (body : Body) (s : World) (id reference : Nat) (patch : Patch) (layout : Nat)
    (wf : WellFormed s) (calls : CallsLive s) (fresh : s.objects id = none)
    (freshReference : s.references reference = none) (scopeOk : ScopedObject patch id)
    (resident : ∀ key provider, applyPatch patch s.machine.bindings key = some provider → s.machine.resident provider) :
    ∃ u, Step body s none u ∧ WellFormed u ∧ CallsLive u ∧ u.objects id = some ⟨patch, layout⟩

theorem layouts_preserved {body layout s u event} (valid : LayoutsValid layout s)
    (step : TypedStep body layout s event u) : LayoutsValid layout u

theorem layouts_history {body layout s u trace} (valid : LayoutsValid layout s)
    (run : Execution (TypedStep body layout) s trace u) : LayoutsValid layout u

theorem method_layout_after_history {body layout s u trace thread id entry provider command result next}
    (wf : WellFormed s) (valid : LayoutsValid layout s)
    (run : Execution (TypedStep body layout) s trace u) (descriptor : Descriptor)
    (live : u.objects id = some descriptor)
    (call : Step body u (some (.action thread (.object id) entry provider command result)) next) :
    layout provider entry = descriptor.layout
```

`formal/Core/ObjectSystem.lean`:

```lean
theorem system_preservation {body s u event} (wf : SystemWellFormed s)
    (step : SystemStep body s event u) : SystemWellFormed u

theorem stutter (body : Body) (s : World) (wf : WellFormed s) : Step body s none s

theorem system_world_step {body s u event} (wf : SystemWellFormed s)
    (step : SystemStep body s event u) : Step body s.world event u.world

theorem system_simulation {body s u trace} (wf : SystemWellFormed s)
    (run : Execution (SystemStep body) s trace u) :
    SystemWellFormed u ∧ Execution (Step body) s.world trace u.world

theorem object_system_soundness {body s u trace} (wf : SystemWellFormed s)
    (run : Execution (SystemStep body) s trace u) :
    SystemWellFormed u ∧ VersionConsistent body s.world.machine trace

theorem certified_world_history {body s u trace} (certificate : ScopeCertificate body) (env : Envelope)
    (wf : SystemWellFormed s) (run : Execution (CertifiedSystemStep certificate env) s trace u) :
    Execution (CertifiedStep certificate env) s.world trace u.world

theorem object_system_guarantees {body s u trace} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (members : Provider → Prop)
    (localCertificates : LocalCertificates body invariants members)
    (wf : SystemWellFormed s) (accepted : allRepresentations members invariants s.world.machine.heap)
    (run : Execution (CertifiedSystemStep certificate (representationEnvelope members invariants)) s trace u) :
    SystemWellFormed u ∧ VersionConsistent body s.world.machine trace ∧
    allRepresentations members invariants u.world.machine.heap ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope s.world.machine)
      (trace.filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope u.world.machine)

theorem fresh_object_no_dependents (s : System) (wf : SystemWellFormed s) (id : Nat)
    (fresh : s.world.objects id = none) (patch : Patch) (scopeOk : ScopedObject patch id) :
    DependentsGone s.registry patch

theorem system_creation_available (body : Body) (s : System) (id reference : Nat) (patch : Patch) (layout : Nat)
    (wf : SystemWellFormed s) (calls : CallsLive s.world) (fresh : s.world.objects id = none)
    (freshReference : s.world.references reference = none) (scopeOk : ScopedObject patch id)
    (resident : ∀ key provider, applyPatch patch s.world.machine.bindings key = some provider → s.world.machine.resident provider) :
    ∃ u, SystemStep body s none u ∧ SystemWellFormed u ∧ CallsLive u.world ∧
      u.world.objects id = some ⟨patch, layout⟩

theorem object_system_call_safety {body s u trace} (wf : SystemWellFormed s) (calls : CallsLive s.world)
    (run : Execution (SystemStep body) s trace u) : SystemWellFormed u ∧ CallsLive u.world
```

### Validation of the object-lifetime increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_operations_retirement.py`:
  **1 passed in 0.71s**. The 61-line test executes the current
  `operations_free` and `operations_release` bodies. It checks initial deferred
  work, busy-stack deferral without resource release, release after drain,
  skipping absent program slots and the unready-map cleanup branch. The stack
  query, work scheduler and resource-release backends are controlled shims.
  Repository pytest configuration rebuilt its shared compiler tools before
  running this focused host test; no guest ran.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 37 `Objects` and 10 `ObjectSystem` theorem declarations have one row,
  their exact Lean names/source locations and their complete source signatures.
  Record-update assignments inside statements are retained.
- `git diff --check`: passed for the owned mapping and test paths.

Only `formal/mapping.md` and the new focused host test change in this increment.
Existing KVM/controller sources remain test references, without a new guest
execution claim, a native ownership/layout proof or M7 closure.

## F1: joined admission, object lifetimes and switch histories

This section exhausts `Core/Evolution.lean`, namespace
`Replacement.Evolution`. The machine derives its switch view from the same
object/dependency binding store. An `operate` step permits only object-key
patches; a factory change must use the switch protocol. Admission supplies
the new provider's invariant on current data and its own/peer obligations.
It does not require unproposed code to satisfy an initial-state invariant.

The table cites concrete mechanisms and controls for parts of the joined
model. No single native execution bridge currently establishes their entire
conjunction. `publication_available` takes an actual coupled publication plus
typing/scope facts; it does not certify every proposed update as safe.
Checkpoint ownership and return in `Core/EvolutionRetention.lean` remain for
F2; controller progress and trace observation modules follow separately.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| factory_change_is_commit | In the atomic specification, any changed non-object key identifies a pending request commit. | `Replacement.Evolution.factory_change_is_commit`; `formal/Core/Evolution.lean:29` | `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (host helper) | EV1, EV2: object-only lifecycle interference is a model premise; complete native history refinement is open.  Code/test path status: [M18](#M18), [M23](#M23), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| load_step | Adding a provider to the resident/admitted predicates projects to a silent coupled load step. | `Replacement.Evolution.load_step`; `formal/Core/Evolution.lean:94` | `runtime/link/component_version.c:435`, `rt_component_version_load` | runtime/tests/test_component_entries_kvm.py::test_component_entry_programs (KVM) | EV3: actual loading allocates bookkeeping; no proof equates it with the abstract heap-preserving load.  Code/test path status: [M23](#M23), [M36](#M36). Existing theorem premises and gap remain. |
| system_step | Every joined transition projects to an object/dependency system step with only operation observations. | `Replacement.Evolution.system_step`; `formal/Core/Evolution.lean:100` | none; proof projection; related `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (host helper) | EV1: observed helper transitions do not implement or export the full coupled system relation.  Code/test path status: [M18](#M18), [M23](#M23), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| preservation | Each joined step preserves leases, calls, layout typing, scope admission, published membership and accepted local contracts. | `Replacement.Evolution.preservation`; `formal/Core/Evolution.lean:108` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer`; `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `kernel/kernel/ebpfos/operations.c:648`, `ebpfos_operations_resolve` | runtime/tests/test_state_contract.py::test_derived_state_admission (restricted scalar contract); tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence (negative control) | EV1, EV3, EV4: scalar admission/retained tables supply parts of the conjunction only.  Code/test path status: [M21](#M21), [M28](#M28), [M29](#M29), [M44](#M44), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| atomic_step | Each joined step refines one atomic-switch step, permitting explicit object-only birth/death patches. | `Replacement.Evolution.atomic_step`; `formal/Core/Evolution.lean:131` | `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `kernel/kernel/ebpfos/operations.c:648`, `ebpfos_operations_resolve` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (host helper) | EV1, EV2: no native trace-to-atomic-specification proof including all object lifecycle interference.  Code/test path status: [M18](#M18), [M21](#M21), [M23](#M23), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| protocol_available | Any switch step keeping bindings unchanged lifts to a joined step keeping its system and admitted set. | `Replacement.Evolution.protocol_available`; `formal/Core/Evolution.lean:149` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`, and `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM; bad-final/stale controls) | EV5: private preparation exists; kernel API does not expose the model request map or arbitrary resumable protocol steps.  Code/test path status: [M18](#M18), [M38](#M38). Existing theorem premises and gap remain. |
| publication_available | A ready pending request with an actual typed/admitted coupled publication has a successful joined commit. | `Replacement.Evolution.publication_available`; `formal/Core/Evolution.lean:169` | `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (host helper) | EV1, EV2: actual coupled publication, layout and scope premises still require concrete discharge.  Code/test path status: [M18](#M18), [M23](#M23), [M41](#M41), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| composition | A finite joined history preserves well-formedness and projects to fixed operations, atomic switches and isolated scope histories. | `Replacement.Evolution.composition`; `formal/Core/Evolution.lean:192` | `runtime/link/component_version.c:679`, `rt_component_version_update`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer` | runtime/tests/test_mixed_entry_kvm.py::test_mixed_entry_transactions (KVM); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (host helper); runtime/tests/test_state_contract.py::test_derived_state_admission (restricted scalar contract); tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence (negative control) | EV1, EV3, EV4: existing mechanisms/tests do not establish the whole native-history conjunction.  Code/test path status: [M18](#M18), [M23](#M23), [M28](#M28), [M29](#M29), [M41](#M41), [M44](#M44), [M47](#M47), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`, `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| infinite_composition | One explicit infinite joined stream preserves well-formedness, fixed operation versions, atomic switches and isolated scope runs. | `Replacement.Evolution.infinite_composition`; `formal/Core/Evolution.lean:231` | none; infinite-run induction and projections | none | EV1, EV6: native infinite-history correspondence is missing; finite tests cannot establish it.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| members_monotone | Every joined step retains all previously admitted family members. | `Replacement.Evolution.members_monotone`; `formal/Core/Evolution.lean:255` | none; proof-level monotone admitted predicate | none | EV3: this is proof membership, not permanent native residency or an append-only runtime registry.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| history_members | Every finite joined history retains all initially admitted family members. | `Replacement.Evolution.history_members`; `formal/Core/Evolution.lean:264` | none; induction over proof-level admitted membership | none | EV3: loading/retirement tests cannot establish a nonexistent runtime admitted-set representation.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| backward_acceptance | An initially admitted provider accepts current data after every allowed joined finite history. | `Replacement.Evolution.backward_acceptance`; `formal/Core/Evolution.lean:273` | `runtime/link/state_admission.c:5`, `rt_state_families`; `runtime/link/state_contract.c:65`, `rt_state_admit_peer` | runtime/tests/test_state_contract.py::test_derived_state_admission (restricted scalar contract); tests/test_local_contract_boundaries.py::test_mutual_state_safety_is_not_effect_independence (negative control) | EV3, EV4: current-state acceptance and full own/peer/effect facts are premises; no general live-heap scan or certificate exporter.  Code/test path status: [M28](#M28), [M29](#M29), [M44](#M44), [M50](#M50). Certificate/admission correspondence is standalone only; production does not enforce this premise. Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_mutual_state_safety_is_not_effect_independence`; historical result is not current coverage. |
| selected_layout | A selected method after a joined history expects its live object descriptor layout. | `Replacement.Evolution.selected_layout`; `formal/Core/Evolution.lean:284` | `kernel/kernel/ebpfos/operations.c:617`, `ebpfos_operations_reserve`, and `kernel/kernel/ebpfos/operations.c:648`, `ebpfos_operations_resolve`; `kernel/kernel/ebpfos/operations.c:254`, `bpf_operations_update` | runtime/tests/object_factory_check.c (controller; no current pytest runner identified); runtime/tests/test_operations_entry_kvm.py::test_operations_entry_transactions (KVM) | EV4: nominal/prototype checks and same-layout fixtures do not prove arbitrary compiled method/layout correspondence.  Code/test path status: [M21](#M21), [M33](#M33), [M42](#M42). Existing theorem premises and gap remain. |

### Gaps

- **EV1 - one concrete execution:** the joined calculus uses one binding
  store for ordinary operations, objects, leases and switches. Existing
  entry/table publication, object-map references and scalar admission cover
  parts. There is no complete native-to-`Evolution.Step` bridge establishing
  every transition, shared-store equality, operation boundary, dependency lease
  and scoped-memory fact. Projection/induction lemmas are proof mechanisms;
  testing a new surrogate joined machine would not exercise the missing bridge.
- **EV2 - factory linearization:** the atomic specification explicitly permits
  object-only lifecycle patches. `factory_change_is_commit` excludes hiding
  non-object changes in those patches. The implementation prepares entries and
  tables, checks expected targets under `entry_lock`, and publishes through
  `entry_switch`/its stopped text and table transaction. Existing mixed-entry
  controls cover stale programs/tables and old frames. Their finite observations
  are not a proof of arbitrary native linearizability, all lifecycle interference
  or every scope's atomic history. The host generation-state test stubs its patch
  backend and does not establish native text-patching atomicity.
- **EV3 - admission is not residency:** `admitted` is a monotone proof family.
  It records invariants/local certificates even if a provider later retires.
  `resident` is separate and can shrink. `members_monotone`/`history_members`
  therefore have no append-only runtime registry to test. The actual loader
  loads programs and populates tables but does not itself prove every own/peer
  obligation or establish a proposed invariant on arbitrary current shared
  data. Its allocations are outside the modeled ordinary-data heap. No generic
  live-heap scan, residency requirement for all past members or new admission
  mechanism is inferred from these theorems.
- **EV4 - accepted data and object types:** `rt_state_families` retains an
  original scalar envelope across same-object family fragments. The existing
  source/IR/BTF control covers widening and layout/access counterexamples.
  It is not a general `LocalCertificates` or `ScopeCertificate` producer, nor
  a proof of every object constructor/method/destructor, all shared effects or
  arbitrary layout coexistence. The existing negative control demonstrates
  that mutual scalar state safety alone does not imply commuting writes.
  `selected_layout` derives its result from the supplied typed lifetime and
  admitted history; original field offsets, allocation extents and borrowed
  lifetimes still need concrete correspondence (also OL2/OL6).
- **EV5 - private protocol:** actual kernel preparation owns unpublished
  resources and has cleanup paths before publication. The Lean request map,
  remaining-edit list and separate invocation/preparation/response transitions
  are protocol abstractions, not a product request scheduler. The unchanged-
  binding premise is what allows `protocol_available` to leave the running
  system untouched. Poisoned post-publication failure is not private abort.
  No under-80-line host fixture can establish arbitrary native preparation
  refinement or the complete coupled publication premises without assuming
  them. Existing stale/failure controls exercise the available mechanism.
- **EV6 - no implicit progress:** `infinite_composition` is a safety result
  about an explicit allowed state stream; it assumes neither fairness nor
  eventual response, successful commit or wall-clock bounds. Finite stress
  and termination of a host test do not supply these separate controller or
  native scheduling proofs. The theorem's `none` test stays an explicit gap.

No new test is added: all identified executable mechanisms already have focused
controls. The remaining `none` entries are proof-level membership/projection
or a missing general execution bridge; a short second model would test assumed
relations rather than production code.

### Exact statements checked in this section

All premises and conclusions are reproduced verbatim from
`formal/Core/Evolution.lean`; namespace: `Replacement.Evolution`.

```lean
theorem factory_change_is_commit {s u event} (step : AtomicStep s event u) (key : Key)
    (factory : ∀ id, key.scope ≠ .object id) (changed : u.bindings key ≠ s.bindings key) :
    ∃ id request, s.requests id = some request ∧ request.outcome = none ∧
      u.bindings = applyPatch request.patch s.bindings ∧ event = none

theorem load_step (body : Body) (s : Machine) (provider : Provider) :
    Objects.SystemStep body s.system none (load s provider).system

theorem system_step {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    Objects.SystemStep body s.system (event.bind operationObservation) u.system

theorem preservation {body certificate invariants layout s u event}
    (wf : @WellFormed body certificate invariants layout s)
    (step : Step certificate invariants layout s event u) : WellFormed certificate invariants layout u

theorem atomic_step {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    AtomicStep (atomic s) (event.bind switchObservation) (atomic u)

theorem protocol_available {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (next : SwitchMachine)
    (event : Option SwitchObservation) (protocol : SwitchStep (switches s) event next)
    (unchanged : next.bindings = s.system.world.machine.bindings) :
    ∃ u, Step certificate invariants layout s (event.map RunningObservation.switching) u ∧
      u.system = s.system ∧ u.admitted = s.admitted ∧ u.requests = next.requests

theorem publication_available {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (s : Machine) (next : Objects.System) (id : Nat) (request : SwitchRequest)
    (found : s.requests id = some request) (pending : request.outcome = none)
    (ready : request.remaining = [])
    (running : Objects.SystemStep body s.system none next)
    (bindings : next.world.machine.bindings = applyPatch request.patch s.system.world.machine.bindings)
    (types : ∀ id descriptor, next.world.objects id = some descriptor → s.system.world.objects id = none → Objects.Fits layout id descriptor)
    (scope : ScopeAdmitted certificate next.world.machine)
    (published : ∀ key provider, next.world.machine.bindings key = some provider → s.admitted provider) :
    ∃ u, Step certificate invariants layout s none u ∧ u.system = next ∧
      u.admitted = s.admitted ∧ u.requests id = some { request with outcome := some true }

theorem composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u) :
    WellFormed certificate invariants layout u ∧
    Execution (Replacement.Step body .fixed) s.system.world.machine
      (trace.filterMap operationObservation) u.system.world.machine ∧
    Execution AtomicStep (atomic s) (trace.filterMap switchObservation) (atomic u) ∧
    ∀ scope, Execution (IsolatedStep body certificate.regions scope)
      (scopeView certificate.regions scope s.system.world.machine)
      ((trace.filterMap operationObservation).filter (fun event => eventScope event == scope))
      (scopeView certificate.regions scope u.system.world.machine)

theorem infinite_composition {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (initial : WellFormed certificate invariants layout (states 0))
    (run : Run (Step certificate invariants layout) states labels) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    ∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))

theorem members_monotone {body certificate invariants layout s u event}
    (step : @Step body certificate invariants layout s event u) :
    ∀ provider, s.admitted provider → u.admitted provider

theorem history_members {body certificate invariants layout s u trace}
    (run : Execution (@Step body certificate invariants layout) s trace u) :
    ∀ provider, s.admitted provider → u.admitted provider

theorem backward_acceptance {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u)
    (provider : Provider) (old : s.admitted provider) :
    invariants provider u.system.world.machine.heap

theorem selected_layout {body : Body} (certificate : ScopeCertificate body)
    (invariants : RepresentationInvariants) (layout : Provider → Entry → Nat)
    {s u next : Machine} {trace : List RunningObservation}
    (wf : WellFormed certificate invariants layout s)
    (run : Execution (Step certificate invariants layout) s trace u)
    (thread id entry : Nat) (provider : Provider) (command : Command) (result : Nat)
    (descriptor : Objects.Descriptor) (live : u.system.world.objects id = some descriptor)
    (call : Step certificate invariants layout u
      (some (.operation (.action thread (.object id) entry provider command result))) next) :
    layout provider entry = descriptor.layout
```

### Validation of the joined-evolution increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_entry_switch_state.py tests/test_local_contract_boundaries.py runtime/tests/test_state_contract.py`:
  **3 passed in 11.05s**. These host controls exercise the actual generation
  helper with a patch stub, the scalar-safety/noncommutation boundary, and
  source/IR/BTF-derived scalar admission including same-object family joins.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 13 `Evolution` theorem declarations have exactly one row with their Lean
  name/source location and complete source signature, including nested record
  assignments in the publication conclusion.
- `git diff --check`: passed for `formal/mapping.md`.

Only the mapping changes in this increment. No new test, KVM execution, native
whole-system proof, controller liveness claim or M7 closure is inferred.

## F1: scheduled controller work and private preparation

This section maps the first seven theorems of `Core/Availability.lean`
(namespace `Replacement`) and all of `Core/EvolutionProgress.lean`
(namespace `Replacement.Evolution`, including its three `Steps.*` lemmas).
The remaining five `Availability` patch/inverse/return declarations stay for
F2. Counted steps include silent preparation but are mathematical witnesses,
not instrumentation or checks added to ordinary calls.

The standalone controller bound counts prepare/commit/abort transitions. The
joined bound starts after invocation and also counts response. For a pending
request with N remaining edits its fuel is N+2; a decided request has fuel 1.
Neither bound includes unrelated work, waits for boundaries or scheduler
stutters. Availability of a path does not imply that Linux schedules it.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| controller_decreases | Every scheduled controller prepare/commit/abort step strictly decreases its patch-length fuel. | `Replacement.controller_decreases`; `formal/Core/Availability.lean:34` | none; finite measure on the Lean Controller relation | none | CP1: no native per-edit transition/fuel correspondence.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| controller_bound | Any counted controller history has at most its initial fuel transitions. | `Replacement.controller_bound`; `formal/Core/Availability.lean:42` | none; induction over Counted ControllerStep | none | CP1, CP2: excludes scheduler stutters, boundary waits and native step cost.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| preparation_completes | A valid final candidate admits exactly patch length plus one prepare/commit transitions. | `Replacement.preparation_completes`; `formal/Core/Availability.lean:49` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`, and `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP1, CP3: validity is a premise; native preparation has additional loops/allocations and can fail.  Code/test path status: [M18](#M18), [M38](#M38). Existing theorem premises and gap remain. |
| abort_available | Any private candidate admits a one-step abort restoring the old running bindings. | `Replacement.abort_available`; `formal/Core/Availability.lean:57` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`; `kernel/kernel/ebpfos/operations.c:549`, `bpf_operations_global_release` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends) | CP3: candidate release is real; not undo of an already published or poisoned transaction.  Code/test path status: [M21](#M21), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| controller_preserves_runnable | A controller step preserves required resident bindings when commit validity requires them. | `Replacement.controller_preserves_runnable`; `formal/Core/Availability.lean:61` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`; `kernel/kernel/ebpfos/operations.c:545`, `bpf_operations_global_publish` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP4: host checks selection/refcounts only; no complete required-key/residency validity extractor.  Code/test path status: [M21](#M21), [M38](#M38), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| controller_runnable | Every counted valid-controller history preserves required resident bindings. | `Replacement.controller_runnable`; `formal/Core/Availability.lean:70` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`; `kernel/kernel/ebpfos/operations.c:545`, `bpf_operations_global_publish` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP1, CP4: native all-interleaving/required-key refinement remains open.  Code/test path status: [M21](#M21), [M38](#M38), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| publish_keeps_current_data | Replacing only the modeled bindings leaves the current heap unchanged. | `Replacement.publish_keeps_current_data`; `formal/Core/Availability.lean:82` | `kernel/kernel/ebpfos/operations.c:545`, `bpf_operations_global_publish` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends) | CP5: selection-only publication; migration epochs and allocator/refcount metadata are different effects.  Code/test path status: [M21](#M21), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| Steps.execution | Erasing the scheduled-step count yields an ordinary observable execution. | `Replacement.Evolution.Steps.execution`; `formal/Core/EvolutionProgress.lean:12` | none; generic counted-trace erasure lemma | none | CP1: mathematical evidence, not a runtime event counter.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Steps.append | Two counted histories concatenate with count n+m and concatenated observations. | `Replacement.Evolution.Steps.append`; `formal/Core/EvolutionProgress.lean:18` | none; generic counted-trace concatenation lemma | none | CP1: native execution-to-counted-history bridge missing.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| Steps.weaken | A pointwise relation conversion preserves counted length and observations. | `Replacement.Evolution.Steps.weaken`; `formal/Core/EvolutionProgress.lean:25` | none; generic counted-trace relation lifting lemma | none | CP1: no native wrapper or second executor implements this proof operation.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| private_protocol | A request-only switch step lifts to private retained work with the same running system and admitted family. | `Replacement.Evolution.private_protocol`; `formal/Core/EvolutionProgress.lean:42` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`, and `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP3, CP6: arbitrary SwitchStep/request-map correspondence is not implemented by the synchronous API.  Code/test path status: [M18](#M18), [M21](#M21), [M38](#M38), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| private_system | Every counted private history leaves the running system and admitted family exactly unchanged. | `Replacement.Evolution.private_system`; `formal/Core/EvolutionProgress.lean:54` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`; `kernel/kernel/ebpfos/operations.c:549`, `bpf_operations_global_release` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends) | CP3, CP5: native reference/allocation bookkeeping is abstracted; the full system projection remains assumed.  Code/test path status: [M21](#M21), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| private_runnable | A private history preserves every initially required resident entry. | `Replacement.Evolution.private_runnable`; `formal/Core/EvolutionProgress.lean:61` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`; `kernel/kernel/ebpfos/operations.c:549`, `bpf_operations_global_release` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP4: no generic extraction of every required key and residency witness.  Code/test path status: [M21](#M21), [M38](#M38), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| invoke_available | A fresh scoped request has an available private invocation step. | `Replacement.Evolution.invoke_available`; `formal/Core/EvolutionProgress.lean:71` | `runtime/link/component_version.c:679`, `rt_component_version_update` | runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP6: API invocation exists; no runtime model request-id map or proof of arbitrary scoped invocation correspondence.  Code/test path status: [M23](#M23), [M38](#M38). Existing theorem premises and gap remain. |
| respond_available | A decided request has an available private response step removing that request. | `Replacement.Evolution.respond_available`; `formal/Core/EvolutionProgress.lean:79` | `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (controlled patch backend); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP6: syscall return is a partial analogue; explicit request outcomes/removal are protocol abstractions.  Code/test path status: [M18](#M18), [M38](#M38), [M47](#M47). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`; historical result is not current coverage. |
| preparation_completes | A pending request admits exactly remaining-edit-count private steps, preserving system, members and all other requests. | `Replacement.Evolution.preparation_completes`; `formal/Core/EvolutionProgress.lean:90` | `kernel/kernel/ebpfos/function_entries.c:479`, `entry_prepare`, and `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (controlled compose/refcount/RCU backends); runtime/tests/test_entry_link_kvm.py::test_entry_link_transactions (KVM) | CP1, CP3, CP6: the model sequence is constructive; no exact native preparation work/step bridge.  Code/test path status: [M18](#M18), [M21](#M21), [M38](#M38), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| work_decreases | Any prepare/commit/abort/respond step of one invoked episode strictly decreases its work fuel. | `Replacement.Evolution.work_decreases`; `formal/Core/EvolutionProgress.lean:153` | none; finite measure on the Lean WorkStep relation | none | CP1, CP2: no native counter is needed; step termination and scheduling remain separate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| work_bound | A counted work history for one invoked episode has length at most its initial work fuel. | `Replacement.Evolution.work_bound`; `formal/Core/EvolutionProgress.lean:165` | none; induction over the episode work relation | none | CP1, CP2: pending fuel is remaining edits+2; foreign work, waits and later id reuse are excluded.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| work_actual | Every classified episode work step is an actual retained joined-machine step. | `Replacement.Evolution.work_actual`; `formal/Core/EvolutionProgress.lean:173` | none; projection from WorkStep to RetainedStep | none | CP1, CP6: actual means the Lean running relation; general native correspondence still missing.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |

### Gaps

- **CP1 - counted model work:** `Counted`, `Steps`, `ControllerStep` and
  `WorkStep` measure abstract transitions. Native preparation performs BTF
  validation, allocations, program/table scans and text preparation; there is
  no proof mapping these to one native terminating step per model edit or
  bounding their instruction cost. The erasure/concatenation/lifting lemmas and
  decreasing measures have no production executor to test. A new C/Python
  controller would only duplicate the model, so their `none` entries remain.
- **CP2 - scheduling and episode boundary:** the bounds are on an already
  scheduled finite history. They assert neither eventual response/commit nor
  a Linux or wall-clock bound. The joined work relation excludes fresh
  invocation; response ends the measured episode. Reusing its identifier begins
  another episode. Foreign work and waits at publication boundaries are not
  counted here. Fairness and response observation require separate theorems.
- **CP3 - private candidate:** `bpf_operations_global_prepare` retains the
  current selection and a composed unpublished candidate. Releasing those
  snapshots before publication leaves the global selection unchanged. The new
  61-line host test executes the actual prepare/replace/publish/release bodies
  with controlled composition, reference and RCU backends. It checks private
  abandonment, composition failure cleanup and explicit publication/refcounts.
  It does not exercise RCU concurrency, full set composition, text patching or
  arbitrary kernel preparation. `entry_prepare` and update cleanup provide
  additional real preparation paths, covered by existing KVM controls. A
  private abort is not a rollback of ordinary data or poisoned published text.
- **CP4 - runnable entries:** the model assumes initially required entries
  have resident providers and requires a valid commit candidate to preserve
  that property. Private work leaves the modeled running system equal. Snapshot
  identity/refcount assertions check only a part of this mechanism; they do not
  call every provider or extract the full `required` inventory. A complete
  native required-key/residency certificate and all-interleaving publication
  bridge are missing. A short harness assuming that inventory cannot prove it.
- **CP5 - current data:** `publish_keeps_current_data` changes only bindings
  by definition. The corresponding selection-only operations publication
  changes the selection pointer and cold ownership references. Native allocator,
  workqueue and reference metadata lie outside the modeled ordinary-data heap.
  Migration epochs intentionally transform data and require their separate
  transfer/return statements; this theorem is not their data-frame certificate.
- **CP6 - joined protocol correspondence:** the synchronous update API has
  preparation, publication/error and return paths, but no native representation
  of this proof's request map, remaining edit list or explicit response-removal
  transition. `work_actual` projects to the Lean `RetainedStep`, not directly to
  Linux execution. Generic controller termination, held-capability retention,
  request-identity and shared dependency-store correspondence remain missing.
  Tests of existing helpers are partial evidence and do not discharge those
  premises. No runtime request registry, counters or scheduling mechanism is added.

### Exact statements checked in this section

`formal/Core/Availability.lean`, namespace `Replacement`:

```lean
theorem controller_decreases {old valid s u} (step : ControllerStep old valid s u) : fuel u < fuel s

theorem controller_bound {old valid s u n}
    (run : Counted (ControllerStep old valid) n s u) : n ≤ fuel s

theorem preparation_completes (old candidate : Bindings) (valid : Bindings → Prop) (p : Patch)
    (checked : valid (applyPatch p candidate)) :
    Counted (ControllerStep old valid) (p.length + 1) (.preparing p candidate)
      (.finished true (applyPatch p candidate))

theorem abort_available (old candidate : Bindings) (valid : Bindings → Prop) (p : Patch) :
    Counted (ControllerStep old valid) 1 (.preparing p candidate) (.finished false old)

theorem controller_preserves_runnable {old required resident s u}
    (initial : Runnable required resident (running old s))
    (step : ControllerStep old (Runnable required resident) s u) :
    Runnable required resident (running old u)

theorem controller_runnable {old required resident s u n}
    (initial : Runnable required resident (running old s))
    (run : Counted (ControllerStep old (Runnable required resident)) n s u) :
    Runnable required resident (running old u)

theorem publish_keeps_current_data (s : State) (b : Bindings) :
    (bindCurrentData s b).heap = s.heap
```

`formal/Core/EvolutionProgress.lean`, namespace `Replacement.Evolution`:

```lean
theorem Steps.execution {S E : Type} {step : S → Option E → S → Prop} {n s u trace}
    (run : Steps step n s trace u) : Execution step s trace u

theorem Steps.append {S E : Type} {step : S → Option E → S → Prop} {n m s mid u first second}
    (left : Steps step n s first mid) (right : Steps step m mid second u) :
    Steps step (n + m) s (first ++ second) u

theorem Steps.weaken {S E : Type} {first second : S → Option E → S → Prop} {n s u trace}
    (convert : ∀ s event u, first s event u → second s event u)
    (run : Steps first n s trace u) : Steps second n s trace u

theorem private_protocol {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (requests : Nat → Option SwitchRequest)
    (event : Option SwitchObservation)
    (actual : SwitchStep (switches s) event (switches (requestOnly s requests))) :
    PrivateStep certificate invariants layout held s (event.map RunningObservation.switching) (requestOnly s requests)

theorem private_system {body certificate invariants layout held n s u trace}
    (run : Steps (@PrivateStep body certificate invariants layout held) n s trace u) :
    u.system = s.system ∧ u.admitted = s.admitted

theorem private_runnable {body certificate invariants layout held n s u trace required}
    (current : Runnable required s.system.world.machine.resident s.system.world.machine.bindings)
    (run : Steps (@PrivateStep body certificate invariants layout held) n s trace u) :
    Runnable required u.system.world.machine.resident u.system.world.machine.bindings

theorem invoke_available {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (scope : Scope) (patch : Patch)
    (fresh : s.requests id = none) (scopeOk : ∀ edit ∈ patch, edit.key.scope = scope) :
    PrivateStep certificate invariants layout held s (some (.switching (.invoke id scope)))
      (requestOnly s (put s.requests id (some (invocation scope patch scopeOk))))

theorem respond_available {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (request : SwitchRequest) (outcome : Bool)
    (found : s.requests id = some request) (done : request.outcome = some outcome) :
    PrivateStep certificate invariants layout held s (some (.switching (.response id outcome)))
      (requestOnly s (put s.requests id none))

theorem preparation_completes {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (request : SwitchRequest)
    (found : s.requests id = some request) (pending : request.outcome = none) :
    ∃ u, Steps (PrivateStep certificate invariants layout held) request.remaining.length s [] u ∧
      u.requests id = some { request with remaining := [] } ∧
      u.system = s.system ∧ u.admitted = s.admitted ∧
      ∀ other, other ≠ id → u.requests other = s.requests other

theorem work_decreases {body certificate invariants layout held id s u event}
    (step : @WorkStep body certificate invariants layout held id s event u) :
    workFuel u id < workFuel s id

theorem work_bound {body certificate invariants layout held id n s u trace}
    (run : Steps (@WorkStep body certificate invariants layout held id) n s trace u) :
    n ≤ workFuel s id

theorem work_actual {body certificate invariants layout held id s u event}
    (step : @WorkStep body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s event u
```

### Validation of the controller-work increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_operations_preparation.py tests/test_entry_switch_state.py tests/test_operations_retirement.py`:
  **3 passed in 1.48s** after shared compiler-tool setup completed. The new
  61-line test executes the current operations selection prepare/publication/
  release helpers with controlled composition, reference and RCU backends.
  Existing controls cover generation-state failures and stack-dependent release
  decisions. These are host tests; no guest ran.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 12 `EvolutionProgress` declarations, including qualified `Steps.*`
  names, and the first seven `Availability` declarations have one row and
  their complete source signatures. The five remaining `Availability` inverse/
  return declarations are explicitly deferred to F2.
- `git diff --check`: passed for the owned mapping and test paths.

Only `formal/mapping.md` and the new focused host test change in this increment.
No native controller-work bound, scheduling guarantee, full publication proof
or M7 closure is inferred from these controls.

## F1: fair completion and observed controller responses

This section exhausts `Core/FairProgress.lean`, `Core/EvolutionFair.lean`
and `Core/EvolutionResponse.lean`. These theorems distinguish a request slot
becoming absent in one episode from observing that episode's response while
later execution, including identifier reuse, continues. Completion may abort;
no theorem here promises that every proposed switch commits.

`WeaklyFair` assumes an eventually productive turn whenever the chosen work
measure stays unfinished. `BoundedTurns` assumes a productive turn inside each
unfinished scheduling window. Merely scheduling a native thread is not yet a
proof that it performs productive finite work. The gap is a number of model
transitions, not elapsed time. No new scheduler, cap, timeout or runtime
observation flag is introduced to enforce these premises.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| rank_le | A nonincreasing natural rank at any later time is at most its rank at the chosen start. | `Replacement.FairProgress.rank_le`; `formal/Core/FairProgress.lean:15` | none; arithmetic induction on a state-stream rank | none | FC1: no native rank/progress certificate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| eventually_zero | Nonincrease, strict productive decrease and WeaklyFair imply rank reaches zero. | `Replacement.FairProgress.eventually_zero`; `formal/Core/FairProgress.lean:22` | none; generic conditional scheduler/rank theorem | none | FC1, FC2: productive fairness is assumed, not proved for Linux.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| bounded_zero | With BoundedTurns gap, such a rank reaches zero by initial rank times gap. | `Replacement.FairProgress.bounded_zero`; `formal/Core/FairProgress.lean:41` | none; conditional bounded-scheduling rank theorem | none | FC1, FC2: gap counts model transitions; no native or wall-clock gap bound.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| episode_actual | Every episode work/foreign step is an actual retained joined-machine step. | `Replacement.Evolution.episode_actual`; `formal/Core/EvolutionFair.lean:17` | none; erasure from EpisodeStep to RetainedStep | none | FC3: actual denotes the Lean relation; native execution bridge remains open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| episode_nonincrease | Episode work decreases fuel; foreign steps preserving the request cannot increase it. | `Replacement.Evolution.episode_nonincrease`; `formal/Core/EvolutionFair.lean:24` | none; case analysis over the modeled episode relation | none | FC1, FC3: no extracted native request fuel or per-transition classification.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| fuel_zero | Episode fuel is zero exactly when its request slot is absent. | `Replacement.Evolution.fuel_zero`; `formal/Core/EvolutionFair.lean:31` | none; equation for the proof request-map measure | none | FC1, FC4: no runtime request-slot representation or fuel counter is required.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| work_enabled | Any outstanding well-formed request has work available: abort if pending, respond if decided. | `Replacement.Evolution.work_enabled`; `formal/Core/EvolutionFair.lean:39` | `kernel/kernel/ebpfos/operations.c:525`, `bpf_operations_global_prepare`, and `kernel/kernel/ebpfos/operations.c:549`, `bpf_operations_global_release`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `runtime/link/component_version.c:651`, `update_link` | tests/test_operations_preparation.py::test_operations_preparation_keeps_running_selection (private-candidate diagnostic); tests/test_entry_switch_state.py::test_entry_switch_stale_and_failed_publication (generation-state diagnostic) | FC2, FC3: private cleanup and API return are partial analogues; existence does not imply native scheduling or termination.  Code/test path status: [M18](#M18), [M21](#M21), [M23](#M23), [M47](#M47), [M51](#M51). Existing theorem premises and gap remain.  Named test entry absent from the cited current files: `test_entry_switch_stale_and_failed_publication`, `test_operations_preparation_keeps_running_selection`; historical result is not current coverage. |
| fair_completion | A WeaklyFair episode run eventually has no request in its chosen slot. | `Replacement.Evolution.fair_completion`; `formal/Core/EvolutionFair.lean:64` | none for native fair completion; related `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | FC2, FC3: closure can abort and assumes a one-episode stream; no arbitrary Linux scheduler guarantee.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| bounded_completion | With BoundedTurns, that request is absent by initial work fuel times gap. | `Replacement.Evolution.bounded_completion`; `formal/Core/EvolutionFair.lean:75` | none for a native transition bound; related `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | FC1, FC2: native private-step cost and productive scheduling gaps are unproved.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| fair_running_system | The same well-formed fair episode stream preserves joined infinite safety and eventually closes its request. | `Replacement.Evolution.fair_running_system`; `formal/Core/EvolutionFair.lean:88` | none for the full safety/liveness conjunction; related `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | FC2, FC3: explicit scheduler assumption plus all native safety/retention bridges are still required.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| actual_step | Erasing any Watch transition yields its actual retained running step. | `Replacement.Evolution.Response.actual_step`; `formal/Core/EvolutionResponse.lean:33` | none; proof-observation erasure | none | FC3, FC4: Watch is ghost evidence; no native observation bridge.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| preservation | A valid Watch transition preserves that an uncompleted watch has a pending request. | `Replacement.Evolution.Response.preservation`; `formal/Core/EvolutionResponse.lean:41` | none; validity invariant of the ghost observation | none | FC4: this is not a new runtime acceptance check.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| zero_completed | For a valid watch, zero watch fuel implies the watched episode completed. | `Replacement.Evolution.Response.zero_completed`; `formal/Core/EvolutionResponse.lean:53` | none; proof-observation fuel lemma | none | FC1, FC4: ghost completion/fuel have no product counter or stored bit.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| fuel_le | Watch fuel never exceeds its underlying request fuel. | `Replacement.Evolution.Response.fuel_le`; `formal/Core/EvolutionResponse.lean:60` | none; arithmetic fact for the ghost completion flag | none | FC1, FC4: no native fuel representation to test.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| productive_decreases | Productive work before completion strictly decreases watch fuel. | `Replacement.Evolution.Response.productive_decreases`; `formal/Core/EvolutionResponse.lean:63` | none; proof-measure comparison for WorkStep | none | FC1, FC4: not a termination certificate for native private work.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| nonincrease | Every watch step is nonincreasing in watch fuel, including arbitrary later execution. | `Replacement.Evolution.Response.nonincrease`; `formal/Core/EvolutionResponse.lean:71` | none; case analysis over ghost watch transitions | none | FC1, FC4: later requests may change; the observed episode stays completed.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| newly_completed | A false-to-true completion step has an explicit matching success-or-abort response event. | `Replacement.Evolution.Response.newly_completed`; `formal/Core/EvolutionResponse.lean:78` | none for Watch/event correspondence; synchronous-return analogue `runtime/link/component_version.c:651`, `update_link` | none | FC4, FC5: no full kernel execution-to-response-label/identifier bridge.  Code/test path status: [M23](#M23). Existing theorem premises and gap remain. |
| completed_step | Once completed, the watch stays completed across any subsequent allowed execution. | `Replacement.Evolution.Response.completed_step`; `formal/Core/EvolutionResponse.lean:90` | none; persistence of a past-event ghost observation | none | FC4: identifier reuse does not erase past responses; no persistent runtime latch is needed.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| valid_history | Every state of a watch run remains Valid from a Valid initial watch. | `Replacement.Evolution.Response.valid_history`; `formal/Core/EvolutionResponse.lean:101` | none; induction over ghost watch validity | none | FC3, FC4: general native annotated-history correspondence is missing.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| response_before | A watch completed after starting incomplete has a matching response strictly earlier in its trace. | `Replacement.Evolution.Response.response_before`; `formal/Core/EvolutionResponse.lean:109` | none for the full event-history statement; related `runtime/link/component_version.c:651`, `update_link` | none | FC4, FC5: syscall return controls do not prove all model response traces.  Code/test path status: [M23](#M23). Existing theorem premises and gap remain. |
| fair_response | Starting incomplete and pending, a WeaklyFair watch run contains an actual matching response event. | `Replacement.Evolution.Response.fair_response`; `formal/Core/EvolutionResponse.lean:126` | none for native fair response; related `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update`; `runtime/link/component_version.c:651`, `update_link` | none | FC2, FC3, FC5: response may report abort; productive fairness and native progress remain assumptions.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| bounded_response | With BoundedTurns, that response occurs strictly before initial request fuel times gap. | `Replacement.Evolution.Response.bounded_response`; `formal/Core/EvolutionResponse.lean:140` | none for native bounded response; related `runtime/link/component_version.c:651`, `update_link` | none | FC1, FC2, FC5: model event bound, with no Linux time/scheduling or step-cost guarantee.  Code/test path status: [M23](#M23). Existing theorem premises and gap remain. |
| fair_running_system | The same well-formed fair Watch stream preserves joined infinite safety and contains a matching response. | `Replacement.Evolution.Response.fair_running_system`; `formal/Core/EvolutionResponse.lean:156` | none for the complete native safety/response theorem; related `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | FC2, FC3, FC4: admitted contracts, ownership, native execution and fairness bridges remain explicit.  Code/test path status: [M18](#M18). Existing theorem premises and gap remain. |
| unfair_stutter | A well-formed pending machine has a constant silent Watch run that is not WeaklyFair for productive work. | `Replacement.Evolution.Response.unfair_stutter`; `formal/Core/EvolutionResponse.lean:178` | none; checked infinite starvation counterexample in the calculus | none | FC6: no assertion that a particular Linux run starves; finite idle tests cannot prove an infinite counterexample.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |

### Gaps

- **FC1 - native progress measure:** the decreasing natural ranks and
  `workFuel`/watch fuel are mathematical certificates. There is no identified
  extraction relating every native preparation, cleanup, lock wait and return
  to a terminating productive model step. These arithmetic/erasure lemmas have
  no product counter or second executor to test. Forward safety simulation
  alone permits infinite native stuttering and does not establish progress.
- **FC2 - productive scheduling:** no mechanism in the inspected runtime,
  componentizer, eBPFOS kernel or AOT paths establishes these `WeaklyFair` or
  `BoundedTurns` premises for all actual native histories. Existing Linux
  scheduling and an eventual finite test return do not supply that certificate.
  `bounded_zero`/`bounded_completion` use a non-strict upper bound for the
  state reaching zero/closure; `bounded_response` places the response event
  strictly before initial fuel times the scheduling gap. None is a wall-clock
  deadline. Work may end in abort without ever enabling successful commit.
- **FC3 - actual joined execution:** `EpisodeStep` classifies one invoked
  episode's work and request-preserving foreign transitions. Its `actual`
  projection is the Lean `RetainedStep`, not a complete native execution bridge.
  Existing operations candidate release, generation-state failure handling and
  `bpf_entry_link_update` cleanup/return paths implement parts of that intent.
  They do not discharge arbitrary object/lease/scoped-memory histories, held
  rollback ownership, native step termination or the shared binding-store
  correspondence needed by the full safety/liveness conjunction. The synchronous
  `bpf_entry_link_update` API exposes no resumable model request or separate
  per-request abort operation; error cleanup alone does not prove enabled abort
  or response from every intermediate native state.
- **FC4 - observation, not mediation:** `Watch.completed`, validity and watch
  fuel are proof observations of one episode. After completion, arbitrary actual
  work and identifier reuse can continue while the old response remains an
  observed fact. No stored native flag or new request registry is required by
  these ghost lemmas. This module's annotated-run relation is a premise; the
  canonical trace-derived annotation and equivalence are established separately
  in `Core/EvolutionObserve.lean`, mapped in the canonical-trace section below.
- **FC5 - returned result and response event:** runtime `update_link` propagates
  `bpf_link_update` results and frees its temporary arrays; kernel
  `bpf_entry_link_update` cleans up private preparation and returns its error.
  These synchronous success/error paths are only analogues of model responses.
  There is no general source-to-native event labelling/episode identity bridge
  proving every actual response and its trace position. Existing KVM controller
  return-code checks and host helper controls cannot establish productive
  fairness or the quantified response bound. Poisoned publication errors are
  not an assumption-free private abort.
- **FC6 - starvation counterexample:** `unfair_stutter` constructs an admissible
  infinite silent model run with a pending request and refutes productive weak
  fairness on that stream. It rules out unconditional liveness from these
  static safety conditions. A finite host sleep, forced scheduling fixture or
  timeout would neither exercise a product implementation of this mathematical
  stream nor establish its infinite claim; its test entry remains `none`.

No new test is added. Existing focused controls exercise the identified private
cleanup and generation-result mechanisms. The remaining `none` entries are
conditional scheduler results, ghost observations, arithmetic helpers or missing
progress/event-refinement certificates; an under-80-line fixture assuming those
relations would not test their implementation.

### Exact statements checked in this section

`formal/Core/FairProgress.lean`, namespace `Replacement.FairProgress`:

```lean
theorem rank_le (rank : Nat → Nat) (decreases : ∀ n, rank (n + 1) ≤ rank n)
    {start time : Nat} (after : start ≤ time) : rank time ≤ rank start

theorem eventually_zero (rank : Nat → Nat) (work : Nat → Prop)
    (nonincrease : ∀ n, rank (n + 1) ≤ rank n)
    (productive : ∀ n, work n → rank (n + 1) < rank n)
    (fair : WeaklyFair rank work) : ∃ time, rank time = 0

theorem bounded_zero (rank : Nat → Nat) (work : Nat → Prop) (gap : Nat)
    (nonincrease : ∀ n, rank (n + 1) ≤ rank n)
    (productive : ∀ n, work n → rank (n + 1) < rank n)
    (scheduled : BoundedTurns rank work gap) :
    ∃ time, time ≤ rank 0 * gap ∧ rank time = 0
```

`formal/Core/EvolutionFair.lean`, namespace `Replacement.Evolution`:

```lean
theorem episode_actual {body certificate invariants layout held id s u event}
    (step : @EpisodeStep body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s event u

theorem episode_nonincrease {body certificate invariants layout held id s u event}
    (step : @EpisodeStep body certificate invariants layout held id s event u) :
    workFuel u id ≤ workFuel s id

theorem fuel_zero (s : Machine) (id : Nat) : workFuel s id = 0 ↔ s.requests id = none

theorem work_enabled {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (id : Nat) (outstanding : s.requests id ≠ none) :
    ∃ event u, WorkStep certificate invariants layout held id s event u

theorem fair_completion {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (run : Run (@EpisodeStep body certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    ∃ time, (states time).requests id = none

theorem bounded_completion {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (gap : Nat)
    (run : Run (@EpisodeStep body certificate invariants layout held id) states labels)
    (scheduled : FairProgress.BoundedTurns (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels) gap) :
    ∃ time, time ≤ workFuel (states 0) id * gap ∧ (states time).requests id = none

theorem fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (run : Run (EpisodeStep certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => workFuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ time, (states time).requests id = none)
```

`formal/Core/EvolutionResponse.lean`, namespace `Replacement.Evolution.Response`:

```lean
theorem actual_step {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u) :
    RetainedStep certificate invariants layout held s.running event u.running

theorem preservation {body certificate invariants layout held id s u event}
    (valid : Valid s id) (step : @Step body certificate invariants layout held id s event u) : Valid u id

theorem zero_completed (s : Watch) (id : Nat) (valid : Valid s id) (zero : fuel s id = 0) : s.completed = true

theorem fuel_le (s : Watch) (id : Nat) : fuel s id ≤ workFuel s.running id

theorem productive_decreases {body certificate invariants layout held id s u event}
    (unfinished : s.completed = false)
    (work : @WorkStep body certificate invariants layout held id s.running event u.running) :
    fuel u id < fuel s id

theorem nonincrease {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u) : fuel u id ≤ fuel s id

theorem newly_completed {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u)
    (before : s.completed = false) (after : u.completed = true) :
    ∃ decision, event = some (.switching (.response id decision))

theorem completed_step {body certificate invariants layout held id s u event}
    (step : @Step body certificate invariants layout held id s event u)
    (closed : s.completed = true) : u.completed = true

theorem valid_history {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation) (initial : Valid (states 0) id)
    (run : Run (@Step body certificate invariants layout held id) states labels) : ∀ n, Valid (states n) id

theorem response_before {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (time : Nat) (completed : (states time).completed = true) :
    ∃ turn decision, turn < time ∧ labels turn = some (.switching (.response id decision))

theorem fair_response {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    ∃ turn decision, labels turn = some (.switching (.response id decision))

theorem bounded_response {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation) (gap : Nat)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels)
    (scheduled : FairProgress.BoundedTurns (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels) gap) :
    ∃ turn decision, turn < workFuel (states 0).running id * gap ∧
      labels turn = some (.switching (.response id decision))

theorem fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0).running)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (Step certificate invariants layout held id) states labels)
    (fair : FairProgress.WeaklyFair (fun n => fuel (states n) id)
      (Productive certificate invariants layout held id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n).running) ∧
    InfiniteVersionConsistent body (fun n => (states n).running.system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n).running) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).running.system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision)))

theorem unfair_stutter {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat) (s : Machine)
    (wf : WellFormed certificate invariants layout s) (pending : s.requests id ≠ none) :
    Run (Step certificate invariants layout held id) (fun _ => ⟨s, false⟩) (fun _ => none) ∧
    ¬ FairProgress.WeaklyFair (fun _ => fuel ⟨s, false⟩ id)
      (Productive certificate invariants layout held id (fun _ => ⟨s, false⟩) (fun _ => none))
```

### Validation of the fair-completion/response increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `/workspaces/.agent-state/full-test/venv/bin/python -m pytest -q tests/test_operations_preparation.py tests/test_entry_switch_state.py`:
  **2 passed in 2.12s** after shared compiler-tool setup. These existing host
  controls exercise actual private-selection preparation/release bodies and
  generation-state result handling with controlled backends. They do not test
  scheduler fairness, infinite runs or native response-event correspondence.
- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- All 3 `FairProgress`, 7 `EvolutionFair` and 14 `EvolutionResponse`
  declarations have exactly one row, their source locations and complete
  signatures, including all scheduling, initial-state and run premises.
- `git diff --check`: passed for `formal/mapping.md`.

Only the mapping changes. No new test, KVM execution, runtime scheduler rule,
observation latch, native completion bound or M7 closure is inferred.

## F1: canonical trace annotation and per-invocation responses

This section exhausts `Core/EvolutionObserve.lean` and
`Core/EvolutionTraceProgress.lean`, namespace
`Replacement.Evolution.Response`, including the named private helper
`switch_invoked`. Its compiled Lean name is recorded in the table.

`actual_partition` derives the work/foreign classification from actual model
steps; `observe_equivalence` and `observation_unique` derive and uniquely fix
the response observation from the event history. A caller supplies no extra
watch stream or per-step classification to the trace-level results. These
closed proof obligations do not close the separate native execution/event
bridge. The `seen` recurrence is proof evidence, not an implementation flag.

Suffix and invocation results restart that observation at a chosen pending
position, so repeated identifiers are tracked as separate episodes. Every
chosen suffix still has its own explicit productive scheduling premise.

| theorem | statement (short) | Lean name and file | implementing code (file:line, function) | test that exercises it (test path, or "none") | gap  2026-11-21 implementation/test correspondence |
|---|---|---|---|---|------|
| switch_partition | An actual switch step with an outstanding id is its RequestWork or preserves the request without its response. | `Replacement.Evolution.Response.switch_partition`; `formal/Core/EvolutionObserve.lean:20` | none; derived classification of the Lean SwitchStep relation | none | TO1: no runtime request-map classifier or native transition correspondence.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| lift_request_work | A retained switching step with projected RequestWork is that request's WorkStep. | `Replacement.Evolution.Response.lift_request_work`; `formal/Core/EvolutionObserve.lean:53` | none; proof lifting between model relations | none | TO1: actual means the retained calculus relation, not a proved native execution step.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| actual_partition | Every actual retained step for an outstanding id is WorkStep or request-preserving nonresponse interference. | `Replacement.Evolution.Response.actual_partition`; `formal/Core/EvolutionObserve.lean:68` | none; classification derived from the joined transition constructors | none | TO1: no extra model classification premise; native step/event bridge remains open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| productive_iff | For an actual outstanding request, WorkStep is equivalent to strict workFuel decrease. | `Replacement.Evolution.Response.productive_iff`; `formal/Core/EvolutionObserve.lean:87` | none; semantic equivalence of model work and its finite measure | none | TO1: no native fuel representation, private-step termination or progress certificate.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| preserved_request_no_response | An actual step preserving an outstanding request cannot emit its matching response. | `Replacement.Evolution.Response.preserved_request_no_response`; `formal/Core/EvolutionObserve.lean:100` | none; derived model request/event coherence | none | TO1: native request identity and response-event labelling are not extracted.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| step_latch | A valid Watch step updates completion by old completion OR a matching response. | `Replacement.Evolution.Response.step_latch`; `formal/Core/EvolutionObserve.lean:111` | none; recurrence of the proof observation | none | TO2: no runtime latch is required; this does not instrument actual call paths.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| responds_iff | The observation predicate is true exactly for an explicit response with this id and some decision. | `Replacement.Evolution.Response.responds_iff`; `formal/Core/EvolutionObserve.lean:126` | none; finite predicate on model observation constructors | none | TO2: source/native response labelling is a separate bridge.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| seen_iff | The trace-derived observation is true exactly when an earlier position contains a matching response. | `Replacement.Evolution.Response.seen_iff`; `formal/Core/EvolutionObserve.lean:143` | none; induction over mathematical event-stream prefixes | none | TO2: past-event observation, not new stored runtime state.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| observe_step | An actual retained step lifts to the canonical Watch step from a valid canonical observation. | `Replacement.Evolution.Response.observe_step`; `formal/Core/EvolutionObserve.lean:162` | none; canonical annotation of a model step | none | TO1, TO2: supplied native event correspondence is still missing.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| observe_run | Every actual retained run starting with a pending request has its canonical Watch run, including later id reuse. | `Replacement.Evolution.Response.observe_run`; `formal/Core/EvolutionObserve.lean:180` | none; constructive annotation of the existing state/event stream | none | TO2: no additional model scheduling/shape condition; native execution refinement remains open.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| unheld_step | Every joined Evolution step is retained when the held checkpoint list is empty. | `Replacement.Evolution.Response.unheld_step`; `formal/Core/EvolutionObserve.lean:194` | none; vacuous checkpoint protection plus the existing residency transition form | none | TO3: empty held checkpoints do not remove native object/code lifetime obligations.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| observe_unheld_run | Every unheld joined run starting pending has its canonical Watch run. | `Replacement.Evolution.Response.observe_unheld_run`; `formal/Core/EvolutionObserve.lean:201` | none; annotation after empty-checkpoint lifting | none | TO2, TO3: does not imply rollback availability without retained saved providers.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| observe_equivalence | For an initially pending id, canonical annotated runs and actual retained runs are exactly equivalent. | `Replacement.Evolution.Response.observe_equivalence`; `formal/Core/EvolutionObserve.lean:210` | none; erasure/lifting equivalence inside the calculus | none | TO1, TO2: no hidden model classification premise; no general native trace decoder.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| observation_unique | An initially incomplete pending Watch run has completion exactly equal to the trace-derived seen predicate. | `Replacement.Evolution.Response.observation_unique`; `formal/Core/EvolutionObserve.lean:221` | none; uniqueness of valid proof observations | none | TO2: later id reuse cannot erase past response history; no discretionary ghost completion.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| trace_work_iff | On an initially pending actual run, traceWork equals Productive on its canonical Watch stream. | `Replacement.Evolution.Response.trace_work_iff`; `formal/Core/EvolutionTraceProgress.lean:13` | none; equivalence derived from strict request-fuel decrease | none | TO1, TO2: no native private-work/progress bridge.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| trace_fair_response | An initially pending actual run with trace productive weak fairness contains a matching success-or-abort response. | `Replacement.Evolution.Response.trace_fair_response`; `formal/Core/EvolutionTraceProgress.lean:26` | none for native fair response; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO1, TO5: explicit productive fairness and native termination/event refinement remain unproved.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| trace_bounded_response | With bounded productive turns, that response occurs before initial workFuel times gap. | `Replacement.Evolution.Response.trace_bounded_response`; `formal/Core/EvolutionTraceProgress.lean:37` | none for the native bound; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO5: model transition bound; no wall-clock or native scheduling gap bound.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| trace_fair_running_system | The same initially well-formed retained trace preserves joined infinite safety and contains a response under trace fairness. | `Replacement.Evolution.Response.trace_fair_running_system`; `formal/Core/EvolutionTraceProgress.lean:51` | none for the complete native conjunction; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO1, TO5: arbitrary object/lease/scope safety and productive native scheduling still need bridges.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| suffix_fair_response | Any pending state with fairness for its shifted trace has a matching response at or after that start. | `Replacement.Evolution.Response.suffix_fair_response`; `formal/Core/EvolutionTraceProgress.lean:71` | none; restarting the proof observation on a trace suffix | none | TO4, TO5: the suffix has its own productive fairness premise.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| suffix_bounded_response | With bounded turns for that suffix, start <= response turn < start + current workFuel*gap. | `Replacement.Evolution.Response.suffix_bounded_response`; `formal/Core/EvolutionTraceProgress.lean:82` | none; shifted trace bound | none | TO4, TO5: bound uses fuel at the chosen pending state, not an earlier episode.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| switch_invoked | An actual invocation step in the plain switch machine leaves its request slot present. | `_private.Core.EvolutionTraceProgress.0.Replacement.Evolution.Response.switch_invoked`; `formal/Core/EvolutionTraceProgress.lean:94` | none; private helper about the SwitchStep invocation constructor | none | TO1, TO6: private compiled name checked; native request-map/event correspondence missing.  Model-only connection; no concrete implementation or test supplied by this row. Existing theorem premises and gap remain. |
| invoked_pending | An actual joined step labelled with this invocation leaves its request slot present. | `Replacement.Evolution.Response.invoked_pending`; `formal/Core/EvolutionTraceProgress.lean:101` | none for native pending-request representation; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO1, TO4: model invocation is tied to its actual step, not an arbitrary label alone.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| invocation_fair_response | An invocation at start has a later matching response under fairness of its post-invocation suffix. | `Replacement.Evolution.Response.invocation_fair_response`; `formal/Core/EvolutionTraceProgress.lean:117` | none for native per-invocation fair response; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO4, TO5: repeated ids are tracked by invocation position; fairness must hold for that suffix.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |
| invocation_bounded_response | Its response satisfies start < turn < start+1+post-invocation workFuel*gap under bounded suffix turns. | `Replacement.Evolution.Response.invocation_bounded_response`; `formal/Core/EvolutionTraceProgress.lean:128` | none for the native per-invocation bound; related `runtime/link/component_version.c:651`, `update_link`; `kernel/kernel/ebpfos/function_entries.c:785`, `bpf_entry_link_update` | none | TO4, TO5: post-invocation state supplies the fuel; no Linux latency guarantee.  Code/test path status: [M18](#M18), [M23](#M23). Existing theorem premises and gap remain. |

### Gaps

- **TO1 - actual means model actual:** classification, work-measure
  equivalence and invocation coherence are derived for `SwitchStep`,
  `Evolution.Step` and `RetainedStep`. No general native decoder proves that
  every intermediate kernel/runtime state, request slot, private action and
  response label corresponds to those relations. Kernel update cleanup and
  runtime `update_link` return values provide parts of the intended mechanism,
  not a native request classifier or a certificate that native private work
  terminates. A safety simulation permitting arbitrary native stuttering would
  still be insufficient for liveness.
- **TO2 - canonical observation is proved:** inside the calculus, annotation
  adds no scheduling or step-shape restriction, and every initially incomplete
  pending valid Watch run has the same trace-derived completion observation.
  There is no discretionary ghost step choosing success or completion. The
  `seen` bit records whether a matching response occurred earlier, including
  across later identifier reuse. No runtime bit, log consumer or per-call check
  is needed to implement these mathematical observations. Their product test
  entries are `none`; a second trace interpreter would test a duplicate model.
- **TO3 - no checkpoint is a vacuous retention condition:** an empty held
  checkpoint list protects no additional saved providers. `unheld_step` proves
  the required residency transition form from the existing joined step. It
  does not allow reclamation of code still held by live object tables or active
  operations, prove arbitrary native lifetime correctness, or guarantee return
  to code that was never retained. No new runtime checkpoint wrapper is implied.
- **TO4 - episode positions and offsets:** suffix results start from an actual
  pending state. Invocation results derive that fact from the actual labelled
  invocation and start their suffix at `start+1`. Their response satisfies
  `start < turn`; the bounded result uses
  `turn < start+1+workFuel(states(start+1),id)*gap`. Earlier responses with the
  same id cannot satisfy this later episode. A fairness premise for one old
  episode is not a theorem of fairness for every later reuse. Native request
  identity, event labelling and all invocation/response histories remain open.
- **TO5 - conditional response guarantees:** weak fairness or bounded
  productive turns is still explicit for the chosen trace/suffix. Trace work
  means strict decrease of the pending request's finite measure before its
  first matching response. Linux scheduling a thread, finite host completion
  or successful KVM controller return does not prove that productive-work
  assumption, native step termination or a bounded scheduling gap. Response may
  report abort. The joined safety conjunction also retains its source/native
  memory, scope, dependency and ownership obligations. No measured latency or
  unconditional successful commit is claimed.
- **TO6 - named private declaration:** the source helper is
  `Replacement.Evolution.Response.switch_invoked` within its own module. Lean's
  imported environment exposes its checked name as
  `_private.Core.EvolutionTraceProgress.0.Replacement.Evolution.Response.switch_invoked`.
  It is included in this inventory rather than omitted by a public-only scan.
  Its imported private name is included in the inventory.

No test is added. All declarations here are proof-level classification,
observation, arithmetic transport or conditional infinite-trace results. The
missing native request/event/progress bridge cannot be exercised by a focused
under-80-line no-KVM test without assuming the relations it must establish.
The Lean build checks the actual proofs instead of adding a surrogate model.

### Exact statements checked in this section

`formal/Core/EvolutionObserve.lean`, namespace `Replacement.Evolution.Response`:

```lean
theorem switch_partition {s u : SwitchMachine} {event : Option SwitchObservation}
    (actual : SwitchStep s event u) (id : Nat) (present : s.requests id ≠ none) :
    RequestWork id (s.requests id) event (u.requests id) ∨
      (u.requests id = s.requests id ∧ responds id (event.map RunningObservation.switching) = false)

theorem lift_request_work {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s
      (event.map RunningObservation.switching) u)
    (work : RequestWork id (s.requests id) event (u.requests id)) :
    WorkStep certificate invariants layout held id s (event.map RunningObservation.switching) u

theorem actual_partition {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) :
    WorkStep certificate invariants layout held id s event u ∨
      (u.requests id = s.requests id ∧ responds id event = false)

theorem productive_iff {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) :
    WorkStep certificate invariants layout held id s event u ↔ workFuel u id < workFuel s id

theorem preserved_request_no_response {body certificate invariants layout held id s u event}
    (actual : @RetainedStep body certificate invariants layout held s event u)
    (present : s.requests id ≠ none) (same : u.requests id = s.requests id) :
    responds id event = false

theorem step_latch {body certificate invariants layout held id s u event}
    (valid : Valid s id) (step : @Step body certificate invariants layout held id s event u) :
    u.completed = (s.completed || responds id event)

theorem responds_iff (id : Nat) (event : Option RunningObservation) :
    responds id event = true ↔ ∃ decision, event = some (.switching (.response id decision))

theorem seen_iff (id : Nat) (labels : Nat → Option RunningObservation) (n : Nat) :
    seen id labels n = true ↔
      ∃ turn decision, turn < n ∧ labels turn = some (.switching (.response id decision))

theorem observe_step {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (n : Nat)
    (valid : Valid (observe id states labels n) id)
    (actual : @RetainedStep body certificate invariants layout held (states n) (labels n) (states (n + 1))) :
    Step certificate invariants layout held id (observe id states labels n) (labels n) (observe id states labels (n + 1))

theorem observe_run {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels) :
    Run (Step certificate invariants layout held id) (observe id states labels) labels

theorem unheld_step {body certificate invariants layout s u event}
    (actual : @Evolution.Step body certificate invariants layout s event u) :
    RetainedStep certificate invariants layout [] s event u

theorem observe_unheld_run {body certificate invariants layout id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@Evolution.Step body certificate invariants layout) states labels) :
    Run (Step certificate invariants layout [] id) (observe id states labels) labels

theorem observe_equivalence {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none) :
    Run (Step certificate invariants layout held id) (observe id states labels) labels ↔
      Run (@RetainedStep body certificate invariants layout held) states labels

theorem observation_unique {body certificate invariants layout held id}
    (states : Nat → Watch) (labels : Nat → Option RunningObservation)
    (initial : (states 0).completed = false) (pending : (states 0).running.requests id ≠ none)
    (run : Run (@Step body certificate invariants layout held id) states labels) :
    ∀ n, (states n).completed = seen id labels n
```

`formal/Core/EvolutionTraceProgress.lean`, namespace `Replacement.Evolution.Response`:

```lean
theorem trace_work_iff {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels) (n : Nat) :
    traceWork id states labels n ↔
      Productive certificate invariants layout held id (observe id states labels) labels n

theorem trace_fair_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id states labels) (traceWork id states labels)) :
    ∃ turn decision, labels turn = some (.switching (.response id decision))

theorem trace_bounded_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (gap : Nat)
    (pending : (states 0).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id states labels) (traceWork id states labels) gap) :
    ∃ turn decision, turn < workFuel (states 0) id * gap ∧
      labels turn = some (.switching (.response id decision))

theorem trace_fair_running_system {body : Body} (certificate : ScopeCertificate body) (invariants : RepresentationInvariants)
    (layout : Provider → Entry → Nat) (held : List RollbackCapability) (id : Nat)
    (states : Nat → Machine) (labels : Nat → Option RunningObservation)
    (wf : WellFormed certificate invariants layout (states 0))
    (pending : (states 0).requests id ≠ none)
    (run : Run (RetainedStep certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id states labels) (traceWork id states labels)) :
    (∀ n, WellFormed certificate invariants layout (states n)) ∧
    InfiniteVersionConsistent body (fun n => (states n).system.world.machine)
      (fun n => (labels n).bind operationObservation) ∧
    Run AtomicStep (fun n => atomic (states n)) (fun n => (labels n).bind switchObservation) ∧
    (∀ scope, Run (IsolatedStep body certificate.regions scope)
      (fun n => scopeView certificate.regions scope (states n).system.world.machine)
      (fun n => scopeLabel scope ((labels n).bind operationObservation))) ∧
    (∃ turn decision, labels turn = some (.switching (.response id decision)))

theorem suffix_fair_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start : Nat)
    (pending : (states start).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id (fun n => states (start + n)) (fun n => labels (start + n)))
      (traceWork id (fun n => states (start + n)) (fun n => labels (start + n)))) :
    ∃ turn decision, start ≤ turn ∧ labels turn = some (.switching (.response id decision))

theorem suffix_bounded_response {body certificate invariants layout held id}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start gap : Nat)
    (pending : (states start).requests id ≠ none)
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id (fun n => states (start + n)) (fun n => labels (start + n)))
      (traceWork id (fun n => states (start + n)) (fun n => labels (start + n))) gap) :
    ∃ turn decision, start ≤ turn ∧ turn < start + workFuel (states start) id * gap ∧
      labels turn = some (.switching (.response id decision))

private theorem switch_invoked {s u : SwitchMachine} {id scope}
    (actual : SwitchStep s (some (.invoke id scope)) u) : u.requests id ≠ none

theorem invoked_pending {body certificate invariants layout s u event id scope}
    (actual : @Evolution.Step body certificate invariants layout s event u)
    (invoked : event = some (.switching (.invoke id scope))) : u.requests id ≠ none

theorem invocation_fair_response {body certificate invariants layout held id scope}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start : Nat)
    (invoked : labels start = some (.switching (.invoke id scope)))
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (fair : FairProgress.WeaklyFair (traceFuel id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))
      (traceWork id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))) :
    ∃ turn decision, start < turn ∧ labels turn = some (.switching (.response id decision))

theorem invocation_bounded_response {body certificate invariants layout held id scope}
    (states : Nat → Machine) (labels : Nat → Option RunningObservation) (start gap : Nat)
    (invoked : labels start = some (.switching (.invoke id scope)))
    (run : Run (@RetainedStep body certificate invariants layout held) states labels)
    (scheduled : FairProgress.BoundedTurns (traceFuel id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n)))
      (traceWork id (fun n => states (start + 1 + n)) (fun n => labels (start + 1 + n))) gap) :
    ∃ turn decision, start < turn ∧ turn < start + 1 + workFuel (states (start + 1)) id * gap ∧
      labels turn = some (.switching (.response id decision))
```

### Validation of the canonical-trace increment

Validated in `yunwei356/ebpfos-dev` on 2026-11-03 UTC:

- `make formal`: **Build completed successfully**, via
  `/workspaces/elan/bin/lake build --wfail`.
- A temporary Lean command importing `Core.EvolutionTraceProgress` inspected
  the compiled environment and confirmed the private name
  `_private.Core.EvolutionTraceProgress.0.Replacement.Evolution.Response.switch_invoked`.
  The successful probe used `ELAN_HOME=/workspaces/elan` and ASCII `<-` syntax.
- The first auxiliary name probe failed after shell encoding changed its Lean
  arrow to `?`; it also downloaded a duplicate default toolchain. The corrected
  probe passed. Its temporary file and unused duplicate toolchain were removed
  after checking for active readers; the existing Workspace toolchain was kept.
- All 14 `EvolutionObserve` and 10 `EvolutionTraceProgress` declarations,
  including the private helper, have one row with their exact signatures,
  source locations and Lean names.
- `git diff --check`: passed for `formal/mapping.md`.

Only the mapping changes in Git. No new test, KVM run, runtime observation
mechanism, native event decoder or M7 closure is claimed.
