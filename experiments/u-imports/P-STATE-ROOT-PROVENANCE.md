# Same-build state-root provenance (2026-10-02)

The transitive C trial stops 29 of P's 37 codegen objects when their retained
IR contains writable globals. `state_roots.py` joins those names to P's
same-build vmlinux BTF data sections and ELF object symbols. It uses exact
names first; LLVM numeric local suffixes are a lower-confidence fallback.
No per-symbol annotation or ownership inference is used.

| Same-build section | Retained root occurrences |
| --- | ---: |
| `.data` | 592 |
| `.rodata` | 70 |
| `.bss` | 69 |
| `.data..percpu` | 56 |
| Multiple sections (`pwq_cache`) | 1 |
| Total | 788 |

These are 227 distinct retained IR names across 29 objects. The section is
exact for 750 occurrences (56 in both BTF and ELF, 694 in ELF only). Another
38 use an LLVM numeric-suffix fallback; their exact ELF identity remains
unproven. All 788 have at least a candidate section. The raw row-level table
is `results/u-imports-typed-entry-20261002/state-roots.tsv`.

The 56 per-CPU occurrences span 22 objects. `qnodes` occurs in 22 and
`osq_node` in ten, both confirmed by BTF and ELF in `.data..percpu`. Seven
objects have only per-CPU roots in this screen. These native lock nodes cannot
be copied to a component-private arena while preserving native lock state.
The `.data` group includes static-call and tracepoint descriptors; their
section location does not settle live update semantics. The `.rodata` and
`.bss` names are likewise native shared objects until ownership and lifetime
are established. The trial therefore still stops all 29 at state; no new
BPF ELF, verifier program, execution, or takeover is claimed. Arena compat
provides isolation, not verification.
