# r-pointer-identity-20261003.tar.gz

Recorded 2026-10-10 from `results/r-pointer-identity-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-identity.md](../../../docs/history/runtime-before-end-state/composed-identity.md):

> Creating a fresh character-device inode caused one live `exact_match` call.
> In a real four-vCPU, 3-GiB KVM guest, the single-provider run admitted and
> executed it once with zero fallbacks and identical native/compiled output.
> The combined run admitted **13/13**, exercised **12**, and recorded **1,167
> compiled calls**, zero native fallbacks, no trace overruns/drops, and exact
> BusyBox output equality (`first_divergence=-1`): `EBPFOS` and
> `hello from the initramfs`. Raw logs:
> `results/r-pointer-identity-20261003/{fresh-char,thirteen}/console.log`.
> Matching image SHA-256:
> `a050e41f3d97e0215ff077a48540cdcca41075d109a26cde4052b5ef625f512f`.
> Compiler: Ubuntu Clang/LLVM 18.1.3; kernel stock verifier, no limit change.

Recorded command/input/tool observations:

- `r-pointer-identity-20261003/thirteen/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #20 SMP PREEMPT Sat Oct  3 21:12:36 UTC 2026
- `r-pointer-identity-20261003/ignored-pointer/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #20 SMP PREEMPT Sat Oct  3 21:12:36 UTC 2026
- `r-pointer-identity-20261003/one/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #19 SMP PREEMPT Sat Oct  3 21:10:22 UTC 2026

Observed results (source statements, including failed attempts):

- `r-pointer-identity-20261003/thirteen/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-pointer-identity-20261003/thirteen/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-pointer-identity-20261003/thirteen/console.log`: libbpf: BTF loading error: -22
- `r-pointer-identity-20261003/fresh-char/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-pointer-identity-20261003/fresh-char/console.log`: COMPOSED_RESULT selected=1 substituted=1 exercised=1 compiled_calls=1 trace_calls=70129 native_trace_calls=71283 share=0.000014 first_divergence=-1
- `r-pointer-identity-20261003/fresh-char/guest-result.txt`: done_second=5

The extract contains 82 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-pointer-identity-20261003.tar.gz.001.csv](r-pointer-identity-20261003.tar.gz.001.csv).
