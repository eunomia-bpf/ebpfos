# X2: compiler-derived scalar field bounds

X2 is complete. Whole-source preparation computes `field:umax:N` BTF member
tags from static constructors and every scalar assignment. Extraction retains
facts for actual argument and global declarations, including types referenced
only through a global. Code generation emits normal LLVM BTF declaration tags
after type recovery. There are no new instructions on the call path.

The first constructor class is static storage. All instances contribute to the
maximum, and every typed pointer use must resolve to those objects. Mutable
objects additionally need a closed writer graph and source bounds for all
writes. Masks and source guards use the existing stored-integer analysis;
optimizer overflow flags and observed maxima supply no assumptions. Unknown
constructors, escaping pointers, opaque writers, partial stores, volatile
objects and allocated instances remain conservative. This does not infer
ranges for every dynamic Linux object.

The generic upstream verifier rule refines an exact unsigned field load only
through a trusted, live pointer. Program tags can describe a native object only
when its actual scalar layout matches. Every overlapping verified store must
preserve the declared maximum; partial stores, unsupported atomics and opaque
helper writes cannot invalidate a reader's assumption. Nested records and
arrays keep these checks. Pointer fields, bounds, authority and modeled
lifetime still use their existing rules. Kernel BTF is walked without the
user-BTF resolution caches.

`make test` passed (`results/u-x2-fields/make-test-merge-exit.json`). Real KVM
passed four production compiler cases, fourteen range-consumer cases, two
native-object controls and the existing nineteen allocation/nine authority
cases. The source-derived native tag admits an ordinary field-bounded loop;
the same C source returns 49 natively and as verified BPF. Its original typed
native getter supplies the fixture object. The untagged control rejects at
its bounds-dependent stack read. The getter is a test primitive, not a claim
that its native body or the whole Linux image was verified.

Positive raw results are `results/u-x2-fields/kvm-final/{field-range-compiler,
field-range-native,owned-scalar,type-authority}` and
`results/u-x2-fields/kvm-rule-2k/field-range`. The kernel image was built from
the retained X1 source snapshot (base `68cb0e922365567ec2f82fedc4838c947dc14912`
plus its recorded patch), with the X2 verifier changes. Its source, config,
vmlinux and bzImage remain in `/workspaces/u-inputs/x2-fields/kernel`.
The merged kernel rule is `a2e8ab4439d6549636e5ed99aaf8265c2f4e0a26`; this names the landed rule,
not an execution claim for every concurrent workstream's kernel change. Compiler
steps are `cd3e40e57e` and `05713c03d3` (LLVM/Clang 18).

Failures remain visible in the raw directories: a missing include, an
unresolved retained argument, a dominance tree constructed for a declaration,
a missing fixture argument, native module preparation/export inputs, absent
global VAR records, mismatched split BTF and the kernel-BTF cache crash caught
by the authority regression. A slow untagged loop control was stopped and
replaced by the immediate stack-bounds control. A helper-copy test hit an
existing pointer contract before the new rule; a 4096-byte allocation returned
NULL. The final 2048-byte scalar-buffer case actually executes and returns 7.
No kernel-symbol trust relaxation was landed.

These are focused compiler, safety and execution results. Whole-image
admission gain is not measured here; the central milestone census owns it.
