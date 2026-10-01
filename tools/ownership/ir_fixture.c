struct pipe_inode_info { unsigned head, tail; };
struct file_operations { unsigned (*read)(struct pipe_inode_info *); };
extern void mutex_lock(void *);
extern void mutex_unlock(void *);
extern void consume(unsigned *);

unsigned e2_read(struct pipe_inode_info *pipe)
{
	mutex_lock(pipe);
	unsigned old = pipe->head;
	pipe->tail = old + 1;
	consume(&pipe->tail);
	mutex_unlock(pipe);
	return old;
}

const struct file_operations e2_fops = { .read = e2_read };
