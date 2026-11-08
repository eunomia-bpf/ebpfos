# Native inventory conflict before per-function compilation

Run `132940Z` stops before per-function compilation or KVM: the prepared
inventory returns **1**, reporting `native inventory still has a definition:
nop_func`. Binding preparation and module preparation both returned **0**.
The failure and original commands remain in `results/wk-20261013T132940Z/`.
[Key CSV](wk-20261013T132940Z-native-inventory.csv).

A focused LLVM extraction of the saved prepared module shows a real
`define void @nop_func()` in section `.ksyms`, with a branch and `ret void`.
It retains `ebpfos.native.entry` metadata naming `nop_func`, function ID
43,451 and prototype ID 823, as well as the attribute
`ebpfos.native.pending-initializer="nop_func"`. Its debug producer identifies
the MC assembly lifter. This conflicts with declaration-only native inventory
rows, which intentionally receive no eBPF unit or admission credit.

SC import/initializer ordering and P assembly lifting are triage owners.
This WK readback establishes the conflicting final state, not the first producer
or a causal commit. It makes no source-equivalence, verifier-admission or
execution claim. The inventory refusal remains intact; no metadata is cleared
and no placeholder is supplied merely to pass it. The watcher retains this
failed run and starts `134808Z` after source changes, with the same selected
image. That successor's verdicts remain pending.

SC subsequently reproduces the conflict on the actual imported declaration
and original ELF bytes. [Repair `577bc745f`](https://github.com/eunomia-bpf/ebpfos/commit/577bc745f)
preserves the checked declaration through assembly lifting; its unchanged
inventory reader returns zero on the focused input. SC's
[analysis/CSV](../../archive/experiments/sc-static-calls/NATIVE-ASSEMBLY-ORDER-20261013.md)
retains six generic controls and 18 assembly-batch tests, with zero KVM loads.
The frozen `140427Z` assembly report already records `nop_func` as `declared
native entry`, with `lifted=false`; its assembly binary differs from the two
failed runs. Thus the repair was adopted at this boundary before its commit,
correcting the earlier claim that it still awaited another boundary. This
locates completed assembly preparation only. Subsequently the unchanged
prepared inventory returns zero and records **21,626 rows** in
`results/wk-20261013T140427Z/functions.tsv.gz`; per-function compilation is now
running. Whole-image compilation and KVM verdicts remain pending, with no
full-run admission recovery inferred. The preceding analysis text, exact
assembly row and successful inventory command remain in the compressed
readback evidence; the CSV retains both phase outcomes.

Raw focused bitcode, text, readback/script and command record:
`results/wk-20261013T132940Z/native-inventory-readback/`. The commands are
`llvm-extract-18 --func=nop_func` on the retained prepared module, followed by
`llvm-dis-18`; both return zero. The full canonical IR, BTF and image are not
copied. Raw stays through analysis/CSV publication.
