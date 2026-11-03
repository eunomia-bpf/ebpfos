# Linking discovery and storage geometry takeover

Question: do the unfinished generic readers preserve callback arrays and the
geometry needed to enumerate embedded record populations, without adopting
a function, type or object by hand?

The setup uses Clang/LLVM/LLD 18.1.3, the retained L8b Native source kernel for
binding discovery, and the retained V module-argument kernel with the
source-built callback fixture for storage geometry. The exact image paths,
source files and guest tests are in `config.json`. The KVM discovery guest
reads its own `/sys/kernel/btf/vmlinux` together with configured source IR.
The population guest reports addresses and values through typed native C;
the host compares those observations with the compiler's symbolic geometry.
Raw evidence stays under `results/lnk-takeover/`.

| Control | Result |
|---|---|
| Source-only callbacks, embedded arrays and operations-pointer shapes | Pass |
| Real kernel BTF, socket methods and multidimensional callback strides in KVM | Pass |
| Static/automatic storage, unions, flexible/variable extents and private-holder closure | Pass |
| Embedded native record addresses and retained values in KVM | Pass |
| Initial `make test` | Collection failed during a concurrent pipeline interface edit; raw failure retained |

The BTF reader now recognizes arrays of callbacks inside a pointed-to table.
The source reader emits each array dimension's stride, including dimensions
which source debug information packs into one array description. The layout
reader emits each embedded record's offset, element extent, symbolic array
dimensions and union alternatives. Pointer fields remain separate allocations;
unknown extents remain unknown. Static, automatic and thread-local storage
keep their original lifetime distinctions. The private-member control follows
the source flow retained by the earlier publication change.

These changes establish discovery and source storage geometry only. They do
not enumerate live heap objects, choose an active union alternative, prove
lifetime/exclusion, perform migration or establish complete automatic L9
binding. No program admission or whole-image coverage is claimed. L5 and L9
remain in progress. The PCID retest still needs an operator-named capable
host; the retained L8b capability evidence is unchanged.
