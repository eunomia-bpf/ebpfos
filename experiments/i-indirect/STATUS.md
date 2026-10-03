# Indirect-call lane

Whole-LTO discovery and opt-in ordinary IR dispatch are implemented in
`tools/componentizer/indirect/`. The host diagnostic checks 2,001 scalar inputs,
two ops-table implementations, an open callback, native pointer identity,
wrong-slot rejection, null and foreign-pointer faults. LLVM 18.1.3 emits BPF
without `callx` for that fixture. Raw: `results/i-indirect-20261003/host-test.log`.
These are diagnostics, not guest execution or a proof.

The paired canonical 999-function census uses original matching-image IR
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726` and image
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The image is non-relocatable; comparisons use its linked native symbol addresses.
Control driver/pass revision: `33455a62`. Control census reports 257 BPF objects
and 94 stock-verifier admissions (`results/m2-canonical-p9185-20261003/`).
The first valid dispatch arm is recorded below; its setup failures remain separate.

The composed function route currently lacks exception-status fault fallback and
raw-tracepoint registration of stock `bpf_throw`. This is a runtime-contract gap,
not a verifier rejection to bypass. No composed takeover increase is claimed.
Arena compat provides isolation, not verification.

## Step 1 measured result

Commit `4e423999`, paired with the frozen `33455a62` canonical pipeline and
matching-image KOperation IDs: **261 compiled / 95 stock-verifier admissions**
versus **257 / 94** in the control, on all **999** canonical functions.
Three real four-vCPU KVM guest batches completed. Raw:
`results/i-indirect-20261003/step1/{coverage.tsv,guests/}`.
The new admission is `__hrtimer_setup`; all 94 control admissions remain.
Nine roots gain BPF codegen and five lose it (mostly declarations lacking debug
prototypes). The 12 previous `callx` first failures all move to other checks;
none of those 12 is newly admitted. Additional composed functions: **0**.
Synthetic-entry admission is not live execution.

Whole-LTO discovery reports 207 sites in 134 canonical functions; 99 sites use
an ops-member set, with 60,770 candidate edges overall and a maximum set of
1,368 for an open `void(pointer)` ABI. These are static candidate edges, not
executed calls. Representative sets:

| Root | Sites and candidate sizes | Narrowing |
| --- | --- | --- |
| `vfs_read` | 47, 15 | `file_operations` read / read_iter |
| `__wake_up_common` | 20 | signature; unknown member writes retain the full set |
| `ktime_get` | 5 | `clocksource` first member, recovered from debug pointer type |
| `d_same_name` | 1 | `dentry_operations` d_compare |
| `irq_chip_ack_parent` | 5 | `irq_chip` irq_ack |

Two setup failures are retained separately: `invalid-bindings/` used a path
that repository cleanup had compressed; `invalid-kop-ids/` omitted the image's
KOperation ID bindings. They are excluded from the comparison above.

The syscall KVM fixture subsequently exposed two real faults in the initial
exception approach: LLVM omitted the mandatory final BPF exit after a noreturn
call, and the canonical image's `CONFIG_UNWINDER_GUESS` JIT does not support
stock `bpf_throw`. Raw attempts are under `fixture-kvm-*`. The next compiler
step uses explicit return-status propagation, not a kernel/configuration change.
