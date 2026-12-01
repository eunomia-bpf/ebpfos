# Indirect-call workstream

**Latest full matching oracle (2026-10-06): 839 compiled /26 admitted
/26 substituted /23 running**, R compiler **5bc8fbae**, Linux **e8e943776**,
all **1,020 canonical functions**. BusyBox records **5,296 compiled calls
/zero fallbacks /first divergence -1**, workload passed. Three bindings are
unexercised. M2 has since published a new **1,012-function** canonical pin;
its matching full compile/load/composition remains pending. See
[M2 status](../m2-busybox-set/STATUS.md).

**Latest isolated codegen/load result (Step 57):** private ABI frame
lifetimes, commit **0cb77ac0**, move the frozen **5d58047e** recipe on its
matching **1,020-function e8e** cohort **825→826 objects /24→24 stock
admitted**. Stack-limit first failures move **29→8**; one becomes an object,
nineteen become call-argument failures, and one becomes an IRQ asm failure.
The new object, `serial8250_tx_chars`, fails stock load with **too many
different kernel function calls**. All 24 admitted objects are byte-identical
to the paired baseline, so composition is not repeated. **Compiled +1
/admitted +0 /composed +0**; the standing running oracle remains **23**.
This isolated older recipe does not replace the 839-object full oracle.

Global-variable BTF and source-origin addresses are integrated: all **826**
objects reach the stock verifier, with **zero ELF-open or extern-resolution
failures**. All **4,069** whole-program candidate rows match the paired
baseline. Cohort candidate sets are **230 sites /146 roots**, sizes
**min 0 /median 11.5 /max 807**. Step 50 retains the older original-cluster
comparison and raw evidence.

**Earlier paired codegen/load result:** the frozen **db39** recipe with the
argument/result-frame cut rules and MC runtime-const lowering emits **827
objects /22 stock admitted**. Relative to Step 54 this is **four object gains
/zero losses /zero new admissions**; relative to the 790-object full baseline,
**compiled +37**. All 22 admitted objects remain byte-identical, so composition
is not rerun. Step 56 records the exact artifacts. The standing running
oracle was **21/1,006** from the previous full composed run. This paired
compiler measurement uses the older 1,006 cohort; M2's newer e8e943 canonical
cohort has 1,020 functions.

## Historical pipeline results

Latest valid cut loader step in the 2026-10-04 pipeline (Step 15): **867 compiled / 174
admitted**, unchanged against its paired selection, on the pinned
1,031-function cohort and matching-source registration image. Static-map
first failures move **119 → 0**; bad native-data relocations are **68** and
missing extern BTF names **29**. Distinct private map identities are verified
in KVM. The linkage-only Step 14 attempt is invalidated below. Composed gain:
**0**.

Latest completed paired canonical result (Step 5): **276 compiled / 109 admitted / 999 functions**,
versus Step 4 **272 / 96** (**+4 / +13**), and frozen original control **257 / 94**
(**+19 / +15**). Fourteen admissions are gained and one is lost versus Step 4.
**Composed canonical increase: 0.** Misses still require integration with the
runtime's full-output fault contract before generic composed takeover can be
claimed.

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
No kernel source, configuration or verifier limits were changed by workstream I.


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


## Step 5: live static-call keys

`__SCT__` calls now load `__SCK__`'s current function and enter the same typed
dispatch. Discovery collects initial targets, visible update-call targets and
direct function-field stores, following constants, selects/PHIs, table members
and direct caller arguments. Unresolved updates retain the matching-type set.
Callback candidates that are themselves static trampolines get compiler-generated
live-key adapters after extraction; no kernel body is hand-rewritten.

Ordinary Linux keys are absent from BTF in the separate fixture image. Dispatch
therefore uses stock helper 113 to copy the key's first eight-byte member from
its supplied native address, checking read status before the target dispatch.
One output slot per function avoids artificial stack growth. Unused key externs
are removed; target native calls retain the existing typed BTF mechanism and
explicit native-call counter.

The host diagnostic checks a live key changing between two installed targets,
an unrelated same-type function and null faulting, and an ordinary callback
whose pointer names the static trampoline adapter. BPF backend diagnostics find
no `callx`, no undefined trampoline/key imports, and the stock read helper. Raw:
`results/i-indirect-20261003/host-static-final-test.log`.

Six loads and executions pass in four-vCPU KVM on the previously documented
full-config fixture image. The three ordinary successes remain 24, 21 and a
native TSC value, with native counters 0, 0 and exactly 1. Null/foreign pointers
and the real `pv_steal_clock` key's unmatched target return `-EFAULT`, leave the
result unwritten and count no target native calls. The guest's key address
`ffffffff82a58e10` matches the supplied table. This tests reading a real key and
faulting, not changing that Linux key or taking over a canonical function. Raw:
`results/i-indirect-20261003/fixture-static-final-kvm/guest.log`.

Whole-LTO discovery finds 4,029 sites, including 602 static sites. Canonical
roots have 222 sites / 142 owners / 64,594 candidate edges / median 15 /
maximum 1,368, with the existing 99 ops-member narrowed sites. The 15 new static
sites contribute 3,824 edges; all retain the matching-type set because an
update cannot be resolved. Sizes: APIC EOI 271, APIC send-IPI 16, softirq entry
and exit 183 each, sched-set-state 121, timer-cancel 965, hrtimer entry 46 and
exit 965, CSD queue 3, RSS stat 121. Raw per-site sizes:
`results/i-indirect-20261003/step5/canonical-candidate-sizes.tsv`.

Two abandoned setup diagnostics are excluded: `invalid-static-ids` added
adapter definitions before extraction and shifted the splitter's numeric IDs;
`incomplete-static-key-declarations` retained unused BTF key externs. The runner
now checks each selected ID's name against its frozen canonical control,
catching the observed selection error. No census result is claimed for either
partial run. The valid full Step 5 census reports **276 compiled / 109 admitted**, versus
Step 4 **272 / 96**: **+4 compiled / +13 admitted / +0 composed canonical
functions**. Three four-vCPU matching-image KVM batches completed. New BPF
objects: `___task_rq_lock`, `down_read_trylock`,
`kmem_cache_alloc_from_sheaf_noprof`, `get_fs_type`; no compilation losses.
Fourteen new admissions include `internal_add_timer`, `generic_fillattr`,
`d_instantiate`, `inode_update_time`, `__ptrace_may_access`, and `uprobe_munmap`.
The lost admission is `native_send_call_func_single_ipi`: a raw libbpf bad map
relocation against a `__tracepoints` global. The 77 `libbpf_open_failed` rows
include this same unresolved global-data convention; none is counted admitted.
First failures: unmapped_x86_operation 676, unmapped_inline_asm 42,
libbpf_open_failed 77, invalid_access 38, pointer_type 36, verifier_reject 8,
unresolved_external_btf 7, llvm_error 3, backend_select 2, libbpf_load_failed 1.
Raw: `results/i-indirect-20261003/step5/{coverage.tsv,guests/}`.

The frozen splitter preserves instruction metadata but drops the named static
adapter inventory. Whole-module host/backend diagnostics retain it; the actual
extracted units consequently still import some trampoline candidates. This is
an observed remaining compiler limitation, not a claimed complete lowering.
The next step moves inventories onto the call instructions and handles direct
`static_call_query()` loads. Source key read faults and target misses still use
explicit status propagation. Arena compat isolates; it does not verify.


## Step 6: preserve extracted adapters and direct key queries

Reachable adapter catalogs now travel on call instructions. The frozen splitter preserves
that metadata, so actual extracted units generate live-key adapters for
trampoline candidates instead of importing assembler trampolines. The diagnostic
explicitly drops the custom named inventory and still checks both host execution
and BPF codegen, including a transitive relay adapter; raw
`results/i-indirect-20261004/host-extracted-query-test.log`. Each site carries the
complete reachable adapter graph rather than unrelated whole-LTO catalogs.
Native source identity
comparisons remain against the supplied Linux addresses. Recursive candidate
graphs remain explicit direct calls for the stock verifier.

Direct key function-field loads (`static_call_query()` and the configuration
without native static-call trampolines) also use the checked native-key read,
including pointer comparisons and returned pointers. A call through such a
loaded pointer uses that key's installed candidates or matching-type fallback.
The host diagnostic changes the live key between installed targets and checks
unrelated/null target faults through both direct-query and trampoline calls,
as well as returned pointers and pointer comparisons without an indirect call.

The direct-query fixture passes the same six stock-verifier loads and real
four-vCPU KVM executions, including the actual Linux `pv_steal_clock` key
address and an unmatched-target fault. Native-call counters remain 0, 0, 1, 0,
0, 0. Repeated after catalog reduction on 2026-10-04; raw:
`results/i-indirect-20261004/fixture-extracted-query-kvm/guest.log`.
This does not change the Linux key or add a composed canonical function.

Whole-LTO discovery before the restart still reported 222 canonical sites / 142
owners / 64,594 edges / 15 static sites / maximum 1,368. Static candidate sets
were 3--965; the saved per-site list is
`results/i-indirect-20261004/last-canonical-candidate-sizes.tsv`. Catalog reduction
changes descriptor reachability, not the candidate selection rule. The fixture
has three candidates per call; the host installed-key sets have two targets
and a one-target transitive relay.

The first Step 6 census stopped at 712/999 rows before any verifier batches,
with early-pass timeouts while full catalogs were attached to every call. Its
partial outcomes are retained under
`results/i-indirect-20261003/incomplete-step6-full-catalog/`; no full-set result
is claimed. The 2026-10-04 rerun attempt stops before compilation: the workspace
restart removed `/tmp/p-atomicxor8-20261003/`, including both original pinned
image and LTO IR. Raw error:
`results/i-indirect-20261004/canonical-rerun-attempt.log`. Available workspace
images do not match the canonical image hash. The prior image and IR must be
restored, or the measurement workstream must establish a new matching-image cohort,
before a valid full-set delta can be reported.

Measured movement this run: **no new canonical measurement; last completed
result remains 276 compiled / 109 admitted / 999, +0 composed canonical
functions**. Six fixture loads and executions pass in four-vCPU KVM; these are
compiler diagnostics and do not add canonical functions. Arena compat provides
isolation, not verification.

## Step 7: count native calls when an export provider is unavailable

Previously an `EBPFOS_COMPONENT_EXPORTS` mapping could create a `.ksyms`
declaration for a provider with no supplied body, label it a component export,
and omit native-call accounting. Dispatch now binds an export only when that
provider definition is present in the IR. Otherwise it retains the original
candidate's counted native import (or existing native wrapper binding).
Compiled-in candidates still take priority. The paired census runner also
accepts `--component-exports`, matching the ordinary indirect runner.

The 2,001-input host diagnostic supplies one real export and one unavailable
export. The real provider executes as compiled code; the unavailable provider
keeps the native result and counter. Static target updates, transitive adapters,
query pointer identity and fault propagation still pass. BPF backend diagnostics
have no `callx` or unresolved static trampoline/key imports. Raw:
`results/i-indirect-20261004/step7/host-test.log`.

The four-vCPU KVM fixture supplies unavailable mappings for a compiled callback
and its native TSC target. All six stock-verifier loads and executions pass;
compiled results remain 24 and 21, the native call is counted exactly once,
and null/foreign/current-key target misses fault with no result publication.
Counters are 0, 0, 1, 0, 0, 0. The stock complexity limit remains 1,000,000.
This uses the same preserved full-config fixture image as Step 6, not the
missing canonical image. Raw:
`results/i-indirect-20261004/step7/fixture-kvm/guest.log`.

The canonical rerun again stops before compilation because the pinned image
is absent; raw `results/i-indirect-20261004/step7/canonical-rerun-attempt.log`.
Candidate selection is unchanged: the last canonical discovery remains 222
sites / 142 owners / 64,594 edges / maximum 1,368, with static sets 3--965.
The fixture has three targets per site. No new full-set size measurement is
claimed while whole-program IR is unavailable.

Measured movement: **this step's canonical delta is unmeasured; the last
completed paired census remains 276 compiled / 109 admitted / 999,
+0 composed canonical functions**. The accounting bug is fixed and tested;
fixture execution does not add canonical functions. Arena compat provides
isolation, not verification.

## Step 8: read an updated Linux key and execute an original C callback

The current-pointer query now has direct KVM execution evidence. The preserved
full-config image's `__SCK__pv_steal_clock` key is at `ffffffff82a58e10`; its
current target is `kvm_steal_clock` at `ffffffff81277db0`, rather than the boot
initializer `native_steal_clock` at `ffffffff812f72a0`. The compiler's checked
read returns that updated pointer. Six stock-verifier loads and executions
pass, with target-native counters 0, 0, 1, 0, 0, 0. The runner checks the updated
KVM target, catching a frozen initializer. Raw:
`results/i-indirect-20261004/step8/fixture-query-updated-kvm/guest.log`.

Another diagnostic compiles the original, unedited scheduler translation unit
`kernel/kernel/sched/build_policy.c` with Clang 18.1.3 using the full-config
kernel's include/configuration and C layout flags. This is a diagnostic C build,
not a replay of the missing canonical whole-program LTO. LLVM's generic
`llvm-extract` exports `native_steal_clock`; the existing composition linker
supplies its body to the fixture. No kernel function is hand-written or key
updated. Its body and debug source location are retained in
`results/i-indirect-20261004/step8/source-target.ll`; exact compiler arguments
are in `kernel-source-command.json` in that directory.

Seven loads and executions pass in four-vCPU KVM. The new callback matches its
real native address, calls the compiled BPF subprogram, returns its source
result 0 and counts no native target call. The ELF has a defined
`native_steal_clock` subprogram and ordinary call relocations to it. The real
static key's updated KVM target remains outside these four candidates, so its
call still faults without publishing a result. Counters are 0, 0, 1, 0, 0, 0,
0. Raw: `results/i-indirect-20261004/step8/fixture-kernel-callback-final-kvm/guest.log`,
`composition.tsv`, `dispatch.log`, and `kernel-callback.o`.

Two excluded setup diagnostics remain visible: a provider with local linkage
was not linked, leaving a native import rejected as `not allowed`
(`fixture-static-kvm`); expecting the real key to select its boot default
instead of the installed KVM target failed the sixth case
(`fixture-static-compiled-kvm`). Neither is counted as a passing run. Exporting
the provider with LLVM's extractor and checking the actual updated pointer
resolved the diagnostic setup errors without changing kernel code or verifier
semantics.

Candidate sizes: four per site in the source-kernel callback fixture, three
in the query-only fixture. Canonical discovery is still the last completed
222 sites / 142 owners / 64,594 edges / maximum 1,368; static sets 3--965.
The full canonical retry still stops before compilation at the missing pinned
image; raw `results/i-indirect-20261004/step8/canonical-rerun-attempt.log`.

Measured movement: **no new canonical delta; the last completed paired result
remains 276 compiled / 109 admitted / 999, +0 composed canonical functions**.
This step strengthens the execution evidence for live queries and compiled
candidate selection. Arena compat provides isolation, not verification.

## Step 9: selected static-key queries

A reproduced gap left `READ_ONCE(key->func)` unmarked when the key address
was a select rather than one global. Discovery kept copied key initializers;
dispatch replaced their addresses but emitted an ordinary kernel-pointer
dereference. The old pass from `810dae37` rejects the final fixture's first
load with `R1 invalid mem access 'scalar'` in real KVM. Raw:
`results/i-indirect-20261004/step9/before-final-kvm/guest.log`.

Discovery now follows its existing finite key resolver through selects, PHIs,
typed table fields and direct caller arguments for these reads too. Metadata
preserves all possible key names and the dynamically selected address across
extraction. Dispatch uses that address with the same checked stock helper 113.
A call unions the installed target sets of its possible keys; an unresolved
update to any key retains the matching-type universe. Host diagnostics exercise
two selected keys, an updated target and rejection of an unrelated same-type
native target without incrementing the counter. The selected call has three
installed candidates, versus two for the single fixture key. The existing
transitive adapter and 2,001-input diagnostics still pass. Raw: `host-test.log`
in the Step 9 directory. No kernel code or verifier semantics changed.

The final selected-key fixture has eight stock-verifier loads and executions
passing in four-vCPU KVM. Selection reads actual `__SCK__pv_steal_clock`
(current `kvm_steal_clock`, `ffffffff81277db0`) and
`__SCK__apic_call_native_eoi` (current `native_apic_msr_eoi`,
`ffffffff81271690`). Selecting an unreadable key address propagates `-EFAULT`
and leaves the result unpublished. The compiled callbacks return 24 and 21;
the native TSC callback is counted once. Counters are 0, 0, 1, 0, 0, 0, 0, 0.
Raw: `results/i-indirect-20261004/step9/selected-key-read-fault-kvm/guest.log`.
This is one fixture object with repeated admissions/executions, not eight
canonical functions. A six-case direct-static-call regression also passes
(`static-key-kvm/guest.log`); its unmatched real key target faults.

The diagnostic uses the preserved full-config Linux
`7.1.8-00253-ge2aef8187f19-dirty` image, GCC 13.3.0 / GNU ld 2.42, #85,
Oct 3 20:06:34. The LLVM compiler is Clang/LLVM 18.1.3; verifier complexity
remains 1,000,000. Neither final object contains callx or a static-key/trampoline
BTF import. An earlier seven-case run completed its case assertions but had
console interleaving in the final exit marker (`selected-key-kvm`); the clean
repeat (`selected-key-final-kvm`) and final eight-case run are the counted
diagnostics.

The exact canonical image has been recovered at
`.build/m2-busybox-canonical/image.bzImage`, SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
The workstream's rerun helper now uses M2's shared hash-checked cache. The canonical
retry stops before compilation because the matching linked IR is still absent
from both its original location and `linked-ir.bc` in the cache. Raw:
`results/i-indirect-20261004/step9/canonical-rerun-attempt.log`.

Candidate sizes: three per site in the KVM fixtures; three installed targets
for the host's selected-key call. The last full canonical discovery remains
222 sites / 142 owners / 64,594 edges / maximum 1,368; static sets 3--965.
New full-set candidate sizes cannot be measured without the matching IR.

Measured movement: **the selected-key diagnostic moves from stock rejection
to eight passing loads/executions; this step's canonical delta is unmeasured.
The last completed paired census remains 276 compiled / 109 admitted / 999,
+0 composed canonical functions**. Arena compat provides isolation, not
verification.

## Step 10: counter exports and packed-call optimization

The archived 999-cohort Step 5 logs contain 23 objects reporting
`map 'i_native_calls': unsupported map linkage static`, including `vfs_read`,
`__wake_up_common`, `ktime_get` and `irq_chip_ack_parent`. The affected names
and raw log paths are retained in
`results/i-indirect-20261004/step10/canonical-static-counter-maps.tsv`.
The compiler created an exported map, but the ordinary callback specialization
internalized it because the map was absent from the driver's public API list.
The descriptor now uses ordinary `llvm.used` retention as a loader export.
This changes symbol linkage, not verifier-visible instructions or limits.

The optimized regression exposed two ABI packing bugs: replacement calls lost
the source calling convention, and cloned pure functions kept `memory(none)`
while reading an argument frame or writing a result frame. O2 consequently
removed the callback continuation or deleted argument initialization stores.
Both packing rules now preserve the call convention and add their frame's
actual read/write effects to the function's memory effects. The ABI source
diff against the frozen `33455a62` base consists only of these fixes.

Host diagnostics now execute all 2,001 inputs both before packing and after
packing plus O2, including a private fastcc callback caller, a six-argument
private function and a pure aggregate-return function. Both runs pass with
the updated ABI plugin. The old ABI plugin aborts after packing; raw
`host-before-abi.log` and `host-test.log` in the Step 10 directory. The BPF
backend diagnostic runs internalization/specialization before checking the
counter export and absence of callx.

The real four-vCPU KVM pair uses the same preserved full-config image and
fixture source. The original counter map fails before load
(`before-final-kvm/guest.log`). Retaining the map alone admits the object but
the old ABI removes the callback path; the first callback returns `-EFAULT`
(`abi-before-kvm/guest.log`). With both compiler fixes, all six stock-verifier
loads and executions pass after internalization, function specialization and
O2 (`fixed-kvm/guest.log`). Compiled results are 24 and 21; the native TSC
callback is counted exactly once; null, foreign and unmatched live static
targets fault without result publication. Counters: 0, 0, 1, 0, 0, 0.
The initial `after-kvm` and `after-final-kvm` failures remain visible; exporting
the fixture state alone did not resolve the missing-call-convention bug.

Raw objects, pre/post optimization IR and command arguments are under
`results/i-indirect-20261004/step10/`. Clang/LLVM 18.1.3; Linux
`7.1.8-00253-ge2aef8187f19-dirty`, GCC 13.3.0 / GNU ld 2.42, #85 Oct 3
20:06:34; stock verifier complexity 1,000,000. Arena compat provides isolation,
not verification. The frozen census helper accepts `--abi-plugin` to measure
this isolated ABI fix without changing its other compiler plugins.

During this run M2 established a new matching-image cohort: 1,031 functions /
109,968 traced calls, Linux `f696333e3`. Its image and linked IR now persist
under `/workspaces/canonical/20261004-f696333e3/`. The old 999-cohort frozen
helper correctly stopped at a changed inventory join; it cannot be used as a
new-cohort baseline. A fresh typed-dispatch census must use the new IR, image,
native addresses and function table, alongside M2's new standard baseline.

Candidate selection is unchanged by this step. The fixture's two sites each
have three candidates; the host selected-key site has three installed targets.
The previous cohort's last discovery was 222 sites / 142 owners / 64,594 edges /
maximum 1,368, with static sets 3--965; these are not new-cohort sizes.

Measured movement so far: **the optimized diagnostic moves from loader/ABI
failure to six passing loads and executions; no new canonical count or
composed-function gain is claimed yet**. The historical 999-cohort result was
276 compiled / 109 admitted; it cannot be compared to the new denominator.

## Step 11: cut-mode counter export

The interrupted Step 10 new-cohort whole-closure census never reached its KVM
batches. It is excluded from totals; its retained diagnostics are compressed
under `results/i-indirect-20261004/step10/current-canonical/`. There was no
in-progress source edit when the maintainer reassigned this workstream.

The pinned cut control has 855 compiled / 140 admitted of 1,031. Its 178
libbpf-open failures comprise 126 static `i_native_calls` descriptors, 51
relocations against native special data sections, and one empty syscall entry.
The earlier `llvm.used` retention fix (846a3c8d) split ELF `.maps`; M3 removed
it in ce07c858. `llvm.compiler.used` still permits internalization. Even
retaining every map with `llvm.used` creates distinct ELF sections. These
diagnostic attempts were rejected; neither marker is in the delivered pass.

Commit 3aca4844 includes the counter in the ordinary specialization and entry
cleanup public API lists, alongside the existing loader maps. The experimental
adapters apply the same rule to frozen drivers. Cut drivers receive the
whole-LTO discovery plugin and lower callbacks and singleton cut imports in
one pre-ABI dispatch stage. The frozen helper also avoids overwriting an ABI
override when copying its control plugins into the shared build directory.

The complete paired cut round used the pinned image
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f` and linked IR
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`. All F/P/U,
ABI, root, entry, section and pruning sources and the machine table match the
control byte for byte at b691a797. The driver is saved 0679b774 source plus the
two counter export changes; dispatcher ce07c858; splitter 0679b774. Exact
arguments, source and binary identities are retained with the raw run.

Real four-vCPU KVM, nine completed guest batches: **857 compiled / 140
stock-verifier admitted of 1,031**. `do_mmap` and `d_set_mounted` now compile;
both are rejected by the verifier. A fresh two-root control without the map
export fix also compiled both and admitted neither, so the observed +2 is
not attributed to this fix (`results/i-cut-20261004/counter-control-two/`).
No previous admission was lost or new
admission gained. Static counter-map errors are zero. Open failures fall
**178 to 68**: another 16 unsupported native-section relocations were masked
by the old counter error. Raw: `results/i-cut-20261004/map-export/`, including
`coverage.tsv`, `summary.json`, `compiler-comparison.json`, `argv.json`,
`driver.py`, compiler logs, objects and all nine guest logs.

The multi-map backend diagnostic checks both exported symbols, a single ELF
`.maps` section and no callx. The optimized four-vCPU execution fixture passes
all six loads and runs: compiled results 24/21, one counted native TSC call,
and null/foreign/unmatched-live-key faults without publication. It uses the
preserved diagnostic image rather than the canonical image; raw
`results/i-cut-20261004/map-export-fixture/`.

A separate cut-mode smoke uses whole-LTO discovery and the corrected 846a3c8d
ABI on the exact canonical image. All five functions compile with no callx:
`__wake_up_common` (20 candidates), `irq_chip_ack_parent` (5), `ktime_get` (5),
`vfs_read` (47 and 15), and `d_same_name` (1). **0/5 admitted**, with raw stock
rejections retained in `results/i-cut-20261004/typed-smoke/`; this is not a
full-set admission result. Canonical whole-LTO discovery is **218 sites / 142
owners / 64,658 edges**, median 16, maximum 1,370; fifteen static-call sites
have sets 3--965. Direct cut imports each have one candidate. No candidate
selection rule changed in the map-export step.

Measured movement: **+2 compiled / +0 admitted / +0 composed gain** against
the 855/140 cut control. Composed BusyBox was not rerun and no new composed
participation is claimed. Arena compatibility isolates; it does not verify.


## Step 12: full cut with whole-program dispatch and native-data imports

The combined prototype completed all nine four-vCPU KVM load batches on the
same pinned 1,031-function cohort: **847 compiled / 133 stock admitted**.
It uses the Step 11 frozen driver and b691a797 lowering sources, whole-LTO
callback/static-call discovery, the corrected 846a3c8d ABI, and an experimental
special-section native-data import rule. This combines changes; its delta is
not attributed to the data rule alone. Raw:
`results/i-cut-20261004/typed-data/` (`argv.json`, `inputs.json`, source/plugin
snapshots, `comparison.json`, `summary.json`, all guest logs; completed compiler
work and objects compressed in place).

All 68 prior open failures advanced: 64 missing external BTF names, three
stock verifier timeouts and one invalid access. There were zero open failures,
but no admission gain among those cases. Native tracepoint variables are absent
from the pinned kernel BTF; a linker address alone does not provide a typed
binding. A three-root KVM smoke confirms successful opens followed by explicit
missing-VAR failures (`results/i-cut-20261004/native-data-load-smoke/`).

`special_mapping_close` gained admission after removal of callx. Eight prior
admissions were lost: `native_send_call_func_single_ipi` has recursive static
adapter call edges; `sched_fork` lacks BTF for the scheduler-class variables;
`__hrtimer_run_queues` encountered an exclusive-arena ownership error;
`rcu_free_slab` has a negative map offset; three slab allocation roots stop at
LLVM's unimplemented RETURNADDR opcode; `vfs_get_tree` times out. The full
comparison lists eleven compiled losses and one compiled gain. Three other
large dispatch units exceed LLVM 18 v3 branch offsets. These are raw failures,
not grounds for changing verifier limits or omitting candidate targets.

Candidate discovery is unchanged: **218 canonical sites / 142 owners /
64,658 candidate edges**, median 16, maximum 1,370; fifteen static-call sites
have 3--965 candidates. Direct cut-import sites each have one target. The
compiler diagnostics still cover compiled subprograms, supplied component
exports, counted native imports, live static keys and fault propagation.
An initial hidden-visibility prototype was interrupted before KVM, corrected
and excluded; raw `results/i-cut-20261004/typed-data-failed-visibility/`.

Measured movement: **-10 compiled / -7 admitted / +0 composed gain** against
Step 11's 857/140, or **-8 / -7 / +0** against the original 855/140 cut.
Composed BusyBox was not rerun. Arena compatibility isolates; it does not
verify. This combined prototype is not selected as a coverage improvement.


## Step 13: isolate and revert the native-data prototype; retain an admission

The isolated native-data round keeps every Step 11 driver/lowering/ABI source
byte-identical, including b691a797 ABI, and changes only the dispatch plugin.
It does not add whole-LTO callback discovery. Linker-defined native data gets
source-typed BTF imports; uses that only compare, return or store addresses
keep the matching-image native address without a BTF VAR dependency. Host
diagnostics check live contents, hidden visibility, GEP/select/address stores
and native identity. Raw: `results/i-cut-20261004/data-address/`, with source
and binary snapshots, `compiler-comparison.json`, `host-test.py`,
`host-test.log`, `argv.json`, `summary.json` and all nine KVM guest logs.

Result: **857 compiled / 140 admitted**. No compilation or admission outcome
changed. Open failures fall **68 to 1**: 63 missing external BTF variables,
two invalid accesses and two pointer-type failures. The remaining open error
is the control ABI's empty `free_slab` entry; the corrected ABI in Step 12
removes it, with that combined round's losses reported above. The isolated
round has singleton cut-import candidate sets; the Step 12 whole-LTO sizes
remain 218 sites / 142 owners / 64,658 edges, median 16, max 1,370, with
fifteen static-call sites of 3--965 candidates.

The native-data rule did not gain an admission. Its uncommitted pass, tests
and README edits were reverted; their tested sources are retained with the
raw experiment. The updated diagnostic dispatcher passed six real four-vCPU loads
and executions, including a counted native call and live-static-key fault,
on the preserved diagnostic image (not a canonical composed gain):
`results/i-cut-20261004/data-address-fixture/`.

Step 12's `special_mapping_close` admission has no native-data import. Its
whole-LTO ops-field candidate set is empty: the known field has no installed
function target. The generated nonmatching-pointer path is the ordinary
fault fallback. The stock-admitted object is retained at
`results/i-cut-20261004/typed-data/objects/12044.o`, with its actual successful
case in `guests/4/guest.log`.

The generic selection reader now uses the adapter's recorded original LTO
input, like `record-round.py`, instead of trying to hash the removed annotated
intermediate. It also accepts the frozen driver's earlier coverage schema,
which predates the compiled-export count. Reconciliation preserves all 198
existing admissions and chooses only the new successful object. The complete
1,031-row selection audits **868 compiled / 199 admitted** from 40 completed
exact-image KVM batches; it is a selection of tested objects, not a fresh
load of the selected combination. Raw: `results/i-cut-20261004/selected199/`,
`results/i-cut-20261004/selection.log`. The unadmitted `put_fs_context` compile
gain is not selected.

Measured movement: isolated data rule **+0 compiled / +0 admitted / +0
composed gain** versus Step 11, and it was reverted. Tested-object selection
**+0 compiled / +1 admitted / +0 composed gain** versus the maintainer's
868/198 selection. Composed BusyBox was not rerun; no new composed
participation is claimed. Arena compatibility isolates; it does not verify.

## Step 14: initial map export emission (invalid map identity)

The later two-map diagnostic found that this attempt preserved section-symbol
relocations with map-offset addends. Libbpf selects maps by symbol offset, so
those references all bound to the first map. The 867/174 run below is raw
evidence of that invalid attempt, not a value-preserving compiler result.
Step 15 corrects the relocations and reruns the paired cohort.

The 119 `unsupported map linkage static` rows in V's published cut table
all named `i_native_calls`. Their objects predate the driver's counter
public-API repair. Hard-coded public-API lists also cannot cover arbitrary
live maps after internalization. The common ELF emission step now exports
all map definitions in `.maps`/`maps`: `normalize_map_exports.py` sets the
ELF symbol binding and BTF VAR storage linkage to allocated global. It does
not retain dead maps, split sections, change map contents or type layouts,
rewrite instructions, change call structure, or change verifier behavior.
The rule runs after every successful backend path, including retries.

The paired measurement applies that same emission rule to V's frozen
1,031-function selection, preserving all compiler outcomes and replacing
only objects requiring exports. **121 objects** need normalization: the
119 first failures and two maps obscured by other first barriers. The
experiment compares executable sections and map contents byte for byte.
All **867 compiled** objects were loaded again in nine completed four-vCPU
KVM batches, on the same matching-source generated-registration image,
SHA-256 `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
This is a paired loader-emission measurement, not a fresh IR codegen census
or an exact-original-image claim. Source IR remains pinned `f696333e3`.

Result: **867 compiled / 174 admitted**, with exactly the same admitted
functions as V's updated selection. V independently added one admission
after the maintainer's 867/173 table; workstream I adds zero. Static-map first
failures move **119 → 0**. Bad native-data relocation first failures move
**53 → 68** because 15 were hidden behind the map error; missing extern
BTF remains **29**. Of the former 119 rows, the next barriers are 52 emitted
instruction/form failures, 20 denied native imports, 15 data relocations,
eight scalar dereferences, seven loader diagnostics, six bounds/loop
failures, five map-ownership errors, four unsupported call ABIs, one
read-only access and one interleaved verifier diagnostic. These are real
later failures, not new admissions. The full first-barrier table has 62
`callx` errors; dispatch retries are the next experiment.
Raw: `results/i-loader-20261004/map-exports/`, `map-exports-guest/`,
`map-exports-decision-table.tsv`, and `map-exports-summary.json`.
Reproduce the selected emission with `normalize-cut-maps.py --cut
results/v-cut-forms-20261004/r11-selected --out <output>`, then load with
`archive/experiments/u-imports/load_cut_set.py` and the image above.

The host regression uses two arbitrary live static maps, confirms unused
map removal and idempotence, and checks unchanged code/data. On that same
registration image, the static fixture fails libbpf open and its repaired
object passes the stock verifier (`arbitrary-maps-guest/guest.log`). A
separate execution-enabled diagnostic image runs all six dispatch cases
again after intentionally internalizing and repairing the native-call map:
compiled callbacks return 24 and 21, one actual native call increments the
counter once, null/foreign calls fault, and an unmatched live Linux static
key faults. Candidate sets are three targets for each of the two fixture
sites; source candidate sets in the cut selection are unchanged because
its executable sections are unchanged. Raw: `dispatch-fixture/guest.log`;
that diagnostic image is `cdac923fc6cc1b94521334c93f4d0acbc076b8773fc0fa83b91bb82d5a462316`
and does not contribute canonical BusyBox functions.

Measured movement for this step: **+0 compiled / +0 admitted / +0 composed**
against the paired 867/174 cut. No composed BusyBox run was performed.
Arena compatibility supplies isolation, not verification.


## Step 15: correct private map relocations, then rerun the whole cut

The two-map regression exposed a real bug in Step 14: globalizing symbols
and BTF VAR linkage alone leaves LLVM's local-map SECTION relocations intact.
LLVM puts the map offset in an LDIMM64 relocation addend, but libbpf chooses
a map from the referenced symbol's section offset and does not use that
addend for map selection. Both lookups therefore bound to the first map.
The first 867/174 run is retained as an invalid attempt, not accepted evidence
for value preservation.

The generic emitter now converts each executable SECTION-relative map
relocation to the corresponding map OBJECT symbol. It transfers the map
offset to the symbol reference and clears the LDIMM64 relocation placeholder.
This is ordinary symbolic relocation emission: opcodes, registers, memory
access offsets, calls, branches, map contents and BTF type layouts are
unchanged. No source control flow is hidden from the stock verifier. Maps
remain in their original section and unused maps remain removable.
The normalizer also repairs objects already globalized by the initial rule.

Host regression confirms two distinct OBJECT relocations, unchanged
instruction structure and map contents, unused-map removal and idempotence.
The matching-registration KVM diagnostic now explicitly reports map 0
`arbitrary_a` at offset 0 and map 1 `arbitrary_b` at offset 32, and admits
the program. Raw: `results/i-loader-20261004/arbitrary-maps-fixed-guest/`.
The execution fixture adds a private guard map before the generated counter;
this catches counter aliasing that the original one-map fixture could not.
All six loads and executions pass on the separate execution-enabled image:
results 24/21, one counted native call, null/foreign faults, and an unmatched
live static key fault. Raw: `dispatch-multi-map-fixture/guest.log`. Its
synthetic callbacks are diagnostics and do not add canonical functions.

Candidate discovery now preserves BPF immediate helper calls. Such calls
already emit immediate CALL instructions; treating helper 1 as a kernel
callback would incorrectly replace the fixture's map lookup with a fault.
This applies only to BPF modules and leaves the native whole-LTO candidate
universe unchanged. The host dispatch test still checks all 2,001 inputs,
bound providers, packed ABIs and live static-call updates, and separately
checks that the BPF helper receives no callback metadata. Fixture candidate
sets remain **3 / 3**. Raw: `host-dispatch-test.log`.

The corrected rule was applied to the same 867 frozen objects and all were
loaded in nine completed matching-registration KVM batches. Shared cleanup
archived provider inputs during the first attempt; the exact archived objects
were recovered into this run's own directory and the full load restarted.
The interrupted four-batch run is retained in `map-relocations-partial-guest/`
and excluded from the final census. Final raw: `map-relocations/`,
`map-relocations-guest/`, `map-relocations-decision-table.tsv`, and
`map-relocations-summary.json` under `results/i-loader-20261004/`.

Result: **867 compiled / 174 admitted**, with exactly the same admitted
functions as the paired updated V selection. **119 → 0** static-map errors;
**53 → 68** bad native-data relocations (15 newly exposed); **29 → 29**
missing extern BTF names. The former 119 rows now stop at 54 instruction/form
errors, 20 denied imports, 15 native-data relocations, eight scalar
dereferences, seven loader diagnostics, six bounds/loop failures, four
unsupported call ABIs, three map leases, one read-only access, and one
interleaved verifier diagnostic. The image remains SHA-256
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`,
with stock verifier limit 1,000,000 and Clang/LLVM 18.1.3 BPF objects.
This is matching-source registration-image evidence, not an original-image
claim. Source candidate sets are unchanged by ELF relocation emission.

Measured movement: **+0 compiled / +0 admitted / +0 composed** against the
paired 867/174 cut. V's earlier +1 from 173 is independent. No composed
BusyBox execution or new workload D_L result is claimed. Arena compatibility
provides isolation, not verification.

## Step 16: dispatch under the cut, with a frozen integrated loader

The 70 roots first stopped by `callx` or static-call trampoline imports were
retried with whole-LTO candidate metadata before the per-function cut, and
dispatch before ABI packing. This uses the pinned `f696333e3` IR, LLVM 18.1.3,
the b691 componentizer passes, the 846a3c8d ABI correction, the a73 driver and
the corrected common map emitter from bf5f1c62. The driver preflight shortcut
was disabled because that older P pass does not emit the newer driver's form
inventory; all 70 roots actually reached compilation. No verifier rule or
budget changed. Frozen input tables and compiler arguments are under
`results/i-loader-20261004/frozen-inputs/` and `dispatch-*-argv.json`.

The initial retry emitted **63/70** objects. The actual-image symbol capture
had five console-spliced records, blocking two compilations before codegen.
`runtime-addresses-kvm.py` now suppresses unrelated console printk only during
the symbol inventory, on a no-KASLR guest, and records the actual image's
symbols. This is a linker-input diagnostic, not BPF verification. The repaired
inventory lets `apic_ack_irq` compile; `__common_interrupt` instead reaches an
unsupported backend instruction in `_raw_spin_unlock`. Combined retry result:
**64/70 compiled / 1 admitted**. `apic_ack_irq` stops on missing extern BTF for
`__fentry__`. The other five compiler failures are `sched_tick` (inline asm),
`__split_vma` (LLVM return-address opcode), `new_slab` (branch distance), and
`anon_pipe_read`/`serial8250_tx_chars` (BPF stack). Failed attempts are retained.
Every one of the 64 emitted objects was disassembled: **zero `callx` and zero
undefined `__SCT__` imports**. Raw: `dispatch-retry/`, `dispatch-retry-guest/`,
`dispatch-inventory-retry/`, and `dispatch-inventory-retry-guest/`. Unselected
large objects are retained in `dispatch-retry/objects.tar.gz`; the selected
object remains unpacked. Disposable assembly and annotated whole-LTO IR were
deleted after compilation.

Candidate inventory for these roots: **101 sites in 67 owners, 27,219 target
edges, median 18 and maximum 1,370 candidates per site**. This includes failed
compilations. Field narrowing stays conservative; unknown writes retain the
matching type set. The only admitted retry, `special_mapping_close`, has a
known-empty `struct.vm_special_mapping:4` slot (zero candidates). Its optimized
diagnostic entry does not execute the source indirect call. That admission is
not composed callback execution. The separate six-case execution fixture in
Step 15 still tests compiled, bound and counted native calls, current static
keys and unmatched-pointer faults. Raw candidate sizes:
`dispatch-candidate-sizes.tsv`.

The full selected 1,031-function cohort keeps every compiler result and
replaces only the admitted retry object. Both the corrected-map control and
this selection were loaded in **nine completed four-vCPU KVM batches each**
with one frozen libbpf archive. Result: **867 compiled / 186 admitted →
867 compiled / 187 admitted**, gaining only `special_mapping_close`, losing
none. This matches V's independently published integrated 187 selection;
it is not an additional admission beyond that selection. U's arena preparation
mapping release accounts for 12 admissions beyond the older 174 control;
those are not attributed to dispatch. A preceding run used the shared archive
and is diagnostic, excluded from this paired comparison.

Image SHA-256 remains
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`;
frozen libbpf SHA-256 is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
The image is the matching-source 18-scalar-registration variant, not the
original canonical image. Stock verifier limit remains 1,000,000.
`load_cut_set.py` now copies its chosen static archive once before loading so
shared rebuilds cannot change the loader between batches, and deletes each
completed batch's rootfs/initramfs.

Assigned first barriers: **static-map linkage 119 → 0; bad native-data
relocations 53 → 68; missing extern BTF 29 → 29**. Fifteen data failures were
previously hidden behind map linkage. The full logs directly classify 67 data
rows; a single unchanged-object repeat confirms `attach_entity_load_avg` as
the 68th after its census diagnostic was console-spliced. The table records
that repeat explicitly. No native-data failure was repaired in this step.
Raw: `integrated-control-guest/`, `integrated-dispatch-guest/`,
`native-relo-diagnostic-guest/`, `integrated-dispatch-decision-table.tsv`, and
`integrated-dispatch-summary.json`, all under `results/i-loader-20261004/`.

Native-data diagnosis: standard upstream pahole v1.28's optional `global_var`
feature increases the original matching ELF's BTF VAR inventory from 234 to
8,935 and supplies tracepoints, scheduler tables and static keys. It still
omits assembly-defined `phys_base` and `init_top_pgt`; the latter has an
unsized array declaration in the linked IR. This is **host metadata evidence
only**, in `native-btf-inputs/`; no image with that feature has been run.
Live bindings need these real VARs, rather than copying native sections into
local data maps. The nine missing packed-function names likewise need actual
ABI providers. These barriers remain unresolved.

Measured dispatch movement against its paired control: **+0 compiled /
+1 admitted / +0 composed**. The inventory repair adds one emitted targeted
retry and zero admissions, without changing selected cohort counts. There
was no composed BusyBox run or new workload D_L result. Arena compatibility
provides isolation, not verification.


## Step 17: live native globals and valid full-LTO BTF metadata

The generic `ebpfos-native-globals` pass turns initialized globals in unsupported
native linker sections into typed `.ksyms` imports before dispatch, ABI packing
and optimization. It uses the matching image's unique symbol inventory and the
source debug type. It does not snapshot shared state. Immutable constants with
LLVM `global_unnamed_addr` can use `.rodata`; unresolved names or missing debug
types remain diagnosed. The pass is opt-in through the indirect driver.
Reproduction and compiler metadata patch:
[`NATIVE-GLOBALS.md`](../../tools/componentizer/whole_kernel/NATIVE-GLOBALS.md).

The stock kernel initially rejected the global-variable BTF emitted by upstream
pahole v1.28: discarded objects, stale pre-LTO extents and duplicate definitions
from multiple CUs overlapped DATASEC entries. The generic encoder patch requires
a matching ELF OBJECT name, section, address and exact storage size, and emits
an identical DATASEC placement once. It preserves native instructions and source
types; it leaves unavailable or stale types unavailable. The accepted image has
**8,792 BTF VAR records**. Compiler identity is **pahole v1.28 plus the linked
patch**, not unmodified pahole. No kernel verifier rule or budget changed.
Upstream's filtered string-variable names, function-local statics and
assembly-only variables still need real metadata providers.

Image SHA-256 is
`2b51c42eb9ffe0d32454196a5f6b2fbf32b6560d4a78ff4f4f3606baf0875e5c`.
This is a matching-source metadata/18-scalar-registration variant of
`f696333e3`, not the original canonical image. The only configuration difference
is `CONFIG_PAHOLE_VERSION=125 → 128`; the stock verifier limit remains 1,000,000.
Native addresses, KOperation IDs and all 768 CPU feature/bug bits were captured
again for this image. The original pinned 1,031 root names and linked IR stay
unchanged. BPF objects use LLVM 18.1.3, b691 passes, the a73 cut driver, the
846a3c8d ABI correction and the corrected bf5 map emitter, with full whole-LTO
dispatch in both variants. Frozen libbpf is cc0b1e61. This reruns every root;
it is not the earlier mixed-object 867/187 selection.

Host diagnostics check 257 reads after independent updates to native state.
The two-object four-vCPU KVM fixture compiles 2/2: its control fails libbpf
section relocation and its typed `jiffies_64` import passes the stock verifier
(**0/1 → 1/1 admitted**). It does not execute the global read. Initial images
with invalid BTF are retained as setup failures and excluded from measurements.

A verbose-loader attempt timed out while printing relocation records for a
large dispatch. `F_LIBBPF_DEBUG=0` optionally suppresses libbpf DEBUG lines;
warnings, errors and the full verifier log remain. Both measured variants use
this setting and the same frozen archive. The verbose attempts remain diagnostic.
An interrupted compiler/guest run resumed from the 300-root checkpoints;
uncompleted outputs and the interrupted guest remain separate. Rootfs,
initramfs, linker temporaries and disposable assembly/IR are deleted after use.

Both full variants compile **821/1,031** roots and admit **161/821** in
**eleven completed four-vCPU KVM groups each**. There are no individual
admission gains or losses. The earlier mixed-object 867/187 selection is not
this baseline: full generic dispatch was applied to every root here. Assigned
first barriers in this matched pair are **static-map linkage 0 → 0; bad
native-data relocations 76 → 0; missing extern BTF at open 25 → 25**.
The original V 119/53/29 table and Step 16's 0/68/29 table have different
compiler selections and images; neither is used to attribute this pass's delta.

All 76 repaired relocation rows remain rejected at later barriers. Across the
complete census, native-kfunc permission rows increase 302 → 338; scalar
dereferences 93 → 108; native read-only access 18 → 23; unsupported call ABI
22 → 26. Missing native externs during **load**, separately from the 25
open-time rows, increase **9 → 16**. These include real compiler-renamed
functions and upstream-filtered string VARs. Raw first diagnostics remain in
`control-decision-table.tsv` and `native-decision-table.tsv`; these counts are
first barriers, not exclusive causes or proof of a later path.

Every emitted object was audited: **1,642 objects, zero `callx`, zero undefined
`__SCT__` imports**. Whole-LTO candidate inventory for the cohort is **218 sites
in 142 owners, 64,658 target edges, median 16 and maximum 1,370 candidates**.
This inventory includes failed compilations and precedes both extraction and
global lowering. Unknown field writes retain the matching-type universe.

Measured full-cohort movement against the paired control: **+0 compiled /
+0 admitted / +0 composed**. The pass removes the data-relocation barrier;
it adds no verified or composed BusyBox function in this run.

Raw build logs, full arguments (including the resumed three-worker runs),
objects, guest output, decision tables and the candidate inventory
are under `results/i-native-globals-20261004/`. Earlier Step 16 and cut raw
outputs were compressed to `results/i-loader-20261004.tar.gz` and
`results/i-cut-20261004.tar.gz`; cited paths remain inside those archives.
No composed BusyBox run or new workload D_L result is claimed. Arena
compatibility provides isolation, not verification.


Commit attribution: `6154c7b9` also captured P's concurrently staged XADD16
emission fix and its report/test (five P paths). That shared-index contribution
is documented in [`XADD16.md`](../p-planner/XADD16.md); it is not attributed to
the native-global pass or this paired census. Subsequent workstream commits explicitly
limit committed paths. The encoder patch uses zero-context hunks to avoid
whitespace diagnostics on embedded upstream context; its C changes are identical.


Storage: the completed full raw run (all emitted objects, KVM logs and matching
image) is `results/i-native-globals-20261004.tar.gz`. The directory remains as
a compact index with decision tables, arguments, exact existing generated L1
registration inputs and all 161 admitted objects per variant. Referenced guest
and build-log paths are inside the archive; rejected objects and disposable
outputs are no longer duplicated on disk.


## Step 18: preserve available callback bodies through the native cut

The native cut now follows whole-LTO indirect-target metadata and static-call
adapter inventories. An available candidate with no native BTF contract is
retained using the existing source-body closure rule. With `--wide-abi-fallback`,
an available candidate wider than five arguments is retained too, so both ends
of its actual compiled call undergo ABI packing together. This also enables the
existing wide fallback for ordinary direct callees in the measured variant.
Declarations without bodies still require real native providers. Candidate
names, kernel address comparisons, bound-export selection, native-call counting
and missed-target faults remain intact; no candidate is dropped to make the
program pass. No Linux C body, verifier rule or budget changed.

`test_cut_callbacks.py` checks direct, indirect, static-key and narrow no-BTF
calls over 2,001 signed inputs per entry, both installed candidate targets and
unmatched pointers. The previous frozen splitter fails this diagnostic on
synthetic packed native imports; the patched frozen and current splitters pass.
The four-vCPU KVM fixture retains the original callback bodies through the cut:
all six cases load and execute, compiled callbacks return 24/21, the actual
native TSC operation counts one call, and null, foreign and real-static-key
misses fault without a target call. This is the separate test-run-capable fixture
image, not a composed BusyBox workload.

The paired baseline is Step 17's **821 compiled / 161 admitted** on the same
1,031 root names and matching-source image
`2b51c42eb9ffe0d32454196a5f6b2fbf32b6560d4a78ff4f4f3606baf0875e5c`.
This is the f696 metadata/18-scalar-registration image variant, not the original
canonical image and not V's earlier mixed-object 867/173 table. Both use LLVM
18.1.3, b691 passes, the a73 driver, 846a3c8d ABI correction, bf5 dispatch/map
emitter and cc0b1e61 frozen libbpf. Every root is recompiled with full generic
whole-LTO dispatch; the current variant adds retained callback bodies and enables
wide source-body fallback. The image and its stock verifier are unchanged.

The complete cut compiles **824/1,031** and admits **162/824** in eleven
completed four-vCPU KVM batches. Seven functions newly compile and four lose
compilation when retained bodies expose real LLVM/backend limitations; the raw
`codegen-changes.json` lists all eleven. Admissions gain `__hrtimer_run_queues`
and `simple_offset_add`, and lose `__kvmalloc_node_noprof` at compilation.
No compile or verifier limit is raised to recover that loss.

Assigned first barriers remain **static-map linkage 0 → 0; bad native-data
relocation 0 → 0**. Missing extern BTF at **open moves 25 → 13** as invalid
synthetic wide native imports are replaced by available original bodies or
expose genuine compiler failures. Missing extern BTF at **load remains 16**;
these are separate first-diagnostic categories. All 13 remaining open-time rows name three native globals: `phys_base`,
`init_top_pgt` and `__per_cpu_start`. They still require real metadata or a
valid provider. No unavailable type is guessed.

The original source-owner inventory remains **218 sites in 142 root owners,
64,658 candidate edges, median 16 and maximum 1,370**. It includes failed
compilations; unknown field writes retain the matching-type universe. Audit of
all **824 emitted objects** finds **zero callx and zero undefined __SCT__**.

The completed baseline archive was compacted during this active run, removing
some live input paths. The exact inputs were recovered from that archive and
copied into the active run. **221 missing-input attempts** are preserved as
excluded diagnostics and retried with identical inputs/options; they are not
compiler regressions. A concurrently changed shared loader required a frozen
3ef05292 loader source to match the original library. Its failed build attempt
is separate from all measured KVM loads. Raw evidence and recovery details are
under `results/i-import-abi-20261004/`.

Measured movement against the paired Step 17 baseline: **+3 compiled /
+1 admitted / +0 composed**. No new composed BusyBox run or workload D_L
result is claimed. Arena compatibility provides isolation, not verification.


## Step 19: emit valid ABI parameter descriptions and actual function visibility

The generic `ebpfos-abi-debug` LLVM pass names missing defined-function
parameters using their existing debug prototype, including generated result
pointers. It retains those descriptions for LLVM's BTF emitter without inventing
missing types or pointer authority. It also synchronizes BTF function visibility
with actual LLVM linkage after internalization: private helpers stay private,
public entries stay global. Their full bodies and calls remain available to the
stock verifier, with private members checked in caller context as specified in
`docs/design.md`. The indirect census adapter enables it through
`--abi-debug-plugin` after packing and internalization.

Without the generated parameter names, the stock kernel rejects some function
BTF and libbpf can discard that optional metadata while still loading the code.
Names alone expose a second emission bug: internalized ELF LOCAL helpers still
have BTF GLOBAL linkage from their source-level debug scope. The names-only
control loses two admissions; actual visibility restores both. Neither rule
changes instructions, prototypes, source types or verifier semantics.

The host emission diagnostic checks a real generated result pointer, static
helper and public entry, idempotence and unchanged executable bytes. The actual
compiler-adapter emission of cohort entry `shmem_parse_monolithic` matches the
frozen correction's function type graphs and executable bytes, and passes the
stock verifier in four-vCPU KVM. The six-case execution fixture also passes with
valid object BTF (`fd=3`) for both product LLVM emission and the frozen correction;
the control loaded with rejected optional object BTF (`fd=-22`). The fixture's
function type graphs and executable bytes match between corrected forms.

The full-cohort metadata measurement uses diagnostic
`normalize-btf-parameters.py` on the same frozen objects. Its optional `--linkage`
uses actual ELF symbol visibility; it preserves all other ELF section payloads,
existing type IDs, source types and string offsets. This is experiment
orchestration for measuring the emission rule, not the production compiler pass.

All three variants load all **824 compiled objects** from the same 1,031-root
cut in eleven completed four-vCPU KVM batches each:

| Variant | Compiled | Admitted | Static-map linkage | Bad map relocation | Missing extern BTF at open / load |
|---|---:|---:|---:|---:|---:|
| Step 18 control | 824 | 162 | 0 | 0 | 13 / 16 |
| Parameter names only (diagnostic) | 824 | 160 | 0 | 0 | 13 / 16 |
| Parameter names and actual linkage | 824 | 163 | 0 | 0 | 13 / 16 |

The complete correction gains `proc_pident_lookup`: the control rejects its
call to `get_pid_task` with "Caller passes invalid args" while describing that
private ELF helper as BTF GLOBAL. Correct BTF STATIC linkage checks its unchanged
body in the caller's actual context and admits the program. No control admission
is lost. The names-only losses `shmem_parse_monolithic` and `vfree` are restored.
Their first failures and the full raw verifier logs remain in the decision tables;
valid metadata can change a first diagnostic while later barriers still reject
other functions. Native-kfunc permission first failures move **342 → 346**;
unsupported-call-ABI first failures move **32 → 26**. These are first barriers,
not exclusive causes or evidence that native effects executed.

The image, LLVM/native compiler and frozen loader identities are those in Step 18.
The actual guest identifies Linux **7.1.8 #3 SMP PREEMPT**, built Oct 4
14:27:41 UTC 2026; it uses the stock verifier and the unchanged 1,000,000
instruction limit. The boot image hash above identifies the measured kernel.
The source candidate inventory remains **218 sites / median 16 / maximum 1,370**;
metadata does not alter candidate discovery or emitted calls. The diagnostic
checks every non-BTF ELF section for byte identity, so the **zero callx / zero
undefined __SCT__** audit applies to all three variants. Names-only and complete
corrections and their changed parameters/linkages are recorded separately.

Raw evidence is under `results/i-import-abi-20261004/`, including
`full-paired-summary.json`, all three decision tables, `candidate-summary.json`,
`instruction-audit.json`, the real compiler-adapter entry diagnostic, and fixture
KVM output. Disposable IR, assembly, rootfs and initramfs outputs are removed;
completed raw logs and emitted objects are archived in
`results/i-import-abi-20261004.tar.gz` after the run.

Measured movement for this metadata rule: **+0 compiled / +1 admitted /
+0 composed** against Step 18. Across both steps versus the matched Step 17
baseline: **+3 compiled / +2 admitted / +0 composed**, ending at
**824 compiled / 163 admitted**. There is no new composed BusyBox run or D_L
measurement. Arena compatibility provides isolation, not verification.


Storage follow-up: the completed archive was read back and checked for all
824 objects and eleven KVM guest logs per variant, plus the exact paired
summary, before redundant directory copies were removed. The live directory
is now a compact index with summaries, tables, exact inputs and the small
execution fixture. Per-case logs and emitted objects are in the archive.

## Step 20 — C++ typed-entry compiler (2026-10-05)

The maintainer's `bf36c005` removed the product-path Python generators;
`c2f61029` retires their frame/copy-in/writeback architecture. I reverted the
unfinished native-object edit before switching tasks. The new
`function_route/route_entry.cpp` emits a C-convention entry **in the source
LLVM module**, forwarding arguments and results directly and preserving the
source call's ABI. It runs explicitly through opt or at Clang's optimizer
pipeline start (`-fpass-plugin`, before IPO). S owns the kernel direct bound
slot and epochs; the compiler interface is in `COMPILER-PORT.md`.

`route_native_abi.cpp` reads binary BTF through libbpf and emits declarations,
not Linux bodies. Normal native Clang lowers them to an ABI dictionary. The
entry pass compares actual LLVM types against that dictionary: this catches
real post-LTO ABI loss and preserves native scalar extension attributes on
the C-facing entry. It does not infer types from printed IR or text BTF.
Kernel bodies, verifier semantics and limits are unchanged.

On all **1,031 pinned functions**, LLVM 18.1.3 emits valid typed-entry IR for
**991**. Explicit failures: **18** missing native BTF FUNCs, **16** changed
native argument counts, **4** parameter types, **2** return types. These are
compiler entry diagnostics, **not BPF codegen, stock-verifier admission or
composed execution**. R independently consumed the interface and reproduced
991/40 in `results/r-unified-native-abi-20261005/summary.json`.

The C++ comparison diagnostic ports the old output, scalar/word inout, field,
identity and pointer-refinement recognition using LLVM instructions, CFG,
attributes and use-def edges. It never stages writes. All **1,013** BTF-backed
rows match the retired policies and tagged-pointer sets. Signature spellings
match on **985** rows; **28** deliberately correct the Python parser's
`'SIGNED' in attrs` bug, which also matches `UNSIGNED` and signed unsigned
enums. Binary BTF and the native frontend retain the true unsigned enum ABI.
The other **18** signature failures match the oracle. The test reports each
unsigned-enum correction explicitly; zero unexplained differences remain.

Seven host tests execute the generated entries against native definitions:
integer extension, booleans, pointer identity, direct field writes, void
results, pair returns, seven-argument calls, the normal Clang plugin path,
and rejection of an IPO-changed ABI. They are diagnostics, not KVM evidence.
Raw: `results/i-route-compiler-20261005/{host-tests.log,entries.json,
contracts.json,comparison.json,native-declarations.json}`. Retired Python
versions are extracted from git into that untracked directory only as test
oracles; no product caller imports them.

Removal accounting: the six requested route modules had **1,700 committed
Python lines** at `bf36c005^` (529 generate, 632 entry, 213 output, 178 field,
93 refinement, 55 identity); the maintainer removed them, not this commit.
Their former product generation now has **zero Python lines and zero regex
uses** in this compiler. Legacy tests may still use their regex oracle. The
new design retires the per-shape native stubs and copy-in/writeback behavior,
so those behaviors are not recreated in C++.

Measured movement for this step: **no new admitted or composed count is
claimed**. The direct-entry cohort has not yet run through S's new kernel
entry and R's single composed KVM round. Last published diagnostic route run
remains **31 substituted / 29 exercised**, with 792 compiled calls; it used
the retired route and is not a measurement of these entries. End-to-end gain
attributable to this compiler step so far: **+0 running functions**.


## Step 21 — typed dispatch fault boundary (2026-10-05)

R's native-ABI unified baseline stopped **524 / 1,031** rows at dispatch with
`indirect fault entry must return integer status`: **1 built / 524 link /
464 codegen / 42 entry**. Dispatch now recognizes compiler-emitted typed
entries through their LLVM metadata and keeps their native return ABI intact.
Faults propagate separately through private compiled callers and reach the
ordinary L1 service `void bpf_ebpfos_component_fault(s32 error)` at the entry.
ELF code sections beginning with `.` remain private functions; they do not
become integer-status BPF entries. A cloned private PIC function is correctly
marked dso_local after cloning, fixing an invalid-IR case exposed by the test.

The existing dispatch tests pass 2,001 host inputs, static live-key changes,
bound exports, native counts and wide callback lowering. The new integration
test executes real compiler-emitted pointer and void entries: matching targets
preserve the result and effects; misses report -EFAULT and skip subsequent
caller effects. Its L1 service is a host mock, not execution evidence. Source
effects before a miss are not rolled back. S must implement and register this
fault service before these objects can be admitted; there is no verifier
exception or successful placeholder path. The API handoff is committed in
COMPILER-PORT.md.

The completed paired full-cohort compile is in
`results/i-route-compiler-20261005/unified-typed-fault/`. Its frozen inventory
validates all 1,031 completed R source units; only the dispatch plugin differs
from R's baseline, and recorded compiler/input/plugin hashes are unchanged
through the run. Candidate discovery is unchanged: **218 sites / minimum 0 /
median 16 / maximum 1,370**, 64,658 total candidate edges.

| First stage | R native-ABI baseline | Typed dispatch |
|---|---:|---:|
| Built | 1 | 1 |
| Entry failure | 42 | 42 |
| Link failure | 524 | 0 |
| Lowering failure | 0 | 2 |
| Codegen failure | 464 | 986 |

All **524** integer-status link failures disappear: **522** now stop at codegen
and **2** expose the stale allocator attribute described in Step 22. The sole
built function remains `ktime_get_coarse_real_ts64_mg`. This is a complete
host compile using R's stock LLVM options; no post-codegen repair or verifier
change is used. Raw tables, per-function logs, candidate inventory, exact config,
identities and paired transitions are retained. Earlier partial-inventory
attempts under `empty-input-table-attempt/` and `codegen/` are setup failures
and are excluded from this paired measurement.

Measured movement: **+0 compiled**, ending at **1 / 1,031 built**. **Admission
and composed execution remain unmeasured (null)** because there is no configured
typed-entry guest runner; no running-count gain is claimed. The fault service
and typed argument/result slot interface remain explicit L1 integration work.


## Step 22 — preserve native entries during private ABI packing (2026-10-05)

The generic argument/return packers previously changed exported typed entries
into frame-taking or void-result private ABIs. They now preserve compiler-marked
entries while packing their private callees. `ebpfos-route-validate-entry`
checks surviving named exports against the native frontend's actual types,
aggregate passing, calling convention and extension attributes after lowering.
This catches an observed calling-convention bug, not a provenance gate.
Unsupported native signatures remain explicit backend failures.

The full pinned 1,031-function entry report is byte-for-byte equivalent as JSON
to Step 20: **991 emitted / 40 explicit entry failures**. All 991 survive private
argument/return packing with their native ABI intact. The whole-module test
also exposed stale `allocsize` parameter indexes on a packed private allocator;
packing now drops that optimizer fact because its scalar parameter is a frame
load. The original Linux body and allocation effects are unchanged. The same
bug is visible in two cut rows (`__vmalloc_node_noprof` and
`__vmalloc_node_range_noprof`).

**11 host tests pass**, including native pair and seven-argument entry calls
after private packing, rejection of the old ABI-changing packer, and a real
host allocation through the packed private ABI. Existing frame tests pass
100,000 differential inputs per variant and preserve pointer BTF offsets;
dispatch/static-call tests also pass. These are host diagnostics.
Raw: `results/i-route-compiler-20261005/{preserved-cohort.json,
preserved-cohort.log,entry-preservation-tests.log,entry-abi-frame-tests.log,
entry-dispatch-packing-tests.log}`. The completed separate full cut compile is in `unified-entry-preserved/`:
**1 built / 42 entry failures / 0 link / 0 lowering / 988 codegen**.
The only stage changes versus Step 21 are the two allocator rows moving from
lowering failure to codegen rejection. All 986 prior codegen failures remain
rejected, and the sole built function is unchanged. Compiler/plugin hashes
are unchanged through the run; the exact config, raw 1,031-row decision table,
per-function logs and paired transitions are retained. No post-codegen repair
is used.

The deleted six-module product path had **1,700 Python lines / 119 regex call
sites**. The maintainer removed those files in bf36c005; this continuation
removes no additional Python. Replacement compiler product code has **0 Python
lines / 0 regex uses**. S's current slot API still takes one verified context
and a u32 result; arbitrary native argument/result entry invocation and the
separate fault service are not available through that API yet. **No new
admitted or composed count is claimed; attributable running gain remains +0.**


Measured movement for Step 22: **+0 compiled**, ending at **1 / 1,031 built**;
**admitted and composed counts remain unmeasured (null)**. Across Steps 21–22,
all **524** dispatch link failures and **2** subsequent invalid-IR lowering
failures are removed, but no additional function completes stock BPF codegen.
The complete table is **1 built / 42 entry / 0 link / 0 lowering / 988 codegen**.
The biggest remaining compiler cluster is MCInst 26; raw first diagnostics
remain visible in both paired summaries. No running-count gain is claimed.
The final host fault test also distinguishes a legitimate native `-EFAULT`
result from an actual dispatch fault: only the miss invokes the separate L1
fault service; successful source continuation is preserved for the native
negative result. All 11 host tests still pass.


Storage follow-up: the complete raw run, including both 1,031-case compiler
logs, entry reports and successful objects, is archived as
`results/i-route-compiler-20261005.tar.gz`. Summaries, exact inputs/configs,
decision tables, paired transitions, host diagnostics and successful objects
remain in the compact directory. Unmeasured alternate-cut bitcode (2.4 GiB)
was deleted; each measured variant retains one small build directory.

At final status, removed legacy route Python names had reappeared as other-workstream
untracked files. Presence is not evidence of use: both frozen measured configs
invoke C++ passes only, and neither imports those generators. I did not delete
or stage shared untracked work. The raw observation is
`untracked-legacy-paths.json`; M2 tracks restorations in PRODUCT-PYTHON.md.
The 1,700-line / 119-call-site removal count refers to bf36c005's committed
cleanup and the C++ replacement, not a claim that every working-tree path
currently remains absent.

## Step 23 — compiler slot bridge and combined compiler run (2026-10-05)

The new `function_route/route_slot.cpp` emits both sides of S's existing
context/u32 direct slot API from LLVM types and binary BTF. Native bridges keep
the logical function symbol, direct/address-taken callers and original Linux
fallback body. They carry successful result bits separately from L1 status and
count compiled calls and native fallbacks. The program pass emits the actual
stock raw-tracepoint context entry with the same export name; no Python code
generator, source/IR regex, bytecode repair or handwritten Linux replacement
is used. Normal Clang pipeline emission and optional compiler-generated native
probe/oracle adapters are tested. Publication still owns slot binding and
epochs; arbitrary pointers and wider results need a wider L1 entry.

On the pinned 1,031-function cohort, the general native entry report remains
**991 emitted / 40 explicit ABI failures**. Of those 991, **94** fit S's current
scalar slot profile. The other 897 report 670 non-scalar/pointer argument,
224 wider/non-scalar result, 2 lowered argument-count and 1 BTF result errors.
This is an explicit subset of the current L1 interface, not a claim that the
other general native entry types have changed. Raw profile:
`results/i-entry-bridge-20261005/{slot-cohort.jsonl,slot-profile.json}`.
Five new host slot tests pass, including 216 direct/caller/address-taken calls,
72 compiled calls and 144 counted fallbacks; these are diagnostics only.

The complete combined run uses R's committed fentry attribute fix (92b0aae1),
I's typed dispatch and preserved native entries. It completes at **778 built /
42 entry / 0 link / 2 lowering / 209 codegen failures**. Paired against R's
fentry-only run (369 built / 523 link / 95 codegen / 42 entry / 2 lowering),
416 former link failures build, 107 reach codegen failure, and 7 former builds
fail codegen: **net +409 built**. All prior 95 codegen failures remain. This run
does not yet use the new scalar slot bridge. Raw configs, identities, paired
transitions and tables are in `results/i-entry-bridge-20261005/combined/`;
complete logs and objects are archived in
`results/i-entry-bridge-20261005-combined.tar.gz` to reclaim shared disk.

Measured movement for this combined compiler run: **369 → 778 built (+409)**;
**admitted and composed remain unmeasured (null)**. No running-count gain is
claimed. LLVM is 18.1.3; no verifier rule or budget changed. Candidate discovery
remains 218 sites, median 16, maximum 1,370, 64,658 candidate edges. The retired
six-module Python path was 1,700 lines / 119 regex calls, removed in bf36c005;
this continuation removes no additional Python. Replacement product Python
and regex count remain **0 / 0**.

## Step 24 — actual compiler-native entry execution (2026-10-05)

The ordinary Clang Kbuild plugins generate the native logical symbol, slot,
counters and fixed tuple probe/oracle for the canonical
`__accumulate_pelt_segments`. Native direct callers reach that bridge without
ftrace redirection, a source hook or a handwritten Linux body. The exact BPF
object from the scalar-slot cohort is stock-verified, sealed and published
through S's existing direct entry. In real four-vCPU KVM: **1 compiled /
1 admitted / 1 composed / 1 exercised**, **12,000** original-body comparisons,
**0 mismatches**. The BusyBox DD/checksum window records **44 ordinary compiled
kernel calls / 0 native fallbacks**; its output is identical after clearing the
binding. Draining the published slot gives counted native fallback with the
same result. Final counters: 10,044 compiled / 2,288 native fallback calls,
including boot and both unbound/closed diagnostic phases.

Raw: `results/i-entry-bridge-20261005/slot-kvm/{console.log,summary.json,
identities.sha256,source-identities.json,kernel.config,provider.o,bzImage}`.
Kernel Linux 7.1.8 #45, Clang/LLVM 18.1.3; image SHA
`06fdb42e36949068727ffacd05427982b879a6450234d8770c07148db9c95713`.
Stock verification processes 3,289 instructions (limit 1,000,000). The verifier
source is byte-identical to S's snapshot and PELT source is byte-identical to
the pinned kernel. No verifier rule/limit or Linux body was edited. The
generic L1 runtime is the existing S implementation; compiler code produces
the native bridge and both argument/result adapters.

The guest exposed two real barriers. Missing retained debug parameters made
the compiler's context entry BTF fail with `Invalid arg#1`; explicitly
finalizing emitted subprograms fixes both native and context entries. The
new host regression reads the actual BPF ELF's binary BTF via libbpf. **6 slot
tests and 11 native-entry tests pass**, as do indirect/static-call host tests.
The complete 1,031-function native contract JSON is unchanged: **991 emitted /
40 explicit failures**. Sealing initially returned EXDEV because libbpf's
unused constant-data map was included in the lease list. The loader now uses
the program's actual kernel-reported map IDs; ownership and exact-map admission
checks remain unchanged. Snapshot/header/include setup failures, the invalid
BTF and failed seals are retained separately; none counts as running evidence.

Movement for the focused BTF/loader correction: **1 → 1 compiled / 1 → 1
admitted / 0 → 1 running**. The new compiler-native direct path now has one
running canonical function. This is not an increment to the retired redirection
path's prior 31 (which already included PELT), and **the full-cohort
admitted/composed counts remain null**. The general native compiler run remains
778 built; the restricted scalar slot profile's first complete run is 60 built /
896 unsupported slot / 42 entry / 32 codegen / 1 lowering.
The metadata-only intermediate rerun is excluded from paired evidence because
its plugins changed while running. The deleted six-module product path remains
**1,700 Python lines / 119 regex uses**, removed by bf36c005; this continuation
removes no additional Python, and replacement product Python/regex remain 0/0.

The final frozen-plugin rerun completes on all 1,031 rows with exactly the same
**60 built / 896 unsupported slot / 42 entry / 32 codegen / 1 lowering**.
Every function keeps its stage: **compiled delta 0** after the BTF fix. Frozen
compiler/input identities remain stable throughout. The guest provider is
byte-for-byte the final cohort's `4609.o`, not a separate reproduction. The
general native contract JSON also remains exactly equal for all 1,031 rows
(991 entries / 40 explicit errors). Raw final config, summary, paired table,
identities and full logs are under `scalar-slot/`; all run logs, successful
objects and frozen plugins are archived in
`results/i-entry-bridge-20261005.tar.gz` (29 MiB). Key summaries, configs,
decision tables, successful guest evidence and host tests remain directly
available; disposable large logs and the excluded intermediate's logs are
removed after archiving. The completed combined native run's separate archive
is unchanged. The retired owned `i-native-btf` source/build outputs (2.1 GiB)
were deleted; one native kernel build directory and one build per current
compiler variant are reused. Shared disk ends below 80%.

Final measured movement: **general native build 369 → 778 (+409)** from typed
dispatch plus preserved entries with R's fentry fix; **restricted scalar build
60 → 60 (+0)** from the BTF correction; focused **1 → 1 admitted / 0 → 1
composed and exercised** from complete admission/publication. The full unified
cohort running total remains unmeasured; the actual compiler-native path's
running count is **1**, and arbitrary pointer/wider-result invocation and the
separate dispatch fault service remain explicit L1 integration work.

### 2026-10-05: all typed-export objects open through libbpf

Maintainer priority: R's 784 compiled typed-export objects all stopped at
host open (681 typed-export section, 68 native-global section relocation,
35 missing extern BTF declarations). The previous unfinished native-lease
prototype was reverted without changing S's work. No deleted Python
generator was restored or called.

`fbf1d53a` puts the native typed export in standard `.text`, with the existing
stock `fentry/<source>` admission root. Its signature remains the function's
real LLVM native ABI. `d02a7f66` adds `ebpfos-native-globals`: matching-image
native globals are emitted as typed `.ksyms` imports of live storage, not
component snapshots of Linux initializers. Source debug types are preserved,
stale definition records are removed, and missing assembler/linker storage
descriptions are emitted from LLVM. Binary BTF is read through libbpf and
available native VAR storage sizes are checked. No integer native addresses
are emitted by this pass. Compiler-owned storage is retained. This also keeps
static-call keys live. The compiler/loader handoff is committed in
`typed-entry/README.md` (`5f2d1a85`).

A complete rebuild uses R's pinned 1,031-function cut inventory and frozen
784-object compiler recipe, replacing the publisher and adding the globals
pass before ABI/constant-table lowering. **784 -> 784 compiled**, **205
codegen / 40 entry / 2 lowering failures**, and **zero per-function stage
changes**. All **784/784** actual emitted objects open with libbpf **v1.8**;
each has exactly one root, tracing program type **26**, fentry attach type
**24**. First host-open barriers **681 / 68 / 35 -> 0 / 0 / 0**; open successes
**0 -> 784**. C++ publisher/global tests, indirect/static-call host tests,
native-cut callback differentials and native entry tests pass. LLVM/Clang
remain **18.1.3**. No verifier code, limit, Linux body or ELF output was patched.

Raw `results/i-loader-20261005/{build.tsv,summary.json,comparison.json,
compiler-config.json,host-open.tsv,host-open.log,host-open-summary.json}`;
large completed compiler logs are individually compressed. The same audited
objects remain in `.build/i-indirect/entry-preserved-cohort/objects/` for R's
load-and-substitute round. One build directory was reused; the interrupted
older build's unused logs and the unfinished owned kernel prototype build
were removed. Shared disk remains below 80%.

Measured movement: **compiled +0**, **host-open +784**. **Admitted / composed /
exercised remain null for this run**, since host opening loads no program and
executes no kernel code. No end-to-end running gain is claimed; R owns the KVM
round on these exact objects. Product-path Python/regex added or restored:
**0 / 0**.

## Step 29 — native typed export, epoch lease and separate faults

Kernel `de109b8a1`, compiler `eb63e2c6` and runtime contract `7a71513f` agree
on `ebpfos_component_typed_enter/exit`: the compiler calls the actual typed
export, L1 retains one published epoch and stock execution scope, and fault
status travels separately from the typed result. S independently exercised
this lease in four-vCPU KVM (`50399b92`). The opaque stack storage is read
from bootstrap runtime BTF independently of source-contract BTF; native IDs
use final-image `.BTF_ids`. Native NULL pointer arguments take pre-entry
fallback. Pointer/aggregate returns and ABI forms requiring main-entry setup
remain explicit limits; no scalar bits are reclassified as pointers.

I's canonical PELT native-entry KVM probe completes: **1 compiled / 1
stock-admitted / 1 composed / 1 BusyBox-exercised**, **13,100** differential
calls with zero mismatches, **60 ordinary BusyBox compiled calls / 0 workload
fallbacks**, matching SHA256 output. A synthetic provider faults before
effects: 1,000 calls take counted native fallback while ignoring its typed
result. Fresh-admission rollback and drain succeed. Native replay after
partial effects is still not a safe general fallback and is not tested or
claimed here. Raw `results/i-typed-slot-20261005/native-kvm/console.log`.

The first run stopped before the verifier at missing kernel VAR BTF for
`runnable_avg_yN_inv`. A generic LLVM use-def rule retains immutable integer
storage whose address is used only for ordinary integer loads; mutable,
externally initialized and escaping storage remains live native imports.
This is normal constant data/constant-table lowering, not bytecode repair,
new pointer authority, changed Linux bodies or weakened verification.
The failed consoles remain in the raw directory. All 27 compiler-route host
tests complete, with four optional tests skipped; no skipped check is claimed
as passing. Kernel build and actual four-vCPU KVM run complete.

Focused measured movement: **compiled 1 -> 1, admitted 0 -> 1, composed 0 -> 1,
BusyBox-exercised 0 -> 1** on the native typed-entry variant. Full unified
counts remain separate. The full 1,031-function frozen-recipe compile completes **784 -> 784**, with
**205 codegen / 40 entry / 2 lowering failures** and no per-function stage
changes. All **784/784** rebuilt objects open with libbpf v1.8 and one
TRACING/FENTRY root. Raw comparison/audit/configuration are under
`results/i-typed-slot-20261005/cohort/`; the same objects are ready for R in
the reused `.build/i-indirect/entry-preserved-cohort/objects/` directory.
Full-cohort admission/running remain unmeasured by this workstream; the focused
native typed-entry running count is **one**. Indirect/static dispatch
is unchanged; the 218-site candidate inventory remains median 16, max 1,370.
No product-path Python generators or regex were restored, invoked or added.

Owned obsolete object/IR copies were pruned from five archived host/previous-
cohort results, retaining raw logs, reports and execution output; unused
kernel link intermediates were removed. Roughly 1.1 GB was reclaimed. Other
workstreams continue building on the shared volume, which remains above the 80%
target; no other workstream files were removed. Product-path Python and regex
removed in this step: **0 / 0**, added/restored/invoked: **0 / 0 / 0**.

## Step 30 — resolve callback identities in the instrumented runtime

`edf8f346` resolves local callback addresses using LLVM source/debug identity
and the live native ELF/DWARF. It preserves distinct header definitions by
compilation unit and supplies no address for an ambiguous origin. Numeric
LTO suffixes are never guessed. The C++ executable is frozen and invoked by
the standard compiler orchestration before extraction/build.

On R's frozen **1,016-function c58** source/runtime pair, all **5,232**
address-taken local definitions resolve, adding **69** source-name address
aliases. Rebuilding the 44 dispatch-link failures moves **743 -> 766 compiled**:
all 44 clear link, 23 build and 21 fail later code generation. Stage failures
are **172 codegen / 65 entry / 11 extract / 2 lower**. The prior 743 objects
are retained exactly; this is separate from the current canonical pin.
The old frozen publisher still leaves **88 host-open failures**, so only
**678/766** open on the host. No ELF is repaired.

A complete matching-image four-vCPU KVM census loads all 766 objects:
**10 admitted**, unchanged. All ten substitute together and execute BusyBox:
**10 composed / 10 exercised**, **637 compiled calls / zero fallbacks**,
matching workload output. None of the 23 new objects is admitted; they stop
at 20 import/load and three open barriers. Several expose stale native-local
import names after their address identity is fixed. Dispatch discovery stays
**217 sites**, candidate range **0..807**, median **15**.

Raw `results/i-native-identity-20261005/` contains `measured-summary.json`,
build/configuration/audit tables, full stock verdicts and both guest logs.
Completed large compiler/host logs are gzip-compressed without losing bytes,
reclaiming **558 MB**; guest logs remain plain. Identity, native/static
dispatch and focused orchestration tests pass. The broader suite retains
five failures and one error concerning frozen plugins and a BTF diagnostic.
The full details and reproduction are in [typed-entry/README.md](typed-entry/README.md).
Product-path Python/regex removed or restored: **0 / 0**; no deleted
generator was invoked. Measured movement against R's completed c58 composed
baseline: **compiled +23, admitted +0, end-to-end running +0**.

## Step 31 — global variable BTF at the image build

`3be0319b` selects upstream pahole v1.31's `global_var` feature in canonical,
whole-kernel and native typed-binding image builds. The generic encoder fix
matches each DWARF allocation to actual ELF storage and deduplicates repeated
LTO DATASEC placements. It changes no native body, BPF instruction or verifier
rule. Original a306 BTF has **236 VARs**; unpatched global-variable encoding
produces **9,392 VARs / six overlaps** and stock KVM rejects its BTF with
`-EINVAL`. Patched encoding produces **8,815 VARs / zero overlaps** and passes
stock BTF_LOAD in real four-vCPU KVM. M2 `561a0c96` publishes the **12cafedb2**
matching-image pin: **1,004 executed functions / 110,667 calls / 8,815 VARs**.

All **730 unchanged 5ed objects** are attempted in a separate four-vCPU KVM
load diagnostic on a306's global-VAR runtime: first missing-variable failures
fall **297 -> 43**, clearing **254** rows. Raw admissions remain **12 -> 12**;
there is no attachment or execution. Their old embedded KOperation IDs are
stale for the new image, so no semantic admission or composed gain is claimed.
M2 independently observes the same 43 remaining variable failures on 12cafe.
The matching-source R a306 round is building with the new encoder and all
native callback addresses resolved (**5,232 resolved / 69 aliases / zero
unavailable**). Its complete counts remain pending.

Raw `results/i-global-var-btf-20261005/` contains full stock BTF rejection and
acceptance logs, binary-BTF name inventories, the 730-object load census and
per-row comparison. Two focused orchestration tests and shell syntax checks
pass. See [GLOBAL-VAR-BTF.md](GLOBAL-VAR-BTF.md) for reproduction and the
19 remaining variable names. No removed product generator was restored or
invoked; product-path Python/regex added: **0 / 0**.

Measured end-to-end movement at this step: **compiled +0 / admitted +0 /
running +0**; the latest completed 5ed result remains **730 / 12 / 11**.
The resolve-barrier decrease is a diagnostic, not an execution gain.

### Completed matching-source unified measurement

R's frozen **1,020-function a306** source/runtime round completes with the
new image encoder: **758 compiled / 17 stock-admitted / 17 substituted
together / 15 exercised / 14 clean running** in four-vCPU KVM. BusyBox output
matches native, **989 compiled calls / 17 fallbacks**; all fallbacks belong to
`sigaction_compat_abi`, excluded from running. Two admitted providers are not
exercised. First compile failures: **179 codegen / 70 entry / 11 extract /
two lower**, zero compiler link failures. First end-to-end stages: **658 load /
179 codegen / 82 resolve / 70 entry / 14 running / 11 extract / two lower /
one libbpf link relocation / three workload exclusions**. The latest canonical
12cafe pin is separate (1,004 functions); no composed count for it is inferred.

The first missing-variable cluster falls **297 -> 53** in the new unified
round. Of 297 old variable-failure roots, **292** reach load in the fresh
round, **44** still fail first at a variable, and five stop earlier. The
unchanged-object control remains the paired diagnostic (**297 -> 43**).
The surviving fresh cluster spans 20 names, led by `jiffies` (18), `phys_base`
(10), `init_mm` (six) and `vmap_zone_size` (three). Types or allocation sizes
for absent DWARF storage are not guessed. Native kfunc permission is now the
largest first end-to-end barrier (332 roots).

The committed native-identity resolver covers all **5,232** local definitions,
adds **69** aliases and leaves **zero unavailable**. All **44** old indirect
address-link failures clear link: **six compile / 38 fail later codegen**.
Candidate sets remain **217 sites / 141 roots**, range **0..807**, median
**15**, with **15 static / 96 ops-field / 106 type-only sites**. Neither
candidate membership nor verifier limits are changed by the image fix.

M2 recovers two serial-interleaved compressed load frames with verified gzip
CRCs before R completes composition. I independently recaptures the two
exact objects in KVM, confirming both rejections. R's original wire/decoded
stock and composed logs remain under `results/r-unified-a306-20261005/`;
workstream summary, candidate inventory, 44-address comparison and independent
recaptures are under `results/i-global-var-btf-20261005/`. Obsolete owned source
and build copies are deleted, reclaiming about **3 GB**; no other workstream output
is removed. No product-path Python/regex added, restored or invoked.

Completed-round movement: **compiled +28 / admitted +5 / substituted +5 /
clean running +3** against the earlier **730 / 12 / 12 / 11** 5ed round.
The cohort changes **993 -> 1,020** and other compiler/runtime landings are
included; this is the collective pipeline result. All five new admissions
previously failed container typing, so no verifier-admission or running gain
is attributed to global-VAR emission alone. Its paired diagnostic remains
**compiled +0 / admitted +0 / running +0**, with **254** old rows clearing the
variable-resolution barrier.

## Step 32 — remove obsolete builds and archive completed evidence

Removed the obsolete `.build/i-indirect/` fixture/cohort copies, the previous
unpatched pahole diagnostic build, completed guest roots and unused copied
images. No active process referenced those owned build paths. The production
encoder remains in `.build/pahole-globals/`; one small BTF diagnostic directory
is retained in `.build/i-native-btf/`. No other workstream output or edit is touched.
This step reclaims roughly **0.85 GiB** of owned builds and result copies.

All **69 files** in the completed global-BTF result directory are preserved in
`results/i-global-var-btf-20261005.tar.gz`, about **11 MiB** versus **42 MiB**
extracted. Every archived regular file was compared byte-for-byte by SHA256
before deleting the extracted directory. Historical result paths in Step 31
and [GLOBAL-VAR-BTF.md](GLOBAL-VAR-BTF.md) now name archive members. Shared disk
usage is approximately **80%** after concurrent workstream cleanup.

A libbpf binary-BTF read of M2's newer `26081f95a` image confirms **8,815 VARs**.
Its unchanged-object control still reports 43 missing-variable rows and 44 old
address-link failures; those objects predate the address resolver. The latest
fresh R round has **53 missing-variable rows / zero indirect-address link
failures / 758 compiled / 17 admitted / 17 substituted / 14 clean running**.
No additional compiler or kernel build is needed to reconfirm the two landed
fixes. No new KVM execution is claimed for this cleanup. Product-path Python,
regex and removed generators added/restored/invoked: **0 / 0 / 0**.

Measured movement in this step: **compiled +0 / admitted +0 / substituted +0 /
clean running +0**; the latest complete fresh observation stays **758 / 17 /
17 / 14**. The remaining metadata omissions and later verifier failures remain
explicit; no unsupported type or storage size is invented.

## Step 33 — include typed function-local static storage in native BTF

Upstream `global_var` still skips function-local static variables. The generic
encoder now includes these only under that feature and when their defining
DWARF type has actual ELF object storage at the same section, address and size.
A short scoped DWARF name acquires an ELF name only for one unique matching
object. Top-level globals keep exact name matching; aliases, discarded storage,
optimized size mismatches, absent types and string filters remain explicit
omissions. No source body, BPF object or verifier rule is modified.

On the frozen 260 native debug ELF: **8,815 -> 9,446 VARs (+631)**, zero
DATASEC overlaps; the full emitted BTF passes stock BTF_LOAD in real four-vCPU
KVM. Twelve first names from R's 53 missing-variable rows now exist, including
`d_alloc_pseudo.anon_ops`, `inode_init_always_gfp.empty_iops` and the stored
warning flags. **41** prior rows' names remain absent. This crosses source
snapshots and measures metadata coverage, not verifier admissions.

Two fixed C-fixture diagnostics pass on the production encoder: ordinary
globals and two independent scoped objects have their actual shared type;
an ambiguous ELF alias and a DWARF eight-byte object optimized into one byte
remain omitted. The ordinary per-CPU feature does not enable scoped storage.
The production tool's source is identical to the KVM-tested prototype. Wrapper
syntax/version checks pass. The cached tool upgrades its recorded applied patch
in place and the default wrapper rebuilds when that patch changes; the patch
record is updated only after a successful tool build.

Raw `results/i-static-var-btf-20261005.tar.gz` preserves the full stock KVM
log, metadata inventory/coverage and both fixture/tool-build logs. The temporary
prototype build and completed guest outputs are removed; production pahole and
one small BTF diagnostic directory remain. No removed product generator is
restored or invoked; added Python is test orchestration, product-path Python
and regex added: **0 / 0**.

M2/R image-build handoff: rebuild with the updated default encoder, refresh the
matching-image pin and actual metadata/operation IDs, then measure the complete
unified producer/load/substitution round. Existing pinned images are not altered
and the detached diagnostic BTF is not used for program imports. The prior 44
address-link failures remain cleared in the completed fresh R round; dispatch
candidate sets are unchanged (217 sites, median 15, max 807).

Measured end-to-end movement in this metadata validation: **compiled +0 /
admitted +0 / substituted +0 / clean running +0**. Latest complete unified
observation remains **758 / 17 / 17 / 14**. No program execution or composed gain
is inferred from BTF metadata admission or the twelve newly available names.
Compiled/admitted/composed counts for an image built with this new encoder are
**unmeasured** until the matching-image unified round completes.

## Step 34 — matching-image unified measurement and remaining VAR diagnosis

The Step 33 handoff is now measured in R's fresh 260 native image:
**9,452 VARs / 143 compiled / 22 stock admitted / 22 substituted together /
19 exercised / 18 clean running** in four-vCPU KVM. BusyBox output matches
native, with 6,629 compiled calls and 17 `sigaction_compat_abi` fallbacks;
that provider and three uncalled providers are excluded. M2 also refreshed
the canonical image to **c775e673d, 1,009 functions, 9,446 VARs**. R's frozen
991-function cohort is separate. See
[GLOBAL-VAR-BTF.md](GLOBAL-VAR-BTF.md#fresh-matching-image-round-after-scoped-var-emission)
for the stage table and causal limits.

First missing-variable resolve failures are **three**, down from 53 in the
prior a306 round. A name-aligned comparison of those 53 finds **42 blocked
earlier at extraction / six absent / three still resolving / two reaching
the verifier**. The two are `get_next_ino` and `inode_init_always_gfp`, whose
scoped storage now has real matching-image VARs; both still reject at load.
The remaining names are `jiffies` (two roots) and `phys_base` (one).
The 812 extraction failures are dominated by `write_ibpb` (808 roots);
the smaller first resolve count is not claimed as fifty cleared programs.

No first compile-link failure remains. Selected typed-dispatch candidates:
**216 sites / 140 roots, min 0 / median 15 / max 807**, including **15 static /
96 ops-field / 105 type-only**. Candidate types and fault semantics are
unchanged; no candidate was excluded to evade an unsupported ABI.

A native LLVM declaration-debug prototype was tested and left out of
production: it preserves native `.text` but produces conflicting BTF types
for a C global declared and defined in different compilation units. Its
scratch build is removed, with diagnostic sources/output in
`results/i-native-btf-followup-20261005.tar.gz` alongside the comparison and
copies of R's real guest consoles. No large IR or image is retained there.
Product-path Python/regex added or restored: **0 / 0**. Own active tools use
one production pahole directory and one small diagnostic directory; disk
is about 79% used.

Measured successive movement: **compiled -615 / admitted +5 / substituted
+5 / clean running +4**, to **143 / 22 / 22 / 18**. This combines cohort and
pipeline changes. The two newly resolved scoped-VAR roots individually move
**admitted +0 / substituted +0 / clean running +0**.

## Step 35 — whole-link compiler metadata for assembly scalars

`native_var_debug.cpp` now emits missing scalar variable debug types at the
**full-LTO link's final extension point**, using the actual LLVM integer width.
There is no per-file or ThinLTO callback. C definitions in linked IR retain
their own types; for non-LTO C definitions, the pahole encoder preferentially
uses their genuine DWARF type, fixing the prototype's conflicting-record bug.
Opaque pointers/aggregates, unsupported widths, missing storage and size
mismatches remain honest omissions. The canonical prepare/refresh and native
binding builders select the new LLD wrapper by default. Nothing changes a
kernel C body, BPF instructions, verifier rules or budgets.

Read-only replay of c775's actual native inputs into owned outputs preserves
native `.text` and System.map exactly. Metadata grows **9,446 -> 9,451 VARs**,
adding `phys_base`, `jiffies`, `smpboot_control`, `initial_code`, `early_recursion_flag`,
with no removed names. Full **four-vCPU KVM stock BTF_LOAD passes**, 59,183
types / ten DATASECs / zero overlaps. Four new host regressions and two
scoped-storage regressions pass, including non-LTO C type preference and
unchanged instructions. A zero-sized ordinary scalar alias is admitted only
with an exact same-section/address backing ELF object of the declared size;
it gets a VAR without a second DATASEC allocation. `jiffies` has the real
eight-byte `jiffies_64` backing. Undersized and per-CPU aliases remain rejected;
no bounds or pointer type is guessed.

Raw `results/i-whole-link-var-btf-20261005.tar.gz` includes commands, inventories,
source identities, host tests and full stock KVM output. Native replay outputs,
detached BTF, completed guest and extracted results are removed after archival.
One small production C++ plugin cache is retained beside production pahole.
Product-path Python/regex added or restored: **0 / 0**.

M2/R: rebuild/re-pin with the default LLD/pahole wrappers before using these
new VARs, refresh actual IDs, then measure the unified round. This is detached
metadata validation, not a new kernel boot or program import test; never use
that BTF as the import metadata for an old image. The new program-level resolve
delta is **unmeasured**. M2's preceding scoped-VAR control already shows
eleven resolve rows moving to verifier rejection, with no admissions.

Dispatch remains unchanged: **216 sites / 140 roots, min 0 / median 15 / max
807**, 15 static / 96 ops-field / 105 type-only in R's frozen 991 cohort.
The previous address resolver's 44-row link gain remains verified by a306.
Main-metric movement in this metadata validation: **compiled +0 / admitted
+0 / substituted +0 / clean running +0**. Latest complete unified result is
**143 compiled / 22 admitted and composed / 18 clean running**.

## Step 36 — bootable scalar-VAR image and real import resolution

The committed default LLD/pahole wrappers now complete normal upstream Kbuild
for kernel **6dffecb30**, including `resolve_btfids`, compressed-image linking
and a real four-vCPU boot. Embedded BTF has **9,451 VARs / ten DATASECs / zero
overlaps**. The scalar pass describes ten live declarations; `jiffies` and
`phys_base` are present in the image that actually boots. Six host regressions
pass. The native-link diagnostic now includes Kbuild's attributes/layout feature
options, and the inventory probe can diagnose overlaps without loading BTF.

All **143 exact retained R260 objects** reload in four-vCPU/3-GiB KVM against
the new image. Relative to M2's same-kernel 6dff control, missing-variable
failures are **3 -> 0** and admissions **22 -> 22**. Only three first verdicts
change: `calc_global_load` reaches a read-only-memory store rejection,
`calc_global_load_tick` reaches a KOperation registration rejection, and
`vdso_fault` reaches a field-store rejection. The ELF hashes are unchanged.
These objects carry earlier image IDs; the KOperation diagnostic is not a
matching-image import verdict. This control binds and executes no providers.

M2's quarantined failed image has six overlaps, including duplicate
`init_uts_ns`, because its private encoder patch application was skipped.
It used an unpatched encoder, rather than exposing a failure in the committed
scalar pass. The default encoder's detached BTF also passes stock BTF_LOAD
after the real `resolve_btfids` transformations. Both failures and successful
guest output remain in the raw archive.

Prepared M2-format inputs are **`/workspaces/canonical/20261005-6dff-i-globals/`**:
boot image, matching optimized IR/map/BTF, fresh symbols, service/KOperation
IDs and libbpf. Image SHA256 is
`214fc8b8ae9671bf6df990b9e4be741ca93818655671ff6fead0fb76a640d302`.
M2's actual build, trace, feature capture, inventory and cohort join tools
produce **997 executed functions / 106,951 calls**, zero loss/unmatched,
20,959 IR definitions. Its `canonical.json` and table are ready for M2/R;
the existing published M2 manifest was not overwritten. The matching-source
unified compile/load/compose round for this new pin remains **unmeasured**.

R's separately completed, frozen **1,009-root c775/e89cec60** round reports
**747 compiled / 19 admitted / 19 composed / 16 clean running**, 17 exercised,
3,881 compiled calls, 17 excluded native fallbacks, equal BusyBox output and
divergence -1. Its older image has **38 missing-variable first failures**:
18 `jiffies`, ten `phys_base`, five `init_mm`, and five other names. The new
image supplies the first names for **28/38**; this inventory coverage is not
a new admission count. There are zero compiler-link failures; its one
`cputime_adjust` libbpf call relocation failure remains visible. The original
44 missing-address link cluster stays cleared. Candidate sizes in c775 are
**217 sites / 141 roots, min 0 / median 15 / max 807**, 15 static / 97 ops /
105 type. In the new 997-root pin: **216 sites / 140 roots**, the same size
range/median, 15 static / 96 ops / 105 type. No dispatch candidate or verifier
structure was removed.

Raw **`results/i-embedded-var-btf-20261005.tar.gz`** retains build commands,
actual-image inventories, unchanged-object hashes and both controls, M2-format
input manifest, raw KVM traces/consoles, R's completed guest evidence and
candidate inventories. Large IR/images stay in the cited canonical directory.
Own completed replay/guest outputs and native build are retired after archival;
production tools and small host fixtures remain. Product-path Python/regex
added or restored: **0 / 0**.

Measured movement of this image fix: **compiled +0 / admitted +0 / composed
+0 / clean running +0**, while the paired diagnostic resolve cluster drops
**3 -> 0**. Latest complete unified movement versus R260 is **compiled +604 /
admitted -3 / composed -3 / clean running -2**, to **747 / 19 / 19 / 16**;
cohort, authority cut and compiler differ, so that is not this fix's effect.

## Step 37 — initialized flexible-array globals retain their real extent

The upstream encoder now emits a VAR for an initialized flexible-array object
whose real ELF allocation is larger than its nominal DWARF/BTF struct prefix.
It requires the exact name, section and address of an allocated STT_OBJECT, a
last zero-length array at the prefix end, integral tail elements and an extent
within the actual ELF section. The struct's genuine type stays unchanged;
only its DATASEC allocation records the real ELF size. Discarded allocations,
ambiguous statics, undersized objects and unbacked aliases remain omitted.

On the Step 36 native ELF, VARs move **9,451 -> 9,454**, with no removed names:

| Variable | BTF prefix bytes | ELF allocation bytes | Section |
| --- | ---: | ---: | --- |
| init_mm | 1,216 | 1,224 | .data |
| init_struct_pid | 128 | 144 | .data |
| bpf_empty_prog_array | 16 | 40 | .bss |

The default production encoder reproduces the exact detached BTF SHA256
loaded successfully by the stock kernel in **four-vCPU/2-GiB KVM**:
59,190 types, 9,454 VARs, ten DATASECs, zero overlaps, BTF_LOAD status zero.
This metadata probe attaches or executes no compiled providers.

The C++ native-global import pass also accepts an extended LLVM allocation
only when this exact VAR has one matching DATASEC extent and a valid flexible
tail. Its emitted import keeps the genuine prefix type. The old pass rejects
the positive fixture with `native_global_btf_storage_mismatch: extended`;
the fixed pass compiles it through BPF codegen. A different, shorter image
allocation remains rejected. Eight targeted metadata/semantic regressions and
the existing native-global import regression pass; product-path Python/regex
added or restored **0 / 0**.

R's in-progress 994-root `r-unified-6dff-20261005` round has already built its
native image with the default encoder: **61,910 types / 9,460 VARs / ten
DATASECs / zero overlaps**. Its actual embedded BTF includes all three
extended allocations. Image SHA256:
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`.
That round's route plugin was built before this import change; a later round
must rebuild the plugin for units retaining extended LLVM definitions.
Program resolution and composition for that round are still **unmeasured**.

M2's separately published unchanged-747-object control already drops missing
variable first failures **38 -> 12**, with admitted **19 -> 19** and no
composition test. The newly supplied `init_mm` covers the first names of five
more c775 rows; later verifier/admission results remain unknown. Remaining
missing names include genuinely unallocated linker boundaries and globals
whose optimized ELF storage is smaller than their old C debug type; this
change does not invent their extent or replace their type.

Raw commands, identities, exact allocation inventories, regression logs and
stock guest console are archived in
**`results/i-flexible-var-btf-20261005.tar.gz`**. The experimental encoder,
detached BTF and completed guest are retired; only the production encoder,
small plugin cache and host fixtures remain. The original 44 missing-native-
address compiler failures remain cleared (`native_identity_summary` for the
active R image: 5,232 resolved / 69 renamed / zero unavailable).

Measured movement in this metadata step is **compiled +0 / admitted +0 /
composed +0 / clean running +0**; latest completed unified result remains
**747 / 19 / 19 / 16**. A fresh-image unified effect remains pending.

## Step 38 — LLVM-narrowed native scalar storage

The full-link C++ debug pass now describes scalar definitions whose optimized
LLVM storage is smaller than their original C integer. It accepts only one
non-fragmented debug record for an integer/boolean scalar up to 64 bits;
opaque pointers and aggregates keep their original descriptions. The emitted
unsigned bit-storage type has the actual LLVM allocation width. The source
value-reconstruction expression is removed from the storage description;
the native and component instructions that reconstruct that value are kept.
Pahole still requires the exact final ELF name, section, address and size.
Normal C definitions and assembly declarations retain the prior behavior.

The C++ import pass uses the actual runtime BTF for storage validation. When
that BTF records an integer of the actual LLVM allocation size, it replaces a
wider source scalar debug type with that matching storage type. Source ABI
and function signatures remain supplied by source BTF. This fixes the generic
cause observed for the one-byte `vmap_zone_size` and
`warn_setuid_and_fcaps_mixed.warned` allocations; their old wider C records
cannot truthfully describe those allocations as VARs. Actual-image emission
for these two globals remains **unmeasured**: R already retired its native
link intermediates, so the read-only replay could not start. No duplicate
kernel build was made.

Two host regressions test a multi-CU whole-LTO fixture whose unsigned-long
and function-local int state are each optimized to one byte. Native instructions and the
complete symbol map stay identical; both zero/nonzero C states execute
correctly. The two previously omitted VARs now have one-byte type/allocation.
The same optimized IR imports them as one-byte `.ksyms` globals and still
reconstructs both original C values in the host diagnostic. The genuine wider
source BTF contains no VARs; the matching runtime BTF supplies the storage.
Nine existing scalar, static, flexible-array and import regressions also pass.
The final fixture's complete BTF passes **stock BTF_LOAD in four-vCPU/2-GiB
KVM**: 20 types / two VARs / one DATASEC / zero overlaps / status zero.
No compiled BusyBox provider is bound or executed in that metadata probe.

Default builders already load this pass through upstream LLD. M2/R must build
the next actual image with it, keep that image's BTF/IDs and re-pin before
claiming a program-level resolution gain. R's completed fresh-image round uses
the preceding native pass and reports **751 compiled / 19 admitted / 19
composed / 16 clean running out of 994**. It has zero compiler-link failures;
this new narrowed-scalar image change is not part of those counts.
Typed indirect/static dispatch is unchanged. Product-path Python/regex added
or restored **0 / 0**; the new Python is host test orchestration only.

Raw tools, source-layout API diagnostic, native/IR semantics, failed replay
constraint, regression logs and stock guest console:
**`results/i-narrow-var-btf-20261005.tar.gz`**. Own completed host and guest
outputs are retired after archival. This metadata step's measured movement
is **compiled +0 / admitted +0 / composed +0 / clean running +0**; latest
completed unified counts are **751 / 19 / 19 / 16**.

## Fresh-image unified result — resolve cluster drops to six

R's frozen 994-root `cabdff8f` compiler round, with native kernel **6dffecb30**
and the default global/scalar/flexible-array image tooling, is complete:
**751 compiled / 19 stock admitted / 19 composed / 17 exercised / 16 clean
running**. Both four-vCPU/3-GiB QEMU runs exit zero. BusyBox output equals
native, first divergence is -1, with 3,818 compiled calls and 17 counted
native fallbacks in the excluded signal provider; two providers are uncalled.
The actual image identity and raw stock/composed consoles are retained.

| First stage | Functions |
| --- | ---: |
| load | 725 |
| codegen | 160 |
| entry | 70 |
| running | 16 |
| extract | 11 |
| resolve | 6 |
| workload | 3 |
| lower | 2 |
| link | 1 |

Missing-variable first failures are **38 -> 6** against the preceding c775
round; all earlier `jiffies`, `phys_base` and `init_mm` failures in the shared
cohort pass resolution. Of the 38 preceding rows, 36 remain in the new cohort:
**31 reach the verifier and reject later, five still fail resolution**. Two
preceding rows are absent, and `pgd_alloc` newly exposes `init_top_pgt`. The
remaining six names are `__end_rodata`, `__per_cpu_start`,
`__start___ex_table`, `init_top_pgt`, `vmap_zone_size` and
`warn_setuid_and_fcaps_mixed.warned`. The last two have the narrowed scalar
cause fixed above, requiring a subsequent native image; the first three are
linker boundaries without allocated object storage, and `init_top_pgt` is
assembly-defined aggregate storage with no variable debug record. No extent
or pointee is invented for these names.

The preceding round's 29 first type-mismatch rows also disappear: 28 shared
rows now reject at load, and one is outside the new cohort. This movement
includes R's image/ABI work and is not solely the VAR encoder's effect.
The two cohorts differ (1,009 -> 994), as do compiler/source/authority inputs.
M2's independent unchanged-object control already isolated a **38 -> 12**
missing-variable reduction with admissions unchanged at 19.

All **44 former missing-native-address compiler link failures remain cleared**.
The full fresh build has zero compiler-link failures; the single reported
link row is the separate `cputime_adjust` libbpf call relocation failure.
Native identity discovery resolves **5,232 locals / 69 renamed / zero
unavailable**. Dispatch retains **216 sites / 140 roots, candidate sizes
min 0 / median 15 / max 807**, with 15 static / 96 ops / 105 type-only sites.
The 11 extraction failures are unresolved native import types, rather than
missing dispatch addresses; five name `__static_call_return`.

Completed raw R evidence and the per-root transition/candidate inventory are
also captured in `results/i-narrow-var-btf-20261005.tar.gz/unified/` before
R retires its files. Main-metric movement versus the preceding completed
round is **compiled +4 / admitted +0 / composed +0 / clean running +0**, to
**751 / 19 / 19 / 16**. The image tooling clears resolution barriers; later
verifier rejections prevent an end-to-end increase.


## Step 39 — complete assembly array globals from real allocations

The C++ full-LTO metadata pass now retains integer-array storage and genuine
complete integer-only records matching LLVM member offsets and allocation.
Opaque pointees and conflicting source descriptions remain omitted. LLVM
can merge identical physical record types, so this describes the actual IR
storage type, rather than reconstructing a lost original C spelling. The
native-global import pass shares this lookup.

For unsized array declarations, the pahole C encoder derives the count only
from a positive final ELF STT_OBJECT at the exact name/address/section, within
that section and containing whole elements. It creates a separate complete
array type. Component metadata uses this count only with a matching runtime
BTF VAR and one exact DATASEC extent. No extent is invented for boundaries.

Thirteen host tests pass, including genuine array field names, unsized-array
completion, fractional/undersized/zero-size allocations, opaque pointers,
scalar aliases, narrowed scalars and initialized flexible arrays. The normal
route compiler and default native plugin bootstrap build successfully. The
compiler freezer copies whole committed headers for both the component and
native recipes, and supports older revisions that predate the include.
Product-path Python and source/IR regex generation added: **zero**.

Upstream Kbuild of **dd9ff6c42 / LLVM 18.1.3**, with the native metadata pass
and patched upstream pahole v1.31, embeds **9,517 VARs / ten DATASECs /
zero overlaps**, versus M2's 9,512. Added allocations: `init_top_pgt`,
`early_top_pgt`, `early_dynamic_pgts`, `real_mode_blob`, `real_mode_relocs`.
`init_top_pgt` is a 4,096-byte array. Complete embedded BTF passes stock
BTF_LOAD in real four-vCPU / 2-GiB KVM. The diagnostic native replay preserves
all .text and System.map exactly. The first array attempt emitted zero-size
objects and failed stock BTF_LOAD; that failure is retained, and the
positive-allocation fix is covered by the fixture and successful guest.

The exact **751 cabdff8f objects** are stock-loaded in four-vCPU / 3-GiB KVM:
**19 admitted / four resolve / 727 verifier-load / one call relocation**,
complete guest end and QEMU exit zero. Against M2's preceding dd9/0865
same-object control: missing VAR **four -> three**, total resolve **five ->
four**, admitted **19 -> 19**. `pgd_alloc` now reaches native-call permission
rejection for `__alloc_frozen_pages_noprof`. The three remaining missing VARs
are linker boundaries `__end_rodata`, `__per_cpu_start`, `__start___ex_table`;
one missing FUNC `pcpu_block_refresh_hint` remains. Versus the preceding
completed 6d/cabd round, missing VAR six -> three (two were cleared by Step38).
This is a compatibility load, with no bindings installed or new composed
execution; old numeric KOperation bindings are not valid for composition.

A matching M2-format diagnostic pin is ready at
`/workspaces/canonical/20261005-dd9ff-i-arrays/`: **1,062 traced functions /
119,085 events**, all exact IR joins, no loss, real four-vCPU KVM. It includes
normal image, retained full-LTO IR, map/BTF, actual features, native symbols,
actual service/operation IDs, libbpf and manifest/cohort. M2's published manifest now selects this pin; its preceding 1,027-root
dd9/0865 cohort is archived. R should compile fresh entries with these
actual IDs before substitution. Large image
and IR stay on PVC, outside results. Raw commands, successful/failed BTF
loads, complete stock cohort log, per-root movement and trace are archived
as **results/i-array-var-btf-20261005.tar.gz**. Owned replay and guest outputs
are retired; only one active native variant is retained during handoff.

The original 44 missing-native-address compiler failures remain cleared.
This change does not modify dispatch: the latest complete cohort retains
**216 sites / 140 roots, candidate min 0 / median 15 / max 807**, with
15 static / 96 ops / 105 type-only. The observed single `cputime_adjust`
call relocation is a different remaining link failure.

Measured movement this step: **compiled +0 / admitted +0** in the 751-object
control. New-image composed/running counts are unmeasured; the latest full
unified result stays **751 compiled / 19 admitted / 19 composed / 16 clean
running**, so established end-to-end movement is **+0 / +0 / +0 / +0**.


Step39 SDK follow-through: whole committed current route_globals/current
native metadata pass and historical0865 native pass compile in the frozen
SDK file layout. The native revision is resolved before component builds,
so later shared HEAD advances cannot select a different native header/CPP
pair. Only the owned header-copy hunk in prepare_unified.py is staged; R's
other pending orchestration edits remain untouched. The default pahole
bootstrap also builds the committed encoder patch. Host evidence:
results/i-array-sdk-20261005.tar.gz. Matching canonical input hashes are
checked again. No generated object/image code changes in this orchestration
step: established compiled/admitted/composed/running movement+0/+0/+0/+0,
latest completed751/19/19/16; new-pin composed execution remains unmeasured.


## Step 40 — current-pin unified KVM result

The published **1,062-function / 119,085-event** array-BTF pin now has a
complete standard native-ABI unified round. Normal Kbuild uses pinned Linux
**dd9ff6c42 / LLVM 18.1.3**, source ABI from the matching pin, route_globals
and whole-link metadata from **498d8caf**, and the current patched upstream
pahole v1.31 encoder. Other C++ passes are R's frozen **eb543980** recipe.
The native import table converges on the first image. Its embedded BTF has
**9,523 VARs / ten DATASECs / zero overlaps**; the canonical image has 9,517.
Compiler and encoder bytes remain unchanged throughout the run.

Four-vCPU / 3-GiB KVM stock-loads every one of the **791** emitted objects.
**19 are admitted**. A second real KVM run reloads exactly those objects,
binds all **19** together, exercises **17** and counts **16 clean running**.
BusyBox stdout matches native, first divergence -1; **6,665 compiled calls /
17 fallbacks**. All fallbacks belong to `sigaction_compat_abi`, which is
excluded from clean running. `kernfs_active` and `tracefs_d_revalidate` are
bound but unexercised. Both QEMU exits are zero and guest-end records complete.

| First stage | Functions |
| --- | ---: |
| codegen | 180 |
| entry | 76 |
| extract | 12 |
| lower | 3 |
| link | 0 |
| resolve | 2 |
| verifier load | 770 |
| workload (fallback / unexercised) | 3 |
| clean running | 16 |

The two remaining missing VARs are actual linker boundaries without allocated
objects: `alloc_vfsmnt` imports `__end_rodata`; `free_percpu` imports
`__per_cpu_start`. Missing extern FUNC / unsupported static map linkage /
bad native map relocation first failures are **zero**. The largest current
barriers are native kfunc permission **263**, typed container offset **131**,
instruction at verifier-log end **118**, scalar dereference **74**. No
verifier rule, budget, native function body or BPF object is rewritten.

Compared with R's preceding **1,009-root / 761 / 18 / 18 / 16** completed
round, whole-round totals become **1,062 / 791 / 19 / 19 / 16**. This is
**compiled +30 / admitted +1 / bound +1 / clean running +0** over different
traced sets: 997 roots are shared, 65 added and 12 omitted.

The paired **997-root** comparison is **752 -> 752 compiled, 18 -> 17
admitted and bound, 16 -> 14 clean running**. Missing-variable failures
**five -> two**: the new allocation/type metadata clears exactly these
three shared roots, all still rejected later:

| Root | Former missing VAR | New first failure |
| --- | --- | --- |
| cap_bprm_creds_from_file | warn_setuid_and_fcaps_mixed.warned | unsupported variable-argument _printk |
| find_vmap_area | vmap_zone_size | _raw_spin_lock kfunc permission |
| pgd_alloc | init_top_pgt | __alloc_frozen_pages_noprof kfunc permission |

Overall missing VAR **seven -> two** also omits two formerly blocked roots
(`find_unlink_vmap_area`, `free_vmap_area_noflush`) absent from the new trace;
this is not counted as clearing them. The new runtime regresses stock
admission for shared `__x64_sys_rseq`: **access beyond the end of member r15
(mend:8) in struct pt_regs with off 0 size 168**. `kernfs_active` remains
admitted but unexercised in this workload. Added roots `cycles_to_nsec_safe`
and `ksoftirqd_should_run` both run clean, keeping the overall total at 16.
The source/cohort/native binding image changed; the admission regression is
reported as observed, not assigned a speculative cause. No running gain is
claimed from the variable metadata fix.

All **44** original missing-native-address roots are present and clear link;
all 44 now fail later at code generation. Full first-stage link failures are
zero. Source/native identity matching resolves **5,232 locals / 69 changed
aliases / zero unavailable identities**. Current cohort dispatch inventory:
**235 sites / 149 roots**, candidate **min 0 / median 15 / max 807**;
**19 static-call / 102 ops-field / 114 type-only** sites. Candidate targets
and fault propagation remain unchanged. Product-path Python/regex added or
restored: **zero**; no removed generator is invoked.

Raw commands, compiler logs, stock and composed wire/decoded consoles,
matching runtime metadata, paired outcomes, candidate/address inventories
and all **791 exact BPF objects** are in
**results/i-array-unified-20261005.tar.gz** (36,184 hash-checked files;
205,553,201 compressed bytes). Actual L1 C glue/config/compiler identity is
in **results/i-array-unified-sources-20261005.tar.gz**. Large IR and kernel images stay
out of results. Own completed source snapshot, link intermediates and guest
roots are retired; only the reusable matching native image/compiler variant
remains under `.build/i-array-route/`, with only the 19 admitted provider
objects retained. All rejected objects remain in the completed archive.

R's `.build/r-array-route` preparation selects the older
`.build/r-dd9-route/compiler/pahole`, which resolves libdwarves from
`.build/m2-canonical-de109/pahole-build/`. That source predates incomplete-array
completion. Use `scripts/build-pahole-globals.sh` / the current cached encoder
for subsequent native links; freezing the LLVM metadata pass alone does not
include the encoder fix. Preserve the encoder's shared-library dependencies.

Measured end-of-round movement: **791 compiled / 19 admitted / 19 composed /
16 clean running; +30 / +1 / +1 / +0** versus the preceding full round.
On shared roots: **+0 / -1 / -1 / -2**. The variable fix clears three paired
resolve barriers and adds **zero** admitted or clean-running functions.


## Step 41 — module-assembly return effects before the native cut

The global-variable image changes and exact native-address matching are already
landed. On the current 990-root `636e0e8a3` pin, the remaining two missing
VARs are unallocated linker boundaries, not missing variable definitions.
M2's fresh full round is running; its unchanged-object projection has two
missing VARs. The original 44 missing-address roots cleared link in step 40.

The next dispatch-area extraction barrier is an assembly-only return target.
`indirect/module_asm.cpp` uses LLVM MC assembly, ELF function extents and MC
opcodes to materialize the ordinary C return effect of `void(void)` functions
starting with RET64. Only unreachable INT3 padding may follow. Relocations,
unsized/non-executable symbols, other instructions/ABIs and every static-call
trampoline in the candidate inventory remain unsupported and unchanged. The
pass runs after whole-program candidate discovery, preserving all candidate
sets and the live-key static-call path, before the per-function cut. No kernel
body, verifier rule, BPF object or candidate universe is rewritten by hand.

Host diagnostics: two return effects execute, fifteen unsupported/mutable
cases retain their declarations; LLVM AST assertions cover ABI exclusions,
relocated opcodes, mutable trampolines and side effects. Published recipe
input tests pass (two tests). The production recipe freezes this C++ pass,
with historical revisions retaining their original pipeline. No product-path
Python or source/IR regex generator is introduced.

The canonical whole-IR diagnostic exposes `__static_call_return` (two bytes).
This is a host extraction result, not stock admission or composed execution.
A paired full 990-root build/load/substitute round follows using M2's exact
matching native image and otherwise frozen compiler recipe. Raw diagnostics:
`results/i-module-asm-20261005/`. The completed prior own round remains
791 compiled /19 admitted /19 bound /16 clean running on its 1,062-root
cohort; this host-only step changes measured counts by zero.


Step 41 follow-up: an ELF relocation starting before a function can overlap
its first opcode. The new regression reproduces this on the original pass.
Relocation widths now come from the x86-64 ELF ABI; unknown/non-data effects
remain unsupported. The corrected host suite executes two return effects
and retains sixteen unsupported/mutable cases. On the complete canonical
LTO input, both compiler revisions emit byte-identical whole IR (SHA256
`a0eefe308ee70f8bb8b41cd786e4025eb065ab30b7be7abbce17f45bb2588271`).
The full round remains frozen on the original pass, with this exact cut
input; this equivalence is a host diagnostic, not a second KVM claim.

All five return-target barriers become `compiled_missing_btf`, but their
next unavailable target is `asm_exc_alignment_check`. Their extraction
counts do not improve. The canonical candidate inventory is byte-identical:
215 sites /139 roots; 15 static-key /96 ops-field /104 type-only, candidate
min 0 /median 15 /max 807. The reused instrumented image contains 9,523
VARs /ten DATASECs /zero overlaps. Whole-cohort stock admission and
composition are still running.


## Step 42 — completed paired composition and real assembly debug definitions

The full 990-root /107,309-event `636e0e8a3` paired round is complete. Frozen
compiler base `d3d7c33a`, added MC pass `4ac6b090`; relocation follow-up
`11968123` gives byte-identical complete cut input. Both stock load and
composition use the same matching native image, four-vCPU/3-GiB KVM, and
exact emitted objects. Results: **763 compiled /21 stock-admitted /21 bound /
20 exercised and clean running**; **4,385 compiled calls /zero fallbacks**,
identical BusyBox output, divergence -1, both QEMU exits zero. Paired baseline
on the exact same 990 roots is **763 /21 /21 /20** (4,606 calls, zero fallbacks).
Every root retains its compilation outcome and first failing stage. Raw
failure strings differ in 59 rows, including process addresses, work paths and
which oversized static adapter LLVM diagnoses first; they are retained.

First stages: **144 codegen /69 entry /11 extract /3 lower /23 resolve /
719 verifier load /one unexercised /20 clean**. Resolution is **21 BTF type
mismatches /two missing VARs**. The latter are `alloc_vfsmnt`'s `__end_rodata`
and `free_percpu`'s `__per_cpu_start`: unallocated linker boundaries, not
allocated variables missing debug types. The image has **9,523 VARs /ten
DATASECs /zero overlaps**. The original 44 missing-native-address link roots
cleared link in step 40; this round has zero link failures. Candidates stay
**215 sites /139 roots**, **min 0 /median 15 /max 807**; **15 static-key /96
ops-field /104 type-only**. No target or static-call mutation is hidden.

All five former return-target extraction failures now compile
`__static_call_return` internally, but stop at `asm_exc_alignment_check`.
Their unavailable-target counts remain one; none adds a compiled or running
root. This is a barrier change, not a metric gain.

A genuine Clang C declaration with `-g` revealed a further compiler bug:
materializing its body retained declaration-only debug metadata and failed
LLVM verification. The pass now emits a distinct definition with the actual
IR `void(void)` prototype and a return debug location. The host suite passes
(two return effects, sixteen unsupported/mutable exclusions, LLVM AST debug
checks, genuine BPF object). That object's real subprogram call passes stock
load and test-run in four-vCPU/2-GiB KVM: **load 0 /execute 0 /retval 0 /QEMU 0**.
Diagnostic image: Linux **7.1.8-00269-gb809cfaaf37b-dirty**, GCC **13.3.0**,
binutils **2.42**, CONFIG_NET=y. The canonical image lacks syscall test-run
support: its diagnostic object loads but execution returns -524, retained as
unsupported, not passing execution. Earlier repeated-test options on the
separate diagnostic image returned -22; removing the unsupported repeat
option gives the successful run. No image, verifier rule or limit is changed.
This fixture is separate from the canonical composition count. Its runner
holds the shared KVM lock and uses 2 GiB; the successful locked rerun is also
retained. The completed historical full round predates the new 2-GiB rule.

Raw paired build/load/composition, exact-object hashes, candidate and import
inventories, and failed diagnostic attempts are preserved in
`results/i-module-asm-20261005.tar.gz`; all 763 exact emitted objects are in
`results/i-module-asm-objects-20261005.tar.gz` (210,427,980 compressed bytes,
every object SHA256 verified). Only the 21 admitted objects remain in the
active build variant. Successful debug-definition host/KVM
validation is in `results/i-module-asm-validation-20261006.tar.gz`.
The completed serial host cut comparison preserves 925/979 bitcode units
byte-for-byte; 54 retain changed debug information. All 21 previously admitted
units are unchanged. Both diagnostics use the same original address table,
before the 69 source-origin aliases used in the measured round; this is not
an exact replay of that round. Raw hashes, commands and cut manifests are in
`results/i-module-asm-cut-check-20261006.tar.gz`. Restart-interrupted attempts
are not counted. No new full-cohort admission or running count is inferred
for `0f56bb91`; its execution evidence is the separate stock-KVM fixture.

Large IR and images stay outside results. Completed raw evidence and all 763
objects are compressed and hash-verified; only 21 admitted objects remain in
the reused build variant. Obsolete guest roots, whole IR and comparison
outputs are retired. Product-path Python/regex added/restored: zero.

Measured movement against the paired 990-root baseline: **compiled +0 /
admitted +0 /bound +0 /clean running +0**; final **763 /21 /21 /20**.


## Step 43 — bind storage-free ELF address symbols without pointer authority

The two remaining missing-VAR rows name linker addresses, not allocated
variables. The C++ native-global pass now binds an external unsized array
when its matching ELF has a global zero-sized STT_NOTYPE symbol in an
allocated section, the supplied address agrees, and no BTF VAR exists.
Only assigned executable/shared-image addresses qualify; object-file offsets,
real STT_OBJECT definitions (including size zero), undefined symbols, other
LLVM storage types/address spaces and mismatched images retain typed imports.
No symbol name or kernel body is special-cased. Binding produces an ordinary
scalar constant; every original memory operation stays verifier-visible.

Host regressions pass: ELF/LLVM distinctions, exact value, visible volatile
load/store, and the existing native-global ELF/BTF test. On the new a402
canonical source, both affected original functions verify as LLVM IR; the
pass binds `__per_cpu_start`, `__start_rodata`, `__end_rodata`, while retaining
19 actual global imports. This is not verifier or composition evidence.

Real four-vCPU/2-GiB KVM on the matching existing test-enabled b809 image:
bound value loads and executes (status zero /retval zero); raw byte load is
rejected by stock verification with **R1 invalid mem access 'scalar'**, -13.
QEMU and fixture exit zero. Shared KVM lock held. The fixture proves no new
memory authority is granted by address binding; it is not a BusyBox count.
Raw source, compiler commands, both exact fixture objects and guest console
are hash-verified in `results/i-native-address-symbols-20261006.tar.gz`
(39 files /967,466 compressed bytes); IR/images stay outside results.
No kernel, verifier or limit changes; product-path Python/regex added zero.

A paired full 990-root compile/load/compose round follows with the original
matching 636 image and frozen recipe, changing only this compiler pass. The
current a402/1,017 cohort is separate and R/M2 are rebuilding it. Latest
completed workstream counts remain **763 compiled /21 admitted /21 bound /20 clean
running**. Measured movement so far: **0 /0 /0 /0**; no inference from the
host or focused fixture is credited to the main metric.

## Step 44 — full paired address-symbol build/load/composition

Compiler rule `15d54c1c` clears the last two missing-variable resolve rows in
this paired historical cohort: **two → zero**. The full **990-root** run uses
the same 636 instrumented image and frozen **d3d7c33a +4ac6b090** recipe as
step 42, changing only the C++ native-global plugin. This is separate from
R/M2's current a402/1,017 rebuild. Current shared orchestration uses at most
four workers and locked four-vCPU/2-GiB guests; the historical baseline
predates the 2-GiB rule. LLVM is **18.1.3**. The reused image records pahole
**1.31**, **9,523 VARs /ten DATASECs /zero overlaps**; no image or verifier
changes in this step.

Measured result: **764 compiled /21 stock admitted /21 bound /19 exercised
and clean running**, **4,329 compiled calls /zero fallbacks**, identical
workload stdout, first divergence **-1**. Both stock-load and composition
QEMU exits are zero. Every emitted object is stock-load attempted; every
admitted object is composed together without replacement or regeneration.

First stages: **144 codegen /69 entry /11 extract /two lower /21 resolve /
722 verifier load /two unexercised /19 clean**. All remaining resolve rows
are **function BTF prototype mismatches**, not missing variables. Link
failures remain **zero**. `alloc_vfsmnt` now reaches the stock rejection
**calling kernel function kmem_cache_alloc_noprof is not allowed**;
`free_percpu` reaches **arg#0 reference type('UNKNOWN ') size cannot be
determined: -22**. Neither adds admission.

The comparison retains **758/763** baseline objects byte-for-byte. Five
objects differ: the two boundary-symbol roots and `complete_walk`,
`serial8250_handle_irq_locked`, `serial8250_modem_status`; the latter three
bind no address symbols and retain distinct generated `.text`/debug records.
All **21 admitted objects are byte-identical**. `kernfs_active`, exercised
in the baseline, has zero calls here; `tracefs_d_revalidate` is also
unexercised. This is an observed workload count; neither a regression nor a gain is
attributed to the compiler rule. The additional emitted `alloc_pid` previously stopped on an
**Invalid no_cfi record** while reading the cut input, before the changed
pass ran; that incidental compilation difference is not credited to this
rule. Its `__top_init_kernel_stack` address binds generically, and the stock
verifier then rejects `kmem_cache_alloc_noprof` permission.

Dispatch candidates are **byte-identical**: **215 sites /139 roots**, sizes
**min 0 /median 15 /max 807**, **15 static-key /96 ops-field /104 type-only**.
No candidate set, static mutation, kernel body, verifier semantic rule or
limit is changed. Product-path Python/regex added or restored: **zero**.

Raw exact compiler snapshots, commands, all root verdicts, object hashes,
paired stage changes and both guest consoles are compressed under
`results/i-boundary-unified-20261006.tar.gz` (**33,123 hash-verified files /
18,041,560 compressed bytes**). All **764** emitted objects are separately
hash-verified in `results/i-boundary-unified-objects-20261006.tar.gz`
(**205,372,699 compressed bytes**).
Only the 21 admitted objects remain in the single reused active variant;
completed source IR and guest files are retired. Focused address-value and
stock memory-rejection evidence is independently archived in step 43.

Measured movement against the paired baseline: **compiled +1 (incidental) /
admitted +0 /bound +0 /clean running -1**; final **764 /21 /21 /19**.
The rule clears the resolve cluster but adds **zero** admitted or running
functions. R can consume the generic rule on its current matching cohort.

## Step 45 — verify registered callback types in the current recipe

The current M2 pin is **c850dcfc0 /992 executed roots**. Its 24 projected
resolve failures came from retained older objects, not a matching-source
rebuild. Direct libbpf BTF inspection of the old `call_timer_fn` object shows
`acpi_thermal_zone_device_hot` taking a pointer to a **FWD**
`thermal_zone_device`; the matching native prototype uses the complete
**992-byte /33-member STRUCT** and has a function-level `bpf_kfunc` marker.
The old frozen type pass treated that registration marker as an unsupported
signature annotation. Existing compiler correction **7be0c44c** distinguishes
registration from a pointer contract and repairs this type after dispatch.
No additional product rule is needed for that observed failure.

A replay of the current C++ recipe confirms the mechanism: early BTF recovery
has the complete record; intervening pruning drops its unused declaration;
dispatch reconstructs the original forward-only candidate prototype; late
BTF recovery restores the complete record before emission. The new
`indirect/test_typed_imports.py` integration regression exercises this full
chain. Plain and registered imports pass; unknown contract tags and mismatched
LLVM ABIs remain unrecovered. Executable sections and native input bytes stay
unchanged; repeating type recovery emits identical BTF. The current plugin
passes all four cases. The recorded older plugin fails the registered case
with zero recovered imports, reproducing the real historical bug. These are
host compiler checks, not KVM execution claims. Python added here is a test
only; product-path Python/regex added or restored: **zero**.

One locked four-vCPU/**2-GiB** stock-load KVM diagnostic consumes **ten exact
already-built objects** from M2's current matching recipe (no second build or
ELF rewriting). All ten previously stopped at extern prototype resolution;
**zero** now have missing variables or prototype resolve failures. All ten
remain **unadmitted**: **five** reach *too many different kernel function
calls*, **three** reach recursive BPF calls, and **two** reach unsupported
`_printk` varargs. Guest/QEMU exit zero. This subset is not the full 992-root
round and supplies no composed count; no unadmitted object is substituted.
The runtime variant image SHA is
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`,
Linux **7.1.8**, LLVM **18.1.3**, libbpf from the c850 canonical package.

The current whole-program address resolver reports **5,232 resolved /69
source-origin aliases /zero unavailable**. The 992-root dispatch inventory is
**217 sites /141 roots**, **min 0 /median 15 /max 807**: **15 static-key /97
ops-field /105 type-only**. It is unchanged by this test/diagnostic step;
its difference from the historical 990 inventory reflects the new cohort.
No target is dropped, static-key mutation frozen, recursion hidden or
verifier budget raised to bypass the newly exposed call-graph barriers.

Raw current/baseline compiler snapshots, direct IR/BTF inspectors and output,
regression controls, exact diagnostic object hashes/objects, commands and
stock guest console are hash-verified in
`results/i-native-prototypes-20261006.tar.gz` (**77 hash-verified files /
9,569,166 compressed bytes**). Large replay IR and completed guest files are removed from the single reused active variant. The full
matching 992-source build/load/composition remains M2/R's ongoing round;
no full-cohort extrapolation is made from these ten cases.

Measured movement this test-only step: **compiled +0 /admitted +0 /clean
running +0**. Latest completed workstream full result remains **764 /21 /19**;
the ten-case admission diagnostic is **10 built /0 admitted /uncomposed**.

## Step 46 — current-image variable and address handoff

M2's current matching **992-root** round includes the generic global-variable
encoder, source-origin native-address resolver and ELF address-symbol binding.
No additional kernel or compiler rule is needed for the original 297-variable
or 44-address clusters. The current image contains **9,523 BTF VAR /10
DATASEC**; the whole-program resolver records **5,232 targets resolved /69
aliases /zero unavailable**. Current dispatch candidates remain **217 sites
/141 roots**, **min 0 /median 15 /max 807**, split **15 static-key /97
ops-field /105 type-only**. No candidate is excluded.

An independent host snapshot examines the **623 completed build rows**:
**463 emitted /99 codegen /48 entry /10 extract /three lower**, zero link
failures. Using the canonical static **libbpf v1.8**, all **463 emitted
objects open** without modification. Inspection of their original BTF before
libbpf's normal extern-linkage normalization finds **669** variable references
across **281** roots, **249** distinct names, and **zero missing VAR names**
in the exact runtime image. All 463 object hashes remain unchanged. These
are partial name-coverage and ELF-open checks, not stock admission, type
compatibility or composed execution claims.

The same diagnostic against the historical 5ed image (**236 VAR /one
DATASEC**) reports **459 absent references /218 distinct absent names /198
affected roots**. This positive control demonstrates that the diagnostic
detects absent variables; the images and cohorts differ, so it is not a
paired verifier or running comparison. The current full build remains
M2's active round; no duplicate full build or additional guest was started.

Raw diagnostic C source/binary, pinned BTF inputs, compiler source snapshots
and configuration, commands, both full name-coverage reports, exact object
hashes and native-address log are archived in
`results/i-current-variables-20261006.tar.gz` (**24 hash-verified files /
2,486,386 compressed bytes**). Completed owned diagnostic files are removed;
one reused active build variant remains. No large IR or image was copied into
results. Product-path Python/regex added or restored: **zero**.

Measured movement for this diagnostic-only step: **compiled +0 /admitted
+0 /bound +0 /clean running +0**. Latest completed workstream full count remains
**764 /21 /21 /19**; matching 992-source admission and running counts are
unmeasured until M2/R completes that round.

## Step 47 — stock-load and compose the current completed-case snapshot

The matching M2 **c850 /992-root** build continues. One fixed snapshot of
its **735 completed cases** has **556 emitted /111 codegen /55 entry /10
extract /three lower**, with **zero indirect-address link failures**.
Two locked four-vCPU/**2-GiB** KVM guests consume these already-built objects:
first all **556** are stock-loaded; then every one of the **15** admitted
objects is bound together and run through BusyBox. No function is rebuilt,
no ELF is changed, and all 556 input hashes remain unchanged.

The load guest records **15 admitted /541 verifier rejections /zero open
failures /zero extern-resolution failures**. In particular there are **zero
missing variables**, missing functions or prototype-resolution mismatches
in this snapshot. Its leading final rejection classes are **179 native
kfunc permission /81 instruction at verifier-log end /80 container offsets
/60 scalar dereferences**. The latter log-ending class is a recorded first
diagnostic, not a claimed root cause. Dispatch still exposes the stock
barriers honestly: **19 recursive-call /13 kernel-call-limit** rejections.
No target is pruned or verifier limit raised.

Composition records **15 bound /15 exercised /15 clean running**, **4,125
compiled calls /zero fallbacks**, identical native/substituted BusyBox
stdout and **first divergence -1**. Both guests exit **QEMU0**, contain their
complete end markers and require **zero console recovery**. Exact runtime
image SHA:
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
This is a partial-round execution result, not an extrapolation to the 257
cases absent from the snapshot. The full 992-source oracle remains M2/R's
active round.

Whole-program dispatch inventory is unchanged: **217 sites /141 roots**,
sizes **min 0 /median 15 /max 807**, **15 static-key /97 ops-field /105
type-only**. Native identities remain **5,232 resolved /69 aliases /zero
unavailable**. The original variable/address blockers are cleared in this
snapshot; no additional product compiler or kernel change is needed for them.

Raw build snapshot, all 556 input hashes and stock verdicts, exact 15
composed objects/entry reports, compiler hashes/configuration, native identity
and candidate inventories, harness sources/commands and both guest consoles
are archived in `results/i-current-round-20261006.tar.gz` (**71
hash-verified files /3,119,530 compressed bytes**). Completed owned guest
directories are removed from the single reused active variant. No large IR
or image is copied into results; product-path Python/regex added or restored:
**zero**.

Measured movement attributable to this validation-only step: **compiled +0
/admitted +0 /clean running +0**. The newly measured partial snapshot is
**556 /15 /15**; it is not paired with the previous full 990-source result
and does not change its **764 /23 /21** unified oracle.

## Step 48 — confirm both assigned clusters in the full matching round

M2's **4b8b168e** C++ recipe completes every **992** source case against its
matching **c850dcfc0** instrumented image. Supporting first stages are
**768 compiled /145 codegen /65 entry /11 extract /three lower**;
**link failures zero**. Its stock-load guest attempts all 768 exact emitted
objects and records **22 admitted /746 verifier rejections**, with **zero
ELF-open, missing-VAR, missing-FUNC or prototype-resolution failures**.
The assigned resolve cluster is cleared in a full matching-source rebuild,
not inferred from older object projection or host name coverage.

All **22** admitted objects bind together in the following workload guest.
**21** execute cleanly, counting **4,973 compiled calls /zero fallbacks**;
`tracefs_d_revalidate` has zero calls and is excluded. BusyBox stdout equals
native and **first divergence is -1**. Both four-vCPU/**2-GiB** guests run
under the shared KVM lock, exit **QEMU0**, have complete end markers and
require **zero console recovery**. Linux **7.1.8**, LLVM **18.1.3**, and
the pinned libbpf **v1.8** are the actual tool/runtime identities. Exact
image SHA remains
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.

The original recorded **297 missing-variable roots** join by exact function
name to **293** current-cohort roots; four are outside this pin. Of those
293, **288** compile and now stop at verifier load, **four** stop at codegen,
and **one** stops at lowering. None is newly admitted. Every one of the
original **44 missing-address roots** remains in the cohort and clears link:
**19 compile and stop at verifier load /25 stop at codegen**. None is admitted.
These per-root joins preserve the cohort exclusions; they are not a paired
single-pass causal comparison.

Native identities are **5,232 resolved /69 source-origin aliases /zero
unavailable**. Dispatch inventory is **217 sites /141 roots**, sizes **min
0 /median 15 /max 807**, **15 static-key /97 ops-field /105 type-only**.
No candidate, key update, native body, verifier rule or budget is changed.
The largest remaining first cluster is **256 native kfunc permission**,
followed by **118 container offsets /118 instruction at verifier-log end
/74 scalar dereferences**. The authority table marks `_raw_spin_lock` as
`mutable_pointer_needs_effect` and `kmem_cache_alloc_noprof` as
`pointer_return_needs_lifetime`; their first diagnostics affect **25** and
**11** roots respectively. They need genuine effect/lifetime contracts,
not blanket registration to bypass the recorded authority exclusions.

Raw original failure rows, all current verdicts and joined transitions,
full build/report/configuration, all 768 input hashes, exact 22 admitted
objects/entry reports, native authority/address/candidate records and both
guest consoles are archived in
`results/i-current-cluster-20261006.tar.gz` (**78 hash-verified files /
4,609,929 compressed bytes**). No extra build or guest duplicates M2's
completed full round. Product-path Python/regex added or restored: **zero**.

The now-unused owned `.build/i-module-asm` variant is removed after preserving
its exact historical native image/ELF/map, configurations and runtime metadata
in `results/i-retired-native-20261006.tar.gz` (**31 hash-verified files /
58,628,968 compressed bytes**), with a separate SHA256 manifest. This image
archive preserves the previously cited step-44 native control; compiler
snapshots and BPF objects were already archived. Current M2 assets are borrowed
read-only and remain untouched. All completed owned result directories are
compressed; no owned kernel build remains active.

Measured totals versus the previous completed **764 /23 /21** full oracle:
**compiled +4 /admitted -1 /clean running +0**, new **768 /22 /21** on a
different matching cohort/recipe. This validation and cleanup adds **+0 /+0
/+0** attributable gain. Both assigned first-failure clusters are zero;
the end-to-end running count remains **21**.

## Step 49 — check the new matching pin's variable and address inputs

M2 publishes **6531fb1b5 /1,006 executed functions**. A host libbpf **v1.8**
inspection of that exact canonical ELF finds **9,517 VAR /10 DATASEC /20,540
FUNC** records; `jiffies`, `init_mm` and `phys_base` retain VAR records.
The existing C++ native-identity resolver, run under `kernel-build.lock`
against the new matching ELF/whole-program IR/address table, reports
**5,232 resolved /zero changed /zero unavailable**. No address candidate is
removed and no product compiler or kernel change is needed for this check.

M2's unchanged-object control on this image has **zero missing variables**;
its sole missing extern is FUNC `pcpu_block_refresh_hint`, also absent from
the host BTF inspection. That control uses older emitted objects and is not
a matching-source rebuild. R's fresh current-C++ **1,006-function** production
round is active; its composition count remains unmeasured. The latest full
matching oracle is still **768 compiled /22 admitted /21 clean running**
on the previous **992-function c850** cohort.

Host diagnostic source/binaries, commands, canonical manifest, exact native
identity output and M2 status snapshot are compressed in
`results/i-pin-6531-20261006.tar.gz` (**12 hash-verified files /1,230,300
compressed bytes**). No image or IR is copied into results. The owned scratch
build and unpacked results are removed; no build or guest duplicates R's
round. Product-path Python/regex added or restored: **zero**.

Measured movement attributable to this host validation: **compiled +0
/admitted +0 /clean running +0**. The end-to-end running count remains **21**;
no new-pin execution gain is claimed.

## Step 50 — both assigned clusters stay clear in the fresh 1,006-function round

R's frozen **db39f5fc** C++ recipe completes all **1,006** matching source
cases on **6531fb1b5**: **790 compiled /137 codegen /64 entry /11 extract
/four lower**, with **zero link failures**. All **790** emitted objects are
attempted in KVM and have `diagnostic_kind=verifier`: **22 admitted /768
stock-verifier rejections**, **zero ELF-open or extern-resolution failures**.
This fresh rebuild clears the projected old `pcpu_block_refresh_hint` import;
neither missing VAR nor missing FUNC remains a first failure.

The following guest binds all **22** admitted objects together. **21** execute,
with **4,805 compiled calls /zero fallbacks**, identical native BusyBox stdout
and **first divergence -1**. `tracefs_d_revalidate` is uncalled and excluded.
Both four-vCPU/**2-GiB** guests exit **QEMU0**, have `F_GUEST_END`, and require
**zero console recovery**. Exact executed image SHA is
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`;
the minimal source-pin image is not substituted for this generated variant.

Exact-name joins retain **294 of the original 297 missing-variable roots**:
**288** now reach verifier load, **four** stop at codegen and **two** at
lowering; three are outside this cohort. All **44** original missing-address
roots remain and clear link: **20** reach verifier load and **24** stop at
codegen. Neither original cluster has an admitted function. The generic
global-variable encoder and source-origin address resolution stay effective;
later stock-verifier barriers still prevent their execution.

The matching resolver reports **5,232 resolved /69 source-origin aliases
/zero unavailable**. Cohort dispatch inventory is **218 sites /142 roots**,
candidate sizes **min 0 /median 15 /max 807**, split **15 static-key /97
ops-field /106 type-only**. No candidate is removed and no verifier rule or
budget is changed. Leading remaining first failures are **234 native kfunc
permission /120 container offsets /76 scalar dereferences**; **22 recursive
calls /18 kernel-call-limit** rejections remain visible.

Original rows and joined transitions, all current build/load/final verdicts,
native identities/candidates, configurations, hashes of all 790 objects,
exact 22 admitted objects/entry reports and both raw/decoded guest consoles
are archived in `results/i-6531-clusters-20261006.tar.gz` (**83 hash-verified
files /4,598,844 compressed bytes**). No image or large IR is copied. The owned
unpacked result directory is removed; no owned build remains. R/M2 inputs are
read-only, and no duplicate build or guest is launched. Product-path
Python/regex added or restored: **zero**.

Measured totals versus the completed **768 /22 /21** oracle move **compiled
+22 /admitted +0 /clean running +0** on a different cohort/image/recipe;
this validation adds **+0 /+0 /+0** attributable gain. Both assigned clusters
are zero, and the new matching end-to-end count is **21/1,006**.

## Step 51 — make wide-call source retention the compiler default

New assignment: pre-object codegen failures in the **1,006-function** round.
Its largest precise cluster is **38 `too many arguments` roots**. The BPF
ABI packs available direct-call definitions into typed frames, but the cut
previously imported native six-or-more-argument functions unless an optional
flag was set. Those declarations cannot use the five-register BPF call ABI.
The C++ cut now retains their available source bodies by default for the
existing frame pass to lower both sides. The complete copied body, pointer
loads and effects stay visible to verification.
Variadic calls remain a separate unsupported case. The explicit
`--wide-abi-fallback=false` control still reproduces the old cut.

Host cut regressions pass, including recursion and typed callback dispatch.
The frame regression on the frozen **db39** ABI pass preserves scalar/pointer
field types and real offsets, handles eliminated arguments and aggregate
results, and matches **100,000 native differential inputs**. These checks
are compiler diagnostics, not KVM admission or execution evidence.

A paired **38-root** trial uses the frozen **db39** C++ recipe and its exact
matching generated native image. Whole-program extraction is queued under
the shared `kernel-build.lock` behind active M2/S builds. Raw ongoing
diagnostics are `results/i-codegen-20261006/`; the single owned active variant
is `.build/i-codegen`. No kernel build or KVM duplicates those workstreams. The
full unified compile/load measurement follows the trial; no result is claimed
before it completes. Current measured totals stay **790 compiled /22 admitted
/21 running**, movement so far **+0 /+0 /+0**.

## Step 52 — paired full compile gains 24 objects, zero new stock admissions

The single full **1,006-function** rerun uses the frozen **db39f5fc** C++ tools,
with `--wide-abi-fallback` explicitly enabled. This exercises the same C++
source-retention rule made default in **02945347**, while holding the other
compiler passes, cohort and generated **6531/unified-db39** native image fixed.
The initial 38-root preparation is cancelled while waiting for the shared
build lock, before its whole-program pass starts; the full rerun supplies all
measurements below. Product code is C++, not a Python or regex generator.

Full first stages change from **790 built /137 codegen /64 entry /11 extract
/four lower** to **814 built /114 codegen /64 entry /11 extract /three lower**.
There are **24 gained objects /zero lost objects**. **23 of the original 38
argument-limit roots** now compile; six still stop at variadic `_printk`
calls and nine clear that barrier but exceed the existing BPF stack limit.
The extra gain is `alloc_pid`, previously a lowering failure. The compiler
retains **245 wide-ABI fallback edges** in the full cut. No native body is
hand-rewritten, and no verifier limit or candidate set is reduced.

One locked four-vCPU/**2-GiB KVM** load guest attempts all **814** exact emitted
objects: **22 admitted /792 stock-verifier rejected**, **zero ELF-open or
BTF-resolution failures**. It exits **QEMU0**, has `F_GUEST_END` and requires
**zero console recovery**. Executed image SHA remains
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`;
Linux **7.1.8**, LLVM **18.1.3** and libbpf **v1.8** are the actual identities.

**None of the 24 new objects is admitted.** Their next first diagnostics are
**ten scalar dereferences /five native kfunc permissions /one container
offset /one unsupported variadic ABI /one pointer-integer operation /six
other diagnostics**. The six raw others include two recursive call graphs,
an invalid spill size, a stack-pointer expectation, prohibited 32-bit pointer
arithmetic and a store at verifier-log end. The final store is a log-ending
diagnostic, not a precise root cause. Raw failures stay visible.

The admitted name set is identical and all **22** admitted object SHA256s
match the baseline exactly. No new composition guest is launched: the prior
**21** exercised functions and **4,805 calls /zero fallbacks** remain the
standing execution oracle, rather than load-only counters being counted as
execution. The new guest has **zero bound/running calls** by design.

Full build and load verdicts, all joined transitions, host regressions,
actual configuration/tool hashes, source/default patch, native identities,
wide fallback bindings and raw/decoded KVM console are compressed in
`results/i-codegen-20261006.tar.gz` (**35,634 hash-verified files /17,509,686
compressed bytes**). All **814** exact objects are separately compressed in
`results/i-codegen-objects-20261006.tar.gz` (**212,624,459 bytes**), with their
SHA256 table in the diagnostic archive. No native image or large IR is copied
to results. Completed input units are removed during compilation; the owned
build and unpacked results are removed after archive verification. Borrowed
canonical and M2 assets are untouched.

Measured movement on fixed inputs: **compiled +24 /admitted +0 /new running
+0**. The supporting counts are **814 /22**; the standing end-to-end result
is **21/1,006**. Next codegen barriers are the existing stack limit and
register/token forms, with variadic ABI calls still unsupported.

## Step 53 — source-retain aggregate results for typed private ABI

The next ABI cluster after Step 52 is ten `only small returns supported`
codegen roots. A native import of an LLVM aggregate result cannot use BPF's
scalar return register; the existing C++ `ebpfos-pack-defined-return` pass
already lowers available definitions to typed caller storage. The native cut
now retains source bodies for aggregate results as well as excess arguments,
so both ends of the edge use that private ABI. Missing bodies are reported
as unavailable imports. The original pointer loads and source effects stay
visible; native imports never receive a fabricated result frame.

`tools/componentizer/whole_kernel/test_cut_result.py` checks the old import
control, new source retention, missing-body diagnosis, LLVM verification,
BPF object emission and 100,000 host differential inputs for an aggregate
containing a scalar and pointer. These are compiler diagnostics, not KVM
admission. The repeated CLI/STI forms include caller-held IRQ state that the
existing closed local token proof does not cover; the repeated `{cx}` user
copies include fault fixups. Their semantics are not dropped to emit objects.

A full paired 1,006-source compile and stock KVM load follows on the frozen
**db39/6531** recipe used by Step 52. The provisional old cut was interrupted
before compilation, reusing its completed whole-program annotation for the
new cut. One owned build directory and four workers are used; heavy source
passes and the load guest take their respective shared locks. Pending actual
measurement, counts remain **814 objects /22 admitted /21 standing running**,
movement from Step 52 **+0 /+0 /+0**.


## Step 54 — all ten aggregate-return roots compile, zero new admissions

The full paired **1,006-source** compile finishes at **823 built /104 codegen
/64 entry /11 extract /four lower**, compared with Step 52's **814 /114 /64
/11 /three**. All ten former `only small returns supported` roots now emit
objects: `atime_needs_update`, `create_pipe_files`, `current_time`,
`inode_set_ctime_current`, `inode_update_time`, `kernfs_refresh_inode`,
`notify_change`, `proc_pid_make_inode`, `setattr_copy` and `shmem_get_inode`.
The source cut retains **274 ABI fallback edges**, versus **245** previously.

There is **one object loss**: `alloc_pid` returns to an `Invalid no_cfi record`
failure before entry emission. That diagnostic also appears in M2's recorded
**8e9** build for this root. It is reported in the joined table; no causal
claim or successful codegen is substituted for the failure. The paired net
object gain is **nine**, and the cumulative count against the original
790-object full baseline is **+33**.

One locked four-vCPU/**2-GiB KVM** load attempts all **823** actual objects:
**22 admitted /801 stock-verifier rejected**, **zero ELF-open failures /zero
BTF-resolution failures**. All 823 verdicts are verifier diagnostics. QEMU
exits **0**, the raw transcript contains `F_GUEST_END`, and console recovery
is empty. The same **6531/unified-db39** image SHA is
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`;
actual Linux **7.1.8**, LLVM **18.1.3**, libbpf **v1.8**.

**None of the ten new objects passes load.** Seven stop at native kfunc
permissions (four at `ktime_get_coarse_real_ts64_mg`, plus `may_setattr`,
`new_inode` and `shmem_reserve_inode`); one stops at a scalar dereference;
two end their logs at stores. Those store endings are not precise root
causes. The full load has **245** native-permission first diagnostics.

The accepted names are unchanged and all **22** accepted object hashes match
Step 52 exactly. Composition is not repeated: the load-only guest has
**zero bound/running calls**, while the prior completed composition remains
**21/1,006 running**. New running gain is **zero**.

This isolates the aggregate-result rule in **6e83f223** on the frozen **db39**
recipe, with the argument-frame rule already enabled. The measured splitter
is the frozen **02945347** source plus this result rule; U's subsequent
transitive read-only classification is excluded. The archive contains the
actual measured C++ source, its difference from the committed version,
effective configuration, joined 1,006-row comparison, exact source bindings,
host regression, tool hashes and raw/decoded KVM evidence. The unchanged
C++ KOperation catalog is reused from Step 52; no product Python generator
or regex over source/IR is used.

`results/i-codegen-result-20261006.tar.gz` retains **35,605 hash-verified
files /18,002,759 compressed bytes**. All **823** exact ELF objects are
separately hash-verified in
`results/i-codegen-result-objects-20261006.tar.gz` (**216,797,328 bytes**).
No image or large IR is copied to results. The owned build and unpacked
results are deleted after verification; borrowed assets are untouched.

Measured movement from Step 52: **compiled +9 /admitted +0 /new running +0**.
Latest supporting counts are **823 /22**; the standing end-to-end running
count is **21/1,006**. Argument-limit, unmatched IRQ/register forms and
faultable-copy semantics remain explicit codegen barriers.

## Step 55 — decode Linux runtime-const patch records before the native cut

The remaining four `shrl $$12,${0:k}` codegen rows are not ordinary constant
shifts: Linux boot patches their immediate from `d_hash_shift`. The same
upstream ABI patches pointer immediates from read-only-after-init globals.
The C++ whole-module MC pass now assembles the constraint-bound template,
checks the decoded instruction together with its allocated runtime-const
section and PC-relative patch relocation, and replaces it with a typed load
of the named LLVM global. This runs before closure extraction, so the global
participates in the existing native-global import path. Shift lowering
truncates the operand to 32 bits, masks the loaded count to five bits, and
zero-extends the result when the original result is 64 bits. Introducing a
global read widens restrictive memory effects on the function, call sites
and transitive callers; the regression includes two `memory(none)` callers.
No initial
placeholder immediate is treated as the running value.

The rule accepts only globals in Linux's `.ro_after_init` storage. It leaves
unsupported instructions, side effects, mutable/missing globals, extra
sections and malformed patch relocations as explicit assembly. Its parser
uses LLVM MC and ELF APIs, with no source or IR-text regular expressions.

`test-runtime-constants.py` passes **524,288 native patched-text comparisons**
(all 256 immediate bytes, 32/64-bit results and typed/integer pointer results),
LLVM verification and BPF codegen. Seven unsupported forms remain assembly.
These are host diagnostics, not an execution or admission claim. The paired
full **1,006-function /6531fb1b5 /db39f5fc image** compile and stock-load census
is in progress under `results/i-codegen-runtime-20261006/`; it uses the
previous measured splitter and frozen plugins plus this MC rule. The newer
1,020-function e8e943 pin remains M2's current canonical set; this paired run
is deliberately labelled with the older cohort to isolate the compiler rule.

Measured result at this step: **823 objects /22 stock admitted /21 standing
composed** remains the previous evidence; new compile and KVM deltas pending.

## Step 56 — four runtime-const gains reach the stock verifier

The full paired **1,006-function** compile completes at **827 built /100
codegen /64 entry /11 extract /4 lower**. Against Step 54's **823 /104 /64
/11 /4**, all four former runtime-shift failures now produce objects:
`___d_drop`, `__d_lookup`, `__d_lookup_rcu`, and `__d_rehash`. There are
**four gains /zero losses**. Nine other existing ELF hashes change; their
admission verdicts remain unchanged. All **22** previously admitted objects
are byte-identical. The running object set has therefore not changed.

The compiler rule is C++ LLVM/MC code, committed in `8e7d46bf`, `cbb7d2c4`
and `5bc8fbae`. Its host regression passes **524,288 native patched-text
comparisons**, LLVM verification, BPF codegen, seven unsupported-form
exclusions, and memory-effect propagation through two callers. The measured
module pass source matches `5bc8fbae` exactly. This isolated run retains the
previous measured argument/result-frame splitter and other frozen **db39**
plugins; it does not claim a test of every concurrent HEAD change. It uses
the **6531fb1b5** source and matching db39 image, SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
M2's newer **e8e943 /1,020-function** canonical pin is a separate round.

One shared-lock **four-vCPU /2-GiB KVM** guest attempts all **827** emitted
objects: **22 admitted /805 rejected /zero ELF-open /zero BTF-resolution
failures**. All rows reach verifier diagnostics. QEMU exits **0**, the raw
guest ends with `F_GUEST_END`, and console recovery is `[]`. None of the
four new objects is admitted:

| Function | Retained verifier diagnostic |
| --- | --- |
| `___d_drop` | Log stops at `atomic64_fetch_or` on a native pointer; no precise cause is retained |
| `__d_lookup` | `R6 invalid mem access 'scalar'` |
| `__d_lookup_rcu` | `calling kernel function __d_lookup_rcu_op_compare is not allowed` |
| `__d_rehash` | `misaligned access off (0x0; 0xffffffffffffffff)+0 size 8` |

Native-function permission failures are **246**, typed container offsets
**121**, scalar dereferences **88**, and other/interleaved verifier logs
**275**. The last class is preserved rather than assigned an invented cause.
The load-only guest binds and runs **zero** functions; its zero counters are
not composed execution. No substitution rerun is claimed because the
accepted set and all its ELF hashes are unchanged.

Dispatch discovery remains unchanged: all **4,065** whole-LTO candidate rows
match Step 54. Cohort roots contain **218** sites, candidate sizes **0–807**
(median **15**); the exact histogram is in `candidate-summary.json`.

Raw and decoded KVM logs, all build/entry diagnostics, compile/load tables,
object digests, measured source, inputs and comparison reports are in
`results/i-codegen-runtime-20261006.tar.gz`: **35,621
hash-verified files /18,303,823 bytes**, archive SHA-256
`c7afbe1186feffd2193643e74c066eee860edb1389aaddc036f2a9b70e22c7eb`. All **827** exact ELF objects are in
`results/i-codegen-runtime-objects-20261006.tar.gz`: **217,052,682
bytes**, SHA-256 `38ba1e66f12da88dc61cdcbd8876e2ff455d6062fd11d3893febba2dc0849b48`; every object digest was
verified through the archive. Owned build and unpacked result directories
are removed after verification. Large source IR and images remain in their
canonical artifact directory.

Measured movement for this step: **compiled +4 /admitted +0 /composed +0**.
Supporting counts are **827 /22**; the standing execution evidence remains
**21/1,006**. Across the three paired codegen rules, objects move **790→827
(+37)** while admission and composed counts remain unchanged.

## Step 57 — private ABI temporary lifetimes (2026-10-06)

Commit **0cb77ac0** adds LLVM lifetime markers to compiler-created argument
and aggregate-result slots in `arena_abi_pass.cpp`. An argument frame begins
before its stores and ends after its direct private call. The callee decodes
the frame into SSA arguments without exposing the frame address to the
source body. A result slot ends after its aggregate is loaded into SSA.
Sequential and mutually exclusive calls can therefore share stack bytes.
The source bodies, typed fields, dispatch comparisons, separate fault status,
native imports and stock 512-byte stack limit retain their semantics.

`test_abi_frame_lifetimes.py` compares against the frozen baseline plugin:
32 sequential six-argument calls and 64 aggregate-result calls each fail
baseline BPF code generation with the stack-limit diagnostic, then emit ELF
with this pass. Both match native results on **100,000 inputs** each.
`test_abi_frame_types.py` also passes its BTF offsets, source pointer-member
types, dead-argument handling and native differential checks. These are host
diagnostics, not composed execution.

The full paired **1,020-function** compile uses M2's frozen **5d58047e**
plugins, matching **e8e943776** source/runtime image, and replaces only the
ABI plugin. This predates the newer 839-object recipe and the 1,012-function
pin. Objects move **825→826 (+1, zero losses)**. Remaining stages are
**114 codegen /66 entry /11 extract /3 lower**. Stack first failures move
**29→8**: **19** expose variadic `seq_printf` call-argument failures,
**one** exposes invalid IRQ assembly, and `serial8250_tx_chars` emits an
object. Call-argument first failures consequently move **10→29**. The other
eight stack cases still need a compiler fix; no verifier budget is raised.

All **826** exact objects are loaded in one matching **four-vCPU /2GiB KVM**
guest: **24 admitted /802 rejected**, all rejections at the stock verifier,
with **zero ELF-open /zero extern-BTF resolution failures**. QEMU exits
**0**, the decoded log contains `F_GUEST_END`, recovery is **[]**, and all
826 cases are parsed. The new UART object fails **too many different kernel
function calls**. All **181** changed previously emitted objects remain
rejected; the admitted set and all **24** admitted ELF hashes are identical
to the paired baseline. This load-only run installs no bindings and executes
no compiled calls. Composition is not repeated, and no new running function
is claimed. The latest full running oracle remains **23/1,020**.

Candidate discovery is unchanged: **4,069** whole-program rows match the
baseline exactly. Cohort roots have **230 sites /146 roots**, candidate sizes
**0–807**, median **11.5**; `candidate-summary.json` retains the histogram.

Raw/decoded guest logs, build/load tables, diagnostics, measured source,
input hashes, candidate summary and object digests are archived in
`results/i-codegen-lifetimes-20261006.tar.gz`: **36,093 hash-verified files
/45,161,145 bytes**, SHA-256
`30a1635403ed8935f085706e795bfdcd2122e3f27fe865fdf25c73e6f815af54`.
All **826** exact objects are retained in
`results/i-codegen-lifetimes-objects-20261006.tar.gz`: **593,998,288 bytes**,
SHA-256 `998b1b6c0f5ccc6104a363e764b064799d500ac283c131920283de2fece97d8f`.
Both archives are read back sequentially and every file hash is checked
before deleting owned build and unpacked result directories. Large IR and
images remain outside results in the matching canonical artifact directory.

Measured movement: **compiled +1 /admitted +0 /composed +0**.
