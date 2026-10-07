# Postorder tree closure contracts, 2026-10-07

Two original-source closures compile, but **0 admitted / 0 running**.
These are the retained-body experiments below. A later
[ordinary-inlining pilot](TYPE-CLOSURE-TREE-INLINING.md) runs the first-node
algorithm inside its owning fixture; its root is excluded by the unchanged
coverage checker, and the successor's parent decode still rejects.
The encoding prototype advances verification to the original tree algorithm;
it does not solve traversal-return or parent-decoding authority. No broad
rollout, native substitution, native dependency, verifier modification or
budget change is made. The failed output-slot compiler ABI was removed.

## Selected source and fixture

Linux source/IR is pinned at
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, using LLVM 18.1.3.
`rb_first_postorder` and `rb_next_postorder` each have one complete source
IR body, including the source's inlined `rb_left_deepest_node` helper. Neither
has a source callee, imported storage or assembly. Original branches,
child-link loads, parent/color mask, traversal backedges and pointer returns
are unchanged. These configured-image functions are outside the current
BusyBox trace. There is no new traced coverage.

The C++ extractor/libbpf C API generates the exact 24-byte `rb_node` and
eight-byte `rb_root` declarations from pinned raw BTF, SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared ELF is recorded, not re-pinned or used for type generation.
The eBPF fixture constructs four distinct private whole nodes and a root;
these selected closures expose no construction export. Its 256 inputs per
root vary eight acyclic child topologies, two colors, NULL/non-NULL input
and node selection. Child topology is valid for these read-only postorder
operations; balanced red-black insertion, concurrent writers and reclamation
are outside the fixture. Native execution uses the original x86 closure
in a separate four-vCPU KVM guest.

Returns are normalized to NULL or one of the four fixture identities.
Forty full-width state words include all child-link identities, logical
parent/color inputs and zero-initialized unused words. In the final successor
fixture, every actual full parent/color word is compared to its saved input
word; four additional state flags must remain one. Its reporting code does
not implement a second bit-mask decoder. This is a readonly post-state
comparison; no shortened hash or source algorithm replaces the closure.

## Compiler form and failed controls

The opt-in C++ `ebpfos-pointer-low-bits` pass now also preserves bounded
aligned encodings whose result stays in an integer field. If the 64-bit
integral base has known alignment A and tag bits stay below A, OR equals
addition. Convert OR/ADD to integer projection of byte GEP, preserving the
source field, full bytes and stores. The existing fully verified direct-call
scalar-index body prevents LLVM's BPF combiner from emitting pointer OR.
All actual arithmetic remains visible to the stock verifier. This neither
converts an unknown load into a trusted pointer nor strips a source decoder.
The written [tag design](../../docs/idioms/tagged-pointers.md) states the
algebra, supported address spaces and exclusions.

The baseline first-node fixture rejects its parent/color encoding:

```text
R3 bitwise operator |= on pointer prohibited
processed 72 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0
```

Four real fixture encodings then use the generic rule. Verification follows
the original child traversal and rejects the pointer return:

```text
cannot return stack pointer to the caller
processed 166 insns (limit 1000000) max_states_per_insn 1 total_states 8 peak_states 8
```

The verifier conservatively rejects even a live caller-owned stack pointer.
A private LLVM ABI experiment stored the same pointer into a fresh caller
slot and reloaded it after a void return. Host differential checks pass
256 cases, with public/address-taken/five-argument/local-stack/musttail
controls excluded. Actual KVM nevertheless rejects:

```text
cannot spill pointers to stack into stack frame of the caller
processed 168 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9
```

That experiment is retained only in raw results, with its compiler source,
host fixtures and logs. Its product pass, CLI switch and tests were removed.
No opaque return service is proposed. A subsequent run without
`--retain-members` is a repeat control, not an inlining proof: the extractor
always retains each measured source root. Ordinary source-preserving
component-local inlining remains an unmeasured alternative.

The first successor run rejects a reporting mask on a NULL-source-input
path, before exercising source decoding on a non-NULL path. That failure
is retained but is not attributed to the source decoder. The corrected
fixture compares complete words against saved inputs, leaving the source
mask intact. Stock verification then reaches the original source decoder:

```text
R0 bitwise operator &= on pointer prohibited
processed 270 insns (limit 1000000) max_states_per_insn 0 total_states 16 peak_states 16
```

`outcomes.json` records both selected roots. Neither observed barrier can be
cleared by adding a BTF layout annotation.

## Evidence, identities and limits

Raw logs, source/compiler/fixture snapshots, original and lowered IR, BPF
objects, graphs and host regressions are compressed in
`results/v-tree-contracts-2d3e88d-20261007.tar.gz`. The archive also retains
the initial host-only ABI build error; that directory is not a KVM result.
Archive SHA256: `926d48f58881a7c3bd87bb62c6ed74ac616d04426cdb7542fb71bdfebbdd370d`
(183,150,320 bytes). Each executed variant's native guest completes
256 CASE/STATE rows. Rejected
eBPF loads produce no paired executions. No canonical exact-object admission
or successful evidence join is claimed for a rejected closure.

The execution test bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The executing stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
retained image-source metadata is archived. This is not the current checkout
verifier identity. Guests report `V_CPUS=4`; raw completion/load-status
markers distinguish a completed oracle from failed eBPF admission.

The local encoding regression passes 63 host inputs / 882 scalar observations,
zero differences, eight unsupported controls and an idempotence check.
A follow-up also checks each entire encoded word against the native address
arithmetic, not just its low bits; its source and logs are archived in
`results/v-tree-encoding-fullwords-20261007.tar.gz` (11,347 bytes; SHA256
`369040b56b3d4253e4c51b9ced1fa68fb32135ccc5041014f7c79f547543c33e`).
It is compiler diagnostic evidence, not KVM admission. Existing accepted
closures are not rerun; no change to their recorded counts is inferred.

**End counts: zero new accepted; 12 distinct V configured-image accepted /
running and seven BusyBox-traced functions remain last verified, with
23,360 paired cases. For the two selected tree roots, classes (a)/(b)/(c)
are 0/2/0: typed pointer-operation/call restrictions, not missing BTF, and
not invalid instruction encodings. No whole-cohort recount or eBPF boot.**
