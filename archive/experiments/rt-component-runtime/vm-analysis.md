# First BusyBox-path runtime component: mapping accounting

RT now loads and links two compiled copies of the original Linux
`vm_stat_account`, then publishes their entry bindings through the existing
compiled execution and drain protocol. BusyBox generates the workload in
separate native and eBPF KVM guests. All **288 source calls, eight publications
and 176 complete observations match**, with zero final errors. This tests
private `mm_struct` objects; live BusyBox syscall routing is still native.

The [selection CSV](vm-selection.csv) comes from WK's completed
`wk-20261012T115821Z` per-function table and the preserved BusyBox execution set.
The original function is compiled, own-body admitted and closure-complete.
The historical BusyBox trace contains 73 calls among 1,031 named functions.
It owns updates to `mm_struct.total_vm`, `exec_vm`, `stack_vm` and `data_vm`.
Exec, brk, mmap and unmapping are real Linux callers; the selected body has
no source callees, pointer stores, timer/work registrations or sleeping.
That makes it a useful first BusyBox-path state component after min/max.
The last completed table had no current-stage native lowering; its counts
are not a result for the expanded declared-native population.

The maintainer's [native-set and assembly-stage decisions](../../docs/native-set.md)
apply. This work adds no KOperation, native registration or kernel change.
The pre-existing documents keep their wording. WK alone owns the full batch;
RT reads the saved table and extracts only the selected original IR with the
lazy C++ component selector. Canonical IR, BTF and images are read in place.

Raw evidence is `results/rt-busybox-vm-20261012-01/` through `-06/`; the final
run is `-06/`. Sources, preprocessed kernel declarations, compiler records,
IR, objects, BTF contracts, disassembly, serial streams, guest output,
verifier logs and work directories are retained compressed. Both guests use
four vCPUs, 1 GiB, KVM and the in-place L1 image
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Linux is 7.1.8 and LLVM is 18.1.3. The captured compiler pipeline uses seven
stages and 23 plugins. Version two additionally uses ordinary LLVM O3
optimization; neither source body is edited. The objects stay resident.

The new product C++ tool `compiled_imports.cpp` prepares separately compiled
imports whose physical BPF declaration differs from their logical Linux
prototype. The accounting body uses a checked 1,216-byte memory argument.
The caller originally retained the complete source record declaration, so
the typed ELF linker correctly refused it. The tool first checks source
types, field layouts, signedness, pointer annotations, complete argument
records, physical register ABI and target layout. Only then does it describe
the import with the actual provider's physical prototype and ELF symbol.
It leaves kernel `.ksyms` imports unchanged. No instructions, values or
call targets change; LLVM's instruction comparison passes. The ordinary ELF
linker still checks the resulting BTF contracts. This packages existing
compiler output; it grants no pointer lifetime or verifier permission.

The [compiler-control CSV](vm-import-controls.csv) records matching import
preparation and rejection of reordered members, signedness, register width,
incomplete records and duplicate providers. The kernel-import control stays
unchanged. These seven controls are host diagnostics, using the final
compiler tool; they claim no additional kernel admission. The real KVM
worker and manager admit at 6,244 and 906 processed instructions respectively,
with the unchanged one-million-instruction limit. The source body and runtime
functions remain independently checked globals or compiler-private helpers.

BusyBox runs 128 `dd`, `cp`, `cmp`, byte-count and removal cycles. File sizes
produce positive page counts, and its shell emits four mapping-flag classes.
The controller submits these to the compiled entry; each source segment
accounts pages and then removes them. Three full, private source-layout
objects preserve state between calls. After every 16 requests, two workers
park after their first real accounting call, retaining nonzero exec/stack
counts and their original compiled caller frames. Publication while held
refuses; the closed entry denies a later request without source execution.
A retained busy scan still refuses after completion. A fresh complete scan
allows publication after both source segments return. Each completed segment
has one version for both calls, and post-drain state is preserved.

[Results](vm-results.csv), [all observations](vm-observations.csv) and
[timings](vm-timings.csv) retain the separate guests. Release-to-publication
medians are 65,246.5 ns native and 63,367 ns eBPF across eight trials.
These intervals include releasing/joining workers, test-run calls, fresh
inspection and publication; they are not general switch latency or an
ordinary-call overhead measurement. Original accounting calls contain no
runtime lookup or counter; the diagnostic entries and observation code do.

A one-function ftrace filter observes **6,538 native `vm_stat_account` calls**
during each guest's actual BusyBox file workload, before the private component
driver starts. This confirms the selected function is on the current workload
path. It also makes the limit explicit: those live calls remain native.
One BusyBox-path source function is runtime-tested; **zero live kernel
functions are replaced**, so no gain toward the 80% routing target is claimed.
The 1,031-name set is from another historical image, not a complete census of
this workload. Full kernel entry integration, execution/reference discovery,
instruction rebinding and executable retirement remain open.

[Attempt CSV](vm-attempts.csv) retains the failures and repairs:

- `01`: only source selection and a kernel-header diagnostic; no guest.
- `02`: the physical prototype refuses typed ELF linking. The import tool's
  first build also exposes a missing direct Dwarf include. Its strict source
  check then catches omitted pointer tags and signed `char` in the fixture.
  Including kernel config before compiler types and using Linux's unsigned
  `char` convention preserves the actual source contract.
- `03`: source matching and instruction comparison pass, but copying the
  compiler's encoded debug name produces a nonexistent external BTF symbol.
  Using the actual ELF symbol for the imported BTF name repairs it.
- `04`: native completes 288 calls; the compiled worker rejects an unbounded
  slot reload after `bpf_loop`. Explicit callback and post-callback bounds in
  the test protocol repair its context contract. No Linux source guard is added.
- `05`: both guests complete all calls and all 176 logged states match, but
  the compiled controller reports two earlier checks against a map copy that
  spans active writes. Readiness is a notification, not a stable state copy.
  The corrected controller takes a new copy after both workers are parked.
  Native polling uses an atomic readiness load.
- `06`: separate native/eBPF execution, states, source multiplicity, busy/late
  refusals and all eight publications pass. Both targeted workload traces
  show the selected original function; general live routing remains open.
