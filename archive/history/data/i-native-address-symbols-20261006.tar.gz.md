# i-native-address-symbols-20261006.tar.gz

Recorded 2026-10-10 from `results/i-native-address-symbols-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 970,752 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Real four-vCPU/2-GiB KVM on the matching existing test-enabled b809 image:
> bound value loads and executes (status zero /retval zero); raw byte load is
> rejected by stock verification with **R1 invalid mem access 'scalar'**, -13.
> QEMU and fixture exit zero. Shared KVM lock held. The fixture proves no new
> memory authority is granted by address binding; it is not a BusyBox count.
> Raw source, compiler commands, both exact fixture objects and guest console
> are hash-verified in `results/i-native-address-symbols-20261006.tar.gz`
> (39 files /967,466 compressed bytes); IR/images stay outside results.
> No kernel, verifier or limit changes; product-path Python/regex added zero.

Recorded command/input/tool observations:

- `i-native-address-symbols-20261006/fixture/kvm/console.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `i-native-address-symbols-20261006/build-shared.log`: clang++: error: linker command failed with exit code 1 (use -v to see invocation)
- `i-native-address-symbols-20261006/build.log`: /usr/bin/ld: failed to set dynamic section sizes: bad value
- `i-native-address-symbols-20261006/build.log`: clang++: error: linker command failed with exit code 1 (use -v to see invocation)
- `i-native-address-symbols-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `i-native-address-symbols-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2
- `i-native-address-symbols-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 40 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-native-address-symbols-20261006/fixtures/host/symbols.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-native-address-symbols-20261006/fixtures/symbols.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-native-address-symbols-20261006.tar.gz.001.csv](i-native-address-symbols-20261006.tar.gz.001.csv).
