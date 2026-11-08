# Conditional exception-table fault-load fallback (2026-10-04)

The existing `EX_TYPE_UACCESS` scalar-load rule tried both stock nofault
readers even when the user reader succeeded. The section pass now calls the
kernel reader only after a user-reader failure, merges the loaded value in
LLVM SSA, and follows the recorded exception-table fixup only when both
readers fail. It preserves predecessor labels for PHIs in the normal and
fixup blocks. This changes the order of effectful helper calls without
changing verifier semantics.

The section fixture passes `opt -passes=u-section-conventions,verify`; a
native mock executes user success, kernel fallback success, and both-fail
fixup. Extracted real `copy_from_kernel_nofault` IR also passes LLVM verify
with four loads lowered (`results/u-sections-20261003/conditional-real-verify.log`).

The previous matching-image canonical run used the same 999 BusyBox-executed
functions, Clang/LLVM 18.1.3, pinned P revision
`33455a62f7e1814dcbfb484e1d00ba9f8b51afa3`, and guest feature vector
as `canonical-fullfeatures`. All 999 compilation rows completed: **261 BPF
objects and 94 stock-verifier admissions before and after**, with no changed
case. The last 61 objects were loaded after the exact image (SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`)
was recovered. Real four-vCPU KVM guest batches completed with QEMU exit 0
and begin/end markers. One guest printk split a PASS line, so that object was
rerun alone and admitted with `LOAD_RESULT 0` in `guests/4/guest.log`.
`copy_from_kernel_nofault`, a rewritten root, still passes the stock verifier.
Raw candidate coverage, compiler logs and guest logs are in
`results/u-sections-20261003/canonical-conditional/`. Generated assembly,
intermediate IR, and completed initramfs files were removed to save disk.
Synthetic-entry admission is not live execution; arena isolation is not
verification.
