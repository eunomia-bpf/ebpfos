# Removing redundant clearing from a real saved call

All 496 comparisons match separately executed Linux. Only two phase words
need clearing for each parser invocation, versus 84 words in the full control.
Source stores remain intact. This answers the recorded initialization question;
the preceding prototype tested mutually exclusive storage sharing with fresh
caller records, and did not measure reduced clearing or repeated child use.

Only the original `kstrtoll` closure and `_ctype` initializer are extracted from
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. C++ LLVM transforms
retain original `kstrtoll`, `_kstrtoull` and `_parse_integer_limit` bodies as
three independently verified globals. Ordinary prefix/radix/parser wrappers
are inlined. Both source call sites still use the same child offset, justified
by the preceding conservative reachability analysis. Source arithmetic, sign/
range checks, scalar widths, initialization, reads and stores remain.

The new analysis tracks definitely assigned bytes on the compiler's control-
flow graph. Branch joins intersect those sets. A pending return connects to
its recorded resume phase, including the dispatcher; entry starts at phase
zero. It does not treat every dispatcher phase as an arbitrary new invocation.
A child's successful status edge adds only fields definitely assigned before
that child's source completion. This supplies the returned-result assignment
before the caller loads it. Calls to the known pointer-reading observer
conservatively require the bytes it reads. Unknown pointer uses and dynamic
record offsets are outside this prototype's supported form.

The loop needs incoming words 1, 2, 4 and 6: input address, base, phase and
original `INT_MAX` argument. Its caller supplies three of them. The inner
caller needs words 1, 2 and 4; its caller supplies two. Therefore each call
site clears only phase word 4. Other fields are assigned by retained source
operations or compiler spill stores before a legal read. The original four-
byte radix initialization and both original eight-byte local zero stores
remain. The analysis is for these fixed private records and known observer
bodies; it is not a general alias, escape or external-call summary analysis.

| Initialization | Steps/entry | Clearing stores/call | BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|---:|---:|
| Full child records | 1 | 84 | 745 | 4,067 | 921 |
| Full child records | 16 | 84 | 824 | 4,407 | 1,019 |
| Required fields | 1 | 2 | 607 | 3,142 | 819 |
| Required fields | 16 | 2 | 686 | 3,482 | 917 |

Clearing-store counts describe the emitted initialization blocks selected by
the observed source call sites; they are not timed store samples. Five
argument stores remain per invocation. Static clearing stores across both
outer sites and the inner site fall 134→3. Actual loaded code loses 138
instructions and 925 JIT bytes. The parser-loop, observer, group and entry
function bodies are byte-identical across paired objects; inner and outer
bodies change. Both emitted inner calls remain. There is no bytecode rewrite,
verifier change or raised budget; the work limit remains 1,000,000.

Actual ELF/BTF reports and named stock checks retain 536/400/272-byte record
bounds and eight-byte output arguments. The record still uses 136 caller,
128 inner and 272 loop bytes. The diagnostic data map remains 7,352 bytes,
plus a separate 256-byte character table. Inner/loop stack sizes remain zero;
the outer caller and byte observer use eight bytes each. These measurements
include diagnostic code and make no cycle, load-time or whole-image gain claim.

The native KVM guest runs extracted original Linux as a standalone executable
and its observed clone separately. Complete input/output/guard images agree.
The 62 inputs cover both signs, `LLONG_MAX`, `LLONG_MIN`, neighboring values,
unsigned overflow, four radices, malformed endings and long leading zeros.
Native outcomes are 27 successes, 23 `-ERANGE` and twelve `-EINVAL`.

Each compiled object reuses one child allocation across 124 calls: all inputs
forward, then backward without resetting child storage. Only the outer 136
bytes and fixture diagnostics are reset; child fields retain prior results,
locals and phases. Four first calls begin with marked storage; the remaining
492 retain actual earlier child data. All comparisons preserve eight-byte
outputs and signed results, 36,120 ordered reads, 2,056 source stores,
992 call tuples and 704 original local loads. Python compares the source
streams and observations; it does not interpret BPF instructions.

One-step forms use 8,828 source entries each; sixteen-step forms use 642.
All 20,428 entries check source input, output guards, frame padding and expected
local values. All 1,488 completed re-entries leave the entire state and
diagnostics unchanged after resetting the per-entry read-event count. Maximum
pending counts remain 257/sixteen. Zero unexpected errors.

Attempt 01 emitted all four forms but stopped at the controller's misleading
nested-loop indentation before any guest ran. It also retains the inherited
unused helper-main return warning. Explicit braces and an explicit return
repair those host diagnostics. Attempt 02 builds cleanly, executes separate
native and BPF KVM guests, and passes extraction. Both attempts' compressed
sources, commands and raw output are retained under
`results/proto-continuation-child-initialization-20261012-01/` and
`results/proto-continuation-child-initialization-20261012-02/`. Attempt 02 also
contains full entry/event streams, emitted LLVM/ELF and verifier logs. Adjacent
CSVs retain key counts, field summaries and failures; each is below 1 MB.
Expanded private build files are archived and read back before removal after
this analysis and the extracts are pushed.

Clang/LLVM 18.1.3, BPF v3, canonical `libbpf-current-cc0b.a`; QEMU 8.2.2,
KVM, host CPU, four vCPUs and 1 GB. Both guests use the same image in place,
SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
reporting Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0.
Canonical IR, BTF and images are not copied; no whole-image batch is run.

This measures initialized, legal source resumptions of a small pure parser.
Untracked aliases, arbitrary externally supplied phases, record escapes,
recursive/interrupt/concurrent entry and unknown callees need further analysis.
Source bytes are observed through stock probe reads and a diagnostic address;
typed input lifetime and actual source faults remain open. Reducing compiler-
private clearing does not justify removing a Linux source store or shortening
its work.
