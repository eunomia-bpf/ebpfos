# F4: paper and related work

The paper and bibliography were moved on main in `7de1e9f638`; the checked
eBPFOS scalar instance is integrated in `3eff5c5d57`. They now live
under `formal/paper/`, beside the self-contained Lean project. The old
`docs/paper/formal/` files were moved rather than retained as a second paper.
The current code map points to the new location.

Every theorem in the paper names its checked Lean declaration. The paper covers
the direct-memory calculus, observation model, local own/peer representation
obligations, finite/infinite and dynamic-admission composition, the combined
operation/dependency/switch system, retained runnable return, behavioral transfer
and mixed trust. It distinguishes representation safety from commutation,
operation configuration consistency from atomic ordinary memory operations,
and retained code return from reversal of current data or completed I/O.

The three instance sections state their actual status. The plugin and
storage/message models have checked certificates and native executable
illustrations. The eBPFOS code map now includes the checked scalar instruction/source and
scoped-entry bridge. F3 is complete for the three stated instances; the paper
does not claim a universal static checker, functional refinement for arbitrary
Linux bodies, a weak-memory result, arbitrary migration or unconditional progress. It is a checked theory paper with those
implementation limits, not a report of completed whole-kernel verification.

The related-work assessment incorporates RELWORK's eleven rounds and now has
the bigger running-system contribution section. Its reading limits and bounded
priority statement remain explicit. The LaTeX section uses that assessment
and credits version-consistent transactions, contextual effects, update
validation, rely-guarantee, unloading, concurrent refinement, Cordis realms and
recovery, shared-memory update mechanisms, distributed version consistency and
static extension admission. No new literature search was run.

`make formal` passes. The full `make test LIT_JOBS=8` completed during this
integration: 1,558 host tests pass, five skip for prepared inputs, and 53 are
outside the host selection. All 346 supported lit cases pass; 201 remain
unsupported. Raw output is `results/formal-f3-scalar-callable/make-test.log`.
The native host build also passes with the normal C compiler and warnings as
errors. The earlier real KVM run builds the Lean project and executes both
native examples; it remains native-tier evidence, not a C-to-Lean proof.
The new eBPFOS run executes the certified scalar bodies in the verified tier,
co-running versions per cgroup, upgrading and returning with old code retained.
Its raw verifier logs and observations are under `results/formal-f3-scalar-callable/`.
The scalar theorem derives scoped operation histories from instruction execution;
the native extraction/JIT, kernel ABI and cold lifecycle interfaces remain explicit.

The current paper builds on the host using Tectonic 0.15.0. The fresh-output
recipe also builds the paper and Lean project inside a real KVM guest:
`results/formal-f4-scalar/paper/status.txt.gz` records both successful statuses,
`formal-build.log.gz` and `paper-build.log.gz` retain their actual output,
and the guest-produced PDF is retained under that raw output directory.
`scalar-config.json` names the current source and runtime inputs retained under
`/workspaces/formal-inputs`. The host PDF is
`/var/tmp/ebpfos-formal/paper-scalar/main.pdf`. No PDF/cache is committed and
nothing has been submitted or published outside the repository.

The earlier F2 guest working-directory mistake is corrected in the F3 commit;
the retained F2 sources really build with Lake in `results/formal-f2-checked/`.
The invalidated raw results are preserved. F1 used a root archive and its
original actual Lake build remains valid. These distinctions are recorded in
the lane CSV and the existing guest-preparation lesson.

The revised related-work positioning credits prior static admission and source
validation while describing the new restricted LLVM/ELF proof data accurately.
Its larger contribution remains the joint running-system contract and local
proof method, rather than a claim that all kernel bodies are now verified.
The earlier F3 blocked status incorrectly treated FORMAL's own bridge work as
an external dependency; that implementation is now landed and checked.
