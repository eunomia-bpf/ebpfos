# Sized global byte-buffer contract

Raw: `results/v-buffer-contract-20261012/`. [Key CSV](BUFFER-CONTRACT-20261012.csv). Kernel patch `e538a77cc`; compiler/caller fixes through `0138e9070`.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Image-gated source buffer/count descriptions; shared kfunc size checks on compiled globals; unchanged base/count forwarding to REP | **+0** in [WK’s candidate two-hub check/CSV](../../archive/history/wk-runs/wk-hubs-20261012T084209029686Z.md); next containing full run pending | **8,192/8,192** separate-native REP pairs match; 1,432 distinct outputs |

The final four-vCPU KVM image passes **29 load controls: 6 admissions, 23 expected refusals**. Caller extent, readonly, NULL, untrusted provenance, count/base identity and callback/freplace restrictions remain checked. Callees get opaque buffers; direct accesses gain no extent. User addresses stay scalar. Globals remain verified bodies. No verifier budget or canonical configuration changes.

WK compiles five real units and checks both hubs independently. Nofault stops at missing scalar write authority for current-task `pagefault_disabled` (type 45190, offset 2028, width 4; U). User copy stops at suffix arithmetic on its nullable opaque destination; its real `rep_movs_alternative` also rejects a fixed-width source load. Two existing dependency bodies admit; three fresh loads plus two exact reuses yield five audited triplets. Entries never execute. Original copy widths, failed-output stores and cleanup still need faithful instruction consumers.

The native oracle boots original Linux separately. The REP differential observes complete destination checksums and remaining counts for lengths 0–64, valid private ranges, overlap and zero-length NULL. It tests no copy-hub fault path or boot. Image/source/plugin hashes and exact commands are in compressed identities and evidence; the candidate uses archived base `0243138642ac` plus five exact patch files. Canonical assets stay in place.

`evidence.tar.gz` retains earlier build, import, boot, BTF-tag oops and differential failures; the CSV records them. `driver-contract-host.tar.gz` and `driver-environment-host-final.log.gz` retain the generic caller repairs: actual image capability, initialized one-byte storage with variable count 0–1, scalar addresses, unchanged Linux instructions/legacy entries, and 20 cache/invocation host tests. Independent globals still receive the full contract range. Every failed and completed WK scope has its own committed analysis/CSV.
