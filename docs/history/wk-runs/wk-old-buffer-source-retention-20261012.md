# Older V source copies retain the finished buffer-contract guest

Raw: `results/wk-old-buffer-source-retention-20261012/`. [CSV extract](wk-old-buffer-source-retention-20261012.csv).

The inactive `.build/v-buffer-contract-20261012/kernel-source` tree contains 58,351 selected files/links occupying 948,219,904 allocated bytes. Every selected body or link matches its committed blob at `ab9e145289a517a4b6ec67ce14169f7e6f45479c`. This equality identifies only selected paths, not the entire private tree. Selection excludes `kernel`, `tools`, `include`, every header/include path, source-root files and all image/build output; unmatched files remain. No process references the broader experiment tree at inventory time.

The image, ELF and configuration are hashed in the CSV and remain in place. Future Kbuild restores only removed matching paths from the recorded pin, preserving retained headers and private kernel changes. Source restoration is unnecessary for using the finished image. No canonical IR/BTF/image is copied, and no new compiler or KVM call or verdict is claimed.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Immediately recheck every captured file/link's metadata, broad process references and retained asset hashes; unlink only captured paths and remove only empty directories. Full compilation and scoped feedback continue.
