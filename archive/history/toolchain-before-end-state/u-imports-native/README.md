# U: uniform import inventory and wrapper candidates

Run `sh archive/experiments/u-imports/run.sh results/u-imports-<run> [vmlinux]`.
The tool reads undefined ELF symbols from the unmodified eventfd, pipe and
brd translation units. Dummy's six-argument `alloc_netdev_mqs` call is packed
by M2's generic arena ABI pass, allowing its complete BPF ELF to emit. The C
generator looks up each symbol in kernel BTF, checks its global ELF symbol,
and renders a typed native wrapper candidate. `bindings.tsv` keeps every
translation-unit import. `discover.py` asks Clang 19 for filtered x86 Kbuild
AST nodes and `semantics.cpp` extracts capability annotations and cleanup
functions. `bind.c` matches cleanup-backed get/put names against BTF types and
emits `imports-generated.c`. It also reports annotation-backed lock pairs in
`lock-pairs.tsv`, leaving them unregistered until their pointer and IRQ state
protocols can be represented. The reference wrappers are registered in the
pinned kernel; `candidates.c` remains diagnostic output.

`sleep.cpp` reads the linked vmlinux disassembly and records direct
reachability to `might_sleep`, `might_resched` or scheduling roots. Indirect
calls remain unknown. Absence of an observed path is not a sleep-safety proof;
the generated reference wrappers are conservatively `KF_SLEEPABLE`.

BTF alone does not say whether a pointer refers to owned arena memory or a
foreign kernel object, whether the caller holds a lock, whether an import may
sleep, or which get/put pair owns a reference. A blanket kfunc registration
would therefore grant unchecked authority. In particular, the stock verifier
requires `KF_ACQUIRE` to return a BTF struct pointer and `KF_RELEASE` to
consume a tracked reference. They cannot be attached directly to wrappers
that preserve the `void mutex_lock()` and `void mutex_unlock()` signatures;
a generated guard object and call-site transformation would be needed.
Linux spinlocks also require critical sections
across instructions, which the generated call prototypes do not express.
The generated `fget`/`fput` pair has a cleanup-backed contract, matching
`struct file *` BTF types, and uses `KF_ACQUIRE | KF_RET_NULL` and
`KF_RELEASE`. Its wrappers are conservatively `KF_SLEEPABLE` and restricted
to admitted sleepable component programs. Other typed candidates still need
ownership and effect contracts. Arena compat components provide isolation,
not verification.

For the per-function BusyBox cut, build the C++ `cut_authority.cpp` with
`tools/componentizer/imports/build-cut-register.sh` and pass the exact-image
`vmlinux`, `stream/bindings.tsv`, output include, report TSV, and measured
set capacity. It emits exact-BTF IDs for scalar imports and for pointers
whose BTF qualifiers support a stock-verifier contract: trusted const
struct arguments, explicitly sized or string-annotated const buffers, RCU
tagged const arguments, and RCU-protected nullable struct results. Mutable
arguments, unowned results, unsized buffers, and images without pointer type
tags remain deferred. The generated IDs share the one syscall-hook set with the
`fget`/`fput` reference pair. An optional priority TSV ranks registrations by
marginal guest admissions and then first denied imports without changing the
kernel's capacity. With `--functions`, `--fallback-targets` emits per-root
source-backed imports for the C++ splitter's `--denied-native-targets` option.
With `--ownership` and `--fields-out`, it also emits exact-image M3 scalar
field candidates for review. `--field-load-dir` emits the loader's numeric
declarations only for rows whose M3 status is `owned`; the current
`single_source_candidate` rows grant no write authority. The matching BTF
type, field offset and size are checked before an owned declaration is emitted.
The `TRACING` hook used by typed exports is non-sleepable: the C++ authority
report retains source-backed calls as fallbacks and emits no sleepable native
kfunc registrations. Its owned scalar field declarations use the same
per-program BTF checker as the syscall and raw tracepoint hooks; see
`TRACING-AUTHORITY.md`. The existing sized atomic effect set is registered
for component tracing programs; see `TRACING-ATOMIC.md`.
Results are in
`CUT-KFUNC-REGISTRATION.md`, `CUT-TYPED-REGISTRATION.md`, and
`CUT-BOUNDS.md`; the C++ port is in `CUT-AUTHORITY-CPP.md`.

For component arena maps, the libbpf loader releases its writable
initialization mapping before program load so the kernel can grant an
exclusive map lease. See `MAP-LEASE.md` for the paired KVM result. To
compare frozen static libbpf variants with `load_cut_set.py`, set
`F_LIBBPF_STATIC` to the archive path.

For BTF-visible native calls wider than five arguments, rerun the cut with
`run.py --wide-abi-fallback` and select only guest-admitted retry objects with
`archive/experiments/u-imports/select_wide_retry.py`. The compiler keeps the wide
callee body so its existing ABI pass lowers both sides of the call. Results
and the static native-site effect are in `WIDE-ABI-RETRY.md`.

The current inventory is `results/u-imports-final-20261001/`. Its import set
differs from the 117-name baseline because the arch port and dummy argument
packing changed concurrently. The four-unit admission retry is in
`results/u-imports-admission-20261001/guest.log`; it uses source-derived
programs and fails before verifier admission on remaining imports or sections.
This is an admission probe, not execution or takeover of those components.

`results/u-imports-ref-filter-kvm-20261001/guest.log` is the four-vCPU stock
verifier check of the generated reference wrappers. A balanced `fget`/`fput`
program loaded; a program that omitted `fput` failed with `Unreleased
reference id=2`. Neither probe was attached or executed.

Run `sh archive/experiments/u-imports/check-lower.sh results/u-lower-<run>
results/u-imports-<run>/pairs.tsv` to check the LLVM import rename and its
BTF extern name. The 2026-10-01 check is in
`results/u-imports-lower-check-20261001/`.
