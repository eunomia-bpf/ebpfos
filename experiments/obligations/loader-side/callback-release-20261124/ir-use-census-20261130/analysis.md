# Retained ext4 IR address-use census

RQ2/RQ4/RQ5. The original callback report's 692 missing final-IR inputs are
now present locally as their lossless `.bc.zst` representations. They cover
all 842 entries in the Native 2470 package and occupy 1,902,295,267 compressed
bytes. The historical missing-input table remains unchanged; this record
supersedes its availability statement for this restored Workspace.

The existing standalone callback survey now optionally reads the original
bitcode through installed LLVM 18 C APIs. It iterates LLVM function use lists,
counts direct callee uses separately and retains every other use with its
actual operand index, LLVM value kind, instruction opcode when applicable,
containing function and printed user IR. Constants and aliases remain raw
users, without a guessed downstream storage contract. Nothing is compiled,
loaded into a guest, or used to accept or refuse publication.

The initial one-module host attempt reports the absent `zstd` executable.
Its output remains under [pilot](pilot/summary.json). The reader then uses
the already-installed libzstd, keeping compressed originals in place.
[pilot-2](pilot-2/summary.json) reads the real ext4_alloc_inode module:
737 non-intrinsic function symbols, 478 definitions, 1,420 direct callee uses
and 524 non-callee uses, with zero reader errors. Its output includes the
actual `store ptr @ext4_end_io_rsv_work` inside ext4_alloc_inode. It also
retains the separate function-address constant array use; that occurrence
is not counted as an independently demonstrated persistent callback store.

The full 692-module command and memory reference are in [config.json](config.json).
Its dry-run resolves all 692 inputs. Full results follow from read-only job 2519, trial
1796076171148145068; the pilot's counts are not extrapolated. CC/LD/AR are all zero.

This census observes first-use edges in the retained final IR. It does not
follow a stored pointer through subsequent loads, copies, control-flow merges,
API internals or object instances, and therefore does not complete alias or
escape closure. It supplies no acquisition/drain proof, callback execution
witness or physical reclamation measurement. The conservative retention and
observed object-callback results from Native 2512/AOT 2515 remain separate.
Images, benchmark settings, paper and design are unchanged.
