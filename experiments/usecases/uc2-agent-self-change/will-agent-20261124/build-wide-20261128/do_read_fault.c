static vm_fault_t do_read_fault(struct vm_fault *vmf)
{
	vm_fault_t ret = 0;
	struct folio *folio;
	bool populate = should_fault_around(vmf);

	if (populate) {
		ret = do_fault_around(vmf);
		if (ret)
			return ret;
	}

	ret = vmf_can_call_fault(vmf);
	if (ret)
		return ret;

	ret = __do_fault(vmf);
	if (unlikely(ret & (VM_FAULT_ERROR | VM_FAULT_NOPAGE | VM_FAULT_RETRY)))
		return ret;

	ret |= finish_fault(vmf);
	folio = page_folio(vmf->page);
	folio_unlock(folio);
	if (unlikely(ret & (VM_FAULT_ERROR | VM_FAULT_NOPAGE | VM_FAULT_RETRY))) {
		folio_put(folio);
		return ret;
	}

	/* The synchronous fault may have populated the cache after the first
	 * fault-around attempt. Map that same eligible window now, so its next
	 * access need not take another exception and mmap/VMA lookup. This is
	 * optional population after the requested page has already succeeded;
	 * keep that page's result if optional population cannot complete.
	 */
	if (populate)
		do_fault_around(vmf);
	return ret;
}
