# Matching container-contract image

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Checked enclosing-object arguments, merged L1 pin `6cb6b4ac3` | Pending WK; matching image ready, 20 native FUNC prototypes present | Fresh separate-native run: 2,048 pairs, zero differences; wrong offset and wrong parent reject |

[Proposed WK image request](CONTAINER-IMAGE-20261012.refresh.json), [CSV](CONTAINER-IMAGE-20261012.csv). The current WK refresh request is preserved. This image includes kernel `f014c2159`, current committed native registrations and pahole 1.31; its configuration has zero differences from the canonical configuration. The previous local build used pahole 1.25; it was corrected before this new execution. LLVM 18.1.3, unchanged verifier limits. Native-import execution coverage belongs to the owning workstreams; FUNC presence alone is not such coverage.

Raw: `results/v-container-merged-20261012/`, including separate native/BPF serial, actual rejection logs, build/host diagnostics and source identities. Every positive equality flag is one; neither rejected BPF program executes. The prior tested image remains in place with `.a32886856955` suffixes. Only this owned build was rebuilt; canonical IR/BTF/images remain in place. No full-image admission round was launched.

Scoped source diagnostics leave two next-path problems unresolved: `xattr_resolve_name`'s link stop names an already admitted six-argument callback; `d_flags_for_inode`'s mutable parent has no closed writer/read-chain recovery. No ABI or pointer-authority relaxation was added. Original container callback admissions still require WK's containing run.
