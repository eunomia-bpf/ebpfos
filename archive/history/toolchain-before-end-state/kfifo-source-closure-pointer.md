# Retired kfifo arena pointer adapter

Archived on 2026-10-07. The arena pointer adapter and its launchers were
removed under the end-state design. The following records the original
experiment, including its failed stock-verifier admission; its recipe is
not a current implementation or closure test.

## Pointer-bearing source method

`run-pointer-kvm.sh` uses the unchanged `__kfifo_skip_r` method, whose source
reads `fifo->data` and then reads a byte through it. Its experiment entry
allocates a private arena page and places both the FIFO structure and byte
data in that page. It applies the same non-code export-metadata cleanup and
checks that the source method's `.text` bytes are unchanged.

```sh
sh archive/experiments/kfifo-source-closure/run-pointer-kvm.sh .build/m3-nullblk-x86_64 .build/kernel-x86_64 results/kfifo-source-pointer-<run>
```

In `results/kfifo-source-pointer-final-20261001/`, Clang 18.1.3 failed to
compile the experiment entry at the arena-to-generic pointer cast. Clang
19.1.1 compiled and linked it. The four-vCPU KVM verifier then rejected the
program with `R6 invalid mem access 'scalar'`: the unchanged method read the
`data` pointer field from an arena object, but its generated BPF did not
retain that field's arena pointer type. The raw Clang 18 failure, linked BPF
object, complete verifier log, image hash, and tool identities are in the
result. The method did **not** execute.

The contrast with `__kfifo_out_linear` narrows the missing compiler work:
owned pointer fields need generic LLVM IR address-space propagation across
loads and function calls before the BPF backend. This diagnostic does not
justify a kfifo-specific rewrite, a verifier exception, or a claim of full
stateful object takeover. Arena compat isolation is not verification.
