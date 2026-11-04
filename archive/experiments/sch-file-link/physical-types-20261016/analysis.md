Linked in place is **238/827, with 0 links attributable to this rule**. RT independently added `set_task_cpu`; the preceding 237 bindings remain. The 22 final caller checks give 8 named bodies admitted and 14 rejected, with 0 complete graph admissions. This scoped compiler step clears all 20 false `__percpu_area` join refusals following the balancing-frame fix. The same 22 selected caller graphs now all emit, versus 2 before this rule, retaining the real `sched_balance_rq` and all newly required real scheduler definitions. [Every changed graph](compilation.csv), [counts](counts.csv), [all 23 files](files.csv), [RT's separate actual switch](../../../../experiments/rt-live/admitted-refresh-analysis.md).

The linker previously required a source LLVM type to map to exactly one destination type pointer. An already joined destination can retain distinct identified types with identical complete physical shapes. This occurred for the empty per-CPU storage placeholder and another retained empty identified type. The generic C++ rule keeps the first remapping representative and checks each additional representative with the existing recursive physical-shape comparison. Every global still needs its own matching type; each symbol retains its binding. Member widths/order, array dimensions, packing, address spaces, opaque types, source/BTF function contracts, single writable ownership and exact mapped-initializer equality retain their existing checks. No storage, pointer trust, lifetime or write authority is invented. [Rule and limits](../../../docs/idioms/compiled-unit-physical-types.md).

Eight new controls include four recovered physical-layout cases and four refusals. Every positive refuses with the old linker and passes with the corrected one; 16,388 bounded native-versus-linked host return/memory observations match while three mutable objects remain distinct. Incompatible member widths, array dimensions and packing still refuse. Existing helper identity/mutable-state, aggregate-constant and source-pointee suites pass, including the source checks for reordered members and recursive/array layouts. [Controls](controls.csv), [regressions](regressions.csv). These establish compiler diagnostics and bounded observations, not universal equivalence or kernel execution. The first control script's invalid floating-point XOR fixture and an initial wrong splitter invocation are retained raw; corrected fixtures and the actual source splitter pass.

All 22 selected caller objects now have final logical KVM verdicts. 8 named caller bodies are admitted, 14 reject, and 0 remain unchecked. **No whole graph loads and no entry is switched or invoked.** Every named-root admission remains distinct from the failed real callee or diagnostic caller that prevents complete admission. [Every exact stop and failed subprogram](functions.csv), [owner/count classes](classes.csv). This is the full selected 22-caller class, not a whole-image census.

The caller stops partition as follows:

| First stop | Callers | Owners |
|---|---:|---|
| stack pointer passed to typed reference | 4 | U/P/V |
| unknown pointer argument shape | 3 | P/V |
| compiled argument write authority | 3 | U/V |
| scalar used as pointer | 3 | V/U |
| pointer reference or trust | 3 | U/V |
| pointer index lacks lower bound | 2 | SCH/V |
| stored pointer trust or lifetime | 1 | U/V |
| Bool pointer argument shape | 1 | P/V |
| stored value lacks BTF pointer type | 1 | U/V |
| typed object variable offset | 1 | SCH/V |

A separate real KVM probe of the balancing function, reusing the complete emitted graph and changing only the diagnostic entry, rejects its map-backed input before the named body is checked: `R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_`. It adds no body-admission or rejection credit. P/U/V must establish the caller contract; map storage cannot stand in for a kernel object by assertion. The [eight named-body candidates](runtime-candidates.csv) give RT exact archived pre-entry IR and each remaining failure. None is marked whole-graph admitted or entry eligible. No newly eligible whole graph is available for RT.

The 22 caller verdicts and one provider diagnostic use four real 4-CPU/4-GiB KVM boots. Their 54 actual loader attempts include 31 retained full-log saturation retries. Capture retries receive no extra function credit. [Every loader receipt](loader-receipts.csv). The earlier [10-caller partial readback](partial-verification.csv) remains explicitly scoped; these completed records supersede its pending status.

Raw evidence: `results/sch-frame-packing-20261016-09/`, with old/new join commands, frozen C++ sources/binaries, complete IR/object/field tables, host controls, and KVM records. The [input archive](archives.csv) passes full CRC readback. Before graphs and prior compiler/image archives are reused from `results/sch-callee-closure-20261016-08/`; the preceding stack archive retains its compiler stages and two successful preparations. No whole-image batch or borrowed-tree modification. The owned build has been retired after the completed KVM evidence push, as recorded below.

The admission image remains SC's 8459-interface Linux 7.1.8 build 6, SHA256 `77147199900a2fd1f139f490406ee554faa4e99f512a7d06b140c6dc843441bd`, boot `aeda2428a840a13c3a661bbb34bcd439255c63a45771f7aba73cd34dd72f8ced`; LLVM 18.1.3/BPF v4. Its historical 2048-subprogram ceiling differs from upstream 256 and is unchanged. RT's 238 bindings belong to its separately reported coherent runtime image; their verdicts are not combined with this image's load diagnostics. No kernel change, budget increase, source-body edit, execution, timing or performance claim.


After the completed evidence push, all 3 new archives pass a second full CRC readback. [Retirement](retirement.csv) removes 2257469440 allocated bytes in 1640 regular files. Zero SCH build trees remain; all 12 stable provider paths still match their published uncompressed hashes. Borrowed SC/WK trees and every compressed raw record remain.
