# Cut the retry; keep the small atomic attempt inline

`results/proto-uprobe-attempt-20261015-01/` contains the first completed pair
of real KVM boots, the selected canonical source, generated IR/objects,
compiler commands, native disassembly, complete guest output and raw verifier
logs, all compressed. The run executes complete original `try_get_uprobe`
separately from its cut forms. Its historical BusyBox worklist cause is
complexity; the private uncut control actually rejects for an infinite loop
at instruction 17 after 41 processed instructions. These are different
checker/input contexts, not a claimed recovery of the historical WK verdict.
The latest completed scoped table has no row for this function.

The ordinary back-edge cut admits a 104-byte step at 748 processed
instructions. Outlining only one wrapping increment/exchange attempt admits
at 751; BPF slots rise 483→486 and JIT bytes 2,391→2,415. The helper receives
the interior count address and expected i32, returns the observed word, and
is independently verified. The caller retains the failed-zero exit, source
barriers, saturation store and parent-pointer selection. Both use exactly
thirteen words and the same failed-nonzero edge, with word 9 copied to word
10 before pending. Sixteen outlined calls admit at 799, with 162 pending
returns versus 4,563 for either single-step form. No timing claim follows.

All 540 native originals match their observed clones and independent model.
All 1,620 compiled comparisons match NULL or the exact parent pointer,
76,257 ordered events, all final 1,024-byte input images and 9,288 complete
32-word pending snapshots. The count is parent+24, so confusing the interior
address with the returned parent would fail the result comparison. There
are 135 failed-zero exits, 120 saturation stores and 12 successful wrapping
increments; retrying after zero or moving saturation before the exchange
would change observed effects. All prefix, provider, done/invalid and ptrace
checks pass. The results are in the adjacent small CSVs; `extract.py` checks
the compressed histories and independently models every saved word.

The reused image is Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
with approved generic checker extensions. LLVM/BPF is 18.1.3/v3; all logs
retain the unchanged 1,000,000 work limit. Each guest has four CPUs/1 GiB.
The existing MC plugin is reused from the preceding reference-count raw
archive, not rebuilt or modified. Neither canonical images nor IR/BTF are
copied. The 3.9-MiB compressed raw root retains all consumed narrow inputs;
temporary work is removed and no `.build` tree is created.

U should retain the cut and inline attempt for this source shape. This is a
new proof-boundary comparison, not another claim that the already measured
reference-count retry idiom is new. Private address adapters and staged
interference leave typed live object bounds, lifetime, concurrent ordering,
legal continuation context and compiled-runtime completion open. There is
no whole-image admission gain, BusyBox execution or replacement claim.
