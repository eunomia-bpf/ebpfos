/* SPDX-License-Identifier: GPL-2.0 */
/* Persistent, single-handle read/write probe over the extracted Linux bodies. */
#include "pipe_shim.h"
#include "arena_entry.h"
#include "arena_services.h"

#ifndef E1_USE_L1_EFFECTS
#error "entry_component.c requires scoped L1 effects"
#endif

/* Clang 18 emits arena globals through this upstream fallback section. */
struct pipe_inode_info __arena *e1_pipe_root SEC(".addr_space.1");
unsigned long e1_pipe_owner SEC(".addr_space.1");

struct e1_call_state {
  struct file file;
  struct kiocb iocb;
  struct iov_iter iter;
};

static noinline struct page __arena *e1_alloc_page(unsigned int flags)
{
  struct page __arena *page = e1_alloc(E1_PAGE_ALLOC_PAGES);
  if (page) page->refs = 1;
  return page;
}

#include "generated_component.c"

SEC(E1_SECTION) int e1_pipe_component(void *ctx)
{
  unsigned long handle = E1_HANDLE(ctx);
  struct pipe_inode_info __arena *pipe;
  struct pipe_buffer __arena *bufs;
  struct e1_call_state __arena *call;
  long result;
  int error;

  if (!E1_FRAME_OK(ctx, 1) && !E1_FRAME_OK(ctx, 2))
    return 22;
  error = bpf_ebpfos_effect_lock(handle);
  if (error)
    return E1_RETURN(ctx, error);
  pipe = e1_pipe_root;
  E1_CAST_KERN(pipe);
  if (!pipe) {
    pipe = e1_alloc(1);
    bufs = e1_alloc(1);
    if (!pipe || !bufs) {
      if (bufs) bpf_arena_free_pages(&arena, bufs, 1);
      if (pipe) bpf_arena_free_pages(&arena, pipe, 1);
      bpf_ebpfos_effect_unlock(handle);
      return E1_RETURN(ctx, -ENOMEM);
    }
    pipe->bufs = bufs;
    pipe->ring_size = 16;
    pipe->max_usage = 16;
    pipe->readers = 1;
    pipe->writers = 1;
    pipe->files = 2;
    E1_INIT_EFFECTS(pipe, 0, 0, handle);
    e1_pipe_owner = handle;
    e1_pipe_root = pipe;
  }
  bpf_ebpfos_effect_unlock(handle);
  if (e1_pipe_owner != handle)
    return E1_RETURN(ctx, -EXDEV);

  call = e1_alloc(1);
  if (!call)
    return E1_RETURN(ctx, -ENOMEM);
  call->file.private_data = pipe;
  call->file.f_mode = ((struct e1_route_frame *)ctx)->method_id == 1 ?
                       FMODE_READ : FMODE_WRITE;
  call->file.f_flags = E1_NONBLOCK(ctx) ? O_NONBLOCK : 0;
  call->iocb.ki_filp = &call->file;
  call->iter.count = E1_REQUESTED(ctx);
  call->iter.handle = handle;
  if (((struct e1_route_frame *)ctx)->method_id == 1)
    result = anon_pipe_read(&call->iocb, &call->iter);
  else
    result = anon_pipe_write(&call->iocb, &call->iter);
  bpf_arena_free_pages(&arena, call, 1);
  return E1_RETURN(ctx, result);
}

char _license[] SEC("license") = "GPL";
