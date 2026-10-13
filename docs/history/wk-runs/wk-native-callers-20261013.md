# Native caller failures in completed WK 212637

Raw: `results/wk-20261012T212637Z/native-caller-failures/`. [CSV extract](wk-native-callers-20261013.csv).

The completed, audited eleven-entry run has 342 original callers with compiler-marked native imports. Forty-five admit their own bodies, leaving 297 without own-body admission. This readback adds no compiler work, KVM loads, admission or closure gain. The completed headline stays 18,314 compiled / 3,243 own-body admitted / 2,905 closure-complete, with BusyBox 55/1,012.

Native-set callers without own-body admission (297): `dependency not compiled` 179 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 44 (SC); `codegen: only small returns supported` 9 (V); `btf_prototype: arg## byte buffer cannot erase provenance or typed write authority` 7 (V); other causes 58.

The 297 partition into 71 uncompiled, 192 unchecked and 34 named body rejections. Missing dependencies and checks that stop before a body are not rejections of that body. The cause ranking uses normalized causes alone; idiom sets do not divide it. The remaining 58 callers are fully enumerated in the CSV, including assembly, provenance, ownership and verifier-limit stops. Owners follow WK's existing cause classifier.

The compressed readback scripts select callers from the retained prepared graph and original verdict flags, then recover their actual compiler and KVM receipts from the completed run's cache manifest. Receipt copies and the final `ranking.json.gz` are ordinary PVC files. The object lookup joins actual prepared-object content hashes to the image/BTF, loader and authority protocol; it preserves the receipt's real originating load ID. Other loads' named rejections are joined in load-ID order. The original admission flags agree, and the cause partition sums to exactly 297. The graph excludes only compiler-marked native import edges.

Future full reports calculate this ranking automatically, publish it in STATUS and the analysis CSV, and retain normalized causes beside function verdict flags for later readbacks.
