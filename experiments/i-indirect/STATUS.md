# Indirect-call lane

Latest paired canonical result: **272 compiled / 96 admitted / 999 functions**,
versus frozen control **257 / 94** (**+15 / +2**), with no control compilation
or admission losses. **Composed canonical increase: 0.** Dispatch-before-ABI is
now the default; misses still require integration with the runtime's full-output
fault contract before generic composed takeover can be claimed.

Whole-LTO discovery and opt-in ordinary IR dispatch are implemented in
`tools/componentizer/indirect/`. It records whole-LTO candidates, compares
Linux pointer identities, selects compiled / bound-export / counted native
calls, and propagates missed-target faults through compiled callers.
The 2,001-input host diagnostic checks bound exports and caller effects after
faults as well as pointer identity and native-call counts. LLVM 18.1.3 emits BPF
without `callx`. Raw: `results/i-indirect-20261003/host-status-test.log`.
Host checks are diagnostics, not guest execution or a proof.

The paired canonical 999-function census uses original matching-image IR
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726` and image
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The image is non-relocatable; comparisons use its linked native symbol addresses.
Control driver/pass revision: `33455a62`. Control census reports 257 BPF objects
and 94 stock-verifier admissions (`results/m2-canonical-p9185-20261003/`).
The first valid dispatch arm is recorded below; its setup failures remain separate.

The compiler returns `-EFAULT` before the source continuation on a miss. The
composed function route falls back when a required full output is unwritten;
for routes that do not require that output, it accepts program status as a
result. This status/result contract still needs integration before generic
fault fallback can be claimed. No composed takeover increase is claimed.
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

Two setup failures are retained separately: `invalid-bindings.tar.gz` used a path
that repository cleanup had compressed; `invalid-kop-ids.tar.gz` omitted the image's
KOperation ID bindings. They are excluded from the comparison above.

The syscall KVM fixture subsequently exposed two real faults in the initial
exception approach: LLVM omitted the mandatory final BPF exit after a noreturn
call, and the canonical image's `CONFIG_UNWINDER_GUESS` JIT does not support
stock `bpf_throw`. Raw attempts are under `fixture-kvm-*`. Step 2 uses explicit return-status
propagation and the existing ABI packer.


## Step 2 verification

Misses now return private `{value, status}` results, and every affected compiled
caller exits on nonzero status before subsequent source effects. Native imports
increment a private ARRAY counter map; misses, compiled callbacks and bound
exports do not. Assembly declarations without debug prototypes use explicitly
reported scalar IR ABI metadata; unknown pointee types remain subject to actual
kernel BTF and stock-verifier checks. Aggregate imports without debug metadata
fail explicitly.

Real four-vCPU KVM executes the nested fixture's two compiled callbacks, one
actual `bpf_ebpfos_effect_tsc` native call (counter exactly one), and two misses
(null and foreign pointer, `-EFAULT`, result unwritten, counter zero).
All five loads pass the stock verifier at its 1,000,000 instruction limit.
Raw: `results/i-indirect-20261003/fixture-nested-kvm/guest.log` and
`fixture-nested.o`; the host also exercises a bound component export.
The compiled fixture identity constants are synthetic, not kernel addresses.
These fixture functions do not contribute to the canonical metric.

This fixture runs on a separate existing full-config image with syscall
program-test-run support, booted with `nokaslr`: image SHA
`cdac923fc6cc1b94521334c93f4d0acbc076b8773fc0fa83b91bb82d5a462316`,
guest `7.1.8-00253-ge2aef8187f19-dirty`, GCC 13.3.0 / GNU ld 2.42,
`#85` (2026-10-03 20:06:34 UTC). It uses that image's real native address table.
The canonical Clang 18.1.3 image admits the fixture but syscall test-run returns
`-524` (`ENOTSUPP`); raw `fixture-kvm-status-live/guest.log` records this.
No kernel source, configuration or verifier limits were changed by lane I.


The full paired 999-function census now reports **267 compiled / 96 stock-verifier
admissions**, versus **257 / 94** in the frozen control and **261 / 95** in Step 1.
All 94 control admissions remain. The new admissions are `__hrtimer_setup` and
`special_mapping_close`; the latter previously stopped at `callx`.
Three four-vCPU matching-image KVM batches reached `F_GUEST_END`.
Raw: `results/i-indirect-20261003/step2/{coverage.tsv,guests/}`.
Whole-LTO candidate sizes remain 207 sites / 134 owners / 99 narrowed sites /
60,770 edges / maximum 1,368; the per-site list is
`step2/canonical-candidate-sizes.tsv`. Additional composed canonical functions:
**0**. Admission of a synthetic entry is independent of live substitution.

The remaining compilation loss against the control is `uprobe_munmap`
(`backend_select`). Some units fail explicitly because a compiled target's ABI
was packed before dispatch; the next paired step moves dispatch before that
existing packing stage. Step 1 compiler evidence is compressed in
`step1/work.tar.gz`; raw guest logs and coverage remain directly available.


## Step 3: before-ABI ordering

Dispatch before the ordinary ABI packer removes the explicit target-ABI
mismatches. The full paired canonical run reports **273 compiled / 95 admitted**
versus control **257 / 94**. Every control BPF compilation remains; two
admissions are gained (`__hrtimer_setup`, `special_mapping_close`) and one is
lost (`__hrtimer_run_queues`). The latter repeats in an isolated matching-image
KVM retry: `-EBUSY`, "map is exclusively owned by another BPF program",
`processed 0 insns`. No rejected object is counted as admitted.
Raw: `results/i-indirect-20261003/step3/{coverage.tsv,guests/}` and
`step3-isolated-retry/guests/0/guest.log`. All three census guests reached
`F_GUEST_END`; all 273 compiled objects disassemble without `callx`.
Step 2's 267 compiled objects also contain zero `callx` instructions.
The same nested KVM fixture passes with this plugin (`fixture-preabi-kvm/`).
The host diagnostic additionally covers a six-argument compiled callback.

Before-ABI dispatch exposes 23 libbpf object-opening failures, including raw
`__tracepoints` relocations, three LLVM/backend failures and two host optimizer
timeouts. These remain visible, alongside the actual verifier failures.
`--dispatch-stage codegen` retains the Step 2 arm; `pre-abi` reproduces Step 3.
The former is the default while the ownership regression remains unresolved.

The ownership regression adds arena allocation/free to an entry that did not
need them in Step 2. It has 874 native candidate branches, each currently with
its own four-byte counter lookup key. The existing arena pass spills large
stack frames before later optimization. The next generic fix reuses one
lookup-key slot per function; the helper consumes key zero synchronously.

Candidate sizes are unchanged: 207 sites, 134 owners, 99 narrowed sites,
60,770 edges, median 13, maximum 1,368. Three sites have zero candidates:
`special_mapping_close`, `__mark_inode_dirty`, `mmap_action_complete`.
In particular, the new `special_mapping_close` admission demonstrates no
matching callback execution. Composed canonical increase remains **0**.


## Step 4: one synchronous counter key per function

Each BPF function reuses one four-byte lookup-key slot across its native branches
and sites. This preserves every candidate comparison, direct call, counter
increment and miss check. It prevents instrumentation from spilling thousands
of otherwise redundant key slots into an arena before optimization.

The full canonical census is **272 compiled / 96 stock-verifier admissions**:
**+15 / +2** against the same frozen control, with **no control compilation or
admission losses**. `__hrtimer_run_queues` no longer contains the added arena
allocation/free, and admission is recovered. All three four-vCPU matching-image
KVM batches reached `F_GUEST_END`. All 272 compiled objects contain zero `callx`.
New admissions remain `__hrtimer_setup` and `special_mapping_close` (the latter
has zero candidate targets and demonstrates no matching callback execution).
Raw: `results/i-indirect-20261003/step4/{coverage.tsv,guests/,callx-scan.txt}`.

The current plugin also passes the 2,001-input host diagnostic and all five
nested real-KVM fixture cases, including the actual native TSC call counted
exactly once and two misses that stop before the caller writes its result.
Raw: `host-key-test.log`, `fixture-key-kvm/guest.log`, `fixture-key.o`.
The fixture uses the separate full-config image identified in Step 2; it is
independent of the matching-image canonical admission census.

| Paired arm (999 functions) | BPF compilation | Stock-verifier admission |
| --- | ---: | ---: |
| Frozen control (`33455a62`) | 257 | 94 |
| Step 1 (`4e423999`) | 261 | 95 |
| Step 2 (`3b0686af`) | 267 | 96 |
| Step 3 (`b5293d9c`, before ABI, separate keys) | 273 | 95 |
| Step 4 (before ABI, shared key) | 272 | 96 |

Candidate inventory remains 207 sites / 134 owners / 99 narrowed sites /
60,770 static edges / median 13 / maximum 1,368. Representative sizes are the
same as the earlier table; all sites are in `step4/canonical-candidate-sizes.tsv`.
The largest open LLVM ABI sets remain conservative because pointer pointee types
are opaque. This inventory is not a C type proof or an executed-call count.

Remaining observed failures include 676 original assembly preflight exclusions,
43 later assembly failures, 80 unresolved BTF imports, 23 libbpf object-opening
failures (including raw tracepoint data relocations), and four LLVM failures.
These are retained honestly. Arena compat provides isolation, not verification.
No canonical composed substitution or canonical runtime native-call count is
claimed; the additional composed-function count remains **0**.

Completed compiler work is compressed in each step's `work.tar.gz`; raw guest
logs, coverage and objects remain available. Disposable guest rootfs/initramfs
files are removed after the measurements.
