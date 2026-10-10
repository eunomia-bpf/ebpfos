# Internal data-map lookup accepted the ELF section name

Guessing libbpf's generated internal-map name can stop an otherwise admitted control before execution. The storage section and generated object-prefix name are different lookup inputs.

## What happened

On 2026-10-10 [f3c57650](https://github.com/eunomia-bpf/ebpfos/commit/f3c57650), the [barrier-scratch prototype](../../experiments/proto/barrier-scratch-contention/README.md)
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

The controller guessed the generated prefix instead of using the API's internal-section lookup. The actual admitted map name was shorter than the guessed name; successful loading did not repair that host lookup.

## Options and trade-offs

Selecting an internal map by its section expresses this fixture's storage
role directly. A guessed object prefix or first-map position is brittle;
equal map size alone does not establish the right contents. This repair is
prototype setup, not an admission gain. The stock verifier was unchanged.
[AGENTS.md](../../AGENTS.md) requires that distinction and preserves the
original failed evidence; no new product gate follows from this observation.

The section query requires little controller work and preserves the same storage object and initial values. Changing object names or relying on first-map position is more brittle; validating actual content remains necessary. The correction has no measured performance effect and fits [Design C++ tooling with libbpf's C API](../design.md), without changing source memory or stock semantics.

## Decision and rule location

The controller requests `.data` through `bpf_object__find_map_by_name`. [Design Compilation](../design.md) owns the toolchain choice; this is a demonstrated API fact, not another admission check.

## Notice it early

Inspect actual map/section names after load, and exercise the real linked libbpf query before timing. Report a failed controller lookup separately from load or execution failure.

## Related lessons

[Map roles](map-role-versus-position.md),
[aggregate map layout](px2-global-map-layout.md).
