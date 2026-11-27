# Sixth source version: Redis read and write iterator handling

R5 report 1951 retained a concrete misaligned stack access in tcp_sendmsg:
copying the entire iov_iter produces a u32 store at fp-133. This version
avoids that aggregate copy. copy_from_iter advances the actual caller-owned
iterator, then Linux iov_iter_revert undoes exactly the successfully copied
byte count before tcp_sendmsg_locked runs. The existing global mutex remains
held across inspection and transmission; inspection itself holds no socket
lock. UBUF and IOVEC are supported by the original revert implementation,
including partial copies and segment crossings. Only the original send
advances the iterator seen by the caller. This is source code, not a new
compiler lowering, contract, unaligned-access rule or verifier relaxation.

Redis 7.2.5 src/socket.c connSocketRead calls read; connSocketWrite and
connSocketWritev call write/writev. Source:
https://github.com/redis/redis/blob/7.2.5/src/socket.c . The retained guest
version identifies 7.2.5. Frozen kernel net/socket.c sock_read_iter initializes
msghdr with msg_iter and msg_iocb only, so msg_get_inq is zero. This version
omits the unused ancillary footer and direct msg_get_inq read. Its explicit
application premise is plain TCP Redis read(2), with TCP_INQ and timestamps
unrequested; it is not a replacement for arbitrary recvmsg ancillary users.
That premise still requires confirmation in the execution setup before any
publication. Peers retain the image function through the cgroup scope.

The earlier ordinary and site refusals remain in the ledger. In particular,
private map-state write provenance and close's new C/D relaxation notes are
not resolved by these I/O changes. No site grants, synthetic pointer facts,
new Native wrapper, trusted publication or performance claim are introduced.
Compile the same component once with the existing producer, then report the
new objects' ordinary and site outcomes before considering execution.
