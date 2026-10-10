# Internal data-map lookup accepted the ELF section name

The [barrier-scratch prototype](../../experiments/proto/barrier-scratch-contention/README.md)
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

Selecting an internal map by its section expresses this fixture's storage
role directly. A guessed object prefix or first-map position is brittle;
equal map size alone does not establish the right contents. This repair is
prototype setup, not an admission gain. The stock verifier was unchanged.
[AGENTS.md](../../AGENTS.md) requires that distinction and preserves the
original failed evidence; no new product gate follows from this observation.

Related: [map roles](map-role-versus-position.md),
[aggregate map layout](px2-global-map-layout.md).
