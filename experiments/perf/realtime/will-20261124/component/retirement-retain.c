/* Published graphs may have private callbacks stored in surviving objects.
 * Keep their existing journal-owned references for this guest lifetime. Entry
 * rollback and source-module release still use the existing protocol.
 * Unpublished journals have no escaped code and keep the original free path. */
static void retained_entry_retire_work(struct work_struct *work)
{
 (void)work;
}

static void retained_entry_release_work(struct work_struct *work)
{
 struct entry_set *set = container_of(to_delayed_work(work), struct entry_set, release_work);
 int error;
 mutex_lock(&entry_lock);
 error = entry_switch(set, set->active, 0);
 if (!error) {
  entry_source_release(set);
  entry_all_quiescent(set);
 }
 if (!error) list_del_init(&set->sharing);
 mutex_unlock(&entry_lock);
 if (!error && !set->published) entry_free(set);
 else if (error) schedule_delayed_work(&set->release_work, HZ / 10);
}

/* Private callback names keep function pointers inside this component.
 * Bind future delayed work to this component's retained callback bodies. */

static struct entry_set *entry_alloc(void)
{
 struct entry_set *set = kzalloc(sizeof(*set), GFP_KERNEL);
 if (!set) return NULL;
 INIT_LIST_HEAD(&set->sharing);
 INIT_LIST_HEAD(&set->generations);
 INIT_LIST_HEAD(&set->generation_node);
 INIT_DELAYED_WORK(&set->release_work, retained_entry_release_work);
 INIT_DELAYED_WORK(&set->retire_work, retained_entry_retire_work);
 set->next_generation = 2;
 return set;
}
