#include "pipe_shim.h"
#include "arena_entry.h"
#include "generated_poll.c"
SEC("socket") int e1_pipe_poll(void *ctx) {
  struct pipe_inode_info __arena *pipe = e1_alloc(1);
  struct file __arena *file = e1_alloc(1);
  if (!pipe || !file) return 0;
  file->private_data = pipe;
  file->f_mode = FMODE_READ | FMODE_WRITE;
  pipe->head = 1;
  pipe->tail = 0;
  pipe->max_usage = 16;
  return pipe_poll(file, NULL);
}
char _license[] SEC("license") = "GPL";
