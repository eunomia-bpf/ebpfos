# m2-u-lease-pinned-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-u-lease-pinned-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 758,972,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `099e8409` arena-lease loader landing, paired on the original pinned image with frozen libbpf archives SHA-256 `826161aa...` and `a4b7a539...`: **869/1031 compiled** in both, stock admitted **189 → 204** (**+0/+15**, 15 gains, zero losses). First terminal barriers in the candidate guest: static map linkage 120, missing extern BTF 109, invalid map FD 108, denied native kfunc 106, bad data relocation 59, scalar dereference 48, invalid BPF form 26, read-only access 17, unsupported ABI 17, loader diagnostic 13, other libbpf open 10, bounds/loop 9, pointer-integer operation 6, interleaved verifier 4, map pointer arithmetic 4, per-CPU provenance 4, unknown effect pointer 3, typed container offset 2; map ownership **25 → 0**, native-import-denied cases **106 → 106**. Cut hubs, x86 opcode/section split; raw `results/m2-u-lease-pinned-20261004/` (nine four-vCPU guests per arm). The separate current libbpf archive `cc0b1e61...` admits 219 on the same image, but it is not one arm of this frozen pair. Composed movement unmeasured; latest separate pinned-image route remains 25 substituted, 22 exercised, 493 compiled calls with identical output. Arena compat isolates; it does not verify.
> - `317f586783a9` (per-function cut, pass `b691a79765ff`, driver `unrecorded`, preflight off, sections on, guest features `b10f15f42304`): compiled **882/1031**, stock verified **159/1031** (ordinary 882/159; dead-entry retry +0/+0); vs prior +1 compiled / +13 verified; first failures: verifier_pointer_type=420, verifier_invalid_access=80, libbpf_open [context excerpt ends]

Recorded command/input/tool observations:

- `m2-u-lease-pinned-20261004/candidate/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-lease-pinned-20261004/candidate/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-lease-pinned-20261004/candidate/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-u-lease-pinned-20261004/candidate/guest-6/guest.log`: OPEN_FAIL -95
- `m2-u-lease-pinned-20261004/candidate/guest-6/guest.log`: libbpf: object '13030__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m2-u-lease-pinned-20261004/control-driver.log`: guest=0 loaded=100 verified=22
- `m2-u-lease-pinned-20261004/control-driver.log`: guest=1 loaded=100 verified=47
- `m2-u-lease-pinned-20261004/control-driver.log`: guest=2 loaded=100 verified=62
- `m2-u-lease-pinned-20261004.tar.gz:artifact-counts`: regular_files=2104
- `m2-u-lease-pinned-20261004.tar.gz:artifact-counts`: member_bytes=1366005648
- `m2-u-lease-pinned-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1738

The extract contains 29,219 observation/field/table rows from 23 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,104 regular files and read 115 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-u-lease-pinned-20261004.tar.gz.001.csv](m2-u-lease-pinned-20261004.tar.gz.001.csv), [m2-u-lease-pinned-20261004.tar.gz.002.csv](m2-u-lease-pinned-20261004.tar.gz.002.csv), [m2-u-lease-pinned-20261004.tar.gz.003.csv](m2-u-lease-pinned-20261004.tar.gz.003.csv), [m2-u-lease-pinned-20261004.tar.gz.004.csv](m2-u-lease-pinned-20261004.tar.gz.004.csv).
