# Pointer identity result in the composed route, 2026-10-03

`identity_contract.py` reads matching-image BTF and source IR. It accepts a
typed pointer result only when the source directly returns a `void *`
parameter marked `returned readnone`. The generated BTF stub carries the
typed arguments, while an identity-result kfunc passes the returned pointer
bits to L1. L1 accepts them only if they equal that invocation's original
argument. This permits a verifier `scalar_or_null` pointer to return under a
different BTF pointer type without granting arbitrary pointer fabrication.
Missing or mismatched output falls back to native. The source body is not
rewritten and the pinned image's stock verifier admitted the provider.

The matching-image `exact_match` body returns its third argument directly.
The default composed command did not call it after publication, so the test
runner accepts an optional `COMPOSED_COMMAND` build setting. The successful
command was:

```
/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello; /bin/busybox mknod /testnull c 1 3; /bin/busybox cat /testnull; /bin/busybox rm /testnull'
```

Creating a fresh character-device inode caused one live `exact_match` call.
In a real four-vCPU, 3-GiB KVM guest, the single-provider run admitted and
executed it once with zero fallbacks and identical native/compiled output.
The combined run admitted **13/13**, exercised **12**, and recorded **1,167
compiled calls**, zero native fallbacks, no trace overruns/drops, and exact
BusyBox output equality (`first_divergence=-1`): `EBPFOS` and
`hello from the initramfs`. Raw logs:
`results/r-pointer-identity-20261003/{fresh-char,thirteen}/console.log`.
Matching image SHA-256:
`a050e41f3d97e0215ff077a48540cdcca41075d109a26cde4052b5ef625f512f`.
Compiler: Ubuntu Clang/LLVM 18.1.3; kernel stock verifier, no limit change.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 44 |
| `__x64_sys_rseq` | 7 |
| `arch_cpu_idle_exit` | 222 |
| `calc_wheel_index` | 9 |
| `d_op_flags` | 10 |
| `exact_match` | 1 |
| `inode_just_drop` | 11 |
| `irq_fpu_usable` | 2 |
| `ksoftirqd_should_run` | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 774 |
| `rw_verify_area` | 55 |
| `set_normalized_timespec64` | 16 |
| `sigaction_compat_abi` | 16 |

Against the prior matching-image 12-provider route, this adds one admission
and one exercised function. The command window changed, so the 1,167-call
total is not a delta from the prior 270-call run; the new provider contributed
one call in this window. The separate canonical 999-function census remains
**260 BPF compiled / 101 stock verified**, a **+0 / +0** change from route
work. This test does not show that all 101 canonical functions route: it uses
the older matching image and only thirteen selected providers. Arena compat
isolation is not verifier admission.
