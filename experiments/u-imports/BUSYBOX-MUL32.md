# BusyBox unsigned 32-bit multiply form, 2026-10-03

The x86 IR for `__const_udelay` contains the pure `mull %edx` form with
two 64-bit constraint operands and `{ i64, i64 }` result. The new generic U
machine rule truncates each operand to 32 bits, multiplies them as unsigned
64-bit values, and returns the high and low 32-bit words zero extended to
64 bits. The form table classifies the same exact signature. An LLVM 18.1.3
plugin build and `opt-18` on the extracted function succeeded; the resulting
IR contains the multiply and shift and no `mull %edx` call.

The full matching-image 993-function set used image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
the same selected functions, KOperation IDs, bindings, and frozen other passes
as `results/u-busybox-wide-shift-20261003/candidate-full/`. Clang and llc
reported Ubuntu LLVM 18.1.3. All three batches finished in real four-vCPU
KVM guests (`F_GUEST_END` in each log). Raw coverage, preflight, object and
guest failure logs: `results/u-busybox-mul32-20261003/full/`.

| Full selected set | Control | With rule | Change |
| --- | ---: | ---: | ---: |
| BPF objects | 229/993 | 228/993 | -1 |
| Stock verifier admissions | 61/993 | 61/993 | 0 |
| Preflight closure stops | 12,473 | 12,444 | -29 |
| Stops naming `__const_udelay` | 1,802 | 0 | -1,802 |

The only BPF-object difference is `_raw_read_lock`: the control emitted an
object that later failed unresolved external BTF; this run failed codegen on
an x86 `incl %gs:` form in its closure. The new run's extracted forms for
that root contain no `mull %edx`; the cause of its codegen difference is
unresolved, so the measured compiled count is reported as a loss. The next
common closure stop after `__const_udelay` is `prb_reserve`. The 16-function
pipe-write slice remains 4 compiled and 1 admitted. These are standalone
synthetic-entry load probes, not BusyBox execution in compiled form; arena
compatibility provides isolation, not verifier admission.
