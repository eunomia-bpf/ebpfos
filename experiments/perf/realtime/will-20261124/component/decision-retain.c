/* Keep resolved decisions and their generation leases until guest shutdown.
 * The retained2272 trace places the earlier malformed new_slab PCP unlink
 * between two page returns through operations_for_object's decision put.
 * Retaining only ptview mappings did not remove that release path. This
 * lifetime intervention covers every caller of the shared put operation;
 * its publication result must establish whether it removes the blocker.
 */
void ebpfos_rule_decision_put(struct ebpfos_rule_decision *decision)
{
 (void)decision;
}

/* Publish with the lockless bind body in the same component. The old caller
 * dropped mmap_lock before mm_retain could use the selected binding. Another
 * thread sharing the mm could replace that binding in between. Keep the
 * original mapping selection and lease transfer in one critical section. */
int ebpfos_rule_bind_view(struct ebpfos_rule_decision *decision)
{
 struct ebpfos_ptview **inputs, *view;
 int error, count = rule_views(decision, &inputs);
 if (count < 0) return count;
 view = ebpfos_ptview_compose(inputs, count);kfree(inputs);
 if (IS_ERR(view)) return PTR_ERR(view);
 mmap_write_lock(current->mm);
 error = ebpfos_ptview_bind(view);
 if (!error && view)
  ebpfos_ptview_mm_retain(current->mm, release_decision, ebpfos_rule_decision_get(decision));
 mmap_write_unlock(current->mm);
 ebpfos_ptview_put(view);
 return error;
}

/* A visitor may supply transient instruction bytes. Keep their contents in
 * the existing changes allocation until ptview_prepare consumes the list.
 * Metadata stays contiguous for the frozen consumer; payload slots follow
 * its capacity. Growing the allocation moves those slots and their pointers
 * together. kvrealloc permits this publication-time buffer to exceed the
 * physically contiguous allocation limit; the paired consumer uses kvfree.
 */
static int collect_change(unsigned long address, const void *bytes, size_t size, void *opaque)
{
 struct binding_changes *set = opaque;
 while (size) {
  size_t part = min_t(size_t, size, PAGE_SIZE - offset_in_page(address));
  unsigned char *owned;
  if (set->count == set->capacity) {
   unsigned int i, previous = set->capacity;
   unsigned int capacity = previous ? previous * 2 : 16;
   struct ebpfos_ptview_change *next = kvrealloc(set->changes,
     (size_t)capacity * (sizeof(*next) + PAGE_SIZE), GFP_KERNEL);
   if (!next) return -ENOMEM;
   owned = (unsigned char *)(next + capacity);
   memmove(owned, next + previous, (size_t)set->count * PAGE_SIZE);
   for (i = 0; i < set->count; ++i) next[i].bytes = owned + (size_t)i * PAGE_SIZE;
   set->changes = next;set->capacity = capacity;
  }
  owned = (unsigned char *)(set->changes + set->capacity) + (size_t)set->count * PAGE_SIZE;
  memcpy(owned, bytes, part);
  set->changes[set->count++] = (struct ebpfos_ptview_change){address, owned, part};
  bytes += part;address += part;size -= part;
 }
 return 0;
}

static struct ebpfos_ptview *rule_prepare_view(struct bpf_operations_set *operations,
 struct ebpfos_task_view_request *tasks)
{
 struct binding_changes changes = {};
 struct ebpfos_ptview *view = NULL;
 int error = bpf_operations_visit_changes(operations, collect_change, &changes);
 if (!error) error = ebpfos_rule_task_visit_changes(tasks, collect_change, &changes);
 if (!error && changes.count)
  view = ebpfos_ptview_prepare(changes.changes, changes.count, NULL);
 kvfree(changes.changes);
 return error ? ERR_PTR(error) : view;
}

/* Frozen Native inlines rule_prepare_view and takes collect_change's address.
 * Compile this unchanged caller with the owned collector above, so both the
 * deferred consumption and its callback use the proposed component closure.
 */
int bpf_kernel_rule_link_create(const union bpf_attr *attr)
{
 struct bpf_kernel_rule_version *versions;
 struct rule_generation *generation;
 struct kernel_rule_link *link;
 struct bpf_link_primer primer;
 struct bpf_prog *program;
 u32 i, count = attr->link_create.kernel_rule.count;
 unsigned long flags;
 int error;
 versions = memdup_array_user(u64_to_user_ptr(attr->link_create.kernel_rule.versions),
                             count, sizeof(*versions));
 if (IS_ERR(versions)) return PTR_ERR(versions);
 program = bpf_prog_get(attr->link_create.prog_fd);
 if (IS_ERR(program)) {error = PTR_ERR(program);kfree(versions);return error;}

 generation = kzalloc(struct_size(generation, versions, count), GFP_KERNEL);
 if (!generation) {bpf_prog_put(program);kfree(versions);return -ENOMEM;}
 refcount_set(&generation->refs, 1);generation->program = program;generation->count = count;
 if (attr->link_create.target_fd) {
#ifdef CONFIG_CGROUPS
  generation->scope = cgroup_get_from_fd(attr->link_create.target_fd);
  if (IS_ERR(generation->scope)) {
   error = PTR_ERR(generation->scope);generation->scope = NULL;goto fail;
  }

#else
  error = -EOPNOTSUPP;goto fail;
#endif
 }
 for (i = 0; i < count; ++i) {
  u32 *fds;

  if (versions[i].function_count) {
   generation->versions[i].tasks = ebpfos_rule_task_prepare(&versions[i]);
   if (IS_ERR(generation->versions[i].tasks)) {
    error = PTR_ERR(generation->versions[i].tasks);generation->versions[i].tasks = NULL;goto fail;
   }
   generation->has_tasks = true;
  }
  if (versions[i].operations_count) {
   fds = memdup_user(u64_to_user_ptr(versions[i].operations_fds), versions[i].operations_count * sizeof(u32));
   if (IS_ERR(fds)) {error = PTR_ERR(fds);goto fail;}
   generation->versions[i].operations = bpf_operations_prepare(fds, versions[i].operations_count);kfree(fds);
   if (IS_ERR(generation->versions[i].operations)) {
    error = PTR_ERR(generation->versions[i].operations);generation->versions[i].operations = NULL;goto fail;
   }
   if (IS_ENABLED(CONFIG_EBPFOS_AUTOBIND)) generation->has_tasks = true;
  }
#ifdef CONFIG_EBPFOS_AUTOBIND
  generation->versions[i].view = rule_prepare_view(generation->versions[i].operations, generation->versions[i].tasks);
  if (IS_ERR(generation->versions[i].view)) {
   error = PTR_ERR(generation->versions[i].view);generation->versions[i].view = NULL;goto fail;
  }
#endif
 }
 kfree(versions);versions = NULL;
 link = kzalloc(sizeof(*link), GFP_KERNEL);
 if (!link) {error = -ENOMEM;goto fail;}
 link->generation = generation;
 bpf_prog_inc(program);
 bpf_link_init(&link->link, BPF_LINK_TYPE_KERNEL_RULE, &kernel_rule_link_ops, program, BPF_KERNEL_RULE);
 mutex_lock(&rule_mutex);
 {
  error = bpf_link_prime(&link->link, &primer);
  if (!error && generation->has_tasks) ebpfos_task_rule_claim();
 }
 if (error) {
  mutex_unlock(&rule_mutex);bpf_prog_put(program);kfree(link);goto fail;
 }
 write_lock_irqsave(&rule_lock, flags);
 list_add_tail(&link->node, &rule_links);++rule_count;link->attached = true;atomic64_inc(&rule_epoch);
 write_unlock_irqrestore(&rule_lock, flags);
 mutex_unlock(&rule_mutex);
 ebpfos_task_rules_changed();
 return bpf_link_settle(&primer);
fail:
 generation_put(generation);kfree(versions);return error;
}
