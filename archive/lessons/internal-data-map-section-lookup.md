# Internal data-map lookup accepted the ELF section name

Guessing libbpf's generated internal-map name can stop an otherwise admitted control before execution. The storage section and generated object-prefix name are different lookup inputs.

## What happened

On 2026-10-10 [f3c57650](https://github.com/eunomia-bpf/ebpfos/commit/f3c57650), the [barrier-scratch prototype](../../experiments/proto/archive/performance/barrier-scratch-contention/analysis.md)
loaded its component successfully in KVM, then stopped before timing because
its controller requested `component.data`. The retained stock verifier log
named the internal map `componen.data`: guessing the generated object prefix
failed. Raw failed setup: `results/px3-barrier-scratch-20261010-01/`.

The libbpf API's lookup checks the real ELF section name when the requested
name starts with a dot. Requesting `.data` found the fixture's initialized
aggregate without guessing its generated name. The final `-02/` control
reported `section=.data name=componen.data bytes=384` and completed both
native and compiled measurements. This API fact was checked in the local
libbpf source and the actual linked-library KVM run.

## Root cause

The [October 12 RT reference test](../archive/experiments/rt-component-runtime/reference-analysis.md)
retains another lookup failure in `results/rt-program-references-20261012-01/`
and `-02/`. The initial allocator component admits, but preparation of its
replacement leaves the controller's name-based map search with fd −1 even
though BTF finds the requested variable. The linked libbpf's `reuse_fd` can
adopt the kernel map-info display name. The corrected controller retains the
source map object selected before reuse and reads its actual descriptor after
preparation; it locates fields through that object's BTF section. Exact old/new
display names were not captured, so name truncation is not a separately measured
cause. Run 06 also keeps the diagnostic control in its own data section so a
whole control-map update never copies the allocator's live source state.
Separate native/eBPF KVM then matches nine loads, eight publications and 272
source calls, including held old entries. No map lease or verifier rule changes.

The controller guessed the generated prefix instead of using the API's internal-section lookup. The actual admitted map name was shorter than the guessed name; successful loading did not repair that host lookup.

The October 13 [CPU-local runtime handover](../archive/experiments/rt-component-runtime/percpu-runtime-analysis.md)
repeats this during the next manager preparation. Runs
`results/rt-percpu-runtime-20261013-01/` and `-02/` complete one actual manager
replacement and 20 source entries in the native guest, then exit 20 before
loading the next manager. The second run adds the missing diagnostic:
`runtime reuse missing map rt_pcpu_old candidate=1 current=0`. The current
replacement object is no longer found through its original map name. The
retained linked libbpf source assigns the reused map's name from kernel map
information; exact old/new display names were not captured here either.

The corrected boundary keeps each actual map object found before reuse, uses
that object for subsequent duplication, field lookup and rebinding, and clears
its pointer when the containing object closes. Run 03 completes all nine
manager loads/closes in both guests. All 24 compiled observations retain the
same two physical map IDs and matching complete CPU-record, journal and arrival
state through handover. This repairs bootstrap reference management, not a
compiler admission rule or new runtime policy gate.

## Options and trade-offs

Selecting an internal map by its section expresses this fixture's storage
role directly. A guessed object prefix or first-map position is brittle;
equal map size alone does not establish the right contents. This repair is
prototype setup, not an admission gain. The stock verifier was unchanged.
[CONTRIBUTING.md](../../CONTRIBUTING.md) requires that distinction and preserves the
original failed evidence; no new product gate follows from this observation.

The section query requires little controller work and preserves the same storage object and initial values. Changing object names or relying on first-map position is more brittle; validating actual content remains necessary. The correction has no measured performance effect and fits [Design C++ tooling with libbpf's C API](../../docs/design.md), without changing source memory or stock semantics.

## Decision and rule location

The controller requests `.data` through `bpf_object__find_map_by_name`. [Design Compilation](../../docs/design.md) owns the toolchain choice; this is a demonstrated API fact, not another admission check.

## Notice it early

Inspect actual map/section names after load, and exercise the real linked libbpf query before timing. Report a failed controller lookup separately from load or execution failure.

## Related lessons

[Map roles](map-role-versus-position.md),
[aggregate map layout](px2-global-map-layout.md).
