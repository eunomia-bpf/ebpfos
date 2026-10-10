# r-composed-unused-pointer-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-composed-unused-pointer-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-unused-pointer.md](../../../docs/history/runtime-before-end-state/composed-unused-pointer.md):

> The matching-image `sigaction_compat_abi` LTO definition uses neither pointer argument; the native image's symbol is also the weak implementation. Its earlier 11-provider KVM run admitted the BPF object but fell back to native on all 13 calls because the wrapper required nonnull pointers. A source-extracted replacement was rebuilt with the generic rule, then loaded alongside the four saved scalar providers in a real four-vCPU, 3-GiB KVM guest. All five providers passed the stock verifier and were enabled. Native and substituted BusyBox output was identical (`EBPFOS`, `hello from the initramfs`); `first_divergence=-1`, with zero trace overruns or dropped events. Image SHA-256: `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`; rebuilt object SHA-256: `7fd691992fd98f38d06bfa5b5ca3ed3d30ce680eb04a69dbf9efa1d6ec355bab`. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/console.log`.

Recorded command/input/tool observations:

- `r-composed-unused-pointer-20261003/five/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026

Observed results (source statements, including failed attempts):

- `r-composed-unused-pointer-20261003/five/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-composed-unused-pointer-20261003/five/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-composed-unused-pointer-20261003/five/console.log`: COMPOSED_RESULT selected=5 substituted=4 exercised=3 compiled_calls=169 trace_calls=39325 native_trace_calls=42594 share=0.004298 first_divergence=-1
- `r-composed-unused-pointer-20261003/five/console.log`: COMPOSED_FAIL divergence, incomplete admission, or no compiled calls
- `r-composed-unused-pointer-20261003/five/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `r-composed-unused-pointer-20261003/five/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `r-composed-unused-pointer-20261003/five/console.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: COMPOSED_RESULT selected=5 substituted=5 exercised=4 compiled_calls=204 trace_calls=40374 native_trace_calls=39021 share=0.005053 first_divergence=-1
- `r-composed-unused-pointer-20261003/five-gpl/guest-result.txt`: done_second=6

The extract contains 28 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-composed-unused-pointer-20261003.tar.gz.key-001.csv](r-composed-unused-pointer-20261003.tar.gz.key-001.csv).
