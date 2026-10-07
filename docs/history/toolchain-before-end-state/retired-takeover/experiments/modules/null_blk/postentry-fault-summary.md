# Generic block fault boundary (2026-10-02)

Kernel `0c56cb5d2` returns a block I/O error when an entered component fails or
returns an invalid frame. A missing binding still falls back to the native
driver because no provider entered. This applies to both `queue_rq` and
`submit_bio`; the route disables component mode after the fault so later I/O
uses the native driver. It does not replay the failed request or bio.

On a clean 7.1.8-00229-g0c56cb5d24f2 image in a 4-vCPU KVM guest, a small
diagnostic BPF provider returned `BLK_STS_IOERR` after entry. Clang 18.1.3
compiled it, and the stock verifier admitted it. The null_blk `queue_rq` write
returned `EIO`, added one fault and zero native entries, then later I/O passed
through the native queue. The brd `submit_bio` write gave the same result and
left the original 4 KiB RAM-disk page unchanged. Both routes separately
passed their missing-binding fallback oracles. The unchanged-source null_blk
no-storage provider still completed 75 component requests with no native
entries during that phase; live switching and return to native also passed.

Raw guest logs are under `results/m3-block-postentry-20261002/` in
`fault-kvm-clean`, `source-kvm-clean`, `bops-fault-kvm-clean`, and
`bops-native-kvm-clean`.
The diagnostic provider checks failure handling, not source-derived takeover;
the source-derived claim comes only from the separate null_blk success run.
No new L1 effect, arch header, or per-driver production code was added.
