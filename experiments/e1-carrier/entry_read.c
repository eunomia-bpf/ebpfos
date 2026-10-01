#include "pipe_shim.h"
#include "arena_entry.h"
#include "arena_services.h"
static noinline struct page __arena *e1_alloc_page(unsigned int flags) {
  struct page __arena *page = e1_alloc(1);
  if (page) page->refs = 1;
  return page;
}
#include "generated_read.c"
SEC("socket") int e1_pipe_read(void *ctx) {
  struct pipe_inode_info __arena *pipe = e1_alloc(1);
  struct file __arena *file = e1_alloc(1);
  struct kiocb __arena *iocb = e1_alloc(1);
  struct iov_iter __arena *iter = e1_alloc(1);
  struct pipe_buffer __arena *bufs = e1_alloc(1);
  struct page __arena *page = e1_alloc(1);
  if (!pipe || !file || !iocb || !iter || !bufs || !page) return 0;
  pipe->bufs = bufs; pipe->ring_size = 16; pipe->max_usage = 16;
  pipe->head = 1; pipe->tail = 0; pipe->writers = 1;
  page->refs = 1; bufs->page = page; bufs->len = 16;
  file->private_data = pipe; iocb->ki_filp = file; iter->count = 16;
  return anon_pipe_read(iocb, iter);
}
char _license[] SEC("license") = "GPL";
