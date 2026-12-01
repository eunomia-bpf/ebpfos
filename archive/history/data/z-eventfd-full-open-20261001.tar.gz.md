# z-eventfd-full-open-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/z-eventfd-full-open-20261001.tar.gz`. Run date 2026-10-01 (name); workstream Z; stored allocation 6,688,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> The generated eventfd ELF is still diagnostic: it has no BPF program entry and unresolved lock, wait/wake, task, and lifetime imports. A real guest stops at libbpf `OPEN_FAIL -95` on `.spinlock.text`, before the verifier (`results/z-eventfd-full-open-20261001/guest.log`). The stock verifier recognizes `bpf_res_spin_lock_irqsave` but forbids ordinary calls while that lock is held; eventfd waits and wakes within its source critical sections. A custom lock/unlock kfunc pair would leave sleepable BPF untracked. L1 therefore adds a per-effect-kind IRQ-safe compare-and-swap transaction (`24d7e24f6`) whose kernel lock is released before BPF resumes. Automatically outlining the remaining source critical sections, lowering waits/task/lifetime operations, generating the program entry, and migrating live state are required for the eventfd oracle. Component release must retire the old native context or it leaks.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/w-blocking/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/w-blocking/STATUS.md):

> - Works: the BPF arch port expresses nonexclusive `wait_event_interruptible_locked[_irq]` as a typed wait marker. The LLVM pass lowers that marker to the handle keyed L1 `bpf_ebpfos_effect_wait_locked` import, without naming eventfd functions.
> - Choice: the sleepable L1 service snapshots a wait sequence while the handle lock is held, drops the lock for `wait_event_interruptible`, and reacquires it before returning. A signal returns `-ERESTARTSYS` with the lock held. A writer must update state and call the L1 wake effect under the same handle lock.
> - Mutex lowering: the BPF arch stores a 64-bit lock handle in `struct mutex`. The LLVM pass replaces `mutex_lock`/`mutex_unlock` calls with arch effect calls; static global mutexes receive source/symbol-derived keys, and `mutex_init` allocates a key. L1 keeps the sleeping mutex kernel-side and releases any leaked hold at provider scope exit. Failed effects throw rather than continue unlocked.
> - Mutex evidence: `results/w-blocking-20261001/mutex-kunit-guest2/guest.log` is a real four-vCPU KVM run on Linux 7.1.8 with the effect suite at 4 pass / 0 fail. `results/w-blocking-20261001/f-mutex-12-shim/` contains 12 source-derived F function builds and one four-vCPU guest run: all 12 lose the raw mutex import as first failure; four reach the stock verifier and eight stop at later imports. None executes as a live component.
> - Mutex boundary: arena/native state migration must bind each owned lock handle; source-derived static keys must be shared by every program using the same global lock. The F probes do not establish those bindings or correct lock behavior across live objects.
> - Scope: the arch marker currently uses wait slot 0. Other wait variants, explicit `prepare_to_wait` loops, multiple independent queues per handle, and IRQ or atomic callers still need semantic lowering. The current L1 lock is a mutex, so this does not establish equivalence for eventfd's kernel-side atomic signal path.
> - Raw host evidence: `results/w-blocking-20261001/combined/` has pinned `fs/eventfd.c` IR, package report, BPF ELF, commands, compiler identity, and logs. Both retained read/write sites call the lowered import; `do_wait_intr_irq` and the wait-entry list code are absent from those functions. The L1 services object built in `.build/kernel-x86_64/`.
> - Oracle harness: `eventfd-oracle.c` exercises a live routed blocking eventfd with a waiting reader, write wake, and `SIGUSR1` interruption; it measures reader thread CPU time and checks route Linux-entry counts. `run-eventfd-kvm.sh` runs it in a four-vCPU guest. Raw Linux smoke: `results/w-blocking-20261001/eventfd-linux-oracle-final/guest.log` (0 ms CPU in each 250 ms window, read value 7, signal `EINTR`, three Linux entries). Raw negative component-mode run: `results/w-blocking-20261001/eventfd-no-provider-final/guest.log` (three Linux fallback entries, correctly fails). A provider must be published for handle `0xefd01`, role 1, before the component-mode route switch.
> - Component KVM oracle: pending. Z has begun handle to arena offset and field import lowering, but its full eventfd ELF stops at libbpf `OPEN_FAIL -95` on `.spinlock.text` before verifier (`results/z-eventfd-full-open-20261001/guest.log`). Wake/lock lowering, migration, and a runnable provider package are still missing. No component blocking-read or signal execution is claimed. Arena compat would provide isolation, not verification.
> - Next: after Z publishes an eventfd provider for the route handle and role, run `run-eventfd-kvm.sh` in `component` mode and retain raw guest output here.

Recorded command/input/tool observations:

- `z-eventfd-full-open-20261001/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026

Observed results (source statements, including failed attempts):

- `z-eventfd-full-open-20261001/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `z-eventfd-full-open-20261001/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `z-eventfd-full-open-20261001/guest.log`: OPEN_FAIL -95
- `z-eventfd-full-open-20261001/qemu-exit-code.txt`: 1
- `z-eventfd-full-open-20261001/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `z-eventfd-full-open-20261001/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1

The extract contains 5 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 15 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [z-eventfd-full-open-20261001.tar.gz.key-001.csv](z-eventfd-full-open-20261001.tar.gz.key-001.csv).
