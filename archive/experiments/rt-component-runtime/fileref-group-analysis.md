# File lifetime component: checked C binding and whole-call switching

The next component groups Linux `init_file`, `__file_ref_put` and its closed
`__file_ref_put_badval` helper. Separate native and compiled four-vCPU KVM guests
alongside BusyBox each complete 144 requests, 432 direct original calls, eight
held-call switches, eight partial-publication rollbacks and 49 expected refusals,
with zero failures. All 24 extracted comparisons pass. This is execution over
private owned state; **live Linux routes replaced remain zero**.

## Why this group

The completed WK open-boundary measurement `20261014T112157Z` admits both roots
with closure: `init_file` (ID12871, 34 source instructions) and `__file_ref_put`
(ID13553, 14). The repair helper has ten instructions and is an auxiliary,
not another original BusyBox function. The group owns file initialization,
credential reference changes and file reference retirement/repair. It has real
open/close callers, a small state graph, no native function imports and no
mutable source globals. BusyBox's native kernel trace records 1,066/1,149
`__file_ref_put` events in the two final guests. Those events establish workload
reach, not redirection of those calls into the compiled fixture.

The selected compiled source comes from WK's completed preparation for
`20261014T125904Z`; native bodies come from the canonical linked IR, read in
place. Both selected inputs are retained byte-for-byte. Reference verdicts and
new source preparation are different cohorts, so this supplies no causal WK
admission delta. An earlier VMA access selection retained current-task/PKRU
context dependencies and was deferred rather than replaced with constants.
The selected inputs, root hashes and attempts are in the adjacent CSVs.

## Product changes and observed failures

LLVM specialized `init_file` to physical `void` after erasing its unused integer
result, while its logical debug prototype still says `int` and carries
`DW_CC_nocall`. The C++ export tool now describes its explicit public C wrapper
with the default C debug convention, retaining all argument/result source types
and the original internal body. Other machine calling conventions still refuse.

The C++ compiled-import binder accepts that integer-to-void physical difference
only when every use is a direct call that discards the result. It retains exact
logical prototype, complete argument records, machine argument attributes,
calling convention and address-space comparisons. Address escapes, used results,
must-tail calls and other return conversions refuse. It rebuilds the call with
no result; it never fabricates the erased integer. Nine host controls include
six invalid refusals, two valid discarded-result cases that the old tool rejects,
and a matching Boolean-return control. The existing export regression retains
unchanged Fast bodies and 33 matching native host entries; another convention
refuses. Host controls are diagnostics, not KVM evidence.

Two fixture-authoring errors stop before execution: an extra `#endif`, then a
runner argument accidentally passing a Python test to the C layout linker.
After correcting that command, the second attempt resumes its unchanged objects
and reaches a real guest load failure: `kernel btf_id 33059 is not a function`,
zero processed instructions, no component requests. The runner had resolved an
existing atomic KOperation from canonical BTF. That same operation is31667 in
the execution image;33059 there is a declaration tag. The final runner supplies
the actual execution-image BTF to the existing binder and recompiles from source.
No bytecode operands are patched, no new KOperation/native binding is added,
and no verifier rule or budget changes. The three-row binding CSV retains both
domains and the rejected number's actual meaning.

## Execution and state

One BPF object contains the three originals as subprograms and the typed test
entry. Version2 is separately compiled after O3 optimization of the same selected
source. Both load with equal symbol, prototype, type-version and mutable-section
contracts. The C runtime owns load, selection, admission closure, holder scanning,
registration publication, rollback and descriptor release. C++ transports libbpf
objects and test requests. The runtime itself executes as verified eBPF in the
compiled guest; the native oracle runs the C protocol and original selected
native Linux bodies in a separate guest. Neither is a native coexistence runtime.

The owned576-byte record contains a168-byte file, two136-byte credentials,
a root pointer, observation state and padding. Each request calls the original
initializer once and reference retirement twice. The fixture supplies the
post-decrement states accepted by Linux's original reference-count helper;
it does not decrement or free a real Linux file. Thirty-two flag patterns,
five credential cases including NULL and eight count cases cover successful
retirement, failed compare-exchanges, saturation and dead-zone repair. The
independent report reconstructs every normalized owned byte after all144
requests and all34 ownership observations, including held partial progress.
Both guests make93 count repairs. Credential usage/non-RCU state, mode/flags,
pointer identity, both retirement results, untouched bytes and padding agree.
The initializer result is never consumed or reported as recovered.

Eight actual requests are held after the old initializer and before the two
old retirement calls. A holder blocks drain, publication, release and new
admission. After the real return, a deliberately stale second registration
forces publication to undo its first applied registration. The post-drain
file/credential state and old binding survive. A retry publishes the replacement,
the next request reaches it, and the old descriptor closes only after drain.
These are two runtime entry registrations; the originals do not register
callbacks, timers or work. This does not claim source registration-idiom coverage.
Both mutable maps retain their IDs through nine loads. Source bodies contain
no switching lookup/counter; executable inspection finds direct subprogram
calls, the existing atomic operation and the bounded diagnostic hold helper.

Both component versions independently check the two original roots, at670
processed instructions,382 translated slots, nine function records and1,932 JIT
bytes. The unchanged C manager verifies at4,990 processed instructions. The
limit remains1,000,000. The image is Linux7.1.8 #6, Clang/LLD18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
with the existing generic typed-store/global-argument checking extensions;
it is not an unmodified upstream verifier. Compiler plugins are restored from
`rt-dentry-selection-20261014-01`, runtime plugins from
`rt-vm-registered-direct-20261013-02`; exact identities/recipes stay compressed
in the raw and summarized in the context CSV.

## Timings and regression

| Transport, microseconds | Native median | Compiled median | Compiled range |
|---|---:|---:|---:|
| Prepare replacement |23680.109|28145.812|19973.015–32160.710|
| Publish |1.466|6.786|6.421–95.012|
| Close old descriptor |87.009|101.796|85.312–294.566|
| Admission closed to publication |207.592|338.124|284.776–449.060|
| Ordinary three-call request |1.231|2.996|1.070–92.490|

There are eight switching samples and128 ordinary samples per guest. The closed
interval includes held-call release, drain, rollback and retry. These are guest
controller timings including BPF test-run transport and clock/scheduling
variation; they neither isolate an ordinary-call switching cost nor establish
zero overhead or a Linux speedup. Descriptor closure is not proof that every
possible physical code/address reference was reclaimed.

A fresh separate native/compiled page-protection regression retains all five
complete histories in each guest and identical executable sections for both
components and the manager. Its144 requests,432 direct calls, eight switches,
eight rollbacks and49 expected refusals still pass. The new group's manager
also retains the preceding executable sections.

## Retained evidence and reproduction

Raw, compressed and untracked:

- `results/rt-access-selection-20261014-01/`: deferred VMA access selection;
  source context/global dependencies, no guest.
- `results/rt-fileref-selection-20261014-01/`: premature assembly-stage input;
  file-assembly header refusal, no guest.
- `results/rt-fileref-selection-20261014-02/`: completed preparation selection,
  canonical native selection, exact source headers and original old ABI tools.
- `results/rt-fileref-group-20261014-01/`: extra-endif host failure, no guest.
- `results/rt-fileref-group-20261014-02/`: host linker error, retained resume
  script, zero-request wrong-descriptor guest and host export controls.
- `results/rt-fileref-group-20261014-03/`: final native/compiled guests, compiler
  records, objects/IR/contracts, BTF reports, host controls and extraction.
- `results/rt-fileref-regression-20261014-01/`: fresh preceding component pair.

The final reproduction runner includes the standalone host export and binding
reports performed separately after the final build; the invoked runner and
reporting version are retained separately. No compiled guest object changes
for those reporting additions. All31 adjacent `fileref-group-*.csv` files are
at most164,576 bytes. Raw work is compressed; expanded failed work is removed
only after this analysis and extracts are pushed.

```sh
python3 archive/experiments/rt-component-runtime/run_fileref.py --out results/NEW-FILEREF
python3 archive/experiments/rt-component-runtime/run_protection.py --out results/NEW-FILEREF-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_fileref.py --run results/NEW-FILEREF --regression results/NEW-FILEREF-REGRESSION
```

Current-checker private BusyBox originals rise from ten to twelve; historical
private originals rise from26 to28, with sixteen still awaiting current-checker
recheck. This is not progress in live replaceable-share accounting. The next
step is this group's owned-layout migration, followed by real caller routing.
Discovery/quiescence of all Linux users, real credential/file lifetimes,
non-NULL callbacks, source effect inverses, locks, escaped aliases and general
physical reclamation remain open. No whole-image batch was run.
