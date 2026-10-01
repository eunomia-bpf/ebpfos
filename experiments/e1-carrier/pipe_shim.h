/* SPDX-License-Identifier: GPL-2.0 */
/* Minimal type surface for source-extracted fs/pipe.c functions. */
#ifndef E1_PIPE_SHIM_H
#define E1_PIPE_SHIM_H
#define __arena __attribute__((address_space(1)))
#define __arg_arena __attribute__((btf_decl_tag("arg:arena")))
/* Clang 18 lacks __BPF_FEATURE_ADDR_SPACE_CAST: emit upstream's cast insn. */
#define E1_CAST_KERN(var) asm volatile( \
  ".byte 0xbf;" \
  ".ifc %[reg], r0; .byte 0x00; .endif;" \
  ".ifc %[reg], r1; .byte 0x11; .endif;" \
  ".ifc %[reg], r2; .byte 0x22; .endif;" \
  ".ifc %[reg], r3; .byte 0x33; .endif;" \
  ".ifc %[reg], r4; .byte 0x44; .endif;" \
  ".ifc %[reg], r5; .byte 0x55; .endif;" \
  ".ifc %[reg], r6; .byte 0x66; .endif;" \
  ".ifc %[reg], r7; .byte 0x77; .endif;" \
  ".ifc %[reg], r8; .byte 0x88; .endif;" \
  ".ifc %[reg], r9; .byte 0x99; .endif;" \
  ".short 1; .long 1" : [reg] "+r"(var))

typedef unsigned long size_t;
typedef long ssize_t;
typedef unsigned int __poll_t;
typedef _Bool bool;
#define true 1
#define false 0
#define NULL ((void *)0)
#define SEC(x) __attribute__((section(x), used))
#define noinline __attribute__((noinline))
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x) = (v))
#define unlikely(x) (x)
#define PAGE_SIZE 4096
#ifdef E1_USE_L1_EFFECTS
#define E1_PAGE_ALLOC_PAGES 2
#else
#define E1_PAGE_ALLOC_PAGES 1
#endif
#define EAGAIN 11
#define EFAULT 14
#define EPIPE 32
#define ENOBUFS 105
#define ENOMEM 12
#define EXDEV 18
#define ERESTARTSYS 512
#define SIGPIPE 13
#define SIGIO 29
#define POLL_IN 1
#define POLL_OUT 2
#define EPOLLIN 0x001
#define EPOLLOUT 0x004
#define EPOLLERR 0x008
#define EPOLLHUP 0x010
#define EPOLLRDNORM 0x040
#define EPOLLWRNORM 0x100
#define FMODE_READ 1
#define FMODE_WRITE 2
#define O_NONBLOCK 04000
#define O_DIRECT 040000
#define IOCB_NOWAIT 8
#define IOCB_NOSIGNAL 16
#define PIPE_BUF_FLAG_PACKET 0x08
#define PIPE_BUF_FLAG_CAN_MERGE 0x10
#define PIPE_BUF_FLAG_WHOLE 0x20
struct page { unsigned int refs;
#ifdef E1_USE_L1_EFFECTS
  unsigned char data[PAGE_SIZE];
#endif
};
struct e1_wait { unsigned long lock;
#ifdef E1_USE_L1_EFFECTS
  unsigned int slot;
#endif
};
struct pipe_inode_info;
struct pipe_buffer;
struct pipe_buf_operations {
  int (*confirm)(struct pipe_inode_info __arena __arg_arena *, struct pipe_buffer __arena __arg_arena *);
  void (*release)(struct pipe_inode_info __arena __arg_arena *, struct pipe_buffer __arena __arg_arena *);
};
struct pipe_buffer {
  struct page __arena __arg_arena *page;
  unsigned int offset, len;
  const struct pipe_buf_operations __arena __arg_arena *ops;
  unsigned int flags;
  unsigned long private;
};
union pipe_index {
  unsigned long head_tail;
  struct { unsigned int head, tail; };
};
struct pipe_inode_info {
  unsigned long mutex; struct e1_wait rd_wait, wr_wait;
  union { unsigned long head_tail; struct { unsigned int head, tail; }; };
  unsigned int max_usage, ring_size, nr_accounted;
  unsigned int readers, writers, files, r_counter, w_counter;
  bool poll_usage;
  struct page __arena __arg_arena *tmp_page[2];
  unsigned long fasync_readers, fasync_writers;
  struct pipe_buffer __arena __arg_arena *bufs;
  struct pipe_buf_operations anon_pipe_buf_ops;
};
struct file { struct pipe_inode_info __arena __arg_arena *private_data; unsigned int f_mode, f_flags, f_pipe; };
struct kiocb { struct file __arena __arg_arena *ki_filp; unsigned int ki_flags; };
struct iov_iter { size_t count;
#ifdef E1_USE_L1_EFFECTS
  unsigned long handle;
#endif
};
struct inode { struct pipe_inode_info __arena __arg_arena *i_pipe; unsigned long i_lock; };
typedef unsigned long poll_table;
#ifdef E1_USE_L1_EFFECTS
/* Canonical component-call ABI; the harness still builds synthetic state. */
struct e1_route_frame {
  unsigned int version, flags;
  unsigned long method_id, object_id, epoch;
  unsigned int input_size, output_capacity;
  unsigned char input[128];
  int status;
  unsigned int output_size;
  unsigned char output[128];
};
_Static_assert(sizeof(struct e1_route_frame) == 304, "component frame size");
_Static_assert(__builtin_offsetof(struct e1_route_frame, input) == 40,
               "component input offset");
_Static_assert(__builtin_offsetof(struct e1_route_frame, status) == 168,
               "component status offset");
_Static_assert(__builtin_offsetof(struct e1_route_frame, output) == 176,
               "component output offset");
#define E1_SECTION "syscall"
#define E1_HANDLE(ctx) (((struct e1_route_frame *)(ctx))->object_id)
#define E1_REQUESTED(ctx) (*(unsigned long *)((struct e1_route_frame *)(ctx))->input)
#define E1_NONBLOCK(ctx) (((struct e1_route_frame *)(ctx))->flags & 1)
#define E1_FRAME_OK(ctx, method) ({                                           \
  struct e1_route_frame *e1_frame = (ctx);                                   \
  e1_frame->version == 1 && e1_frame->method_id == (method) &&              \
  e1_frame->object_id && e1_frame->input_size >= 8 &&                       \
  e1_frame->output_capacity >= 8;                                           \
})
#define E1_RETURN(ctx, e1_r) ({                                              \
  struct e1_route_frame *e1_frame = (ctx);                                   \
  long e1_result = (e1_r);                                                   \
  unsigned long e1_moved = e1_result < 0 ? 0 : e1_result;                   \
  e1_frame->status = e1_result < 0 ? (int)e1_result : 0;                    \
  __builtin_memcpy(e1_frame->output, &e1_moved, sizeof(e1_moved));         \
  e1_frame->output_size = sizeof(e1_moved);                                 \
  0;                                                                         \
})
#define E1_INIT_EFFECTS(e1_p, e1_i, e1_ino, e1_h) do {                      \
  struct iov_iter __arena *e1_iter = (struct iov_iter __arena *)(e1_i);     \
  struct inode __arena *e1_inode = (struct inode __arena *)(e1_ino);        \
  (e1_p)->mutex = (e1_h);                                                   \
  (e1_p)->rd_wait.lock = (e1_h); (e1_p)->rd_wait.slot = 0;                  \
  (e1_p)->wr_wait.lock = (e1_h); (e1_p)->wr_wait.slot = 1;                  \
  (e1_p)->fasync_readers = (e1_h); (e1_p)->fasync_writers = (e1_h);        \
  if (e1_iter) e1_iter->handle = (e1_h);                                     \
  if (e1_inode) e1_inode->i_lock = (e1_h);                                   \
} while (0)
#else
#define E1_SECTION "socket"
#define E1_HANDLE(ctx) 0UL
#define E1_REQUESTED(ctx) 16UL
#define E1_NONBLOCK(ctx) 0
#define E1_FRAME_OK(ctx, method) 1
#define E1_RETURN(ctx, e1_r) (e1_r)
#define E1_INIT_EFFECTS(e1_p, e1_i, e1_ino, e1_h) do { } while (0)
#endif
static __attribute__((always_inline)) inline bool pipe_empty(unsigned int h, unsigned int t) { return h == t; }
static __attribute__((always_inline)) inline bool pipe_full(unsigned int h, unsigned int t, unsigned int n) { return h - t >= n; }
static __attribute__((always_inline)) inline bool pipe_is_empty(struct pipe_inode_info __arena __arg_arena *p) { return pipe_empty(p->head, p->tail); }
static __attribute__((always_inline)) inline bool pipe_is_full(struct pipe_inode_info __arena __arg_arena *p) { return pipe_full(p->head, p->tail, p->max_usage); }
static __attribute__((always_inline)) inline struct pipe_buffer __arena __arg_arena *pipe_buf(struct pipe_inode_info __arena __arg_arena *p, unsigned int i) { struct pipe_buffer __arena *bufs = p->bufs; E1_CAST_KERN(bufs); return bufs + (i & (p->ring_size - 1)); }
static __attribute__((always_inline)) inline bool pipe_has_watch_queue(struct pipe_inode_info __arena __arg_arena *p) { return false; }
/* These local stand-ins are boundary crossings, not working Linux services. */
#ifndef E1_USE_L1_EFFECTS
noinline void e1_mutex_lock(unsigned long __arena __arg_arena *p) { asm volatile("" : : "r"(p) : "memory"); }
noinline void e1_mutex_unlock(unsigned long __arena __arg_arena *p) { asm volatile("" : : "r"(p) : "memory"); }
noinline void e1_poll_wait(struct file __arena __arg_arena *f, unsigned long __arena __arg_arena *w, poll_table *t) { asm volatile("" : : "r"(f), "r"(w), "r"(t) : "memory"); }
noinline void e1_wake(unsigned long __arena __arg_arena *w, unsigned int mask) { asm volatile("" : : "r"(w), "r"(mask) : "memory"); }
noinline void e1_fasync(unsigned long __arena __arg_arena *f, int sig, int reason) { asm volatile("" : : "r"(f), "r"(sig), "r"(reason) : "memory"); }
noinline void e1_spin_lock(unsigned long __arena __arg_arena *p) { asm volatile("" : : "r"(p) : "memory"); }
noinline void e1_spin_unlock(unsigned long __arena __arg_arena *p) { asm volatile("" : : "r"(p) : "memory"); }
#endif
noinline void e1_free_pipe(struct pipe_inode_info __arena __arg_arena *p);
#define mutex_lock e1_mutex_lock
#define mutex_unlock e1_mutex_unlock
#define poll_wait(f,w,t) e1_poll_wait((f), &(w)->lock, (t))
#define wake_up_interruptible_all(w) e1_wake(&(w)->lock,0)
#define wake_up_interruptible_sync_poll(w,m) e1_wake(&(w)->lock,(m))
#define kill_fasync(f,s,r) e1_fasync((f),(s),(r))
#define spin_lock e1_spin_lock
#define spin_unlock e1_spin_unlock
#define free_pipe_info e1_free_pipe
/* Read/write import surface, with typed local diagnostic stand-ins. */
#define E1_COND_BREAK() ({ __label__ e1_break, e1_continue; asm volatile goto("1:.byte 0xe5; .byte 0; .long ((%l[e1_break] - 1b - 8) / 8) & 0xffff; .short 0" :::: e1_break); goto e1_continue; e1_break: break; e1_continue:; })
#define E1_LOAD_ARENA(x) ({ struct page __arena *e1_tmp = (x); E1_CAST_KERN(e1_tmp); e1_tmp; })
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
#define GFP_HIGHUSER 0x1
#define __GFP_ACCOUNT 0x2
#ifdef E1_USE_L1_EFFECTS
#define current (pipe->mutex)
#else
#define current 0
#endif
static noinline struct page __arena __arg_arena *e1_alloc_page(unsigned int flags);
noinline int e1_page_count(struct page __arena __arg_arena *p);
noinline void e1_put_page(struct page __arena __arg_arena *p);
noinline void e1_pipe_buf_release(struct pipe_inode_info __arena __arg_arena *p, struct pipe_buffer __arena __arg_arena *b) { asm volatile("" : : "r"(p),"r"(b) : "memory"); }
noinline int e1_pipe_buf_confirm(struct pipe_inode_info __arena __arg_arena *p, struct pipe_buffer __arena __arg_arena *b) { int n=0; asm volatile("" : "+r"(n) : "r"(p),"r"(b)); return n; }
#ifndef E1_USE_L1_EFFECTS
noinline int e1_copy_to_iter(struct page __arena __arg_arena *p, unsigned int off, size_t len, struct iov_iter __arena __arg_arena *it) { int n=0; asm volatile("" : "+r"(n) : "r"(p),"r"(off),"r"(len),"r"(it)); return n; }
noinline int e1_copy_from_iter(struct page __arena __arg_arena *p, unsigned int off, size_t len, struct iov_iter __arena __arg_arena *it) { int n=0; asm volatile("" : "+r"(n) : "r"(p),"r"(off),"r"(len),"r"(it)); return n; }
noinline int e1_wait(unsigned long __arena __arg_arena *w, int condition) { int n=0; asm volatile("" : "+r"(n) : "r"(w),"r"(condition)); return n; }
noinline int e1_signal_pending(unsigned long task) { int n=0; asm volatile("" : "+r"(n) : "r"(task)); return n; }
noinline void e1_send_sig(int sig, unsigned long task, int priv) { asm volatile("" : : "r"(sig),"r"(task),"r"(priv) : "memory"); }
#endif
#define alloc_page e1_alloc_page
#define page_count e1_page_count
#define put_page e1_put_page
#define pipe_buf_release e1_pipe_buf_release
#define pipe_buf_confirm e1_pipe_buf_confirm
#define copy_page_to_iter e1_copy_to_iter
#define copy_page_from_iter e1_copy_from_iter
#define wait_event_interruptible_exclusive(w,c) e1_wait(&(w).lock,(c))
#define signal_pending e1_signal_pending
#define send_sig e1_send_sig
#define spin_lock_irq e1_spin_lock
#define spin_unlock_irq e1_spin_unlock
#define smp_load_acquire(p) (*(p))
#define iov_iter_count(p) ((p)->count)

#ifdef E1_USE_L1_EFFECTS
#include "l1_effects.h"
#endif

#endif /* E1_PIPE_SHIM_H */
