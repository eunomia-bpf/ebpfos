# Per-function direct-call cut (2026-10-04)

The splitter now has an opt-in `--cut-native-callees` mode. It leaves the
selected root as a definition and converts each direct callee with an exact
matching-image address and BTF `FUNC` name into a one-target typed import.
Lane I's dispatch pass lowers that import to a counted native call, or to a
compiled export only when a callable provider definition has actually been
supplied in the same IR. Callees lacking an exact BTF name remain in the
unit and are counted as fallbacks. In particular, an LTO suffix is not
silently stripped from a static name: the base name can denote a different
native address. The previous whole-closure mode remains the default.

The current canonical cohort is 1,031 BusyBox-executed functions from Linux
`f696333e3`, linked IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`
and four-vCPU image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Both rounds use the same pinned `b691a797` P/U/ABI revision, lowering table,
feature bits, entry shape and stock verifier. The cut uses the current
splitter (binary SHA-256 `ba98a501047efeac13d05089b9977dd18771461cdad0d04c7269c2b52efd5df2`)
and the committed lane I dispatch pass. Preflight unmapped-operation
stops fell from **737 to 94 selected roots**. That is a compiler projection,
not a verifier admission or an executed component.

The completed whole-closure baseline produced **265/1,031 BPF objects** and
**95/1,031 stock-verifier admissions** in real four-vCPU KVM. Raw baseline:
`results/m2-canonical-f696-20261004/standard-b691/`.
The cut produced **855/1,031 BPF objects and 140/1,031 stock-verifier
admissions**: gains of **590 compiled** and **45 admitted** functions. All nine
cut guest batches used the exact image above, exited 0, and recorded guest
begin/end markers. Raw cut run: `results/u-closure-20261004/canonical-cut/`.
Its extracted roots contain 3,230 distinct native-import candidates and 71
missing-BTF fallback bindings. Of the compiled objects, 733 have at least one
native dispatch site; their emitted IR has 3,428 such sites in total. These
are static sites, not calls observed in BusyBox.
Of the 140 admitted objects, 64 contain native dispatch sites, 266 sites in
total. Across admitted roots the median is zero and the maximum is 20 sites.
The per-root table is `canonical-cut/native-call-sites.tsv`. The first run's
coverage counter collapsed repeated sites for the same target; 257 rows were
recounted from `arena_abi.log`, with the original coverage preserved as
`canonical-cut/coverage-before-site-recount.tsv`.

Host fixture tests cover closure preservation, the cut, typed counted
dispatch, missing-BTF fallback and recursion. A real four-vCPU KVM fixture
with registered `bpf_ebpfos_effect_current_handle` compiles and passes the
stock verifier (1/1). A second fixture imports BTF-visible `get_random_u32`:
it compiles but the stock verifier rejects it with `calling kernel function
get_random_u32 is not allowed` (0/1 admission). BTF visibility alone does not
grant kfunc call permission. Raw logs and guest outputs are under
`results/u-closure-20261004/fixture-effect/` and
`results/u-closure-20261004/fixture-arbitrary-native/`.

`native_imports` is the number of distinct cut callees in a root's extracted
unit; `native_calls` counts emitted native dispatch sites. The latter is a
static dependency count. Workload `D_L` requires reading the counter map
during composed BusyBox execution; a verifier load does not execute a root.
No compiled-export binding is claimed in this round. The missing-BTF
fallback and the stock verifier's kfunc allowlist remain the two unresolved
import classes exposed by this cut. Arena compatibility gives isolation,
not verification.

In the full cut guest logs, 324 load cases contain `calling kernel function
... is not allowed`, including imports of `get_signal`, `get_random_u16` and
`_raw_spin_lock`. Another 29 cases report a missing extern BTF name. The
first-failure table records 369 pointer-type rejects, 178 libbpf-open
failures, 63 invalid accesses and 46 other verifier rejects; a first failure
can precede a later import error in the same program. These are the largest
remaining admission limits of the cut, separate from the compile gain.
