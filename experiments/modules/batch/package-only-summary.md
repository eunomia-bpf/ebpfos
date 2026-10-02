# Generated package-only batch (2026-10-02)

The batch driver can now measure package compilation without booting KVM.
This mode keeps load and takeover as `not_run` and skips module-version
coherence checks, which apply to execution. When `modules.order` is absent,
module presence is reported as `unknown` rather than inferred from stale
`.ko` files.

Using `.build/kernel-x86_64` and Ubuntu Clang 18.1.3, all 19 planner rows
were attempted. Eight generated packages built: dummy, veth, null, zero,
full, loop-control, memory and misc file ops. Loop-control and misc packages
built despite their whole-TU BPF codegen failure. Eleven rows did not
package: nine `generated_package_build`, one `c_frontend`, and one
`generated_package_unsupported`. The detailed first errors are in the raw
package folders; the table's generic build class needs further refinement.

The build lacks `modules.order`, and its brd/null_blk modules have vermagic
different from the image. No package was loaded or taken over in this run;
`complete=0` is expected. Existing live counts remain 6/19 source-derived
and 5/19 generated-only, from earlier coherent KVM runs. Raw output:
`results/m3-batch-package-only-20261002-r2/` and its sibling `.log`;
committed table: `coverage-package-only.tsv`.

Incremental cost: zero effects, zero arch headers, zero driver code.
