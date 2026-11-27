/* Published graphs may have private callbacks stored in surviving objects.
 * Keep their existing journal-owned references for this guest lifetime. Entry
 * rollback and source-module release still use the existing protocol. */
static void entry_retire_work(struct work_struct *work)
{
 (void)work;
}

static void entry_release_work(struct work_struct *work)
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
 if (error) schedule_delayed_work(&set->release_work, HZ / 10);
}
