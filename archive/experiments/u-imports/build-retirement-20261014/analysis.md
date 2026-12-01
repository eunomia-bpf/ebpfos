# Retire published U build workspaces

The maintainer requested at most two build workspaces per workstream and removal after each pushed step. The adjacent [inventory](data.csv) identifies 17 old U workspaces, totaling 2,958,155,776 allocated bytes. The latest 117-function storage workspace was already removed after commit `2e672a164` was pushed; its 7,556,800,512 allocated bytes are separate from this inventory.

These trees hold completed or superseded scoped compiler diagnostics, not active WK inputs. Compressed raw results and their published study analyses remain. `results/u-build-retirement-20261014/retained-tools-and-sources.tar.gz` additionally preserves remaining host executables, frozen compiler sources and small reports before scratch removal; generated IR and guest files are rebuildable intermediates and are not duplicated. Unfinished small source queries are preserved without an execution claim.

After this inventory is pushed, remove exactly its listed directories. Keep only `.build/u-scalar-storage-authority-20261014` for its still-used field-authority tool until the next scoped step finishes. This maintenance changes no compiler or verifier result. The next group may use one additional build workspace, with lowered inputs restored one root at a time and checked intermediates discarded.
