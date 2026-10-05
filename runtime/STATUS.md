# Lane R status

- New task: one pipeline builds each pinned cohort function through its real
  BTF entry, verifies/loads that object and composes all accepted providers.
  Retire synthetic-census acceptance plus a separate route rebuild.
- Last split-pipeline step is verified: generic live aggregate global bindings
  preserve object identity and original typed field reads; no snapshots/casts.
  Native accessor generation and host/extraction regressions pass.
- Final four-vCPU, 3-GiB KVM: **31 composed / 29 exercised / 792 compiled
  calls**, zero native fallbacks/imports, identical output, no trace loss,
  guest exit 0. New `vma_wants_writenotify`: **22 compiled calls**.
- All-183 diagnostic: **31 enabled / 29 exercised / 1,963 calls**, no fallback
  or imports, identical output; exit 1 for 152 unavailable/rejected objects.
- Latest retained M2 cut snapshot: **892/1,031 built / 222 admitted**,
  115 source-bearing / 107 probe-only. Cited, not rerun. Its diagnostic-entry
  acceptance does not prove execution with native arguments.
- This step: **892 -> 892 built / 222 -> 222 admitted / 30 -> 31 composed**.
  The unified pipeline will report built, accepted, loaded, running and calls.
- Raw `results/r-native-object-route-20261005/{matching-all,final}/`;
  counts `final/calls.tsv`; API and identities `composed-native-objects.md`.
- Reused route image SHA-256
  `2b4f7a8cada6150b3eccea33ad8a100fa5c1d572ff66089d4c6a534e4c83c8f9`;
  differs from the census image. Matching callbacks rebuilt after relink.
  No kernel submodule edit, verifier change or budget increase.
- U `73a6a693` supplies syscall-program scalar field declarations. Current
  RAW_TRACEPOINT route and retained image lack that write callback; direct
  stores also need undo on invocation faults before native fallback.
  Candidate rights do not prove ownership. Staged outputs remain transitional.
- `make kvm-test` last passed 10/10 four-vCPU guests:
  `results/kvm-test-20261003T232442Z/` (not rerun this step).
- Next: build the whole 1,031-function cohort once in real-entry form and
  cluster its first end-to-end failures. S owns attach/direct entries, V types.
  Arena compatibility isolates; it does not verify.
