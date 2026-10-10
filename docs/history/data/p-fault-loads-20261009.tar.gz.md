# p-fault-loads-20261009.tar.gz

Recorded 2026-10-10 from `results/p-fault-loads-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 17,211,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> All 120 file rows now have 31 lifted, 47 C-body alias obligations and 42
> unavailable; `csum_partial_copy_generic` is newly lifted, with no losses.
> Full-image admission is pending; no closure gain is claimed.
> Raw compiler replay, KVM logs and prior failures:
> `results/p-fault-loads-20261009.tar.gz`.

Recorded command/input/tool observations:

- `p-fault-loads-20261009/family-aligned-debug/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #22 SMP PREEMPT Fri Oct  9 15:48:54 UTC 2026
- `p-fault-loads-20261009/family-final/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #22 SMP PREEMPT Fri Oct  9 15:48:54 UTC 2026
- `p-fault-loads-20261009/family-final/native-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #23 SMP PREEMPT Fri Oct  9 16:40:33 UTC 2026

Observed results (source statements, including failed attempts):

- `p-fault-loads-20261009/compiler/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `p-fault-loads-20261009/compiler/plan/README.md`: were tried in KVM. None reached the verifier or a takeover: 23 fail external
- `p-fault-loads-20261009/compiler/idioms/README.md`: Aggregate result-buffer checks retain their stricter structural agreement.
- `p-fault-loads-20261009/compiler/idioms/README.md`: on both sides. The fetching exchange remains even if its result dies;
- `p-fault-loads-20261009/compiler/idioms/README.md`: `test_hardware_fences.py --plugin PASS.so --out RESULTS` checks 200,000 host
- `p-fault-loads-20261009/run-final.log`: gzip.BadGzipFile: CRC check failed
- `p-fault-loads-20261009/run-o0.log`: FileNotFoundError: [Errno 2] No such file or directory: '.build/p-fault-loads/family-typed/closure-o0.o'
- `p-fault-loads-20261009/run-o1.log`: RuntimeError: eBPF load or execution failed: bpf

The extract contains 2,871 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 674 regular files and read 174 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-fault-loads-20261009.tar.gz.001.csv](p-fault-loads-20261009.tar.gz.001.csv).
