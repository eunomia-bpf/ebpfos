# A socket queue can retain a file with no installed descriptor or active call

The [queued SCM_RIGHTS prototype](../../experiments/proto/scm-rights-queued-file/README.md)
ran 36 native KVM cases with ring/linear objects. After sending a reader,
closing its only installed descriptor, closing the sending socket and holding
the receiver queue for 30 ms, the reader file remained present in every case.
There was no read entry, active read body or registered wait during that hold.

The trap is counting only descriptors and entered calls when deciding whether
a component's operations can retire. A queued ancillary file reference still
owns the original open file description. Closing the sender does not clear
the receiving socket's queue. Twelve full receives installed a descriptor that
retained the original method/layout and read matching bytes; final descriptor
close released the reader. Twelve receives without ancillary space reported
`MSG_CTRUNC` and released it. Twelve receiver closes dropped the queued owner
and released it as well.

The source accounts for those owners. In
[scm_fp_copy](../../kernel/net/core/scm.c), `SCM_RIGHTS` obtains a file reference
with `fget_raw`. [unix_attach_fds and unix_scm_to_skb](../../kernel/net/unix/af_unix.c)
move the file list into a message queued on the receiving socket. Full receive
uses [scm_detach_fds](../../kernel/net/core/scm.c) to install descriptors, while
truncation drops uninstalled files through `__scm_destroy`. Receiver close
purges messages in `unix_release_sock`; the message destructor also destroys
the file list. Preserve those native reference and cleanup paths when compiling
the socket and file components; a descriptor census is not an ownership census.

The [analysis and CSV](../../experiments/proto/scm-rights-queued-file/analysis.md)
record all outcomes, timings and retained compressed raw. Reader presence is
an endpoint-lifetime observation, not a full reference count. The companion
writer kept each allocation alive for inspection, and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
single-process diagnostic does not exercise eBPF, code replacement, Unix-socket
reference cycles or global code retirement.
