# Component preparation storage

Question: can the retained component inputs and raw evidence fit below the requested 90% volume use before another preparation?

Jobs 2162/2167/2168/2169 operate on completed ext4 and loop intermediates with 24 parallel workers and libzstd. results.csv and the four original JSON records give exact file and volume sizes. Compression retains the original bytes as .zst representations; runtime files and recorded consumer inputs stay readable in place. Private copies of unbound objects are compressed; bound runtime objects remain unchanged. New producer copies of the same unbound object use the existing shared-file helper.

| Action | Files | Before bytes | After bytes |
|---|---:|---:|---:|
| Initial intermediates, 2162 | 6,690 | 24,845,467,684 | 9,973,889,875 |
| Unbound object copies, 2167 | 5,210 | 28,361,209,792 | 4,795,944,308 |
| Restore referenced package IR, 2168 | 2,605 | 4,240,702,342 | 10,540,100,684 |
| Unreferenced load IR, 2169 | 2,605 | 10,539,299,332 | 4,240,281,494 |

The first selection incorrectly assumed the filename load.bc identified the consumer input; entries.json actually records package.bc. All 2,605 referenced IR files were restored before consumers, and the selection now reads actual load_ir/ir references before compressing unused files. Raw bytes remain recoverable throughout. This mistake and correction are part of the result.

Available volume space moves from 55,588,978,688 bytes before 2162 to 90,803,093,504 after 2169, about 84% use. Other jobs write concurrently, so per-file byte changes are exact while volume changes include those writers. The identity control estimates 8 GiB additional space from the old preparations; actual retained identity output was about 3.12 GB. Actual ext4 rerun 2173 estimates 30 GiB with baseline reuse, starts at about 84% use, and records before/after disk values. A later preparation is sized again from its retained predecessor before submission.

Conclusion: compressing unused evidence and preserving actual consumer references restores room for the next preparation. No raw evidence is deleted.

After the2173 rerun, jobs2227/2228 retain the newly unused intermediates
again:1,236 paths7,170,609,044→2,844,524,405bytes, and1,236 unbound object
paths9,645,268,576→1,622,971,056bytes. Available volume space moves
68,454,854,656→76,793,397,248bytes, about86%use, while the next identity
control writes concurrently. New unbound source/object paths can be hardlink
aliases: summed path bytes count both names, whereas volume space counts the
physical inode once. This and concurrent writers explain the difference.
Actual consumer references remain uncompressed, and raw bytes stay retained.

After 2230, jobs2235/2239 retain another 1,567 intermediate paths (11,286,309,956→4,436,777,803 bytes) and 1,384 unbound-object paths (12,913,246,816→2,161,126,172 bytes). Completed identity-unit copies2240 and upstream-unit copies2244 are retained as zstd after their compositions completed. Actual runtime load IR stays readable; future per-TU replay can restore its exact compressed inputs. Paths sharing inodes and concurrent writers remain distinct from physical volume savings. The volume is below90% before the next preparations.
