# Historical same-name import expectation

This exact fixture and LLVM specification expected the production importer
to reject changed enum types. Frozen commit `8f4742bd1d` instead treats
equal decoded function names as one source function before comparing types.
The November 19 host failure is retained in the test result CSV and raw log.

The current control is [verifier/test_btf_c_enums.py](../../../verifier/test_btf_c_enums.py):
header emission and matching imports are tested, production negative outcomes
are recorded, and full graph rejection is tested only in the disconnected
standalone comparator. The production limitation remains; no compiler check
is restored. This archive is excluded from test discovery.
