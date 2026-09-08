# Source atomic execution

Exact authenticated source add64, subzero64, xadd32 and sret cmpxchg64 operations
now lower to volatile system-scope seq_cst LLVM atomics. The pass requires exact
call/declaration types, identical SSA memory operands and proved alignment.
Compare-exchange preserves both the zero flag and old value in the exact source
result layout. Unproved operands and unsupported layouts retain their original
operation. No object lifetime or writable pointer authority is inferred.

Real four-vCPU KVM used the retained pinned arena-storage kernel and existing
20-line runner. The source-generated operation passed upstream admission
(66 processed instructions), produced 197 JIT bytes, executed and returned1.
Guest checks successful and failed comparisons, old values, and final map words
9 and7, with every other word unchanged. This is a component execution result,
not BusyBox or the final authoritative workload gate.

The old generic BPF target failed on XADD return values; raw failure is retained.
The image driver now selects BPF v3 explicitly and records the ISA in its
manifest; reuse rejects a different or historical unspecified target. The test
compiler helper retains its historical generic default unless selected.

Validation:70 provenance/backend tests and10 atomic tests pass. Independent
review found packed/nonstandard-layout result alignment bugs; both were fixed
before execution and covered by rejection tests. The actual v71 source graph
produces64 lowered atomic sites, including credential reference updates; the
current transformed module passes opt-18 verification. Its sites are retained.

The corrected full image and portals pass from unchanged v71 source closures
at .build/selfhost-successor-load-image-compiler-kvm-v72b and corresponding
portals directory. LLVM marks a source atomic provider fully lowered only after
its last use disappears. Image accounting removes exactly those two providers;
all other missing providers still fail. Eleven atomic/closure tests pass.
The closure-only repair emits exactly the same operation.bin as the KVM run.
Full request integration now passes:1,466 components,138,175 canonical
instructions and7,062 compiler calls. Exact ALU32/JMP32 retry forms retain their
width, initialization register, bounds, unique control flow and captured source
bytes. The compact mutable latch has5instructions; the legacy latch has9.
99 request/provenance tests pass, including real v3 body mutation regressions.
The request manifest includes857 rebased compiler initializer fields and2
explicitly preserved runtime-initialized fields. These counts describe compiler
integration, not execution speed, application continuity or donor retirement.

Retained request: /tmp/opencode/v72b-request-complete. No full workload KVM gate
was rerun while allocation lifetime/authority remains unproved. The new real KVM
result in this batch is the197-byte atomic operation above. Allocation identity, publication/reference protection,
reclamation and ARRAY/AS0 pointer reload authority remain open.
