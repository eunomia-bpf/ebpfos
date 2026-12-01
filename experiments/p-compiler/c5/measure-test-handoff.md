# MEASURE test handoff to P and NOREFUSE

The full `make test` run in results/measure-development/make-test-final.log
failed runtime/tests/test_native_storage_image.py:39 while asserting that
read_native prepared without a refusal. All compiler tests passed. This is a
host fixture diagnostic, not a Linux function census or KVM execution result.

The test and kernel_global_storage_pass.cpp are being changed by the storage
workstream in this shared checkout. A current focused replay passes (raw:
results/measure-development/native-storage-recheck.log). The retained
storage.log records both ambiguous static allocation and native symbol
relocation; the final native.json now has no refusal. The first failure alone
does not identify the exact intermediate source state or prove a regression.
MEASURE changed neither file and is rerunning the full suite.

The next full suite also encountered changing assembly-test expectations:
test_asm_mc_refusal.py, test_asm_trap_context.py and test_asm_narrow_xchg.py.
The saved trace says `AssertionError: 0 == 0` while the current source line is
assertEqual(returncode, 0); the earlier loaded tests used the opposite test
while the live source was updated. This is not evidence that equality itself
failed. The full trace is results/measure-development/make-test-retry.log.
Current focused replays are being recorded separately. NOREFUSE/INLINEASM own
these test/policy changes; MEASURE changed no assembly compiler or test.

The next full run saw an older native-memory-contract expected set (including
unused scalar/address entries), while the current test expects only actual
memory users. Current focused replay passes, with the layout-source cases,
in final-failures-recheck.log. These are not M1 code changes or compiler-gain
measurements. The combined current-source full validation is in
make-test-combined.log.

The completed combined run again loaded an older native-memory-contract
expectation, now including weak_reader. The current control omits that weak
body and passes in a fresh process. The same replay reproduces V's separate
private-holder publication disagreement. Raw: make-test-combined.log and
combined-failures-recheck.log in results/measure-development/. The complete
compiler suite passes, but the complete make test does not.
