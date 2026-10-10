# An entry-name substring replacement changed an integer type

While adapting the [ordinal-width prototype](../../experiments/proto/bpf-loop-paired-ordinal-width/README.md),
a Python substitution of `t32` with `n32` also matched the substring in
`uint32_t`. The C++ harness then failed with unknown type `uinn32_t` before
any KVM execution. [The diagnostic extract](../../experiments/proto/bpf-loop-paired-ordinal-width/failed-build.csv)
records return code 1 and zero guest runs. Original source snapshots and
compressed compiler output remain in
`results/proto-bpf-loop-paired-ordinal-width-20261010/`.

Restoring `uint32_t` allowed a separate completed run. When adapting fixture
entry names, restrict replacement to the intended identifier prefixes or
explicit names and review the source difference. A compile failure caused by
orchestration is a host diagnostic, not a verifier rejection. Both attempts
are cited in the prototype analysis; raw is retained until that analysis and
its adjacent small extracts are pushed.
