# null_blk generated-package fixture input (2026-10-02)

The batch driver now passes `M3_GENERATED_PACKAGE_DIR` to its `null_blk`
fixture. The KVM runner copies that package's provider and descriptor into
the guest, instead of rebuilding the source provider when a package is
supplied. The guest still checks the live FD, fault fallback, stock verifier,
component requests, return to native and detach.

For this harness regression, the package input contained the previously
admitted source-derived `null_process_cmd` provider, not a package emitted by
the generic `blk_mq_ops.queue_rq` builder. The batch fixture completed in
KVM (`code=0`, verifier and takeover markers present), and its run directory
contains no rebuilt `source-provider`. The supplied and guest provider bytes
have the same SHA-256. Raw evidence:
`results/m3-nullblk-generated-input-20261002/batch/`, with the direct
runner check under `kvm/` and the coherent build logs beside them. The image,
configfs and null_blk modules all report `7.1.8-00213-gf22125085ecf`.

This closes an input-wiring error, not the generic package gap. The generic
builder still rejects `null_queue_rq` for unresolved same-unit and kernel
imports; the prior generated-only batch count remains 5/19. Incremental
cost: zero effects, zero arch headers, zero driver implementation lines.

As a generic closure probe, recursively extracting `null_queue_rq` from the
unchanged BPF translation unit pulled in data-transfer and allocation paths.
The BPF backend then rejected stack arguments, a 128-bit multiply helper and
variadic printk. Raw: `results/m3-recursive-closure-20261002/null_blk/codegen.log`.
Whole-function recursion therefore does not yield an admissible no-storage
package; the queue route's scalar frame also needs a source-compatible
adapter before a generated `queue_rq` package can be run.
