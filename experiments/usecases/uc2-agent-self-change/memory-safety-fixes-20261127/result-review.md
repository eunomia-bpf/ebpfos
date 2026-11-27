# Independent result review, 2026-11-27

Reviewer: matrix_result_review. Read-only inspection of the fixed plan,
selection and producer tables, all 77 ordinary verdict records and original
controls, the preflight and remaining site reports, retained upstream patch
reports, projected old/new sources, producer metadata and queue receipts.
No new execution, producer, replay, checker or paper edit was performed.

## Judgment

- Run status: incomplete for a fully classified 80-half verifier comparison;
  all 40 selected pairs have terminal pipeline outcomes and the available
  observations are valid. Three halves fail production and two fail symbol
  resolution before code analysis. This is not a missing job to rerun.
- Tested hypothesis: inconclusive for fault-specific refusal of these Linux
  bugs. No demonstrated refusal names the reported faulting access. One raw
  refusal-to-admission transition exists, with important input-contract and
  fault-location limits below.
- Research value: supporting evidence about the current producer/verifier
  boundary; not an independent safety proof or performance result.
- Paper impact: mechanism and selected-corpus boundary, not a direct thesis
  challenge. Paper edits remain paused.
- Next paper decision: retain the complete transition table and limitations;
  do not claim detection of the upstream faults or general bug prevalence.
  Return to the retained agent loop. These results do not authorize a repeat.

## Independently recomputed accounting

The fixed CSV contains 40 function pairs from 27 upstream commits. Producer
records cover 80 halves: 77 produced function entries, three producer failures.
There are 34 commit/translation-unit groups. MS031's two preflight entries
are included once; the remaining replay supplies 75 distinct entries.

| Ordinary paired outcome | Pairs |
| --- | ---: |
| Both rejected | 32 |
| Both verified | 4 |
| Old rejected, new verified | 1 |
| Old verified, new rejected | 0 |
| Both symbol-resolution infrastructure failure | 1 |
| Production incomplete | 2 |
| Total | 40 |

The 77 real ordinary rows contain 66 rejections, nine verified rows and two
load-infrastructure rows. The latter are MS002 copy_process, both stopping
at missing mm_init.__key with processed instructions zero. MS006-new lacks
inet_connection_sock.unhashed_state in the configured headers; MS039-old/new
historical filemap_map_pages bodies fail API compatibility. None of these
five rows is a verifier refusal of the Linux fault.

All 77 ordinary records have diagnostics, untruncated logs, unambiguous
submitted captures and executed BPF_PROG_LOAD syscalls. Every direct errno
matches its unchanged-exporter control errno. The two infrastructure rows'
control label is merely rejected; their direct diagnostics establish the
more precise infrastructure classification. Syscall execution is loading,
not execution or publication of the selected kernel function.

The site report separately has 69 rejected, four accepted and four open.
It includes baseline-control and correspondence findings; those totals must
not replace ordinary admission counts. MS010-new is ordinary verified but
site rejected because its old baseline control rejects. MS031-new is open,
not rejected by ordinary verification. Site acceptance of unchanged old
inputs is reflexive, not validation of the Linux bug's absence.

## The one transition is not a demonstrated UAF detector

MS010 tcp_sk_exit_batch uses upstream commit 647b81ddefc6364290e67bf33c89d54971f8995e.
Its old normalized PC8, tcp_ipv4.c:3559, reads R7+1048 to obtain hashinfo
before calling inet_pernet_hashinfo_free. It rejects R7 as ptr_or_null.
The independent upstream report instead identifies a TIME_WAIT teardown race:
inet_twsk_kill continues using ehash/hashinfo after the purge has missed it
and tcp_sk_exit_batch frees the private structures. The fix adds a grace
period and changes refcount handling. The nullable list-member read is not
the reported concurrent use of freed ehash in inet_twsk_kill.

The entry abstraction also changes: the old log begins R1=trusted_ptr_list_head;
the fixed log begins R1=mem(sz=16). In the fixed log list-derived R7/R8 values
become scalar and their +1048 dereferences are admitted; C/D/E notes are
retained. Both halves have native_sequence=true. Producer metadata uses the
same recipe, original=False and no codegen options on both sides, so this is
an observed difference in generated inputs, not evidence of a manual grant.
The cause of that abstraction difference has not been isolated. Report the
raw transition, but do not attribute it to detecting the timing/lifetime bug
or to equivalent input contracts. No rerun is needed for this honest bound.

## Both-admitted pairs and early refusals

The four both-admitted pairs are MS003 dup_task_struct, MS005 inet_csk_accept,
MS030 ext4_find_inline_entry and MS031 ext4_group_desc_csum. The nine verified
halves include native sequences in MS030-old/new and MS010-new; the other six
are marked non-native sequence. Admission applies to these actual submitted
packages and configured entry contracts, not complete callee or source proofs.

For example MS005 changes the Fast Open acceptance decision, whereas the
reported fault writes through reqsk_fastopen_remove. MS030's reported OOB
access is in ext4_search_dir, and MS031's is in crc16. Those are not rejected
by these both-admitted caller entries. MS003 participates in the task lifetime
fix alongside copy_process, whose two halves cannot resolve their symbol.
Do not treat those separate functions as independent full-fix experiments.

The 32 both-rejected pairs stop at early root, field, list, callback or
nullable-pointer accesses. Source/patch comparisons provide no demonstrated
fault-site match. Examples: MS001 rejects sockaddr memory at af_inet.c:500
before the reordered put_port cleanup associated with tcp_diag_dump's UAF;
MS019 rejects xattr.c:1644 before the memmove offset path; MS024 rejects the
directory entry at dir.c:87 before the patch's dotdot boundary condition;
MS032 rejects the initial inode-state bit access before ext4_find_extent's
reported OOB read. MS040's listener root rejects before the reported NULL
write in reqsk_fastopen_remove. A source comment xattr.c:0 for MS026 cannot
supply a precise source line; retain the PC and mark line correspondence
unknown. Unrelated refusal is not evidence that the real Linux bug was caught.

## Identity, scope and retention

All 34 group old/new source differences are nonempty and follow the selected
upstream change direction; current configured source projection and the two
historical-body substitutions remain distinct provenance cases. MS009 and
MS010 source diffs confirm the actual roots despite lexical hunk-label misses.
The historical MS039/MS040 bodies use current configured surrounding types;
they are not complete historical kernel executions. MS039 compatibility
failures correctly remain in the matrix. The earlier reversed projection
screen is invalid and is not included in these counts.

The corpus is selected by available upstream memory-bug reports, Fixes tags,
image membership and compatible source construction. Functions, commits and
faults are different populations, and missing item6 samples do not prove lack
of reachability. Frozen headers, callee boundaries, native sequences, abstract
entry inputs and untested inter-thread behavior limit interpretation. There
is no unsafe-body execution, publication/restoration measurement or timing
claim in this matrix. Preserve all failures, raw guest output, exact inputs,
normal controls and reports. No blocking defect prevents publication of this
bounded record; claims of fault-specific detection would exceed its evidence.

## Final table review

Read the resulting ordinary-verdicts.csv (80 halves) and paired-verdicts.csv
(40 pairs) against the independent accounting above. Counts, direct/control
classifications and diagnostic PCs agree. Verified rows correctly leave the
refusal PC blank instead of mislabeling the last successful instruction as a
refusal. Interpret fault_site_refusal=no as no matching refusal in the
observed diagnostic, not a proof of universal nondetection or unreachable
bug code. For MS026 the normalized PC is known but the printed source line
is zero; exact source-line correspondence remains unknown. The reported
fault is in a different xattr traversal root, so this nullable setup refusal
is not positive detection evidence.

For a paired field interpreted over both halves, MS006 should be unknown
because its fixed half fails production; retain no on its observed old
half. That makes MS002/MS006/MS039 the three pairs without a complete pair
of code-verifier outcomes. This is a presentation clarification, not a new
run, promotion rule or experimental gate.

The completed sites report was readable during this review. Its queue job
receipt had not yet been confirmed by the reviewer; a report file's existence
alone is not terminal queue evidence. The parent should retain job2101's
actual terminal receipt before claiming that processing step complete.

Parent closeout: original2099 and2100 have terminal rc0 receipts now
retained in matrix-review. Redundant2101 was stopped with receipt1/Pueue
Killed, although its worker also emitted a compact result summary. Reporters
share the same output path, so the retained full report is not attributed to
a specific final writer; all use the same75 retained inputs. The killed job
is not counted as another successful review or a new experiment. No review
process remains. MS006 paired correspondence was changed to unknown and
MS026 source-line uncertainty was made explicit.
