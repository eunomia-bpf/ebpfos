# u-cpu-producer-writers-20261011.tar.gz

Recorded 2026-10-10 from `results/u-cpu-producer-writers-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-producer-writers-20261011.md](../../archive/experiments/u-imports/percpu-producer-writers-20261011.md):

> Raw `results/u-cpu-producer-writers-20261011/` retains all commands, the exact
> query source, canonical identities, original kernel source and complete query.
> The first host build omitted `Module.h` (retained reproducer rejects); the
> corrected build passed. An uncached printing attempt was explicitly stopped
> at **279.930 seconds**, exit -15, with only 8,192 partial bytes. Sharing LLVM's
> slot tracker completed the unchanged storage query in **43.499 seconds**, exit
> 0. These diagnostic stop/completion times are not a performance comparison.
> The first CSV publisher also rejected a Python reserved keyword before writing
> its extract; that source/error is retained. Compressed raw is retained; zero
> canonical IR/BTF/images were copied.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-producer-writers-20261011/initial-reproducer-build.log.gz`: .build/u-cpu-writers/initial.cpp:46:26: error: member access into incomplete type 'llvm::Module'
- `u-cpu-producer-writers-20261011/initial-reproducer-build.log.gz`: /usr/bin/../lib/gcc/x86_64-linux-gnu/13/../../../../include/c++/13/bits/unique_ptr.h:97:16: error: invalid application of 'sizeof' to an incomplete type 'llvm::Module'
- `u-cpu-producer-writers-20261011/slow-query-observation.json.gz`: elapsed_seconds=279.929999999702
- `u-cpu-producer-writers-20261011/slow-query-observation.json.gz`: status=Name:	audit Umask:	0022 State:	R (running) Tgid:	935079 Ngid:	0 Pid:	935079 PPid:	935078 TracerPid:	0 Uid:	0	0	0	0 Gid:	0	0	0	0 FDSize:	64 Groups:	0  NStgid:	935079 NSpid:	935079 NSpgid:	935077 NSsid:	935077 Kthread:	0 VmPeak:	 1499940 kB VmSize:	 1227868 kB VmLck:	       0 kB VmPin:	       0 kB VmHWM:	 1370360 kB VmRSS:	 1110064 kB RssAnon:	 1068148 kB RssFile:	   41916 kB RssShmem:	       0 kB VmData:	 1066020 kB VmStk:	     132 kB VmExe:	       8 kB VmLib:	  122584 kB VmPTE:	    2332 kB VmSwap:	       0 kB HugetlbPages:	       0 kB CoreDumping:	0 THP_enabled:	1 untag_mask:	0xffffffffffffffff Threads:	1 SigQ:	2/128220 SigPn
- `u-cpu-producer-writers-20261011/slow-query-observation.json.gz`: reason=stop repeated uncached Value::print module metadata numbering; no verdict
- `u-cpu-producer-writers-20261011/initial-reproducer-build.log.gz`: 42 |   auto module = parseIRFile(argv[1], error, context);
- `u-cpu-producer-writers-20261011/initial-publication.log.gz`: SyntaxError: invalid syntax
- `u-cpu-producer-writers-20261011/audit.json.gz`: elapsed_seconds=43.49929586891085

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 19 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-cpu-producer-writers-20261011/slow-audit.csv.gz: some rows disagree with the table header; the CSV records the extent

CSV extracts: [u-cpu-producer-writers-20261011.tar.gz.001.csv](u-cpu-producer-writers-20261011.tar.gz.001.csv).
