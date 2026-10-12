# Packed buffer contracts

Raw: `results/v-packed-buffer-contract-20261012/`; [key CSV](PACKED-BUFFER-CONTRACTS-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Remap byte-count annotations with the physical scalar-packet ABI; refuse counts moved into packet storage | Original gains pending WK; generic `packed_span` changes from caller rejection to independently admitted | 2,048 separate-native KVM observations, zero differences |

WK's formatter regression exposed an unchanged `arg:sz:2` pointing at format flags after packing. Its false inference was removed in `44923562b`; this repair preserves valid relations during the same ABI change, including an unmoved pointer whose count moves. Four focused cases and the existing ABI suite pass. Old/new executable instructions match. The old rule rejects the identical forwarding control because its size index names a pointer; the candidate checks its call and admits both globals, processing 1,689 instructions with the unchanged million-instruction limit.

The direct-access attempt rejects on a nullable source and never executes. The passing control forwards to the existing fixed-width copy, including zero-count NULL calls; it establishes no new dynamic callee bound. LLVM 18.1.3, four CPUs, separate native Linux; image identities and failed attempts are retained. No new KOperation, kernel change, full run, original-body recovery or BusyBox gain is claimed.
