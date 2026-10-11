# Result and measured scope

This answers the next population-change question after
`percpu-layout-population`, whose slots were fixed despite CPU hotplug.
That experiment did not allocate or retire CPU storage. Here an actual
hash-map deletion and reinsertion change the live population inside a
multi-step migration interval. `migration-rollback` previously measured
unpublished migration storage and partial in-place failure, but not undo
after a key changed object. `futex-address-reuse` measured late wakeups,
not an inverse field operation on an unrelated record.

The stock path uses a one-entry `BPF_MAP_TYPE_HASH`, a 24-byte array-map undo
record and a 136-byte array-map observation record. All operations execute
as ordinary TC `BPF_PROG_TEST_RUN` invocations with repeat 1. CPU 2 migrates
object A; a separate thread on CPU 1 deletes A and constructs B at key 0.
The thread joins before the capacity failure and undo. No saved pointer is
dereferenced after deletion. A lookup during undo obtains the current live
record B: this is wrong-object modification within valid memory bounds.
The delayed-reuse control constructs B only after A has been restored.
The original counter code stays unchanged throughout; no candidate binding
is published. This isolates recovery before publication.

| Policy, per guest | Trials | Undo applies to | Incorrect new-record histories |
|---|---:|---|---:|
| No migration | 16 | No record | 0 |
| Key alone | 16 | New record B | 16 |
| Key and recorded identity | 16 | Skips B | 0 |
| Reuse after undo | 16 | Original record A | 0 |

In trial 0, A's identity is 100 and B's is 101. B starts at counter 200 /
marker 2000. Undo by key swaps B to counter 2000 / marker 200, then its
original-code increment of 3 returns 2003 and its reader returns 2017.
The actual no-migration and both controls return 203 / 217 and retain marker
2000. B's identity remains 101 in every policy. The checked control records
saved identity 100 / current identity 101 and skips the inverse operation;
the delayed-reuse control records 100 / 100 and restores A before its deletion.

`extract.py` independently derives every field of all 128 combined cases
and 1,152 phase rows, then compares native/JIT records exactly and compares
each policy with the actual no-migration history. Per guest there are 560
source entries, including 128 counter calls, 48 migrations, 32 applied undos,
16 skipped undos, 128 creations, 128 deletions and 64 expected insertion
failures. The compiled guest's key-1 insertion really fails with `-E2BIG`
because the one-entry map is full. Native C++ enforces the fixture's explicit
one-record capacity and reports the same error; it does not measure native
Linux's hash-map implementation. Neither source path conceals an error:
the insertion-failed stage and case retain -7 before recovery resets the
observation's current-operation error. All unexpected errors are zero.

Clang 18.1.3 builds native C and BPF v3. Clang C++ uses libbpf's C API;
QEMU 8.2.2 uses KVM, host CPU, four vCPUs and 1 GiB. Both boots reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; these ordinary scalar-map
operations use the stock verifier/JIT. All 64 independent loads admit:
each has 176 BPF instructions / 815 JIT bytes / one function, processed 204
instructions / 14 states. The work limit stays one million instructions.
Actual map descriptions, BTF member offsets, public bytecode/JIT and complete
logs are extracted. No guest module or native fallback is used.

Compressed raw under `results/proto-migration-key-reuse-20261011-01/` retains
both serial streams and guest archives, actual source and transport snapshots,
compiler output, BTF/IR, native disassembly, 64 full admission records and
loaded code dumps, CPU samples, image configuration/version and commands.
The first build and both boots complete with controller exit 0; no failed
build, timeout or rejected load preceded them. Raw remains retained.

The native oracle uses C++ allocation/deallocation and C field-operation
bodies, not native kernel object allocations. The compiled path measures
actual hash-map binding replacement but does not establish physical address
reuse or immediate backing-storage reclamation. This is one ordered
interleaving between synchronous compiled steps, not simultaneous memory
access or a general concurrent migration protocol. Explicit distinct IDs
avoid collisions here; no nonwrapping generation scheme, object registry,
generated migration, typed-store authority or general retirement proof is
implemented. Checking identity and later writing would require further
exclusion if replacement could occur inside that interval; that remains open.
