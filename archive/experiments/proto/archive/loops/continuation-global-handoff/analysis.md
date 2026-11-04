# A zero-argument handoff receives its own stock verifier check

Raw: `results/proto-continuation-global-handoff-20261012-01/`. Frozen compiler
sources, shared cut, selected IR, objects, full read streams, commands, stack
reports and guest/verifier logs remain compressed. Builds, both guests and
extraction pass on the first attempt. The inherited unused-main warning and
nonfatal libbpf token diagnostic remain raw. Scratch is archived and checked
before removal, after this analysis and CSVs are pushed.

This answers the [bounded handoff loop](../../../../../../experiments/proto/archive/loops/continuation-bounded-handoffs/README.md)'s
next question. Its private helper had an unused context pointer. That earlier
experiment repaired inherited global metadata; this experiment gives the helper
an actual zero-argument global definition. It compares fresh private/global
forms at ceilings one/eight. Historical WK selection remains `strpbrk`, rank
20 with 12,263 recorded compiled callers in `wk-20261011T175901Z`, not new
whole-kernel coverage. Canonical `linked-ir.bc` is read in place and only this
named leaf is extracted.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ libbpf C API
with canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM, four CPUs and 1 GiB.
Both fresh guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0,
October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the newer typed-store/
global-argument extension image. No verifier semantics, budget or kernel change.

C++ LLVM checks `use_empty()` before removing the helper argument. It clones
into a zero-argument function, gives that definition external/default visibility
and matching global BTF, and changes the call sites. The original private helper
retains its pointer argument and static BTF. All 20 actual BTF function rows
match these interfaces: the two global handoffs have zero parameters and global
linkage, the private controls one parameter and static linkage. No Linux export
is internalized or has its signature changed. The step, reader and copy remain
global in every form.

The global logs explicitly start `Validating handoff_once()` with only `R10=fp0`
and finish its named `safe for any args that match its prototype` check. Private
handoffs are checked in caller context. Both forms retain the independent step,
reader and copy checks; their actual memory arguments are nullable, bounded to
80 bytes. Actual ELF BTF supplies 144 record-field rows. This establishes the
named helper's independent admission rather than inferring it from load success.

| Helper | Ceiling | Loaded BPF slots | JIT bytes | Processed instructions | Total/peak states |
|---|---:|---:|---:|---:|---:|
| Private pointer | 1 | 284 | 1,439 | 486 | 37/37 |
| Global zero-argument | 1 | 282 | 1,427 | 436 | 35/35 |
| Private pointer | 8 | 284 | 1,440 | 3,015 | 106/90 |
| Global zero-argument | 8 | 282 | 1,428 | 529 | 36/36 |

Each log retains the one-million instruction-work limit. Sizes come from
`bpf_prog_info`, work/states from complete verifier logs. All 1,936 non-entry
executable bytes match within each pair; entry text changes 192→176 bytes.
Loaded code shrinks two slots/twelve JIT bytes. Step/copy have zero local stack,
handoff/reader eight bytes, entry zero. Signature removal and global verification
change together; this does not isolate linkage alone or measure latency/cycles.

The two singleton record maps stay 80 bytes: six header words, three encoded
pointer words, three bytes and five padding bytes. Source/diagnostic storage
stays 19,520 bytes; map values total 19,680, excluding map overhead. Copy has
ten word loads/stores with real private-record alignment. Source-byte observation
uses stock `bpf_probe_read_kernel` to log role, offset and byte from valid fixture
arrays. This is compiled loop-structure evidence, not typed direct kernel loads
or a proof of the encoded source pointers' authority/lifetime.

Fresh native execution checks original/observed Linux source on 1,961 inputs.
All four BPF forms match 7,844 pointer results, both unchanged arrays and every
event in 1,854,280 ordered reads. Pending sentinels and completed/invalid
re-entry controls pass. NULL accept is tested only with the two empty inputs
handled without dereferencing it. Every form executes 464,308 inner calls and
458,425 handoffs; outer entries remain 464,308/62,773 at ceilings one/eight.
The longest source case completes 261,631 handoffs and 261,634 reads in every
form, so the entry ceiling does not truncate that tested source call.

All 1,849,388 executing-address comparisons and 1,857,232 selector checks pass,
including movement within entries. All 1,054,162 inactive-phase checks and
1,030,630 last-copy comparisons at pending returns pass. Intermediate records
are overwritten and not separately byte-compared; their address sequence and
full source reads/results are checked. Native code still initializes maps,
resets trace diagnostics and invokes the next entry, with no record writes
between resumes. CPU/context retention between entries, concurrent publication,
fault behavior, source lifetime and a complete compiled runtime remain open.
