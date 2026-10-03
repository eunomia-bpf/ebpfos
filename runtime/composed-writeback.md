# Bounded write-only output in the composed route, 2026-10-03

`output_contract.py` reads matching-image BTF and the unchanged source IR.
It accepts one `nocapture writeonly` struct pointer of 8–32 bytes only when
the final block before the sole return stores every 64-bit word. The BPF
entry gives the source BPF stack storage; per-function kfuncs stage the words
in the active invocation. L1 commits the complete output to the original
typed argument after successful dispatch, before returning to the native
caller. Missing words or dispatch failure take the native fallback with no
partial commit. The stock verifier sees the original source body.

For `set_normalized_timespec64`, matching BTF says `struct timespec64` is
16 bytes. The unchanged source has two 64-bit stores in its final block and
paired ±1,000,000,000 loop steps. The generated entry admits signed inputs
within ±4,000,000,000 and sends others to native; the bounded source loops
remain visible to the stock verifier. The unbounded trial exhausted verifier
logging, and the first bounded trial reloaded an unchecked frame scalar,
losing the bound. The final entry passes the checked SSA value to the source.
Those diagnostic logs are compressed under `results/r-output-copy-20261003/`.

The final object passed stock admission in a real four-vCPU, 3-GiB KVM guest.
Single-provider run: 6 compiled calls, zero native fallbacks, native and
substituted BusyBox output identical. Combined run: **11/11 admitted**, **10
exercised**, **279 compiled calls**, zero native fallbacks, output identical
(`first_divergence=-1`) and zero trace overruns/drops. Kernel image SHA-256:
`9a827df54813ab3fb85d89f7a1d83eceb0ba534392cb526576b327cb7e97e472`.
Compiler: Ubuntu Clang/LLVM 18.1.3. Raw:
`results/r-output-copy-20261003/{bounded-reuse,eleven}/console.log`.
The current pinned kernel also built and `make kvm-test` passed all 10 tests
in real four-vCPU guests: `results/kvm-test-20261003T205155Z/`.

| Provider | Compiled calls |
| --- | ---: |
| `__accumulate_pelt_segments` | 20 |
| `__x64_sys_rseq` | 4 |
| `arch_cpu_idle_exit` | 56 |
| `d_op_flags` | 4 |
| `inode_just_drop` | 4 |
| `irq_fpu_usable` | 1 |
| `ksoftirqd_should_run` | 0 |
| `rcu_is_cpu_rrupt_from_idle` | 126 |
| `rw_verify_area` | 45 |
| `set_normalized_timespec64` | 6 |
| `sigaction_compat_abi` | 13 |

The matching-image 1,021-function census remains **163 BPF compiled / 52
synthetic-entry stock-verifier admitted**, a **+0 / +0** change from route
work. This step moves live-route participation from 10 to **11 admitted**
and 9 to **10 exercised** in its composed oracle, adding six compiled calls
for the newly routed function. The earlier 10-provider run counted 642 calls
in a different command window; totals across windows are not comparable.
The newer canonical 999-function set is a different image and is not counted
by this route run. Other borrowed-pointer writes and pointer-result
provenance remain stock-verifier blockers. Arena compat isolation is not
verification.
