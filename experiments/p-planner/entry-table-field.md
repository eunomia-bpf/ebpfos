# Same-image destination fields for ops-table stores (2026-10-02)

The in-Kbuild inventory now records a direct table store's LLVM GEP field
index, byte offset, and containing struct size. A same-image BTF probe
matches that struct name and size, follows anonymous aggregates at the
offset, and selects members whose pointee name matches the table's typed
constant initializer. Three selected tables have direct stores:

| Object | LLVM destination | Same-image BTF member |
| --- | --- | --- |
| pipe | `inode`, index 43, byte 328, size 544 | `i_fop`: `file_operations *` in 3/3 same-size variants |
| brd | `gendisk`, index 8, byte 72, size 576 | `fops`: `block_device_operations *` in 1/1 variant |
| dummy | `net_device`, index 2, byte 8, size 2560 | `netdev_ops`: `net_device_ops *` in 3/3 same-size variants |

`inode` has an anonymous union at byte 328. Each BTF variant also names a
`free_inode` function pointer there; matching the table pointee selects
`i_fop`. These member names and variant counts are in
`contract.yaml` under the three `entry_table_uses[].btf_destination` maps.
Eventfd and two pipe uses pass table addresses to calls and have no direct
store destination in this audit.

The four source units were replayed from saved Kbuild commands with Clang
18.1.3. Only the store field and BTF evidence differs from the prior
contract; eight committed planner tables, including boundary and
337-candidate coverage, compare byte-for-byte. Raw LLVM IR, inventories,
BTF member rows, compiler identity and regenerated planner output are under
`results/p-table-field-20261002/`.

This identifies a same-image candidate field at each direct store. It does
not prove the global table reaches a live registered object, that the
object-local pointer has the BTF variant selected by name and size, or that
registration and object lifetime are safe. This was a static compile and
BTF audit; no guest execution or verifier admission is claimed.
