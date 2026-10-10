# Peeking at a queued file can create owners without consuming the message

The [repeated-peek prototype](../../experiments/proto/scm-rights-peek-owners/README.md)
ran 36 native KVM cases with ring/linear objects. Every `MSG_PEEK` left the
tagged datagram readable. Full peeks installed two distinct reader descriptors
per case in 24 cases. Both retained the original layout/method and read
successive checked payloads from the same object. After queue removal and
first-descriptor close, the second descriptor still owned the file; it remained
alive during a 30 ms hold and released on final close.

The trap is treating a non-consuming receive as free of ownership effects.
Message consumption and descriptor installation are separate effects. Removing
the queued owner cannot undo references already installed by peeks. Twelve
controls peeked without ancillary space: each returned `MSG_CTRUNC` and installed
no fd, while leaving the original queued owner alive. A consuming no-space
receive, by contrast, removed the queued owner while retaining any descriptors
installed by earlier peeks.

In [Unix datagram receive](../../kernel/net/unix/af_unix.c), the non-peek path
detaches the queued file list; the peek path calls `unix_peek_fds` to duplicate
it instead. [scm_fp_dup](../../kernel/net/core/scm.c) takes a reference to each
file. [scm_detach_fds](../../kernel/net/core/scm.c) installs those it can return
and destroys the temporary list, while
[receive_fd](../../kernel/fs/file.c) retains the file for its newly installed
descriptor. Preserve these reference effects when compiling socket operations;
neither a peek nor a queue purge is an inverse for every installed reference.

The [analysis and CSV](../../experiments/proto/scm-rights-peek-owners/analysis.md)
document all outcomes, timings, raw output and one repaired console-message
interleaving. Reader presence is a lifetime observation, not a reference count.
The companion writer kept each allocation inspectable and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
native diagnostic executes no eBPF or component replacement and does not prove
global code retirement.
