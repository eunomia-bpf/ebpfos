/* SPDX-License-Identifier: GPL-2.0 */
/* Persistent, single-handle read/write probe over the extracted Linux bodies. */
#include "pipe_shim.h"
#include "arena_entry.h"
#include "arena_services.h"

#ifndef E1_USE_L1_EFFECTS
#error "entry_component.c requires scoped L1 effects"
#endif

/* map_extra fixes the arena base; page zero holds this handle's pipe. */
#define E1_ARENA_BASE (1ULL << 44)

struct e1_call_state {
  struct file file;
  struct kiocb iocb;
  struct iov_iter iter;
  struct inode inode;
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

  struct e1_route_frame *frame = ctx;
  unsigned int method = frame->method_id;
  unsigned int file_flags;

  if (!E1_FRAME_OK(ctx, 1) && !E1_FRAME_OK(ctx, 2) &&
      !(frame->version == 1 && frame->object_id && method == 4 &&
        frame->output_capacity >= 4) &&
      !(frame->version == 1 && frame->object_id && method == 5))
    return 22;
  error = bpf_ebpfos_effect_lock(handle);
  if (error)
    return E1_RETURN(ctx, error);
  pipe = bpf_arena_alloc_pages(&arena, (void __arena *)E1_ARENA_BASE,
                               1, -1, 0);
  if (pipe) {
    E1_CAST_KERN(pipe);
    bufs = e1_alloc(1);
    if (!bufs) {
      bpf_arena_free_pages(&arena, pipe, 1);
      bpf_ebpfos_effect_unlock(handle);
      return E1_RETURN(ctx, -ENOMEM);
    }
    pipe->bufs = bufs;
    pipe->ring_size = 16;
    pipe->max_usage = 16;
    pipe->readers = 1;
    pipe->writers = 1;
    pipe->files = 2;
    pipe->r_counter = pipe->w_counter = 1;
    E1_INIT_EFFECTS(pipe, 0, 0, handle);
  } else {
    pipe = (struct pipe_inode_info __arena *)E1_ARENA_BASE;
    E1_CAST_KERN(pipe);
  }
  bpf_ebpfos_effect_unlock(handle);
  if (pipe->mutex != handle)
    return E1_RETURN(ctx, -EXDEV);

  call = e1_alloc(1);
  if (!call)
    return E1_RETURN(ctx, -ENOMEM);
  file_flags = bpf_ebpfos_effect_file_flags(handle);
  call->file.private_data = pipe;
  call->file.f_mode = (file_flags & 3) == 1 ? FMODE_WRITE : FMODE_READ;
  call->file.f_flags = file_flags;
  call->inode.i_pipe = pipe;
  call->inode.i_lock = handle;
  call->iocb.ki_filp = &call->file;
  call->iter.count = method == 1 || method == 2 ? E1_REQUESTED(ctx) : 0;
  call->iter.handle = handle;
  if (method == 1)
    result = anon_pipe_read(&call->iocb, &call->iter);
  else if (method == 2)
    result = anon_pipe_write(&call->iocb, &call->iter);
  else if (method == 4) {
    __poll_t mask = pipe_poll(&call->file, (poll_table *)0);
    __builtin_memcpy(frame->output, &mask, sizeof(mask));
    frame->output_size = sizeof(mask);
    frame->status = 0;
    bpf_arena_free_pages(&arena, call, 1);
    return 0;
  } else {
    result = pipe_release(&call->inode, &call->file);
    frame->status = result;
    frame->output_size = 0;
    bpf_arena_free_pages(&arena, call, 1);
    return 0;
  }
  bpf_arena_free_pages(&arena, call, 1);
  return E1_RETURN(ctx, result);
}

char _license[] SEC("license") = "GPL";
