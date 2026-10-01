struct pipe_inode_info { unsigned head, tail; };
struct file_operations { unsigned (*read)(struct pipe_inode_info *); };
struct proto_ops { unsigned (*sendmsg)(struct pipe_inode_info *); };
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
const struct proto_ops e2_proto_ops = { .sendmsg = e2_read };

unsigned e2_different_locks(struct pipe_inode_info *a,
                            struct pipe_inode_info *b)
{
	mutex_lock(a);
	unsigned head = a->head;
	mutex_unlock(b);
	return head;
}

unsigned *e2_saved;

void e2_forward(struct pipe_inode_info *pipe)
{
	e2_saved = &pipe->tail;
	unsigned *loaded = e2_saved;
	*loaded = 7;
}
