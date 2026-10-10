# Masked pointer words retained a pointer kind before narrow spills

Masking address bits can produce a source integer without making the verifier forget the register's pointer kind. A later byte, halfword or word stack store can then be rejected as a partial pointer spill, even though the source wanted only those low bits. Source representation and the stock abstract kind must agree at that store. [September 27 record](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## What happened

On 2026-09-27 [d9da97ad](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c) reported `invalid size of register spill`: its earlier address-space cast made a mask operand `PTR_TO_ARENA`, and the studied verifier retained that kind through the arithmetic. The retired Python packer appended a 32-bit self-move after selected masks to obtain a scalar before a narrow frame store. Its committed fixtures covered a positive word store, retained pointer dereference, intervening branch, full-width spill and a scalarization request outside the cast set. These are source/host controls; this commit names no matching KVM raw directory or new passing guest result. The verifier behavior is attributed to its recorded analysis, not a rerun here.

The patch claimed an instruction-stream proof of exactly one narrow store and a dead value afterward. The [whole historical scanner](https://github.com/eunomia-bpf/ebpfos/blob/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c/tools/component-gen/target_upstream_jit_request.py) uses a Boolean `stored` and sets it again for later narrow stores; it does not implement the stated second-store rejection. It explicitly handles ALU32 but not every ALU64 or load destination, and skips LDDW pairs without their destination effects. Inference: its stated complete liveness proof is stronger than the implemented scan. No bad guest result is claimed from these omissions; they remain unexecuted negative-control opportunities and do not authorize a current bytecode repair.

## Root cause

The earlier cast changed the register kind, while the source's masked numeric observation and narrow storage remained. The packer then attempted to recover scalar form from an incomplete bytecode-use model. The first is the reported stock rejection; the second is an inferred proof gap in the retained source, kept separate from an observed execution bug. [Commit and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## Options and trade-offs

Widening the store would retain pointer spill form but overwrite bytes the Linux source did not write. Removing the earlier cast may restore an integer kind while making the earlier pointer operation inadmissible. A true source integer extraction can preserve the exact low bits and storage width, provided all later observations and real pointer uses stay intact; generic LLVM value/use analysis costs compiler effort. The historical 32-bit move adds an instruction and truncates upper bits, so its safety depends on the claimed use scope, with no measured runtime benefit. A post-codegen scanner is cheaper than full IR reasoning but its declared proof must not exceed the operations it models. Today [design P2–P4](../design.md) and [AGENTS.md](../../AGENTS.md) require C++ source-faithful lowering and unchanged stock semantics; they exclude the retired arena tier and structure-hiding bytecode repairs. [Historical alternative](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## Decision and rule location

The old packer added the self-move for its recognized cases. The arena route is retired; [design Compilation/Verification](../design.md) own current representation and admission. The narrow-spill constraint remains a compiler fact, and the historical scan's unproved scope remains open rather than being promoted to a general Linux rule. [Arena confinement lesson](arena-confinement.md) explains the separate absence of object authority.

## Notice it early

Inspect both the emitted store width and the register kind immediately before it. Preserve high-bit numeric observations and genuine later dereferences when testing a scalar extraction. Two stores, a load or LDDW overwriting the register, and ALU64 operations are available unexecuted controls for the historical scan; an existing positive store fixture cannot establish their liveness behavior. [Whole scanner and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).
