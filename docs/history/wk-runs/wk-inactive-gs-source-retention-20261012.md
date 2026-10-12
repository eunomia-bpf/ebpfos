# Inactive GS source copies retain private edits and guest assets

Raw: `results/wk-inactive-gs-source-retention-20261012/`. [CSV extract](wk-inactive-gs-source-retention-20261012.csv).

Three inactive GS `kernel-source` trees contain 97,883 selected source files/links occupying 1,147,674,624 allocated bytes. Every selected body or link target matches its Git blob at `c51102437296ad5ad667760b0e7a0dd2cdbb54e4`. Selection excludes `kernel`, `tools`, `include`, every header/include path, source-root files and all image/build output. One mismatching private `arch/x86/net/bpf_jit_comp.c` remains; its path is recorded in the CSV. All nine image/ELF/configuration assets are hashed and retained in place. The broader three build trees have zero active process references at inventory time.

Matching concerns only the selected paths, not an entire private source tree. Before later Kbuild, restore removed matching paths from the recorded pin while preserving the retained private file and headers. The compressed inventory retains the exact removed-path selection. No canonical IR/BTF/image is copied; this inventory starts no compiler or KVM guest and changes no verdict.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Recheck captured file/link metadata, broad active references and retained asset hashes immediately before unlinking these paths. Concurrent new files remain untouched. Full compilation and scoped checks continue independently.
