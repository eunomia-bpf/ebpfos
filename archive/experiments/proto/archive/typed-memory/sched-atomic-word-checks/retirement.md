# Completed raw retirement

After d5c3e766b and c95e6ba48 were confirmed pushed, removed the owned
`results/proto-sched-atomic-word-checks-20261016-01/` tree, including its
`all-checks/` subtree and excluded attempts. All KVM work had completed and
a scan found no process file descriptor or mapping in this tree.
[Retirement counts](retirement.csv):7,810 regular files,534,094,744 logical
file bytes,562,003,968 allocated bytes counted once per inode. These are
pre-removal filesystem counts, not a disk-wide before/after estimate.

All analyses,827-function tables, instruction sites, guard code, timings and
failure extracts remain committed. Complete verifier logs, generated source
units, private tool builds and guest outputs were retired at the maintainer's
request. No own .build tree existed. No WK/canonical IR, BTF, image, shared
SDK or other workstream's results were removed; the kernel directory symlink was
not followed. The raw path was confirmed absent after removal.

Reproduction now requires regenerating this run from the retained WK inputs
in place; the committed report names historical evidence rather than promising
that an untracked raw tree remains present. This retirement changes no count,
timing or execution claim.
