#include "pipe_shim.h"
#include "arena_entry.h"
#include "arena_services.h"
#include "generated_release.c"
SEC(E1_SECTION) int e1_pipe_release(void *ctx) {
  struct pipe_inode_info __arena *pipe = e1_alloc(1);
  struct file __arena *file = e1_alloc(1);
  struct inode __arena *inode = e1_alloc(1);
  if (!pipe || !file || !inode) return 0;
  pipe->files = 1; pipe->readers = 1; pipe->writers = 1;
  E1_INIT_EFFECTS(pipe, 0, inode, E1_HANDLE(ctx));
  file->private_data = pipe; file->f_mode = FMODE_READ;
  inode->i_pipe = pipe;
  return E1_RETURN(ctx, pipe_release(inode, file));
}
char _license[] SEC("license") = "GPL";
