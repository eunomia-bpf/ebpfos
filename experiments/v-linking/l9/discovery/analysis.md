# Binding discovery: arrays, storage and private holders

Question: can one type traversal discover callback storage and operations-table
pointers, retain array offsets and strides, and find inline members after their
standalone definitions disappear?

The shared C++ reader now walks BTF variables as well as record types. The
source reader records global storage shapes and every surviving holder from
inline debug scopes, including transitive copies. It keeps source identities
without inventing native BTF IDs or patchable entries. Arrays of callbacks,
embedded records, unions and qualified types use the same traversal; unknown
source array extents remain unknown. Returned source names own their storage
after each LLVM module is released.

The component reader also follows function addresses through constant
aggregates and global aliases to the code holding them. Unpatchable callbacks
become private members of each such holder rather than independent text
replacement roots merely because their addresses are taken. The holders stay
separate, and indirect target sets remain open.

Setup: Clang/LLVM 18.1.3, the Native L8b kernel recorded in `config.json`, and
a real KVM guest using four-level paging with PCID disabled. The static reader
reads that guest's `/sys/kernel/btf/vmlinux` and optimized source bitcode built
from `runtime/tests/binding_source.c`. The host controls use unrelated record
and member names, standalone callback variables, table arrays and shared inline
helpers. These are discovery tests; they load no replacement body.

| Control | Result |
|---|---|
| Host BTF/source shapes, storage and transitive inline holders | Pass |
| Guest ext4, socket, scheduler, work and timer BTF shapes | Pass |
| Guest optimized inline holder identities and source array storage | Pass |
| Earlier repository host and compiler suite | Pass |
| Private callback-array holders in host and KVM discovery | Pass |
| Initial guest supplied with an older reader | Failed; retained separately, rebuilt and rerun |
| Initial source-name ownership control | Failed; owned strings repair passes |

Raw guest output is under `results/autobind-l9/discovery-storage-holders-kvm/`;
`results.csv` retains failures and retries. The source and BTF files are read
only. The additional holder control is under
`results/autobind-l9/holder-current-kvm/`, with the reader rebuilt from current
sources and focused host checks in `results/autobind-l9/holder-current-unit.log`. This change adds no instructions
to kernel functions and no NOP space.

The callback-array control uses the existing scalar fixture and its historical
entry catalog. It tests discovery, rather than live holder publication or a
new entry-reservation mechanism.

Limits: shapes do not establish allocation lifetime, execution context or
shared-state compatibility. Private-holder records describe where an inline
member survives; actual replacement still needs the existing component compiler
and a transaction covering every holder. The earlier deferred source pass added
capture/enter/leave calls and is now set aside. Its functional guest does not
establish L9's required absence of added call-path instructions. Complete default mapping publication,
deferred inheritance and the final container rollback acceptance remain open.

Conclusion: the discovery gap is repaired in focused host and KVM controls.
L9 is not complete, and this report makes no coverage claim.
