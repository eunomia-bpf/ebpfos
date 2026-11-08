# Protocol-bounded loops

This is the conditional safety argument for [option E](../../../docs/design/verifier-scope.md).
The shared kernel implements one generic rule in [contract parsing](../../../kernel/kernel/bpf/check_btf.c)
and [stock SCC state comparison](../../../kernel/kernel/bpf/states.c), committed as
`12248cc4ea5b90b25f4dfaf864723b3d8804b964`. It is a candidate for upstream review;
it has not been reviewed upstream. The [fresh class comparison and CSVs](../../../experiments/u-verifier/protocol-rule-20261028/analysis.md)
measure 50 causal body admissions among 60 strictly comparable pairs from all
66 attempted eligible failures. Preparation and comparison exceptions remain
explicit. The compiler's E option remains optional; default integration and
joint post-A–D whole-image tiers remain pending.

The [source-effects record comparison](../../archive/experiments/u-imports/wave33-20261027/analysis.md)
recognizes the complete function-only E declaration in comparison copies when
the complete supplied source units otherwise match. It retains instructions,
globals, source types, argument attributes, other contracts, source-location
values and loop-hint values. Debug-node sharing and empty retained-node lists
may have equivalent representations after scope rebasing. Supplied sources
and emitted programs retain their declarations. Callee declarations without
the definition and complete E record remain outside this comparison. The
[complete-source preparation](../../archive/experiments/u-imports/wave34-20261027/analysis.md)
retries an interface refusal with the source unit reader's existing
`--direct-call-closure` option, retaining the initial inputs and decisions.
It supplies the actual definitions from each original source image only to
the source checker; compiled calls and verifier inputs are unchanged. Unknown
contracts and changed callee effects still refuse. A match establishes no
native progress premise or execution proof, and grants no pointer, field or
stored-value authority.

## Contract and state comparison

A BTF function declaration tag, `loop:kernel_protocol`, supplies the external
progress assumption. The loader must have `CAP_SYS_ADMIN`; malformed,
duplicate and unknown loop contracts fail preparation. The tag applies only
to its function's subprogram record. It names no Linux function, subsystem or
particular loop syntax and supplies no memory or execution-context fact.
An untagged program follows the existing verifier path.

At a checkpoint in a control-flow strongly connected component, the candidate
may cover a current state with an active ancestor state at the same instruction.
It requires equal callback and may-goto depths, the existing
`states_equal(..., RANGE_WITHIN)` relation and equal active iterator depths.
The ordinary state comparison runs **before** the iterator-depth helper:
the comparison checks frame counts, call sites, references, registers and
stack compatibility. The helper indexes current frame/stack storage using
the ancestor's layout, so it cannot establish those preconditions itself.
The initial candidate put these operations in the opposite order; the review
and correction are recorded in the [state review](../../archive/experiments/u-imports/loop-state-20261026/analysis.md).
No guest crash is claimed from that source finding.

A successful comparison goes through the existing loop-hit path rather than
merely stopping exploration. That path records the backedge in the existing
per-call-chain SCC visit and propagates precision information to a fixed
point after all paths in that visit have been explored. This matters when an
exit reads a value that was not yet marked precise when a backedge matched.
The existing transfer checks, stack/read tracking, pointer rules, reference
and lock/RCU/IRQ rules still apply. Limits on processed instructions, states
and call depth are unchanged; failure to find a covering state still rejects
or exhausts the ordinary verifier work limit.

## Conditional safety argument

The argument depends on the existing verifier's state abstraction, transfer
checks, `RANGE_WITHIN` comparison and SCC propagation being sound. The new
rule supplies no replacement for any of them. A state at an admitted entry
satisfies its original entry contract. Each explored instruction must satisfy
the existing transfer checks. At a covered backedge the current state lies
within the ancestor state under the existing relation, with the same resource
and call context. Repeating this argument covers every finite number of loop
iterations; the ordinary path checks still cover each explored exit. SCC
precision propagation is needed to make that argument valid for reads on
paths explored after the first backedge match.

The additional premise is progress: the native protocol eventually permits
an exit under the same environment and scheduling assumptions. This premise
is not established by state convergence, administrative privilege, source
shape or the load tests. An intentionally nonterminating protocol can still
be memory-safe and can occupy a CPU indefinitely. The candidate therefore
does not prove termination or establish a general bound on execution time.
A formal proof of the verifier extension is not supplied here.

## Preserving the native premise

The optional source compiler selects complete loop forests whose loops are
compiler-known finite loops, fresh volatile/atomic observations or pointer
walks advanced through their carried cursor. It withholds opaque exits,
unknown loops and irreducible control flow. These are preparation candidates,
not a proof of protocol progress or an admission tier.

A cursor update may join pointer loads from different fields of its current
node. The source classifier follows PHI/select and pointer-bitcast joins only
when every arm advances through such a load. A self edge, cyclic join, unrelated
base, ordinary cursor arithmetic or opaque called result stays unqualified.
This recognizes compiler joins without changing an instruction or establishing
the native progress premise. [Whole-source and matched measurements](../../archive/experiments/u-imports/wave16-20261027/analysis.md).

An exit can also depend on a locked scalar compare-exchange or fetch-add
written as inline assembly. The selector queries the existing MC decoder's
read-only footprint interface and requires one exact locked 32- or 64-bit
memory instruction, with its result in the loop's exit dependencies. It
does not lower the assembly. Unlocked, GS, narrow, multi-instruction and
unrelated atomic operations remain unqualified by this rule; ordinary calls
remain opaque. The [whole-source class and KVM comparison](../../archive/experiments/u-imports/wave18-20261027/analysis.md)
separate exact WK inputs from image-specific KOperation ID bindings.

The compiler requires an explicit native-original input and compares the
complete supplied source module before assigning E. This includes global
initializers and helper/producer bodies, rather than only the loop body.
It ignores debug information, source filenames and preparation option tags;
literal loop hints compare by value. A changed module carrying a previous E
tag fails preparation. This conservatively withholds unrelated changes.
It cannot establish an external binding's behavior or the progress of a
producer outside the supplied module. Subsequent compilation must preserve
the source behavior under the design's ordinary lowering obligations.

Select E on the native source before lowering C's indirect calls. C changes
the instruction module, so assigning E afterward against the raw original
correctly supplies no contract; trying to reassign retained E after lowering
fails the same source comparison. The
[whole-source composition measurements](../../archive/experiments/u-imports/scope-composition-20261026/analysis.md)
retain all 1,250 E tags through C, including 60 functions changed by both
options. The selector's `E_present` report records metadata already present
or just emitted; it establishes neither a valid kernel contract nor actual
verifier use. Original written types for F remain source inputs independent
of the lowered representation.

The differential effects check is independent. A changed read-only traversal
or producer can stay within shared-state effects while failing to terminate.
Likewise, [type-level write authority](kernel-writes.md#type-level-write-authority)
does not transfer a progress assumption. Neither check supplies E's premise.

## Evidence and open acceptance

The [paired KVM controls](../../archive/experiments/u-imports/protocol-loops-20261026/analysis.md)
retain 22 load verdicts, including invalid memory, reference leaks and invalid
contracts; the accepted flag loop has three separate native/BPF result pairs.
Those synthetic observations are not a proof of state abstraction or general
Linux equivalence. The [complete-module source controls](../../archive/experiments/u-imports/loop-inputs-20261026/analysis.md)
retain all 20,965 prepared functions byte for byte and both frozen source name
lists, while demonstrating initializer, helper and producer counterexamples.
The [state-review CSVs](../../archive/experiments/u-imports/loop-state-20261026/analysis.md)
distinguish the new candidate's regression measurements from these earlier
results. A matched post-A–D whole-image delta, complete function tiers and
binding losses remain necessary before default integration.

The [matched L1 comparison](../../archive/experiments/u-imports/l1-loop-20261026/analysis.md)
reproduces the observed `delay_with_tsc` loop refusal with actual KOperations
enabled. Plain and tagged instructions match within each image; only the
tagged candidate admits. Each pair uses its own image's actual KOperation
BTF bindings. Twenty-two syscall load controls pass on that L1 pair, and the
default fixture retains twenty-two load verdicts and twelve synthetic
execution rows on the earlier isolated pair. The Linux body is never run.
This supplies one focused admission gain, with whole-image acceptance and
the native progress premise still open.

The [completed-class comparison](../../archive/experiments/u-imports/completed-classes-20261026/analysis.md)
selects both eligible own-loop refusals from all 1,920 completed disjoint WK
records. Both freshly compiled tagged candidates admit; the other six paired
loads reject. `read_hpet` has 86 instructions in this preparation versus 84
in the saved WK object, so its result belongs to the fresh paired input.
The rule and images are unchanged, no Linux body executes, and neither the
selected class nor its two gains supplies whole-image acceptance.

The [wave06 class replay](../../archive/experiments/u-imports/wave06-loops-20261026/analysis.md)
adds three exact-input complete admissions under the same rule: the binding
invocation enter/exit waits and retirement wait. Every untagged control
reproduces the saved WK ELF on both images. The three admitted tagged
candidates preserve instructions and permissions; their source progress is
still assumed from the native protocol. Two tagged hash walks instead change
instructions and reject scalar-pointer accesses before using E. Whole-image
acceptance and default integration remain pending. The initial independent
units stop before the intended body checks; replaying whole-image source
preparation and original closure/driver order is necessary for this group.

The [wave07 class replay](../../archive/experiments/u-imports/wave07-20261026/analysis.md)
adds an exact-instruction/permission admission for process_shares_mm; all four
untagged controls reproduce WK ELF. The other newly eligible traversal,
find_uprobe_rcu, changes instructions and rejects before E. A read-only source
diagnostic identifies 180 pointer-result functions whose ordinary address-result
analysis is disabled by E's function annotation, including the two earlier hash
walks. This is a generic compiler class, not 180 measured admission gains.
Both full frozen lists retain their predicate results. No compiler rule,
verifier rule, budget or default is changed by the diagnostic.

The [result-contract comparison](../../archive/experiments/u-imports/loop-results-20261026/analysis.md)
repairs that compiler barrier by recognizing only the known function-only loop
tag as unrelated to result authority. Unknown/mixed function tags and pointer
type annotations stay excluded, and the emitted loop tag stays intact. All
138 compiled class members and fourteen compiled frozen direct callers regain
their saved WK instruction streams. Five of the six observed loop failures
then admit independently and completely on the unchanged E kernel; the sixth
uses E and still refuses a scalar-pointer access. Seventeen earlier own-body
admissions also recover from the metadata regression. Complete whole-image
acceptance and default E integration remain pending. The raw control for one
old admission and the frozen caller import stops retain the limits of this
particular image and load context; no target body executes.
