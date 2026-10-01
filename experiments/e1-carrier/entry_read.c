#include "pipe_shim.h"
#include "arena_entry.h"
#include "arena_services.h"
static noinline struct page __arena *e1_alloc_page(unsigned int flags) {
  struct page __arena *page = e1_alloc(E1_PAGE_ALLOC_PAGES);
  if (page) page->refs = 1;
  return page;
}
#include "generated_read.c"
SEC(E1_SECTION) int e1_pipe_read(void *ctx) {
  if (!E1_FRAME_OK(ctx, 1)) return 22;
  struct pipe_inode_info __arena *pipe = e1_alloc(1);
  struct file __arena *file = e1_alloc(1);
  struct kiocb __arena *iocb = e1_alloc(1);
  struct iov_iter __arena *iter = e1_alloc(1);
  struct pipe_buffer __arena *bufs = e1_alloc(1);
  struct page __arena *page = e1_alloc(E1_PAGE_ALLOC_PAGES);
  if (!pipe || !file || !iocb || !iter || !bufs || !page) return 0;
  pipe->bufs = bufs; pipe->ring_size = 16; pipe->max_usage = 16;
  E1_INIT_EFFECTS(pipe, iter, 0, E1_HANDLE(ctx));
  pipe->head = 1; pipe->tail = 0; pipe->writers = 1;
  page->refs = 1; bufs->page = page; bufs->len = 16;
  file->private_data = pipe; file->f_mode = FMODE_READ;
  file->f_flags = E1_NONBLOCK(ctx) ? O_NONBLOCK : 0;
  iocb->ki_filp = file; iter->count = E1_REQUESTED(ctx);
  return E1_RETURN(ctx, anon_pipe_read(iocb, iter));
}
char _license[] SEC("license") = "GPL";
