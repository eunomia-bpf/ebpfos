# Third source version: export the ordinary map declaration

1941 failed before candidate BPF_PROG_LOAD because the map's BTF linkage was
static (-95 from libbpf). The retained LLVM definition is weak_odr. The shared
unit extractor's source-global copying rule maps a unique initializer to
weak_odr; an ordinary replaceable C weak definition is copied with external
linkage instead (`batch_units.cpp`, GlobalVariable materialization).

The shared map declaration now has standard C `weak` and default visibility
attributes. Its type, one-element ARRAY shape, pinning, state initialization,
cache behavior and all three entry definitions are unchanged. Recompile the
component through the same producer. Before another report, inspect every
emitted map's LLVM/ELF/BTF linkage: source intent alone is insufficient.
The three entries still require one actual pinned map ID during publication.

This is a changed C source version. The -95/preload failure remains recorded
for r2; it is not relabeled an instruction-level verifier rejection. The
ordinary report will use new objects and a fresh guest, the existing bpffs
setup and unchanged resource/verifier settings. No application timing has
been submitted and the one five-pair cohort remains unused.

Producer 1942 completed rc 0 with three entries. Inspection of **each** actual
bound object finds ELF GLOBAL binding and BTF_VAR_GLOBAL_ALLOCATED=1 for
`uc1_redis_state`; retained load.bc now has an ordinary global definition.
`producer-1942/map-linkage.json` records those observations. The earlier
static-map refusal is not assumed to recur, and no verifier result is inferred.

The next standalone ordinary/site capture reads IDs from map FDs already
duplicated by the unchanged syscall logger. It also reads key zero of this
named map and records whether its value is still zero; it writes no fixture
and does not alter copied load inputs. This can distinguish an observed common
map from merely equal source declarations. Capture errors stay observations,
not new admission gates. An actual published component still needs its own
common-ID and lifetime observations before a cache-hit claim.

1943 completed: all three originals verified/site accepted. All three changed
roots reach normal BPF_PROG_LOAD and are rejected with -13; site rejects too.
Receive processes 216 instructions before an untrusted_ptr_or_null access
(last source in tcp.c:2753). Send/close process 69/66 instructions before
scalar-pointer dereferences at state.h:107 in the connection tree. Full logs
and source context are retained; these are not missing-symbol or preload
failures. Map observations show IDs 2,2,7 (each 96 bytes, zero key all zero)
during the refused attempts; they do not establish one live publication map.
No source body executed, and no witness/timing was submitted.
