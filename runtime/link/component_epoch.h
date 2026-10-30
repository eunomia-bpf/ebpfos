/* SPDX-License-Identifier: GPL-2.0-only */
/* Borrow entry fds from distinct component objects for one cold transaction. */
static int epoch_components(struct rt_component_version *const *versions,size_t count,
 struct rt_component_version *view)
{
 size_t total=0,at=0;
 if(!versions||!count)return -EINVAL;
 for(size_t i=0;i<count;++i){
  if(!versions[i]||versions[i]->table_count)return -EOPNOTSUPP;
  size_t entries=target_count(versions[i]);
  if(entries>UINT_MAX-total)return -E2BIG;
  total+=entries;
 }
 if(!total)return -EINVAL;
 view->members=calloc(total,sizeof(*view->members));if(!view->members)return -ENOMEM;
 view->count=view->entry_count=total;
 for(size_t i=0;i<count;++i)for(size_t m=0;m<versions[i]->count;++m){
  struct member *member=&versions[i]->members[m];if(!member->entry||member->table_only)continue;
  if(member->fd<0)return -EBADF;
  for(size_t b=0;b<(member->binding_count?member->binding_count:1);++b)
   view->members[at++]=(struct member){.name=member->binding_count?member->bindings[b]:member->name,
                                     .fd=member->fd,.entry=1};
 }
 qsort(view->members,total,sizeof(*view->members),compare_member);
 for(size_t i=1;i<total;++i)if(!strcmp(view->members[i-1].name,view->members[i].name))return -EEXIST;
 return 0;
}
/* Order by the live journal, not component order or a newly supplied catalog.
 * Same-sized target substitutions must never redirect a program to another
 * user of the changed layout. Names come from the journal's actual BTF. */
static int epoch_order(int link,struct rt_component_version *view)
{
 struct bpf_link_info info={};uint32_t size=sizeof(info);int error=bpf_link_get_info_by_fd(link,&info,&size);
 if(error)return error;
 if(info.type!=BPF_LINK_TYPE_ENTRY||info.entry.count!=view->count||info.entry.operations_count)return -EINVAL;
 uint32_t *ids=calloc(view->count,2*sizeof(*ids));
 struct member *ordered=calloc(view->count,sizeof(*ordered));
 struct btf *base=NULL,*types=NULL;
 if(!ids||!ordered){error=-ENOMEM;goto done;}
 info.entry.target_btf_ids=(uintptr_t)ids;info.entry.prog_ids=(uintptr_t)(ids+view->count);size=sizeof(info);
 error=bpf_link_get_info_by_fd(link,&info,&size);if(error)goto done;
 base=btf__load_vmlinux_btf();error=libbpf_get_error(base);if(error){base=NULL;goto done;}
 types=btf__load_from_kernel_by_id_split(info.entry.target_btf_obj_id,base);
 error=libbpf_get_error(types);if(error){types=NULL;goto done;}
 for(size_t i=0;i<view->count;++i){
  const struct btf_type *function=btf__type_by_id(types,ids[i]);
  if(!function||!btf_is_func(function)){error=-EINVAL;goto done;}
  const char *name=btf__name_by_offset(types,function->name_off);
  struct member *member=find_member(view,name);if(!member){error=-EXDEV;goto done;}
  ordered[i]=*member;
 }
 free(view->members);view->members=ordered;ordered=NULL;error=0;
done:
 btf__free(types);btf__free(base);free(ids);free(ordered);return error;
}
int rt_component_versions_link_epoch(struct rt_component_version *const *versions,size_t count,const char *module)
{
 struct rt_component_version view={};int error=epoch_components(versions,count,&view);
 if(!error)error=create_link(&view,module,-1,0,BPF_F_ENTRY_EPOCH);
 free(view.members);return error;
}
int rt_component_versions_update_epoch(struct rt_component_version *const *versions,size_t count,int link,
 struct rt_component_version *const *expected,size_t expected_count,int migration,int reverse)
{
 struct rt_component_version view={},previous={};int error=epoch_components(versions,count,&view);
 if(error)goto done;
 error=epoch_order(link,&view);if(error)goto done;
 if(expected){
  error=epoch_components(expected,expected_count,&previous);if(error)goto done;
  error=epoch_order(link,&previous);if(error)goto done;
 }else if(expected_count){error=-EINVAL;goto done;}
 error=update_link(&view,link,expected?&previous:NULL,migration,reverse);
done:
 free(view.members);free(previous.members);return error;
}
