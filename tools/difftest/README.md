# Differential oracle and comparator diagnostics

This directory retains deterministic operation traces, a separate native
Linux syscall oracle, byte-stream comparison and deliberately incorrect
host adapters that test the comparator. It does not compile, admit, load or
substitute kernel components. Closure admission and differential execution
are measured by the current pilots in [`docs/idioms/`](../../docs/idioms/).

## Retained tools

| Files | Purpose |
| --- | --- |
| `trace.c` | Seeded operation traces for pipe, eventfd, block, char, net and veth |
| `replay.c`, `common.c`, `common.h` | Replay, deterministic payloads, complete byte-stream logs and first divergence |
| `linux_*_adapter.c` | Separate native Linux syscall oracle |
| `buggy_*_adapter.c` | Deliberately incorrect host implementations for comparator diagnostics |
| `*_adapter.h`, `*_adapter_example.c` | Host test interfaces and inert example implementations |
| `run.sh` | Build the host tools, replay the same trace twice and compare logs |
| `check.sh` | Every kind must pass the identical-oracle control and detect its incorrect adapter |

An optional host adapter may be linked with `DIFTTEST_COMPONENT_OBJ` for
comparator diagnostics. This historical option name denotes a user-space
test object, not an eBPF component or permission to route native kernel
objects. An unavailable adapter is an error, not a native fallback.

## Host diagnostics

```sh
sh tools/difftest/check.sh
sh tools/difftest/run.sh pipe 7 400 linux buggy
sh tools/difftest/run.sh eventfd 7 400 linux buggy
sh tools/difftest/run.sh block 7 400 linux linux
sh tools/difftest/run.sh char 7 400 linux buggy
```

`run.sh` arguments are kind, seed, operation count and the two adapter names.
`DIFTTEST_OUT` selects the output/build directory and `CC` the host compiler.
Exit status zero means identical logs; nonzero means a mismatch or failure.
The deliberately incorrect examples are expected to return nonzero.

Network controls require user/network namespaces and dummy/veth support.
They use throwaway native devices and never dispatch through a substituted
eBPF function. Block controls use `/dev/ram0` when available; otherwise a
regular file is a host diagnostic only, not a block-driver execution claim.

Traces carry their seed and operation count. Replay emits return values,
errors, CRCs, poll state and complete moved bytes as `D<offset> <hex>` lines.
The byte comparison detects changes that equal checksums alone could miss.
Pipe/eventfd generation maintains progress or uses nonblocking operations;
char exercises null/zero/full behavior and block accesses remain aligned.
Net/veth logs use adapter-owned transmitted counters to avoid unrelated
background network traffic changing the oracle's output.

For a closure test, compile and admit the complete source closure and run it
in a four-vCPU KVM guest through an eBPF fixture driver. Run the original
native closure separately on the same inputs and compare values and state.
Host self-tests establish neither stock-verifier admission nor execution of
kernel functions; no closure-count gain follows from their success.

The retired takeover manifests, route measurements and instructions are in
[`docs/history/toolchain-before-end-state/difftest/`](../../docs/history/toolchain-before-end-state/difftest/).
The takeover gates and route KVM runner are deleted.
