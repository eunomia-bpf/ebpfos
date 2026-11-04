# Missing assembly summary during discovery

Whole-image `081005Z` stopped before per-function compilation in indirect
discovery with `std::out_of_range`. SC's guarded lookup is now being consumed
by run `084455Z`, with image `533673dfcfd0` and limits unchanged. Its full
bindings command now completes with return code 0 and LLVM verification;
prepared inventory is complete; streamed per-function extraction and
compilation are running together. Final compilation and admission/closure
counts remain pending. The actual command/output and small checkpoint are
`results/wk-20261013T084455Z/bindings.gz` and
`bindings-complete-readback.json.gz`; no canonical input is copied.

Raw compiler/control commands, output, source fixture and compared headers:
`results/wk-20261013T081005Z/bindings-recovery/`.
[CSV extract](wk-bindings-recovery-20261013.csv).

The final host fixture compares a restored prior `map::at` lookup with the
current guard. The prior lookup aborts with `std::out_of_range: map::at`.
The guard passes both source-contract variants: the existing proof-call
shape can select memory effects without an MC cache entry, while the real
callee's untyped function-pointer store remains an unknown writer. Both
fixed cases leave the complete LLVM module byte-identical. No descriptor is
registered, no eBPF object is emitted or loaded, and no KOperation is added.

Two earlier fixture attempts stop before reproducing this bug: the first
omits the x86 target triple; the second uses a code operand that already
populates the MC cache. Their failure logs remain distinct from the final
prior/fixed comparison. The final fixture and actual before/after control
outputs are retained; these are host controls, not KVM admission evidence.

At 2026-10-13T09:09:25Z, compilation had processed 3,500 of
21,628 attempts and emitted 3,048 units, including auxiliaries.
This is progress, not an original-function admission count; no new KVM load
has started. `results/wk-20261013T084455Z/compile-progress-readback.json.gz`
retains the observation.

Phase wording corrected: inventory completion did not establish completion
of streamed function-unit extraction. The active sharded extractors and
runner enqueue each unit into lowering as it arrives. The original early
readback remains unchanged; `phase-scope-readback.json.gz` and the compressed
runner source under `results/wk-20261013T084455Z/` retain the correction.
The preparation and inventory commands both returned 0; this host readback
issues no new compiler or KVM call and changes no admission count.
