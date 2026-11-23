// SPDX-License-Identifier: GPL-2.0-only
/**
 * filemap_splice_read -  Splice data from a file's pagecache into a pipe
 * @in: The file to read from
 * @ppos: Pointer to the file position to read from
 * @pipe: The pipe to splice into
 * @len: The amount to splice
 * @flags: The SPLICE_F_* flags
 *
 * This function gets folios from a file's pagecache and splices them into the
 * pipe.  Readahead will be called as necessary to fill more folios.  This may
 * be used for blockdevs also.
 *
 * Return: On success, the number of bytes read will be returned and *@ppos
 * will be updated if appropriate; 0 will be returned if there is no more data
 * to be read; -EAGAIN will be returned if the pipe had no space, and some
 * other negative error code will be returned on error.  A short read may occur
 * if the pipe has insufficient space, we reach the end of the data or we hit a
 * hole.
 */
ssize_t filemap_splice_read(struct file *in, loff_t *ppos,
			    struct pipe_inode_info *pipe,
			    size_t len, unsigned int flags)
{
	do { extern unsigned long long bpf_trace_vprintk(unsigned long long, unsigned long long, unsigned long long, unsigned long long, unsigned long long); unsigned long long m10_args[] = {(unsigned long long)current, (unsigned long long)current->pid, (unsigned long long)current->tgid, (unsigned long long)pipe}; bpf_trace_vprintk((unsigned long long)"M10V1 event=outer_enter version=2 task=%px pid=%d tgid=%d object=%px\n", sizeof("M10V1 event=outer_enter version=2 task=%px pid=%d tgid=%d object=%px\n"), (unsigned long long)m10_args, sizeof(m10_args), 0); } while (0);

	struct folio_batch fbatch;
	struct kiocb iocb;
	size_t total_spliced = 0, used, npages;
	loff_t isize, end_offset;
	bool writably_mapped;
	int i, error = 0;

	if (unlikely(*ppos >= in->f_mapping->host->i_sb->s_maxbytes))
		return ({ ssize_t m10_result = (0); do { extern unsigned long long bpf_trace_vprintk(unsigned long long, unsigned long long, unsigned long long, unsigned long long, unsigned long long); unsigned long long m10_args[] = {(unsigned long long)current, (unsigned long long)current->pid, (unsigned long long)current->tgid, (unsigned long long)pipe}; bpf_trace_vprintk((unsigned long long)"M10V1 event=outer_exit version=2 task=%px pid=%d tgid=%d object=%px\n", sizeof("M10V1 event=outer_exit version=2 task=%px pid=%d tgid=%d object=%px\n"), (unsigned long long)m10_args, sizeof(m10_args), 0); } while (0); m10_result; });

	init_sync_kiocb(&iocb, in);
	iocb.ki_pos = *ppos;

	/* Work out how much data we can actually add into the pipe */
	used = pipe_buf_usage(pipe);
	npages = max_t(ssize_t, pipe->max_usage - used, 0);
	len = min_t(size_t, len, npages * PAGE_SIZE);

	folio_batch_init(&fbatch);

	do {
		cond_resched();

		if (*ppos >= i_size_read(in->f_mapping->host))
			break;

		iocb.ki_pos = *ppos;
		error = filemap_get_pages(&iocb, len, &fbatch, true);
		if (error < 0)
			break;

		/*
		 * i_size must be checked after we know the pages are Uptodate.
		 *
		 * Checking i_size after the check allows us to calculate
		 * the correct value for "nr", which means the zero-filled
		 * part of the page is not copied back to userspace (unless
		 * another truncate extends the file - this is desired though).
		 */
		isize = i_size_read(in->f_mapping->host);
		if (unlikely(*ppos >= isize))
			break;
		end_offset = min_t(loff_t, isize, *ppos + len);

		/*
		 * Once we start copying data, we don't want to be touching any
		 * cachelines that might be contended:
		 */
		writably_mapped = mapping_writably_mapped(in->f_mapping);

		for (i = 0; i < folio_batch_count(&fbatch); i++) {
			struct folio *folio = fbatch.folios[i];
			size_t n;

			if (folio_pos(folio) >= end_offset)
				goto out;
			folio_mark_accessed(folio);

			/*
			 * If users can be writing to this folio using arbitrary
			 * virtual addresses, take care of potential aliasing
			 * before reading the folio on the kernel side.
			 */
			if (writably_mapped)
				flush_dcache_folio(folio);

			n = min_t(loff_t, len, isize - *ppos);
			n = splice_folio_into_pipe(pipe, folio, *ppos, n);
			if (!n)
				goto out;
			len -= n;
			total_spliced += n;
			*ppos += n;
			in->f_ra.prev_pos = *ppos;
			if (pipe_is_full(pipe))
				goto out;
		}

		folio_batch_release(&fbatch);
	} while (len);

out:
	folio_batch_release(&fbatch);
	file_accessed(in);

	return ({ ssize_t m10_result = (total_spliced ? total_spliced : error); do { extern unsigned long long bpf_trace_vprintk(unsigned long long, unsigned long long, unsigned long long, unsigned long long, unsigned long long); unsigned long long m10_args[] = {(unsigned long long)current, (unsigned long long)current->pid, (unsigned long long)current->tgid, (unsigned long long)pipe}; bpf_trace_vprintk((unsigned long long)"M10V1 event=outer_exit version=2 task=%px pid=%d tgid=%d object=%px\n", sizeof("M10V1 event=outer_exit version=2 task=%px pid=%d tgid=%d object=%px\n"), (unsigned long long)m10_args, sizeof(m10_args), 0); } while (0); m10_result; });
}
