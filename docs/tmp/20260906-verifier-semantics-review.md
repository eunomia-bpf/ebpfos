# Pointer and loop verifier review, 2026-09-06

Requested directly by the user: inspect and think carefully about the pointer and loop verifier problems. These are review findings and evidence for the internal agents to assess, not a prescribed implementation route. Preserve correctly running work. The review-time instruction authorized modifications to the existing Linux BPF verifier and assigned Astra to technical agents. That historical model assignment is superseded by the execution and continuation rules in AGENTS.md; it does not restrict the current implementation model or direct assistant repairs. At 2026-09-06T15:02Z the Workspace assistant Astra probe failed with account usage limit and OpenCode listed no Astra route. The desktop assistant host is running an actual assistant model/max verifier_design agent against this dedicated Workspace; do not report local fallback models as Astra.

## Pointer finding

The v49 raw failure at instruction 140577 adds the sign-extended vscnprintf return to the vpanic.buf map-value pointer. The actual resolved IR at lines 670795-670818 establishes, for size=1024, a return in [0,1023]: negative vsnprintf results fail the unsigned comparison after sign extension and take the size-1 arm. Caller lines 724867-724876 guard n!=0 before buf[n-1]. Hence the accessed offset is [0,1022] on the guarded path.

The implementation agent's proposed late LLVM AND with 1023 can preserve semantics only with that range proof. An arbitrary mask or clamp without a proof can change behavior. The emitted canonical BPF must retain a verifier-visible bound on the actual value used for address arithmetic; a JSON sidecar or source type alone is not understood by upstream BPF_PROG_LOAD. A [1024 x i8] GEP type is not itself an index bound, especially without inbounds. The 32 MiB arena extent is also not the individual object's extent. The measured 281 GEP shapes are candidate sites, not 281 confirmed verifier failures.

## Loop finding requiring assessment

- tools/component-gen/target_upstream_jit_request.py:2147-2160 explicitly projects typed loads to copies and removes feedback edges for verifier processing.
- Lines 2617-2625 record verifier_backedge_executions=0 and publication_requires_identity_bound_native_traversal_restoration=true.
- Lines 2637-2716 similarly replace authenticated scalar loads with zero and record a later native scalar-load restoration requirement.
- tools/component-gen/ebpfos_pointer_provenance_pass.cpp:2321-2400 recognizes pointer PHI/load/backedge shapes and requires llvm.loop.mustprogress, but this recognizer does not establish a numeric trip bound or an acyclic finite data-structure invariant.

LLVM mustprogress is NOT a termination bound: observable interaction such as volatile memory access satisfies it. A volatile self-link traversal can therefore satisfy mustprogress without terminating. Checking one iteration does not in general prove later-iteration memory safety either. SCC/DFS describes where cycles are; it is not by itself a termination or invariant proof.

The currently searched tracked source has producers and assertions for the native traversal/scalar restoration flags, but no other consumers of those exact fields. cmd/ebpfos-upstream-jit-compiler.c:429-434 submits the request instructions to upstream BPF_PROG_LOAD and lines 463-480 export its translated/JIT bytes. Therefore the observed upstream artifact certifies the projected program. This review has NOT found evidence that it also certifies the original loop/load semantics. Hash binding proves identity/integrity, not semantic equivalence. Assess whether a sound contract/consumer is missing before counting projected verification as original-program completion.

## Direction to evaluate autonomously

Prefer compiler output whose executed canonical BPF directly exposes the proven pointer bounds and loop invariants to upstream verification. Different loop classes may need different existing mechanisms: genuinely bounded loops, applicable upstream iterator contracts, or bounded work plus preserved continuation state for retries/long-lived OS work. Neither arbitrary truncation nor moving OS business logic into native helpers automatically preserves the requested semantics. Which classes and route to implement is for the internal agents to decide against the current BusyBox blocker; this review does not require unrelated formalization, a new verifier/JIT, or stopping active work.

Primary references:
- https://docs.kernel.org/bpf/verifier.html
- https://docs.kernel.org/bpf/bpf_iterators.html#open-coded-bpf-iterators
- https://llvm.org/docs/LangRef.html#llvm-loop-mustprogress-metadata
- https://llvm.org/docs/GetElementPtr.html

## Update: authorized Linux verifier design review (2026-09-06T15:13Z)

User: “我觉得改 verifier 也行, 你具体思考一下怎么做, 和底下的 agent 说. 底下的 agent 也需要用 gpt6 astra”. AGENTS.md commit 6d3685b records this update. Linux modifications being small is a preference, not a ban on verifier changes.

An actual assistant model/max technical agent in the desktop assistant session is independently checking the current Workspace kernel, which is a project-modified Linux 7.1.8 tree at b9f21ad136a09594ec22f255f2c35e7c81fd9ba2. Its initial evidence identifies existing state-containment machinery in kernel/bpf/states.c:bpf_is_state_visited for iterator/may_goto/callback loops, and a separate ordinary-loop rejection. A possible minimal extension is to reuse this existing verifier machinery for full real backedges and inductive memory-safety invariants, keeping termination/liveness a separate obligation. This is a candidate for internal agents to evaluate, not a mandated patch recipe or authorization simply to ignore infinite-loop rejection.

Correction of scope: kernel/bpf/verifier.c already contains lower_kop_proof_regions / restore_kop_proof_regions for a distinct terminal KOperation backedge path. The earlier exact-field search finding applies to the Python traversal/scalar restoration markers, not to every restoration mechanism in the project. The Astra review is examining whether this existing terminal path establishes the needed state invariant; do not generalize its restoration into a proof of arbitrary traversal loops.

For pointer ranges, inspect the actual BPF call/lowering boundary: this kernel's ordinary subprogram exit propagates the R0 abstract state, while independently verified global-function calls initialize a scalar return as unknown. A general return-range summary would need to be derived from verified bodies and cover every exit/call context; an LLVM metadata claim or hash alone is not a safety proof. The mathematical vscnprintf bound above remains a candidate for a simpler compiler-visible proof.

The implementation agents should select the smallest change that advances real BusyBox and preserves executed semantics. Existing correct work should continue. The completed Astra review follows below. It is a design handoff, not an implementation or BusyBox PASS claim.

## Completed assistant model/max design review (2026-09-06T15:17Z)

The technical subagent actually used assistant model with reasoning=max. It read the dedicated Workspace kernel at b9f21ad136a09594ec22f255f2c35e7c81fd9ba2 (Linux 7.1.8 project tree, also recorded by v49 identity.txt). The following is a concrete candidate for the internal implementation agents to assess autonomously, not a mandated sequence or a claim that code has been changed.

### Loop invariant extension in the existing verifier

kernel/bpf/states.c:bpf_is_state_visited (around line 1203) already accepts convergent iterator/may_goto/callback backedges using states_equal(..., RANGE_WITHIN). The ordinary-loop infinite-loop rejection is around line 1334. A minimal prototype can evaluate using the same machinery for ordinary real backedges under the existing eBPFOS execution semantics, while retaining the actual loads, loop body and backedge.

The containment direction is current state within cached old state, not the reverse. regsafe (around 508) checks scalar range/tnum, type and ID relationships; states_equal (around 944) also checks call frames, references and execution context. Invariant intuition: initial states belong to I; each loop-body execution starting in I is safe; every returning backedge state remains in I. This proves arbitrary iterations without enumerating them. It does not prove termination.

Reuse the existing loop=true -> hit -> add_scc_backedge path (around 1384-1466), keeping all sibling and exit branches. Do not clear branches or return whole-program success from a local loop match. Once the SCC visit entry has branches==0 and its paths are checked, propagate_backedges (around 1049) propagates precision requirements to a fixed point. Plain NOT_EXACT pruning is insufficient for an unfinished branch that may later demand an exact scalar. The source contains second-iteration unsafe-access examples. Initially accepting only invariants that the current abstract domain can close is a smaller experiment than adding general widening; improve precision only where a real failing program demonstrates the need.

### Existing component execution boundary and liveness

BPF_F_EBPFOS_COMPONENT already exists (include/uapi/linux/bpf.h:1316) with aux.ebpfos_component; evaluate reusing it instead of adding another program type. The current compiler uses BPF_PROG_TYPE_SYSCALL and BPF_F_SLEEPABLE (cmd/ebpfos-upstream-jit-compiler.c:426-427). The component flag has CONFIG_EBPFOS_BUILD, context ABI and metadata requirements (kernel/bpf/syscall.c:2935-2953), so merely setting one flag is not an integration design. Do not implicitly reinterpret every SYSCALL/SLEEPABLE program as resident OS work.

An OS safety mode establishes partial correctness: every executed operation remains safe. It does not establish eventual CAS success, lock release or scheduling fairness. Respect the actual scheduler/wait contracts; blindly injecting yield can be invalid while holding locks, under IRQ/RCU constraints, or in a non-sleepable region. Counted loops retain their bounds; pointer traversals need a stable object invariant; resident/retry loops need their real continuation/scheduling semantics. Upstream iterators promise eventual and persistent NULL. may_goto really introduces counter/timeout exits (fixups.c:1931, core.c:3403); an exhausted retry cannot be reported as a completed operation unless that matches the source semantics.

### Pointer range and lifetime obligations

The v49 return/offset range is established in the earlier IR analysis. Existing verifier mechanisms can express it: check_cond_jmp_op (verifier.c:16927), adjust_ptr_min_max_vals (14371), check_mem_access (6923). prepare_func_exit (10476) preserves ordinary subprogram R0 abstract state, whereas check_func_call (10120) initializes independently verified global-function scalar return as unknown. This is a real potential loss point, but it has NOT been established as v49's particular loss point. Trace the actual canonical BPF and preserve a proven bound in compiler output, or fix a demonstrated loss of verified range facts. A return summary must follow from all verified exits and its caller preconditions; function names, LLVM sidecars and hashes are not standalone safety proofs.

For p=p->next, each newly loaded pointer needs valid type/range and lifetime facts. Existing check_map_kptr_access (5262), check_ptr_to_btf_access (6579), ownership and reference-invalidation machinery are candidates to reuse. BTF/GEP types and an address within the 32 MiB arena do not alone prove that the specific object remains live. Loading a real arena-relative scalar and checking it before constructing an address can prove arena bounds, but must not be described as proving subobject lifetime.

### Discriminating validation examples

- A true bounded loop and n in [1,1023] accessing a 1024-byte buf[n-1] should retain their actual comparisons and pass; negative, overflowing or missing-upper-bound variants should fail.
- A traversal that re-establishes each node's valid type/range/lifetime may converge in OS safety semantics. A self-cycle is not evidence of termination. A second-iteration out-of-bounds access, use-after-free, or reference invalidated by unlocking must still fail.
- A CAS retry/idle loop may have a closed memory-safety invariant without a completion guarantee. Keep its real loop, not a single-pass projection. Ordinary non-OS verification semantics should retain their existing nontermination rejection.
- The decisive integration evidence is actual complete-loop/load verification and JIT execution in the real 4-vCPU KVM workload, then BusyBox echo, cat and sh. No such new result was produced by this review.

### Existing terminal KOperation restoration: precise scope

kernel/bpf/verifier.c:lower_kop_proof_regions (3284) / restore_kop_proof_regions (3545) do implement terminal KOperation backedge projection/restoration. Their checks include KF_NORETURN, the exact backward-jump shape, same subprogram, not targeting an ldimm64 second half, and no entering the restored backedge while bypassing KOP. The reviewed functions do not show a target-state-containment check. Their full native-effect contract has not been audited here. This is distinct from the Python traversal/scalar restoration fields; neither finding proves arbitrary restored traversal safe. Prefer actual backedges participating in the existing invariant checks over generalizing this projection path.

Source anchors:
- https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/kernel/bpf/states.c#L1203
- https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/kernel/bpf/syscall.c#L2935
- https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/kernel/bpf/verifier.c#L3284
- https://docs.kernel.org/bpf/graph_ds_impl.html
- https://docs.kernel.org/bpf/bpf_iterators.html#open-coded-bpf-iterators
