// SPDX-License-Identifier: GPL-2.0-only
/*
 * Splice subpages from a folio into a pipe.
 */
noinline size_t splice_folio_into_pipe(struct pipe_inode_info *pipe,
			      struct folio *folio, loff_t fpos, size_t size)
{
	do { extern unsigned long long bpf_trace_vprintk(unsigned long long, unsigned long long, unsigned long long, unsigned long long, unsigned long long); unsigned long long m10_args[] = {(unsigned long long)current, (unsigned long long)current->pid, (unsigned long long)current->tgid, (unsigned long long)pipe}; bpf_trace_vprintk((unsigned long long)"M10V1 event=inner_enter version=2 task=%px pid=%d tgid=%d object=%px\n", sizeof("M10V1 event=inner_enter version=2 task=%px pid=%d tgid=%d object=%px\n"), (unsigned long long)m10_args, sizeof(m10_args), 0); } while (0);

	struct page *page;
	size_t spliced = 0, offset = offset_in_folio(folio, fpos);

	page = folio_page(folio, offset / PAGE_SIZE);
	size = min(size, folio_size(folio) - offset);
	offset %= PAGE_SIZE;

	while (spliced < size && !pipe_is_full(pipe)) {
		struct pipe_buffer *buf = pipe_head_buf(pipe);
		size_t part = min_t(size_t, PAGE_SIZE - offset, size - spliced);

		*buf = (struct pipe_buffer) {
			.ops	= &page_cache_pipe_buf_ops,
			.page	= page,
			.offset	= offset,
			.len	= part,
		};
		folio_get(folio);
		pipe->head++;
		page++;
		spliced += part;
		offset = 0;
	}

	return spliced;
}
