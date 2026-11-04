# Matching-image BusyBox checked-output-root round

The full saved BusyBox set joins **1,021** executed functions to the same
linked IR and image as the preceding round. The generic, opt-in
`--checked-output-root 16` rule binds one synthetic null argument to a
checked array-map value only when the target writes through fixed offsets
within 16 bytes and neither reads nor passes that pointer onward. The F/P/U,
arena and KOperation inputs stayed pinned to the preceding round. The added
root pass is revision `f2221699`.

| Same-image full set | Baseline | Checked output root | Change |
| --- | ---: | ---: | ---: |
| BPF compiled | 101 | 101 | 0 |
| Stock-verifier admitted | 12 | 14 | +2 |
| Unmapped x86 first failures | 897 | 897 | 0 |

`calc_wheel_index` and `set_normalized_timespec64` changed from scalar
invalid-access rejection to admission. No other compiled or verified row
changed. Both KVM guest batches reached `F_GUEST_END` with four CPUs on image
SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Compiler: Ubuntu Clang/LLVM 18.1.3; pinned baseline pass revision:
`8245772a`; kernel source gitlink: `860ca4a0`.

Raw coverage, inputs, guest verifier logs and objects:
`results/r-busybox-root-main-20261002/current/`. Baseline:
`results/m2-busybox-cycle-20261002/round-matching-20261002/current/`.
The result is synthetic-entry load admission, not live component execution
or Linux object ownership. Arena compat state provides isolation, not
verification.
