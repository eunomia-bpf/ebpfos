# proto-migration-access-count-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-migration-access-count-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/migration-access-count/README.md](../../../experiments/proto/archive/runtime/migration-access-count/README.md):

> Analysis, summary, cases,
> states, actor reports, admission,
> attempts, maps, layouts and
> extended migration lesson.
> Compressed raw remains in `results/proto-migration-access-count-20261011-01/`.

Recorded command/input/tool observations:

- `proto-migration-access-count-20261011-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-migration-access-count-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-migration-access-count-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-migration-access-count-20261011-01/publication-expected.json.gz`: experiments/proto/archive/runtime/migration-access-count/analysis.md=# One release erased another writer's reservation  [Active-access migration](../migration-active-access/README.md) and [access retries](../migration-access-retry/README.md) measured one accessor. This next question measures two successful overlapping reservations and the release boundary between their field updates. The held writer already owns access and has selected the original field; no reservation retry is involved.  `results/proto-migration-access-count-20261011-01/` is the only execution attempt. Builds and separate native/JIT KVM guests succeed first time. [Attempts](attem
- `proto-migration-access-count-20261011-01/publication-expected.json.gz`: experiments/proto/archive/runtime/migration-access-count/control.cpp=// SPDX-License-Identifier: GPL-2.0-only #include <bpf/libbpf.h> #include <bpf/bpf.h> #include <bpf/btf.h> #include <sys/ioctl.h> #include <sched.h> #include <fcntl.h> #include <unistd.h> #include <cstdio> #include <cstring> #include <fstream> #include <vector> #include <string> #include <thread> #include <chrono> #include <atomic> #include <cerrno> #include "abi.h"  extern "C" __u64 native_step(shared_state *, hold_control *, observations *, unsigned, __u64, __u64); static std::ofstream layouts; static bool layout(bpf_object *o,const std::string &name) {  auto *b=bpf_object__btf(
- `proto-migration-access-count-20261011-01/prepublication-status.log.gz`: M tools/eval/whole_image/test_preparation_results.py
- `proto-migration-access-count-20261011-01/prepublication-status.log.gz`: ?? tools/componentizer/idioms/finite_symbol_results.h
- `proto-migration-access-count-20261011-01/prepublication-status.log.gz`: ?? tools/componentizer/idioms/test_finite_symbol_results.cpp
- `proto-migration-access-count-20261011-01/native/kernel.log.gz`: [    1.312341] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-migration-access-count-20261011-01/native/kernel.log.gz`: [    1.324745] busybox (69) used greatest stack depth: 13512 bytes left
- `proto-migration-access-count-20261011-01/native/reports.csv.gz`: numeric.release_calls.count=128

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 451 regular files and read 299 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-migration-access-count-20261011-01/publication-bases.json.gz: scalar bases.docs/implementation.md too large for a key-data record
- proto-migration-access-count-20261011-01/publication-bases.json.gz: scalar oldrow too large for a key-data record
- proto-migration-access-count-20261011-01/publication-bases.json.gz: scalar newrow too large for a key-data record
- proto-migration-access-count-20261011-01/compiled/base-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-count-20261011-01/compiled/base-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-count-20261011-01/compiled/base-1-9-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-count-20261011-01/compiled/base-2-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-migration-access-count-20261011-01/compiled/base-3-7-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

137 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-migration-access-count-20261011-01.tar.gz.001.csv](proto-migration-access-count-20261011-01.tar.gz.001.csv), [proto-migration-access-count-20261011-01.tar.gz.002.csv](proto-migration-access-count-20261011-01.tar.gz.002.csv).
