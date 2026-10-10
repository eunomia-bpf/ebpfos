# LOCK byte masks: guaranteed following scalar reads

Raw: `results/p-byte-following-20261009.tar.gz`.
[First CSV page](p-byte-following-20261009.tar.gz.001.csv),
[second](p-byte-following-20261009.tar.gz.002.csv) and
[third](p-byte-following-20261009.tar.gz.003.csv) preserve saved commands,
identities, source comparisons, controls and failures. This review ran no
compiler or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Reuse a complete scalar read guaranteed on every continuation before an ordinary-memory write | No whole-image admission delta measured; six assembly sites removed, zero functions leave or enter assembly | 61 final host controls pass; separate saved KVM record reports 1,024 pairs with zero differences and canonical stock loading. |

The historical machine comparison reduces AND8mi sites 160→157 and OR8mi
sites 402→399. Site removal does not establish complete compilation, admission
or closure for the containing functions. Saved comparison input is the
`121314` prepared linked bitcode, referenced by path and digest rather than
copied; its historical compiler/plugin and guest identities remain in the CSV.
Clang identifies itself as Ubuntu 18.1.3 (1ubuntu1).

Initial controls retain two failures: a stale/unproved expected refusal and
an expected following-read lowering that was absent. The saved summary says
the corrections use the source inbounds address and admit the guaranteed
following read. The initial family also encountered an intervening
`llvm.assume` that accesses inaccessible memory; its write check was corrected
to exclude those writes while preserving execution-transfer checks. These are
historical fixes, not new scope or pointer authority.

The previous compiler fails the following-read control with a retained
`lock; orb` operation. Its family codegen also fails to allocate output
registers for `{@ccs}` constraints. Final successful controls do not erase
these failed attempts or establish a current whole-image delta.

[Separate KVM analysis/CSV](p-byte-following-kvm-20261009.tar.gz.md) describes
byte offsets, masks, full-word and neighbor observations and the distinct
native, BPF-execution and canonical-admission images. Those sequential pairs
do not establish concurrency stress coverage, universal equivalence or an
all-eBPF BusyBox boot.

Prior reader-v9 inspection streamed selected text fully. Repeated identical
log lines retain counts and source coordinates, not repetition order.
Artifact and ELF classifications remain build diagnostics. Earlier
bounded-reader history remains in Git; source, canonical IR/BTF/images and
object bytes were not copied. CSVs are unchanged.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `d85f807e`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
