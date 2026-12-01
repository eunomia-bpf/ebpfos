# Finished output retirement

After 1bdff190ddddf6940fc1571f21625356bf5b740f and all extracted tables were pushed, verified every committed
prototype file against disk and found zero open descriptors or mappings under
`results/proto-sched-binary-result-lowering-20261016-01`. Removed that complete finished directory: 528 files,
162648014 logical bytes, 164397056 allocated file bytes. It contained the
compressed compiler work archive, JIT/verifier outputs, native-machine dump,
controls and switch receipts already cited by analysis.md. No active run used
it; no canonical RT input, image, BTF, IR or another workstream's output was removed.
Owned `.build` trees remain0. [Exact record](cleanup.csv).
