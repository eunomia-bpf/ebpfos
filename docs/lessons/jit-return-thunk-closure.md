# Emitted return thunks are component dependencies

A two-instruction constant-return BPF component emitted 31 JIT bytes in the
mitigation-enabled KVM image. Its final jump's measured kernel target was
`retbleed_return_thunk`. Copying exact text into the minimal boot guest without
linking that thunk produced KVM shutdown (exit 8), not a successful return.
The image without mitigations emitted a self-contained 27-byte RET version.

A source BPF call graph can miss dependencies introduced by the JIT and CPU
mitigation selection. The loader/handoff must account for emitted targets and
final addresses; the finding does not authorize disabling mitigations or
rewriting bytecode. Closure and bootstrap requirements remain in
`docs/design.md` P1/P8/P9. This is an isolated linking diagnostic, not a WK fix.
Evidence: `experiments/proto/bootstrap-jit-linking/README.md`, compressed raw
output with exact bytes, address, target symbol and failure in
`results/px3-bootstrap-linking-20261010-02/`.
