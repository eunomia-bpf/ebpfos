struct pipe_inode_info { unsigned head, tail; };
unsigned sample(struct pipe_inode_info *pipe)
{
	unsigned old = pipe->head;
	pipe->tail = old;
	pipe->head++;
	return pipe->tail;
}
