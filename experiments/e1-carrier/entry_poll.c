#include "pipe_shim.h"
#include "arena_entry.h"
#include "generated_poll.c"
SEC(E1_SECTION) int e1_pipe_poll(void *ctx) {
  struct pipe_inode_info __arena *pipe = e1_alloc(1);
  struct file __arena *file = e1_alloc(1);
  if (!pipe || !file) return 0;
  file->private_data = pipe;
  E1_INIT_EFFECTS(pipe, 0, 0, E1_HANDLE(ctx));
  file->f_mode = FMODE_READ | FMODE_WRITE;
  pipe->head = 1;
  pipe->tail = 0;
  pipe->max_usage = 16;
  return E1_RETURN(ctx, pipe_poll(file, NULL));
}
char _license[] SEC("license") = "GPL";
