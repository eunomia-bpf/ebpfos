# BusyBox time-read effect, 2026-10-03

The generic L1 `timespec64` effect calls the native real, multigrain-real, or
coarse multigrain-real clock reader (modes 0, 1, and 2). P replaces direct
calls to those Linux C APIs. It preserves the synthetic probe entry's call to
the selected source function, so a source function is never counted merely
because its entry was replaced by the effect. The kernel service is commit
`0b857e402` on `ebpfos/v7.1.8`.

The four-vCPU BusyBox KVM trace in `results/p-time-20261003/trace-sleep/`
executed `busybox sh -c 'echo EBPFOS | cat; cat /hello'` and yielded 987 exact
functions in the linked IR. The trace, both load runs, and the kernel image
have SHA-256 `4fbe55db32f2f689f963481e6c5e5348bfd56083e4df5309c39effa9bcaf7dca`.
Clang and LLVM are 18.1.3; the guest runs Linux 7.1.8+ with its stock verifier.
The image and linked IR remain under `/tmp/p-time-20261003/`, outside results.

| Same image, 987 functions | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Old P pass: `results/p-time-20261003/full-control-matched/` | 155 | 57 |
| Time effect: `results/p-time-20261003/full-final/` | 157 | 57 |

Only `current_time` and `atime_needs_update` newly compile. The verifier
resolves the new kfunc call in `current_time`, then rejects an untyped shared
inode pointer; `atime_needs_update` rejects its pointer before reaching that
call. Both report `verifier_invalid_access`. No previously compiled or admitted
function regressed. The executed `ktime_get_coarse_real_ts64_mg` source root
still invokes its body and rejects `verifier_pointer_type`; a focused guard
check is in `results/p-time-20261003/root-guard/`.

These are standalone synthetic-entry loads, not composed replacement
execution. Next: the pipe-write functions listed in `slice.md`, starting with
the largest generic blocker that can preserve typed pointer proof.
