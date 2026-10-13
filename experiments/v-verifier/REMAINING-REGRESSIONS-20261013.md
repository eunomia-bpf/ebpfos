# Remaining type regressions

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing checked numeric-output extent, supplied by the measurement entry | `__uuid_parse`: scoped admission; containing WK pending, no new-rule attribution | No new differential; no compiler rule changed |

LLVM18.1.3, WK image `533673dfcfd0`: the cached `184705Z` UUID body
admits at 1,609 processed instructions with its existing 256-byte output
contract. Both the current frozen WK driver and the pushed V driver supply
that extent. This does not establish its real callers' 16-byte buffers.
`__add_preferred_console` stops at ELF opening (`-ENOENT`) without its linked
dependency; its body is unmeasured. Neither original was executed.

The exact saved `140427Z` stops remain: `kthread_probe_data` accesses the
maybe-NULL current-task pointer at instruction23 in its inlined pagefault path
(U binding); `timer_list_next` writes through the scalar private iterator,
first rejected at instruction14; `extract_package` adds an unknown table
offset to its nullable battery argument at instruction42.

**VMA still stops:** unchanged callbacks151/152 reject scalar parent/child
reloads at instruction12 before reaching rotate. Its separate leaf admission
does not close the real caller path. No pointer-storage authority was added.

[24-row CSV](REMAINING-REGRESSIONS-20261013.csv) cites compressed raw
`results/v-remaining-regressions-20261013/`: two scoped loads, selected saved
receipts, derived inputs, exact commands and artifact hashes. No whole-image
preparation/load batch or new test fixture was created.
