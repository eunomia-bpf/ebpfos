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
Its dry-run resolves all 692 inputs. Read-only job 2519, trial
1796076171148145068, completed with return 0 in 58.59 seconds. All 692 modules
were read, with zero module errors. Its worker log has zero CC/LD/AR lines.

## Full census and ELF comparison

| Observation | Count |
|---|---:|
| Decoded original bitcode bytes | 4,818,135,016 |
| Module/function-symbol occurrences | 106,320 |
| Module/defined-function occurrences | 76,063 |
| Direct callee uses | 143,261 |
| Non-callee first-use edges | 77,567 |
| Direct function-address store occurrences | 874 |
| Distinct callback/storing-function name pairs in those stores | 127 |
| Callback symbol names in those stores | 44 |
| Previous ELF direct-store sites with exact callback/storer IR store | 51 / 53 |

These are counts of the retained module copies, not a count of unique Linux
definitions or live callback instances. Eight of the 44 stored symbol names
also occur as declarations in at least one module; their addresses are not
automatically private BPF bodies. The declaration field remains per record.

All 77,567 exported records were reread, and each module's record count
matches its inventory row. [use-kinds.csv](use-kinds.csv) records 76,066
constant-array uses, 874 stores, 419 call arguments, 175 integer comparisons,
25 PHI uses, four constant-expression uses and four select uses. Constant
arrays include producer function-address records; an array use alone does
not demonstrate a long-lived kernel object retaining the address.

[elf-direct-store-joins.csv](elf-direct-store-joins.csv) retains every one of
the original 53 ELF site rows. The exact callback and containing-function
names find a direct IR store for 51 rows. The other two have concrete
first-use forms: mask_and_ack_8259A feeds a PHI in init_8259A; start_secondary
feeds a constant ptrtoint expression. [first-use-gaps.json](first-use-gaps.json)
preserves those actual LLVM records. Their later SSA/constant uses were not
followed by this first-use reader. They are unjoined sites, rather than
evidence that the ELF stores disappeared or lack lifetime obligations.

A subsequent read of the two original definitions in retained module 532
resolves both named transport paths manually. In init_8259A, the PHI at
line 54 feeds the store to i8259A_chip field 7 at line 84. In native_kick_ap,
the constant ptrtoint is directly stored to initial_code. The unmodified
function excerpts and [manual-transport-paths.csv](manual-transport-paths.csv)
retain these paths. Together with the 51 direct joins, all 53 old ELF
direct-store rows now have corresponding IR path evidence. The automatic
first-use comparison remains 51/53; this focused manual read does not
silently extend its algorithm to other PHIs, constants or aliases.

The former 186 producer-table bindings and 45 reviewed handoff-contract sites
remain separate evidence classes. This exact direct-store comparison does
not transfer its 51 matches to those 231 rows or establish their full closure.
The ext4_end_io_rsv_work store inside ext4_alloc_inode is present in the full
run as well as the pilot.

[full-2519](full-2519/summary.json) retains all 692 compressed per-module
use-list exports and the complete module inventory. The compressed exports
total 3,495,340 bytes. Original queue paths and the worker log remain linked
beside [result-2519.json](result-2519.json). No guest or compilation followed
the pilot, and no input was replaced or removed.

This census observes first-use edges in the retained final IR. It does not
follow a stored pointer through subsequent loads, copies, control-flow merges,
API internals or object instances, and therefore does not complete alias or
escape closure. It supplies no acquisition/drain proof, callback execution
witness or physical reclamation measurement. The conservative retention and
observed object-callback results from Native 2512/AOT 2515 remain separate.
Images, benchmark settings, paper and design are unchanged.
