# Common native boundary: registered and exercised

| Rule | Advanced / newly admitted | Differential test |
|---|---|---|
| Preserve original native ABI before optimization; compose every generated provider in its owning unit | 5 source interfaces restored; 164/164 providers present once; 5,895 IDs register, return 0 | One KVM family: 8,192 native/native record result/store pairs, 0 differences |
| Require complete source prototype and effects for checked native targets; retain addresses separately from permission | 61 scheduler status dispatchers and 23 references register; 9 incompatible references still refuse; WK source admissions pending | 256 BPF/native matches, 8 invalid targets refused with unchanged outputs, 7/7 native guard controls |
| Keep matching ABI calls direct | Actual loaded JIT: one five-byte direct E8 to original `int_sqrt` | Two loaded copies; adjusted medians 38.75–40 ns direct, 126.25–127.5 ns checked status |

Timing includes the native body and call-site work; boundary-only overhead is
**not isolated**. The native record family executes two userspace binaries in
KVM; it is not scheduler or BPF record-caller execution.

The original exception-based BPF family rejects **-524**: this base uses
`UNWINDER_GUESS`, and its JIT cannot call `bpf_throw`. The successful leaf
PoC returns error 91 explicitly before subsequent effects. Production SC
exception paths remain unchanged and need supported stock unwind facilities.
No scheduler admission, in-place replacement, or admission-loss count is claimed;
WK owns the module batch.

All 5,808 prior native entries have unique FUNC records, but **3,268 of 5,809**
compared parameter/result graphs differ; three function tags differ separately.
The refreshed BPF substrate includes a changed `bpf_attach_type` enum; normalizing
that enum in an analysis-only copy does not clear the strict graph differences.
No loaded BTF or comparison rule is weakened. Use this image's matching BTF.
The pre-recompile semantic audit preserves 22,545 original functions and 32,622
allocations; the three later C-unit rebuilds make no whole-image byte-equality claim.

Image: `.build/p-native-binding-bulk-20261014/common-catalog/early-ready/`
(`arch/x86/boot/bzImage` SHA256 `9e5b95be82c80dc6bbd92436404b936df0c78ce7fd054931af6f018d678516ad`).
Actual KVM uname is Linux 7.1.8 #6 / Clang 18.1.3. Native base is borrowed from
`/var/tmp/sc-native-inline-cr4-20261012/`; BPF/L1 sources are frozen at kernel
`82f7f089ef763927a94f214c0ae53e5ba2053af0`. The executed scheduler request file
is `scheduler-status-20261015.requests.json`; SC's later `c95a0869` packet layout
passes separate host checks (253 controls), not a new image execution.

Compiler [definition](native-common-catalog-20261015.def) redirects `va_alloc`
to its generated scalar packet; [capture definition](native-common-catalog-20261015-capture.def)
retains both native entries. Source-unit ABI adapters are generated before normal
LLVM prelink optimization. 151 private dotted copies receive unique symbol/debug
names on the same Function values; MC-visible assembler references refuse.
`__SCT__x86_idle` retains its original C declaration's type only, with no duplicate
callable body or state. Matching original calls get no adapter.

Compressed raw: `results/p-native-common-catalog-20261015/`;
`checked-family/` retains the rejected exception load,
`native-oracle/` the original oracle, and `checked-return-family/` the successful
execution, verifier logs, JIT bytes and timings. `replay-inputs.tar.gz` preserves
source snapshots, commands and derived inputs, borrowing canonical inputs in place.

[Counts](native-common-catalog-20261015-counts.csv),
[ABI](native-common-catalog-20261015-abi.csv),
[providers](native-common-catalog-20261015-providers.csv),
[prototypes](native-common-catalog-20261015-prototypes.csv),
[registry](native-common-catalog-20261015-registry.csv),
[results](native-common-catalog-20261015-differential.csv),
[refusals](native-common-catalog-20261015-invalid-targets.csv),
[guards](native-common-catalog-20261015-guards.csv),
[JIT](native-common-catalog-20261015-jit.csv),
[cost](native-common-catalog-20261015-cost.csv),
[remaining references](native-common-catalog-20261015-refusals.csv),
[private symbols](native-common-catalog-20261015-private-symbols.csv),
[source units](native-common-catalog-20261015-source-units.csv),
[identity](native-common-catalog-20261015-identity.csv).
