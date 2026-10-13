# Late enclosing writer selection

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Re-check the existing bounded enclosing-writer proof after instruction lowering | Pending WK; `internal_container_klist_get` now selects checked non-null 504-byte memory instead of its prepared nominal contract | 2,048 separate-native KVM pairs, zero differences; baseline and 40-byte map callers reject |

The last V enclosing-object regression has extent 0 before existing atomic
binding and 504 afterward. Type selection now reuses that complete proof,
independently per argument. Declarations retain prepared contracts; unresolved
calls, escapes and unproved writes keep their obligations. Host controls pass.
Original instructions and the matching generic family instructions are unchanged;
older family modes also match. No new KOperation, kernel change, per-CPU change,
whole-image run or original-function load loop.

The shared record/byte control uses an existing atomic operation, with native
Linux run separately. Eight globals verify at 560 processed instructions;
baseline rejects at 68, short map at 67, both before BPF execution. A stack-offset
control was admitted and intentionally differed in 63/64 cases; it is not a
short-object rejection because stack storage has no C allocation boundary.
Initial typedef-mismatched and incomplete MC diagnostics remain in raw.
LLVM 18.1.3; L1 `11d33b167c3e`, native `b068d04e3e74`; limits unchanged.
[CSV](LATE-ENCLOSING-WRITERS-20261013.csv) cites compressed raw
`results/v-late-enclosing-writers-20261013/raw.tar.gz`. WK measures original recovery.
