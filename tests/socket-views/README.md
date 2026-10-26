The socket observer holds a real socket file while a kernel worker reads its
operations and calls the mmap method 64 times. The version body has no added
instrumentation. `workload.c` covers creation, listener inheritance, descriptor
transfer, creator exit and explicit revocation through the Session library and
`tools/rt.py session` command.

`queued.c` and `runtime.process.socket_queue_check` keep SCM_RIGHTS messages
unread after their creators exit and their views are unlinked or revoked.
Full delivery peeks descriptors, closes the duplicates, then consumes the same
objects. Truncated delivery sets MSG_CTRUNC; closing an unread channel tests
queue disposal. The messages retain code until their file references are
released, and module removal succeeds while the global receivers remain alive.
Transport sockets are created after clearing selection. Separate native boots
compare functional results for all three cases. Counts of undelivered rights
are not kernel free counters. These tests do not cover arbitrary descriptor
cycles. [Steps and CSVs](../../experiments/rt-linking/socket-queue-20261026/analysis.md).
