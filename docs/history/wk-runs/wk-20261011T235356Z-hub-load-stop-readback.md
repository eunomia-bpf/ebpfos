# Exact nofault hub load stop

Raw: `results/wk-20261011T235356Z/hub-load-stop-readback/`. [CSV extract](wk-20261011T235356Z-hub-load-stop-readback.csv).

The readback parses the real retained KVM triplet for load 11038 from `results/wk-hubs-20261012T013957967367Z/kvm/cached.tar.gz`. Nofault-copy emits 91 instructions, but libbpf open returns −2 before any verifier check: `failed to find BTF for extern 'init_top_pgt'`. Its own body remains **not checked**. The normalized unresolved-symbol cause is useful for ranking; alone it hides the concrete binding needed by this hub. The board now displays the actual libbpf message for load-opening failures. Future scoped checks apply the same generic presentation rule.

The six-hub compiled/admitted/closed counts remain **2/0/0**, with zero compiler calls and zero new KVM calls in this readback. The source scoped check reused ten actual load records. All other hub states and full-run totals stay as measured; this is diagnostic detail, not a gain. The compressed before/after board and page, actual triplet, observer, controller source and passing 12 host tests retain the evidence. STATUS stays at 40 lines; the adjacent CSV is below 1 MB. Canonical inputs and live full-run preparations are untouched.
