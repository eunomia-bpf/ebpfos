# Sized global byte-buffer contract

Raw: `results/v-buffer-contract-20261012/` (`evidence.tar.gz`, `identity.json.gz`). [Key CSV](BUFFER-CONTRACT-20261012.csv). Kernel patch: `e538a77cc8a35f90582decefc2301e79445fe9a1`.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Generic source byte-buffer/count arguments; shared kfunc size checks on compiled global calls; opaque unchanged-base/count forwarding to REP | WK two-hub measurement and next containing full run pending | 8,192/8,192 separate-native REP pairs match; 1,432 distinct outputs |

The final four-vCPU KVM image passes 29 load-only controls: six admissions and 23 expected refusals. Rejected programs are never executed. Caller checks cover span, mutability, NULL, typed write authority and untrusted provenance. Independent bodies gain no direct memory extent: only the unchanged scalar count and original pointer base may forward to a checked size consumer. User addresses stay scalar. Callback/freplace paths without these preconditions reject. Existing stack liveness and size budgets are retained. The compiler describes source use without changing executable IR; two positive/six excluded host cases are idempotent, and the legacy image emits no new tags.

The native oracle boots canonical original Linux separately. The BPF guest loads the compiled global REP family (317 instructions, three functions, two globals), then compares remaining counts and destination observations for lengths 0–64, private valid ranges, one-byte forward overlap and zero-length NULL. This does not test the copy hubs' fault paths or establish whole-image admission.

Candidate image SHA256 `8d816ff92c1c8ea12dde7fe1a0289eddcc2b34734b5a0fea92ad353683c4a87f`; native image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`. LLVM 18.1.3. Canonical configuration delta is empty. Candidate source is the archived kernel base `0243138642ac25d1c6e8d4f157f03e7bd9dc9823` plus the five exact patch files; subsequent shared kernel commits are not silently included in this image. Compiler instruction/operation plugins use committed snapshot `fe4640aced1f81fc53d95a448a6f3b82c161c5fc`; the type plugin includes the owned rule. Raw identifies commands, plugins, actual images and all cases. Canonical assets remain in place.

Earlier attempts are retained: removed affine candidate, missing `off` build, linker exit 137, incomplete build5, Python import shadowing, executable-mode boot panic, missing-tag ERR_PTR guest oops, unavailable/invalid freplace prerequisites, checksum stack overflow and wrong global root name. Their partial results are not added to the final counts.

Source audit finds that nofault wide-load failures store retained outputs before cleanup, and its 8/4/2/1-byte copy order differs from byte REP under overlap and faults. Those effects remain required. A fresh kfunc memory-pointer return would lose stack provenance; no such return or native tail algorithm is introduced. Actual scoped hub rows determine the next barrier.

WK’s [first selected-hub attempt/CSV](../../docs/history/wk-runs/wk-hubs-20261012T075907743236Z.md) stops before compilation because source capture omitted `tools/kvm_guest.py`. Capturing that committed dependency fixes the import; seven snapshot/cache host tests pass (raw `hub-snapshot-repair.log.gz`). No KVM verdict comes from this attempt.
