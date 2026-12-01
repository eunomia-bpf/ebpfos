# e1-canonical-frame-stock-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-canonical-frame-stock-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 6,705,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The effects-mode read/write entries now use the canonical 304-byte
> `ebpfos_component_call_frame` layout: they validate the method and lengths,
> read the requested byte count from the eight-byte input, translate the route's
> nonblocking flag, and return the operation status plus an eight-byte moved
> count. Static size/offset assertions match the native ABI. These entries
> still construct fresh synthetic pipe state on every call, so the change is
> ABI wiring rather than a semantic pipe implementation. Both effects-mode
> objects compile (`results/e1-canonical-frame-20261001/`), and the four
> diagnostic baseline objects still load on stock 7.1.8 in KVM
> (`results/e1-canonical-frame-stock-20261001/guest.log`).

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/STATUS.md):

> - Upstream Linux 7.1.8 from kernel.org; its `fs/pipe.c` is byte identical to pinned `kernel/fs/pipe.c`.
> - Real 4-vCPU, 3072 MiB KVM final load: `results/e1-phase2-final2-20261001/guest.log`. All four reduced pipe bodies load on the stock verifier: poll 122, release 264, read 584, write 4159 processed insns.
> - Read object: 64 B largest frame, four BPF call frames, 112 B largest summed frames. Write: 88 B, two frames, 88 B. These stack figures are compiled-object estimates; raw disassembly is alongside the guest log.
> - Real arena alloc/free and anonymous page release load. Twelve of 18 operation kinds remain diagnostic stubs. Arena refcount decrement requires a real component lock.
> - Service probes: `results/e1-phase2-service-probes2-20261001/guest.log` (stack user-copy and map-value lock pass; arena user-copy, user-write, arena lock, and socket signal fail). Syscall write also rejected `bpf_send_signal`.
> - Blocker sequence: arena pointer cast → `arg:arena` tags → read 8193-jump complexity / write global arena return. Source outlining and a static helper resolved the last two.
> - Verdict: this regex-based feasibility harness is not the componentizer or a semantic pipe implementation. Arena-SFI is isolation, not verification. Stock BPF admits reduced control flow; full compat needs typed L1 effects for lock/wait, copy, wake/poll/fasync, signal, and lifecycle accounting.
> - Phase 3: 13 generic L1 effect kfuncs and native scope API in `kernel/kernel/ebpfos/services.c`; base implementation 529 C lines plus 28 header lines, non-KUnit `.text` 3,998 B. Contract in `SERVICES.md`.
> - Kernel `7cdde962e` publishes `ebpfos_effect_kfunc_allowed(u32)` in `include/linux/ebpfos_services.h`; R's `e5f1ed9f6` provider rule uses it. Membership KUnit passed in KVM.
> - Effects-mode read/write entries now match the canonical 304-byte call frame and compile; four baseline loads still pass in stock KVM: `results/e1-canonical-frame-stock-20261001/guest.log`.
> - Admitted-load KVM: `results/e1-admitted-l1-20261001/guest.log`; policy and 2/2 service KUnit pass, four objects fail `-EINVAL` before verifier logging due to L1's BTF metadata precheck.
> - Kernel `4943fb9f8` permits ordinary component BTF and upstream program-type kfuncs. KVM retest `results/e1-admission-fix-kvm-20261001/guest.log` reaches verifier, then all four reject the arena map at 0 processed insns: L1 requires one frozen ordinary ARRAY map.
> - Combined single-handle read/write entry uses a fixed first arena page for persistent state; a precreated arena FD avoids libbpf's automatic user mmap. Real KVM load passes: `results/e1-lease-20261001/persistent-final-load/guest.log` (5,706 processed insns; mmap after lease denied `EBUSY`).
> - Real KVM service KUnit: `results/e1-services-kvm-20261001/kunit-guest/guest.log`, 2 pass/0 fail. E1 effects-mode objects compile but ordinary BPF loading is correctly denied by component admission filter.
> - Kernel `80a2c5e38` replaces state hashing and frozen ARRAY admission with an exclusive map lease, pushed and pinned by parent `b485376`. `make kvm-test` passes 4/4 in real KVM: `results/e1-lease-20261001/kvm-test-20261001T101643Z/`.
> - KVM routed execution passes: `results/e1-lease-20261001/execute-count-fix/guest.log` seals and publishes the arena provider, routes both pipe fds, writes 5 bytes and reads identical `hello`. The earlier `EPROTO` came from a synthetic iterator count bug, now fixed.
> - E1 routed adapter passes D's 100-operation Linux-vs-compat trace with both sides in the same KVM guest: `results/e1-lease-20261001/diff-100-guest/guest.log` (`E1_LINUX_RC=0`, `E1_DIFF_RC=0`), including read/write/poll/release and operations after close. A focused writer-close, readiness and EOF trace also passes: `results/e1-lease-20261001/diff-edge-guest/guest.log`.
> - Final extended smoke passes: `results/e1-lease-20261001/smoke-extended/guest.log`. Earlier native-poll divergence is preserved at `results/e1-lease-20261001/diff-short2/guest.log`.
> - Outcome: stock verifier adm [context excerpt ends]

Recorded command/input/tool observations:

- `e1-canonical-frame-stock-20261001/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `e1-canonical-frame-stock-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-canonical-frame-stock-20261001/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `e1-canonical-frame-stock-20261001/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `e1-canonical-frame-stock-20261001/qemu-exit-code.txt`: 1
- `e1-canonical-frame-stock-20261001/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `e1-canonical-frame-stock-20261001/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `e1-canonical-frame-stock-20261001/guest.log`: processed 122 insns (limit 1000000) max_states_per_insn 0 total_states 9 peak_states 9 mark_read 0
- `e1-canonical-frame-stock-20261001/guest.log`: processed 264 insns (limit 1000000) max_states_per_insn 2 total_states 26 peak_states 32 mark_read 0
- `e1-canonical-frame-stock-20261001/guest.log`: PROGRAM e1_pipe_release PASS fd=5
- `e1-canonical-frame-stock-20261001/guest.log`: processed 585 insns (limit 1000000) max_states_per_insn 3 total_states 48 peak_states 48 mark_read 0
- `e1-canonical-frame-stock-20261001/guest.log`: PROGRAM e1_pipe_read PASS fd=5
- `e1-canonical-frame-stock-20261001/guest.log`: processed 4161 insns (limit 1000000) max_states_per_insn 9 total_states 198 peak_states 224 mark_read 0
- `e1-canonical-frame-stock-20261001/guest.log`: PROGRAM e1_pipe_write PASS fd=5

The extract contains 25 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 38 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-canonical-frame-stock-20261001.tar.gz.key-001.csv](e1-canonical-frame-stock-20261001.tar.gz.key-001.csv).
