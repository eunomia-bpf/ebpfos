# Original copy closure review — 2026-10-07

**92/21,462 configured-image functions confirmed closure-complete (0.4287%),
in checked private caller contexts.** One new root, `memcpy_orig`, joins the
repeated `memset_orig` in a distinct selection. The50 selections have79,936
separately run native/BPF pairs with zero differences. Wrapper callers,
complete subsystem admissions, concurrent switches and two-view tests receive
no additional credit.

## Original instruction bodies and complete replay

The frozen C++ LLVM MC compiler at48e6f072 decodes the original image-matching
271-byte/78-instruction copy and172-byte/48-instruction fill. Both are retained
as ordinary compiled subprograms. Generic private-call address projections,
guarded narrow/full-width identities and coupled pointer/count recurrences
preserve the source accesses and loop conditions. Standard LLVM code generation
retains scalar-derived addressing with `-disable-lsr`. No verifier rule,
budget, bytecode postprocessing or external native callee is introduced.

The committed driver and C++ replay reproduce initial driver IR, both lifted
bodies, final IR and the **complete original ELF object byte-for-byte**. The
native oracle also reproduces byte-for-byte; it links the original assembly
objects after exposing only their local entry symbols. A virtual-file overlay
preserves the recorded driver source path without touching shared files.

| Artifact | SHA-256 |
| --- | --- |
| Both lifted original bodies and driver | `016e053c4a16253e420c318b3c631723395f106e40d9dc76402bfc44efad1213` |
| Final bitcode | `83b5b082a9ccda207771bff4c01cc5391db2d658e285f8685e875f45d6c6364a` |
| BPF object | `946084c3e5c0f822a75e9152b4451f17d8e1ba203206a46f5c54c2f60423957b` |
| Native source oracle | `54e5edd8f8a7ad33510cc7df7b79687c2cecc5c43f5500aa1fba41647de4c288` |

Actual loaded BTF/FUNC records retain the driver and both source bodies in
one program. Fresh canonical four-vCPU admission processes6,350 instructions
at the unchanged1,000,000 limit, with maximum/total/peak states4/143/76 and
3,367 JIT bytes. The fresh canonical execution attempt then returns
`-EOPNOTSUPP` (`-524`) before case0: that image does not implement the syscall
program test-run operation. Its successful admission and failed execution logs
are both retained; zero BPF execution cases are attributed to that attempt.

The fresh native oracle runs separately in the canonical Linux7.1.8+ #10
image. Fresh BPF execution uses the existing
Linux7.1.8-00269-gb809cfaaf37b-dirty #63 test image, with its actual image hash
in the raw commands and ledger, four CPUs, the same object, the same6,350
stock-verifier instructions and3,379 JIT bytes. This is a private closure test,
not an all-eBPF kernel or a native-kernel function substitution.

## Actual allocation and independent states

LLVM global alignment alone did not describe the earlier BPF allocation:
static non-mmapable storage was observed at an address ending in `0x58`.
The committed fixture retains buffer BTF linkage, so libbpf selects an actual
mmapable array. The C++ observer checks the loaded map's flags and system page
size; both fresh admission and execution record
`flags=1024 requested_alignment=256`. Native buffers are actually aligned
by the compiled ELF allocation. This repairs the observed test allocation
bug; it does not introduce a predicate or pointer-bit assumption into the
original copy implementation.

[review-copy.py](review-copy.py) independently checks all256 buffer bytes,
return identity and untouched word for every case. Each fresh guest has512
copy and512 fill cases, lengths0..96 and eight source/destination offsets.
The complete states match all34,816 reported values per guest. Copy requests
include224 cases with the source offset below the destination offset,64 equal
and224 above; the underlying allocations remain disjoint. Twelve requests
have zero length. These offset counts do not establish overlapping-buffer
semantics, arbitrary sizes or original kernel caller facts.

The recorded producer streams also pass the same independent model. They are
repeat evidence for this selection, not another1,024 headline pairs. Tests
reject a missing copy bank, corruption of the unchanged source, and a false
returned-pointer identity even if the two streams would agree.

Five historical labels represent **four distinct failed objects**: independent
narrow/full count recovery, pointer/count cancellation, backward-loop access,
and reconstructed narrow tail count. The identities and induction labels have
identical object bytes and the same failure; their repeat is retained without
double counting. The failures were observed in the older caller/allocation
contexts and execute zero BPF cases. They are not whole-function rejections
and do not establish that the old allocation was valid. Historical load
controls total32; compiler attempts remain11.

## Closure accounting and switching limits

P-ASM's lane-local88-function table used an older original graph and ledger.
Its emitted source graph matches the current M2 original-body overlay exactly.
This review joins the new selection with M2's retained callback/static-call
dependencies rather than replacing that graph with the older table. Only
`memcpy_orig` moves from closed/unverified to admitted. `__memcpy` and every
other caller require their complete entry/context closure to be admitted.
All conditional idiom and complete subsystem obligations remain.

Source copy admission supplies no migration-generator or storage-domain proof.
Migration must preserve permitted pointer observations, actual allocation
requirements and retained references, and recompute address-derived facts for
the new representation. A parked partial copy must retain its completed
progress and operation identity without replaying an effect. It cannot gain
overlap, lifetime, synchronization or exceptional-access guarantees from this
private test. [Switching obligations](../../docs/idioms/component-switching.md#allocation-and-address-facts-during-migration-2026-10-07).
The34 conditional model queries and23 missing-premise controls are unchanged;
the compiled publication/quiescence/migration runtime is still absent.

Raw:`results/m2-copy-round-20261007.tar.gz`: cited selected driver/lifted/final
IR, original source objects, frozen C/C++, exact compiler/oracle replay,
successful and failed guest streams, numerical states, distinct negative
controls, complete refreshed closure sets and report tests. Whole kernel IR
and images remain outside results. Removed product Python paths:0/82 restored.
