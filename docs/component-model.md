# Component model: what a component is, and what gets loaded

Terminology and semantics that keep a logical component distinct from the BPF
programs that implement it. This is normative for the runtime, the compiler
manifest, and every verifier argument: a load/verify/admit decision is made
per **independently loaded BPF program**, and a **publication** event is made
per **component package**. Confusing the four layers below is the root of the
"one mega-program" misread, so each is stated with its load and publication
unit.

## The four layers

### Logical component (contract + abstract state)

A logical component is the object an unmodified application sees. It is the
contract `C = (I, O, A, ->, Inv, Cap)` from
[`design.md`](design.md): typed calls `I`, typed results `O`, application-
visible abstract state `A`, the allowed transition relation `->`, the
invariant `Inv`, and the authority `Cap`. A component **outlives any
implementation** of it: the stable object identity and `A` persist across
replacement; `M -> M'` only needs `A` preserved, not amplified, and every
in-flight operation linearized entirely in one epoch.

A component is **a package, not a function**. "The component" never means
"the one BPF program that implements it."

### Component package

A component package is **1..N independently verifier-loaded BPF programs**,
each with its own entrypoint and its own subprogram closure. The package is
the unit of:

- **admission** — every program in it must be verified, frozen, and admitted
  (identity, ABI, roots, portals, CPU features, verifier/JIT build identity,
  exact emitted bytes) before any of it is published;
- **publication** — the routing table changes once, atomically, when every
  program's load is complete;
- **rollback** — the previous package's programs stay valid and drainable
  until the new package commits, so a failed new package leaves the old epoch
  intact.

A one-program package is the common case. A multi-program package is the
same unit split across independently loadable entries — the verifier sees
each entry on its own, and publication composes them through the typed
dispatcher. The package is the only thing the runtime names; individual
programs are admitted as a set.

### Independently loaded BPF program

One `bpf_prog`: one entrypoint, one verifier load, one file descriptor, one
subprogram closure (its internal callees). This is the unit the Linux BPF
verifier and JIT actually reason about, and the unit every load verdict
attaches to. An admission record, a JIT freeze, and a verifier rejection
are all scoped to a single program. When a component spans more than one
program, each program earns its own verdict; the package verdict is the
conjunction of its members' verdicts.

### Subprogram / internal function

A non-entry BPF function **within one program**. It is not independently
loadable: its identity is local to its program, it is reached only through
that program's entry and subprogram calls, and it is never a publication or
admission unit on its own. The 1375 subprograms in the current image are
internal functions; they are grouped into independently loaded programs, and
each such program is admitted separately.

#### How one entry keeps its closure

An entry and its internal callees are **one verifier unit, one file
descriptor**: the loader appends the subprograms the entry reaches from the
object's shared `.text` and relinks them into a single image. Two properties
follow, and `tests/component-closure-entrypoints` holds both as a regression
under real KVM:

- the entry keeps only the closure it **reaches**. `entry.one` retains `base`
  alone (7 instructions) while `.text` holds 11; the `nested` body it never
  calls stays out, because the verifier rejects an unreachable subprogram.
  Grafting the whole section onto every entry is therefore not merely wasteful,
  it is a verifier rejection.
- several entries of one component share helper bodies **at source**, not at
  load: each entry gets its own extracted copy, so two entries become two
  independently admitted programs with distinct program ids, not one.

The loader fails closed on anything that is not a closed, linked closure: a
FUNC set that does not tile the section, an out-of-range callee, or a call
whose target was not retained.

## The typed dispatcher and stable handles

The runtime addresses a live object by a **stable handle**: a binding of
{contract, implementation epoch, capability rights, versioned state}. The
**typed dispatcher** routes a call to the entry program of the live
implementation of that contract, by the contract's typed identity, never by
name and never by a workload allowlist. Replacement of the implementation
does not move the handle: the epoch field in the handle is what changes, and
only at a published cutover.

### Capability and epoch

Two properties attach to every in-flight operation, and a replacement that
violates either is inadmissible (design.md's cutover conditions 3 and 4):

- **capability** — the new implementation holds no more authority than was
  delegated to the old one; rights are attenuated, never amplified;
- **epoch** — every in-flight call completes wholly in the old epoch or
  wholly in the new one; no call spans both. A call that began under the old
  epoch finishes under it; a call that starts after cutover runs the new
  implementation.

## The 304-byte component call frame

A component provider is invoked only through
`bpf_ebpfos_executor_root_call`; `bpf_prog_test_run` refuses a component-
marked program with `-EPERM`. Its whole effect surface is plain stores into
the writable half of the 304-byte `struct ebpfos_component_call_frame`
(status at offset 168 through 304); component programs are mapless; and the
frame is the only value the caller observes back. The frame is a typed ABI:
`abi = "ebpfos-component-call-frame-v1"`, `context_size = 304`
(`tools/component-gen/source_component.py`). One call frame is one typed
edge in the call frame; a call chain is the composition of frames, each
bound to the epoch of the call that produced it.

## Two-phase prepare / publish / rollback

Replacement of one component package with another is two phases so that no
caller can observe a half-ready package:

1. **Prepare (all FDs, nothing published).** Load, verify, freeze, and admit
   **every** program in the new package; hold every program file descriptor
   open; hold the old epoch's FDs open too. No routing table has changed. If
   any program fails to verify or to admit, the phase is abandoned and the
   old epoch is untouched — the failure is closed by construction, not by a
   special case.
2. **Publish (one atomic epoch switch).** With every new FD ready, change
   the routing epoch for the package's contract once. From this point the
   dispatcher sends new calls to the new entries; the old epoch's FDs stay
   live and drain in-flight operations, and stay valid for rollback until
   the new epoch commits.
3. **Rollback (old epoch still valid).** If the new epoch misbehaves, the
   package reverts its routing to the old epoch, whose programs were never
   destroyed during prepare; drain completes under the old epoch and the new
   package's FDs are closed.

The invariant is: **prepare accumulates all FDs before any routing change;
publish is a single routing switch; rollback is only possible because the old
epoch's FDs were never released during prepare.** No phase may publish an
entry whose siblings have not all passed admission.

## The 1375-function aggregate image is stress evidence, not the runtime

The current selfhost-successor image packs 1375 component subprograms into a
single BPF program of 137,569 packed instructions (2,653 component calls,
6,844 compiler calls; `.build/tujr-dynamic-caller-frame-pointer-65ff/`,
`component_identities` = 1375). That aggregate is **diagnostic / verifier-
scalability stress evidence**: it exercises the verifier's state-explosion
and `BPF_COMPLEXITY_LIMIT_JMP_SEQ` limits under cumulative load and is the
object of the verifier-frontier reductions. It is **not** the runtime model
and not the publication unit.

The runtime is the 1..N-program component package: each entry loads,
verifies, freezes, and admits independently; the package is prepared as all
its FDs, then published and rolled back as a single epoch switch. The
aggregate image's value is that it measures the verifier against a dense
multi-component closure at once; its defects (state explosion, jump-sequence
complexity) are defects of the *stress*, and they are worked down in
[`verifier-model.md`](verifier-model.md), not in the runtime.

That classification is now enforceable rather than aspirational: the loader
can build a multi-entrypoint package whose members each retain their own
closure (`cmd/ebpfos-elf.c`, `tests/component-closure-entrypoints`), so the
aggregate is no longer the only way to load more than one component body at
once. It stays a benchmark that measures the verifier against a dense closure.

The rule that keeps the layers from collapsing: **a load/verify/admit
verdict attaches to one independently loaded program; a publication attaches
to one package; a logical component is the contract that a package
implements and that no single program is.**
