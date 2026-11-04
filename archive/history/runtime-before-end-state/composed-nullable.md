# Source-checked nullable pointer entry, 2026-10-03

The BTF-generated typed pointer accessor can return null because the native caller passed null. The ordinary entry guard then falls back before a source function's own null branch can run. `entry.py --nullable-checked-pointers` emits an optional variant: for a used pointer argument, it preserves the nullable accessor value when the lowered source IR explicitly compares that argument with null **and** LLVM marks the function `memory(read)` or `memory(none)`. Other pointers retain the nonnull guard. The source body is unchanged and the stock verifier must admit the generated program. The default guarded entry remains available.

In the matching Clang/LLVM 18.1.3 image, `rw_verify_area` checks its position pointer for null in source IR. The same extracted source body and BTF stub were used for a guarded and nullable entry. Both passed the stock verifier and ran in separate real four-vCPU, 3-GiB KVM guests with native and substituted BusyBox output identical (`EBPFOS`, `hello from the initramfs`, `first_divergence=-1`). Paired raw: `results/r-null-rw-20261003/{guarded,nullable}/console.log`. Guarded: **30 compiled calls / 7 native fallbacks**. Nullable: **37 compiled calls / 0 fallbacks**. The total routed calls were 37 in each run. The nullable object SHA-256 was `bb0b3aa785f82e890cd20abbbed48fc7059188234480ab206eb40f1985545e15` before and after the added read-only eligibility check.

The nullable provider then ran with nine other providers in the same four-vCPU guest. All ten passed stock admission; nine were exercised, with **642 compiled calls**, identical BusyBox output, `first_divergence=-1`, and zero trace overruns or drops. Raw: `results/r-null-rw-20261003/ten-strict/console.log`. Matching image SHA-256: `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`.

| Provider | Compiled calls | Native fallbacks |
| --- | ---: | ---: |
| `__accumulate_pelt_segments` | 38 | 0 |
| `__x64_sys_rseq` | 4 | 0 |
| `arch_cpu_idle_exit` | 119 | 0 |
| `d_op_flags` | 4 | 0 |
| `inode_just_drop` | 4 | 0 |
| `irq_fpu_usable` | 1 | 0 |
| `ksoftirqd_should_run` | 0 | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 414 | 0 |
| `rw_verify_area` | 45 | 0 |
| `sigaction_compat_abi` | 13 | 0 |

The eleventh previously admitted provider, `kernfs_active`, was not rebuilt for this run: its extracted source still references `__preempt_count`, which the earlier whole-function compiler lowered. The previous 11-provider oracle remains 11 admitted, 10 exercised and 699 compiled calls; these totals come from different command windows and must not be added. In the paired `rw_verify_area` result, this change moves **7 calls from native fallback to compiled execution**. The saved matching-image 1,021-function census remains **163 compiled / 52 stock-verifier admitted**, **+0 / +0** from this routing change; the current 999-function census is a separate image and remains **258 compiled / 100 admitted** at the latest committed round. Borrowed-pointer writes and pointer-result provenance still prevent all verified functions from taking part. Arena compat isolation is not verification.
