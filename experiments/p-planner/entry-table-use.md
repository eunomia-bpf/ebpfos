# Typed ops-table use candidates (2026-10-02)

The in-Kbuild inventory pass now records direct uses of a typed constant
table's global address when a function stores it or passes it as a call
argument. It records the destination GEP struct for a store, or the direct
callee for a call. These are binding candidates, not proof that the table
reaches a live registered object or that its lifetime is safe.

Replaying the four saved Kbuild compile commands with Clang 18.1.3 found 16
table uses in their source units. Five belong to the four selected tables:

| Object | Table use candidates |
| --- | --- |
| eventfd | `do_eventfd` passes `eventfd_fops` to `anon_inode_getfile_fmode` |
| pipe | `create_pipe_files` passes `pipeanon_fops` to `alloc_file_pseudo` and `alloc_file_clone`; `get_pipe_inode` stores it in `struct.inode` |
| brd | `brd_alloc` stores `brd_fops` in `struct.gendisk` |
| dummy | `dummy_setup` stores `dummy_netdev_ops` in `struct.net_device` |

`contract.yaml` carries these five rows as `entry_table_uses`. The other
eleven observed uses involve other tables in the same units. The replayed
inventory was overlaid on the earlier 2,220-file in-Kbuild inventory; the
four replacements have the same table and function signature records as
before. Two also omit old spurious callback-unresolved records that the
planner already filtered. After removing `entry_table_uses`, the contract is
identical to the prior one; eight committed planner tables, including the
boundary and 337-candidate coverage tables, compare byte-for-byte.

Raw plugin, LLVM IR, inventories, compiler identity, replay log and planner
output are under `results/p-table-use-20261002/`. The pass sees only direct
global addresses of constant structs with direct function slots. Aliased
tables, runtime-built tables, indirect flows and actual registration/lifetime
remain open. This is static compile evidence; no guest execution or verifier
admission is claimed.

Reproduce the focused inventory from the repository root with:

```sh
sh tools/componentizer/plan/build.sh results/p-table-use-20261002/inventory.so
python3 tools/componentizer/plan/table_use_replay.py \
  --build results/p-planner-20261001/build \
  --plugin results/p-table-use-20261002/inventory.so \
  --out results/p-table-use-20261002 \
  fs/eventfd.c fs/pipe.c drivers/block/brd.c drivers/net/dummy.c
```
