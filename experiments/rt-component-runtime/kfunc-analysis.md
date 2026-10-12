# Component publication with checked kfunc imports

The ELF publication linker now retains external BTF functions in `.ksyms`
for libbpf and L1. Ordinary component imports still bind to one compiled
definition with the same callable prototype and interface type versions.
A kernel import that also has a compiled definition refuses. The standard
libbpf linker preserves kernel relocations and resolves compiled calls directly;
there is no runtime symbol lookup or native fallback.

This follows the operator's [current native-set stage](../../docs/native-set.md).
The existing architecture documents retain their wording. The next priority is
the failures exposed by that set, but WK's completed expanded failure table was
still pending when this step was selected. This experiment addresses a measured
RT publication barrier and a kfunc prototype failure. It adds no native-set
entry and claims no admission of the projected 12,700 dependent functions.

The chosen component remains the three original Linux min/max members from
[the selection table](selection-analysis.md). Its selected source bitcode is
restored from the compressed `rt-packed-reorder-20261012-03` artifacts, without
copying canonical image IR or BTF. The provider and caller are emitted as separate
BPF objects through the project's captured 23-stage compiler pipeline. The
caller updates live min/max state, then passes its result through the stock
numeric iterator's `new`, `next` and `destroy` kfuncs. Its source checks the
nullable `next` result and destroys the iterator before return. The original
Linux min/max bodies stay compiled eBPF; their cross-object calls are direct.

Final raw evidence is `results/rt-kfunc-link-20261012-07/`: compressed sources,
IR, objects, disassembly, compiler records, both serial streams, guest output
archives, verifier logs and `work.tar.gz`. Four-vCPU/1-GiB guests use KVM and the
same in-place L1 image `.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`,
SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Linux is 7.1.8; compilation uses LLVM 18.1.3. The base compiler inventory is
retained in `context.json.gz`; the actual ABI override and its built bytes are
recorded in `compiler-record.json.gz`. That pass is rebuilt from committed
`f24fac1f7` with its complete relative include tree. The runner now also reports
this override directly in future context records. No verifier code or budget
changes. The final program has six checked functions; verification processes
325 instructions with the unchanged one-million-instruction limit.

Native execution runs first in a separate KVM guest: the same unmodified Linux
source is compiled to native instructions, and the diagnostic caller returns
its result directly. Compiled execution runs in the second guest. These are
private component objects in the test process, rather than TCP/RxRPC callers
or an all-eBPF kernel boot. All 16,384 requests match return values, all six live
timestamp/value fields and completed-call counts. Both guests report zero
failures. The compiled controller retains `BPF_F_EBPFOS_COMPONENT`, assigns its
maps to the entry, and removes only libbpf's optional internal-data mapping so
L1 can acquire exclusive ownership; initialization and ownership checks stay.

[Loading CSV](kfunc-loading.csv) retains every earlier stage:

| Raw run suffix | What actually happened |
|---|---|
| `01` | The old linker rejects the real kfunc import. New linking controls pass, but controller compilation lacks the L1 flag header; no guest runs. |
| `02` | Native runs; L1 refuses an ordinary call to the load KOperation descriptor before checking instructions. A descriptor requires its compiler proof/emission and is unsuitable as an ordinary kfunc test. |
| `03` | Native runs; libbpf refuses the numeric iterator's pointer-return prototype after the archived ABI pass describes it as a scalar. No compiled source call executes. |
| `04`, `05` | V's committed ABI repair clears the prototype barrier. L1 rejects the optional writable internal-map alias with `EBUSY`; assigning an exclusive entry alone does not remove that alias. |
| `06` | Removing the optional mapping admits the same component. The controller then supplies unsupported `repeat=1` to SYSCALL test-run; zero compiled calls execute. |
| `07` | Correct test-run arguments execute all 16,384 compiled calls and match the separate native trace. |

The final negative controls reach their intended checks: libbpf refuses a
scalar instead of the iterator-pointer prototype and an absent kernel symbol.
L1 refuses four-byte iterator storage with `cannot pass in iter at an offset=-4`
and `expected uninitialized iter_num as arg #0`. They execute no source calls.
These are concrete prototype/state checks, not evidence for arbitrary pointer,
reference or native-set contracts.

[Linking CSV](kfunc-linking.csv) records old refusal/new binding plus ordinary
unmarked imports, missing min/max providers and conflicting compiled-definition
refusals. The existing actual shared-global regression in raw run `03` binds the
matching record and rejects equal-size reordered fields; its
[CSV](kfunc-global-controls.csv) retains the diagnostic.
[State CSV](kfunc-states.csv) contains selected observations. `extract_kfunc.py`
compares every record in the compressed final traces before writing the small
extracts. There is no whole-image batch, switch-latency measurement, newly
loaded independent JIT component or code-retirement claim in this step.
