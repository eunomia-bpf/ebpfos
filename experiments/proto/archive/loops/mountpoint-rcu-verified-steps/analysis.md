# Mount choice before an odd-sequence wait

`results/proto-mountpoint-rcu-20261013-preflight/` contains one canonical leaf
extraction and the configured IR. It exposed two source loops and the three
output stores: the two path pointers precede the wait; the output sequence
follows it. It is preparation evidence, with no execution claim.

`results/proto-mountpoint-rcu-20261013-01/` contains the frozen C++ sources,
unchanged generic cut, assembly plugin, compressed original/transformed IR,
objects, build commands, and two separate completed KVM runs. The native
guest executes 322 original stable controls and 322 observed source calls.
The compiled guest admits both returning forms, then executes 322 cases per
form. Both guest return codes are zero. This first pair completed without a
driver or adapter repair.

The completed WK table gives the selected failure and a direct edge from
the traced `handle_dots` caller. Its 843 overlapping graph paths are selection
context only. The compacted historical archive is read in place from
`results/wk-history.tar.gz`, nested member
`wk-history/wk-20261012T212637Z.tar.gz`. No full compilation or admission batch
was run. Selection and all inputs are retained with this prototype.

The uncut body rejects for an infinite loop at instruction 79 after 124
processed instructions. The same private adapters with the two taken back
edges replaced by pending returns admit at 547 processed instructions;
the sixteen-call group admits at 610. The 1,000,000 limit is unchanged.
The verifier explicitly checks the named global step for any arguments
matching its prototype, and also checks the group independently. This
prototype's contract remains private scalar-address data, not a contract
for arbitrary live Linux mount pointers.

All 644 compiled comparisons preserve 95,396 ordered memory events:
93,812 reads and 1,584 writes. Full normalized input/output images match;
each entry's trace prefix and current output fields match, including all
26,251 pending returns. True and false source outcomes are both covered:
264 / 58 per form. False outcomes retain the original path and sequence.
The one-step form returns pending 6,794 times at the ancestor edge and
17,952 times at the wait edge; the sixteen-call form returns pending
383 / 1,122 times. Original Linux stable controls agree with the same final
return/output model as the scheduled observed source calls.

The permanently odd controls are especially useful for U. After 64 entries,
both forms remain at the wait header. They have performed both path stores,
but no sequence-output store and no final-result publication. This rules out
restart-from-entry behavior in the measured wait. It does not prove lifetime,
ordering or fairness for concurrent kernel writers.

The README records the exact original blocks, conditions, predecessor
stores, direct resumption and all 22 existing full-width cells. The source
has no iteration cap. Diagnostic driver/observer limits fail rather than
publish a shortened source result. The image is the reused dirty diagnostic
Linux #63 image recorded in [context.csv](context.csv), with the unchanged
verifier and JIT; current WK image admission and closure gains are unmeasured.
