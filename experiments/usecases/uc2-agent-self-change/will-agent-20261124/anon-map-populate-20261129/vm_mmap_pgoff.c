unsigned long vm_mmap_pgoff(struct file *file, unsigned long addr,
	unsigned long len, unsigned long prot,
	unsigned long flag, unsigned long pgoff)
{
	loff_t off = (loff_t)pgoff << PAGE_SHIFT;
	unsigned long ret;
	struct mm_struct *mm = current->mm;
	unsigned long populate;
	LIST_HEAD(uf);

	ret = security_mmap_file(file, prot, flag);
	if (!ret)
		ret = fsnotify_mmap_perm(file, prot, off, len);
	if (!ret) {
		unsigned long request_flags = flag;

		/* Populate ordinary writable private anonymous allocations through
		 * the existing GUP path. Explicit sparse/nonblocking mappings keep
		 * their original demand-fault behavior. */
		if ((flag & (MAP_TYPE | MAP_ANONYMOUS | MAP_NONBLOCK | MAP_NORESERVE)) ==
		    (MAP_PRIVATE | MAP_ANONYMOUS) && (prot & PROT_WRITE))
			request_flags |= MAP_POPULATE;
		if (mmap_write_lock_killable(mm))
			return -EINTR;
		ret = do_mmap(file, addr, len, prot, request_flags, 0, pgoff, &populate,
			      &uf);
		mmap_write_unlock(mm);
		userfaultfd_unmap_complete(mm, &uf);
		if (populate)
			mm_populate(ret, populate);
	}
	return ret;
}
