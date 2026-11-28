static struct dentry *lookup_fast(struct nameidata *nd)
{
	struct dentry *dentry, *parent = nd->path.dentry;
	int status = 1;

 u32 owner=bas_tgid();struct bas_command *command=bas_find(&ba_commands,&owner);
 if(command&&command->op){
  struct bas_target_key target_key={.cgroup_id=command->cgroup_id,.id=command->target_id};
  struct bas_target *previous;struct path old={};long result=0;
  if((nd->flags&LOOKUP_RCU)&&!try_to_unlazy(nd))return ERR_PTR(-ECHILD);
  previous=bas_find(&ba_targets,&target_key);if(previous)old=previous->path;
  if(command->op==1){
   struct file *file=fget_raw(command->fd);
   if(!file)result=-EBADF;
   else{
    struct bas_target next={.path=file->f_path};path_get(&next.path);
    result=bas_update(&ba_targets,&target_key,&next);
    if(result)path_put(&next.path);else if(old.dentry)path_put(&old);
    fput(file);
   }
  }else if(command->op==2){
   if(previous){result=bas_delete(&ba_targets,&target_key);if(!result)path_put(&old);}
  }
  command->result=result;command->op=0;
 }
 struct bas_key key={};u64 group=bas_cgroup();u32 *selected;
 bas_parent(&key,d_inode(nd->path.dentry),group);bas_count(0);bas_count(1);
 if(bas_root(&key)){
  bas_name(&key,nd->last.name,nd->last.len);
  if(!bas_declared(&key)){bas_count(6);return ERR_PTR(-ENOENT);}bas_count(4);
 }else{
  bas_name(&key,nd->last.name,nd->last.len);selected=bas_find(&build_action_views,&key);
  if(selected&&*selected){
   struct bas_target_key target_key={.cgroup_id=group,.id=*selected};
   struct bas_target *target=bas_find(&ba_targets,&target_key);struct path old;
   bas_count(3);if(!target)return ERR_PTR(-ENOENT);
   if((nd->flags&LOOKUP_RCU)&&!try_to_unlazy(nd))return ERR_PTR(-ECHILD);
   old=nd->path;nd->path.dentry=dget_parent(target->path.dentry);
   nd->path.mnt=mntget(target->path.mnt);nd->inode=d_inode(nd->path.dentry);nd->state|=ND_JUMPED;
   path_put(&old);return dget(target->path.dentry);
  }
  bas_count(8);
 }
 parent=nd->path.dentry;

	/*
	 * Rename seqlock is not required here because in the off chance
	 * of a false negative due to a concurrent rename, the caller is
	 * going to fall back to non-racy lookup.
	 */
	if (nd->flags & LOOKUP_RCU) {
		dentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);
		if (unlikely(!dentry)) {
			if (!try_to_unlazy(nd))
				return ERR_PTR(-ECHILD);
			return NULL;
		}

		/*
		 * This sequence count validates that the parent had no
		 * changes while we did the lookup of the dentry above.
		 */
		if (read_seqcount_retry(&parent->d_seq, nd->seq))
			return ERR_PTR(-ECHILD);

		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
		if (likely(status > 0))
			return dentry;
		if (!try_to_unlazy_next(nd, dentry))
			return ERR_PTR(-ECHILD);
		if (status == -ECHILD)
			/* we'd been told to redo it in non-rcu mode */
			status = d_revalidate(nd->inode, &nd->last,
					      dentry, nd->flags);
	} else {
		dentry = __d_lookup(parent, &nd->last);
		if (unlikely(!dentry))
			return NULL;
		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
	}
	if (unlikely(status <= 0)) {
		if (!status)
			d_invalidate(dentry);
		dput(dentry);
		return ERR_PTR(status);
	}
	return dentry;
}
