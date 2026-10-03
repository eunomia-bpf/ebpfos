# Indirect-call lane

Whole-LTO discovery and opt-in ordinary IR dispatch are implemented in
`tools/componentizer/indirect/`. The host diagnostic checks 2,001 scalar inputs,
two ops-table implementations, an open callback, native pointer identity,
wrong-slot rejection, null and foreign-pointer faults. LLVM 18.1.3 emits BPF
without `callx` for that fixture. Raw: `results/i-indirect-20261003/host-test.log`.
These are diagnostics, not guest execution or a proof.

The paired canonical 999-function census uses original matching-image IR
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726` and image
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The image is non-relocatable; comparisons use its linked native symbol addresses.
Control driver/pass revision: `33455a62`. Control census reports 257 BPF objects
and 94 stock-verifier admissions (`results/m2-canonical-p9185-20261003/`).
The dispatch arm is running under `results/i-indirect-20261003/canonical/`.
No candidate-arm KVM outcome is claimed until its guest batches complete.

The composed function route currently lacks exception-status fault fallback and
raw-tracepoint registration of stock `bpf_throw`. This is a runtime-contract gap,
not a verifier rejection to bypass. No composed takeover increase is claimed.
Arena compat provides isolation, not verification.
