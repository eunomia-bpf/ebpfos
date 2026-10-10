# An empty pipe can retain a released page for reuse

The [72-case native KVM prototype](../../experiments/proto/pipe-empty-page-cache/README.md)
consumed anonymous pipe buffers in four orders, with and without a real tee
alias. A pipe releasing its shared buffer while another queue held the page
did not cache it. The final consumer, with a free cache slot and one reference,
retained the page in that pipe's `tmp_page` cache.

All 54 cases with both queues empty kept that original page cached across
native `synchronize_rcu`; the other 18 kept it queued in the alias. Grace
intervals were 3.53228–320.43943 ms. Later original writes reused the page
in 36 cases, and alias writes reused it in the other 36. All 369,360 returned
bytes matched, with 144 EOFs and no history errors. Each new buffer had its
own offset-zero range and merge flag, including reused alias pages whose
earlier tee buffer had no merge flag.

Inference for migration: empty queue counts cannot stand in for absence of
owned storage. The final release can transfer a live page reference to one
pipe's cache, which a later write consumes. Preserving only queued buffers
would omit reachable `tmp_page` fields. The cache contains page pointers,
not buffer operations; storage ownership and future callback targets remain
separate questions. This complements the
[shared append lesson](px1-moved-pipe-page-append.md): append and released-page
reuse have different native preconditions.

[Analysis and adjacent CSV](../../experiments/proto/pipe-empty-page-cache/analysis.md)
cover the only directory, `results/px1-pipe-empty-page-cache-20261010a/`,
with compressed raw retained. The observer holds no extra page reference and
changes no cache or buffer fields. The original stays live through each
page-equality comparison, avoiding freed-address reuse as an identity test.
This sequential native control covers available cache slots, not full-cache
eviction, concurrent migration, code retirement or stock BPF admission.
[The design](../design.md) owns the migration and lifetime obligations.
