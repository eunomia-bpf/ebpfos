// SPDX-License-Identifier: GPL-2.0-only
#include "component_version.h"
#include "cgroup_rule.h"
#include "btf_slots.h"
#include "source_initializers.h"
#include "object_side.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

int rt_component_module_load(const char *path)
{
 int fd = open(path,O_RDONLY|O_CLOEXEC);
 if (fd < 0) return -errno;
 int error = syscall(SYS_finit_module,fd,"",0) ? -errno : 0;
 close(fd);return error;
}
int rt_component_module_unload(const char *name)
{ return syscall(SYS_delete_module,name,O_NONBLOCK) ? -errno : 0; }

struct member {
 char *name, *target;
 char **bindings;size_t binding_count;
 struct bpf_program *program;
 int fd, entry, kind, table_only; /* BTF global=1, static=2; staged native=3 */
 uint32_t field_proto;int field_source;
 char *log;
 struct bpf_ebpfos_field_access *writes;size_t write_count;
};
struct table_binding {uint32_t slot;char *field;struct member *member;};
struct operations_table {
 char *name, *section;struct bpf_map *map;int fd;uint32_t size;uint64_t offset;
 struct table_binding *bindings;size_t count;
};
struct rt_component_version {
 struct bpf_object_skeleton *skeleton;
 struct bpf_object *object;
 void *data;
 struct member *members;
 size_t count, entry_count;
 struct operations_table *tables;size_t table_count;char *directory;
 char *module,*side_source;
 enum bpf_safety_policy policy;
 char *boundary_report;
};
static pthread_once_t handlers_once = PTHREAD_ONCE_INIT;
static int handler_error;
static void handlers(void)
{
 int id = libbpf_register_prog_handler("component.native/", BPF_PROG_TYPE_NATIVE,
                                   BPF_TRACE_ENTRY, NULL);
 handler_error = id < 0 ? id : 0;
}
static int compare_member(const void *left, const void *right)
{ return strcmp(((const struct member *)left)->name, ((const struct member *)right)->name); }
static struct member *find_member(struct rt_component_version *version, const char *name)
{
 struct member key = {.name = (char *)name};
 return bsearch(&key, version->members, version->count, sizeof(key), compare_member);
}
static int member_types(struct rt_component_version *v, const struct btf *btf)
{
 if (!btf) return -ENOENT;
 for (uint32_t i = 1; i < btf__type_cnt(btf); ++i) {
  const struct btf_type *type = btf__type_by_id(btf,i);
  if (!btf_is_decl_tag(type)) continue;
  const char *tag = btf__name_by_offset(btf,type->name_off), *prefix = "component.native.member/";
  if (strncmp(tag,prefix,strlen(prefix))) continue;
  const char *split = strchr(tag+strlen(prefix),'/');
  char *name = strndup(tag+strlen(prefix),split-tag-strlen(prefix));if (!name) return -ENOMEM;
  struct member *member = find_member(v,name);free(name);
  if (!member) continue;
  member->kind = 3;member->target = strdup(split+1);if (!member->target) return -ENOMEM;
 }
 for (size_t i = 0; i < v->count; ++i) {
  struct member *member = &v->members[i];if (member->kind == 3) continue;
  int id = btf__find_by_name_kind(btf,member->name,BTF_KIND_FUNC);
  if (id < 0) return -ENOENT;
  int linkage = btf_vlen(btf__type_by_id(btf,id));
  member->kind = linkage == BTF_FUNC_STATIC ? 2 : 1;
 }
 return 0;
}
void rt_component_version_close(struct rt_component_version *version)
{
 if (!version) return;
 if (version->skeleton) bpf_object__destroy_skeleton(version->skeleton);
 for (size_t i = 0; i < version->count; ++i) {
  if (!version->skeleton && version->members[i].fd >= 0) close(version->members[i].fd);
  for(size_t b=0;b<version->members[i].binding_count;++b)free(version->members[i].bindings[b]);
  free(version->members[i].writes);
  if (version->members[i].field_proto && version->members[i].field_source > 0)
   close(version->members[i].field_source);
  free(version->members[i].bindings);
  free(version->members[i].name);free(version->members[i].target);free(version->members[i].log);
 }
 for (size_t i = 0; i < version->table_count; ++i) {
  if (!version->skeleton && version->tables[i].fd >= 0) close(version->tables[i].fd);
  for (size_t b = 0; b < version->tables[i].count; ++b) free(version->tables[i].bindings[b].field);
  free(version->tables[i].name);free(version->tables[i].section);free(version->tables[i].bindings);
 }
 free(version->module);free(version->side_source);free(version->boundary_report);
 free(version->directory);free(version->tables);
 free(version->data);free(version->members);free(version);
}
static int allocate(const char *const *members, size_t count,
                    const char *const *entries, size_t entry_count,
                    struct rt_component_version **out)
{
 struct rt_component_version *v = calloc(1, sizeof(*v));
 if (!v) return -ENOMEM;
 v->members = calloc(count + entry_count, sizeof(*v->members));
 if (!v->members) {free(v);return -ENOMEM;}
 v->count = count;
 for (size_t i = 0; i < count; ++i) v->members[i].fd = -1;
 for (size_t i = 0; i < count; ++i) {
  v->members[i].name = strdup(members[i]);
  if (!v->members[i].name) {rt_component_version_close(v);return -ENOMEM;}
 }
 qsort(v->members, count, sizeof(*v->members), compare_member);
 for (size_t i = 0; i < entry_count; ++i) {
  struct member *member = find_member(v, entries[i]);
  if (!member) {
   member = &v->members[v->count++];member->fd = -1;
   member->name = strdup(entries[i]);
   if (!member->name) {rt_component_version_close(v);return -ENOMEM;}
   member->entry = 1;
   qsort(v->members, v->count, sizeof(*v->members), compare_member);
   continue;
  }
  member->entry = 1;
 }
 v->entry_count = entry_count;*out = v;return 0;
}
int rt_component_version_open(const char *path, const char *const *members, size_t count,
                             const char *const *entries, size_t entry_count,
                             struct rt_component_version **out)
{
 struct rt_component_version *v;struct stat status;struct bpf_program *program;
 int error, fd;
 *out = NULL;pthread_once(&handlers_once, handlers);
 if (handler_error) return handler_error;
 error = allocate(members,count,entries,entry_count,&v);if (error) return error;
 fd = open(path,O_RDONLY);if (fd < 0) {error = -errno;goto fail;}
 if (fstat(fd,&status)) {error = -errno;close(fd);goto fail;}
 v->data = malloc(status.st_size);
 if (!v->data) {error = -ENOMEM;close(fd);goto fail;}
 size_t offset = 0;
 while (offset < (size_t)status.st_size) {
  ssize_t n = read(fd,(char *)v->data+offset,status.st_size-offset);
  if (n < 0 && errno == EINTR) continue;
  if (n <= 0) {error = n < 0 ? -errno : -EIO;close(fd);goto fail;}
  offset += n;
 }
 close(fd);
 v->skeleton = calloc(1,sizeof(*v->skeleton));
 if (!v->skeleton) {error = -ENOMEM;goto fail;}
 v->skeleton->sz = sizeof(*v->skeleton);v->skeleton->name = "component";
 v->skeleton->data = v->data;v->skeleton->data_sz = status.st_size;v->skeleton->obj = &v->object;
 error = bpf_object__open_skeleton(v->skeleton,NULL);if (error) goto fail;
 bpf_object__for_each_program(program,v->object) {
  const char *section = bpf_program__section_name(program);
  struct member *member;const char *target;int native = !strncmp(section,"component.native/",17);
  if (native) {
   const char *split = strchr(section+17,'/');
   if (!split || split == section+17 || !split[1]) {error = -EINVAL;goto fail;}
   char *name = strndup(section+17,split-(section+17));
   if (!name) {error = -ENOMEM;goto fail;}
   member = find_member(v,name);free(name);target = split+1;
  } else {
   target = rt_component_source(section);
   if (!target) {error = -EPROTO;goto fail;}
   member = find_member(v,target);
  }
  if (!member) continue;
  
  free(member->target);
  member->target = strdup(target);if (!member->target) {error = -ENOMEM;goto fail;}
  member->program = program;
  if (native) member->kind = 3;
  if (!native) bpf_program__set_flags(program,bpf_program__flags(program)|BPF_F_EBPFOS_COMPONENT);
  if (v->policy == BPF_POLICY_SAFE && !native)
   bpf_program__set_safety_policy(program,BPF_POLICY_SAFE);
 }
 /* A callable entry needs its own program even when another root retains
  * its function body as a subprogram. Table-only entries still publish a
  * program FD through the operations map rather than a text target. */
 for (size_t i = 0; i < v->count; ++i)
  if (v->members[i].entry && !v->members[i].program) {error = -ENOENT;goto fail;}
 error = member_types(v,bpf_object__btf(v->object));if (error) goto fail;
 *out = v;return 0;
fail:
 rt_component_version_close(v);return error;
}

/* Pinned programs retain their used maps. Recover the complete DATASEC
 * name from map BTF; kernel map names alone are truncated to 15 bytes.
 */
static int pinned_side_map(const struct rt_component_version *version,const char *name,int *owner)
{
 int found=-ENOENT;
 for(size_t m=0;m<version->count;++m) {
  if(!version->members[m].entry)continue;
  int program=version->members[m].fd,error;
  struct bpf_prog_info info={};uint32_t size=sizeof(info);
  error=bpf_prog_get_info_by_fd(program,&info,&size);if(error){if(found>=0)close(found);return error;}
  uint32_t *ids=calloc(info.nr_map_ids,sizeof(*ids));
  if(info.nr_map_ids&&!ids){if(found>=0)close(found);return -ENOMEM;}
  info=(struct bpf_prog_info){.nr_map_ids=info.nr_map_ids,.map_ids=(uintptr_t)ids};
  size=sizeof(info);error=bpf_prog_get_info_by_fd(program,&info,&size);
  if(error){free(ids);if(found>=0)close(found);return error;}
  for(uint32_t n=0;n<info.nr_map_ids;++n) {
   int fd=bpf_map_get_fd_by_id(ids[n]);if(fd<0){error=fd;break;}
   struct bpf_map_info map={};uint32_t bytes=sizeof(map);
   error=bpf_map_get_info_by_fd(fd,&map,&bytes);if(error){close(fd);break;}
   struct btf *types=map.btf_id?btf__load_from_kernel_by_id(map.btf_id):NULL;
   error=libbpf_get_error(types);if(error){close(fd);break;}
   int matches=rt_side_map_matches(name,types,map.btf_value_type_id);
   btf__free(types);
   if(!matches){close(fd);continue;}
   if(found>=0)close(fd);
   else {found=fd;*owner=program;}
  }
  free(ids);if(error){if(found>=0)close(found);return error;}
 }
 return found;
}
static int side_module(int program,char **out)
{
 struct bpf_prog_info info={};uint32_t size=sizeof(info);
 int error=bpf_prog_get_info_by_fd(program,&info,&size);if(error)return error;
 
 int fd=bpf_btf_get_fd_by_id(info.attach_btf_obj_id);if(fd<0)return fd;
 char name[256]={};struct bpf_btf_info native={.name=(uintptr_t)name,.name_len=sizeof(name)};
 size=sizeof(native);error=bpf_btf_get_info_by_fd(fd,&native,&size);close(fd);if(error)return error;
 
 *out=strdup(!strcmp(name,"vmlinux")?"":name);return *out?0:-ENOMEM;
}
int rt_component_version_reuse_side_fields(struct rt_component_version *next,
 const struct rt_component_version *previous)
{
 if(!next||!previous||!next->object)return -EOPNOTSUPP;
 if(previous->object) {
  int error=rt_side_object_maps_reuse(next->object,previous->object);if(error)return error;
 }
 
 struct bpf_map *map;
 bpf_object__for_each_map(map,next->object) {
  const char *name=bpf_map__name(map);
  bool objects=rt_side_object_map(name);
  if(strncmp(name,".data.side.",11)&&!objects)continue;
  if(objects&&previous->object)continue;
  int owner=-1,old=-ENOENT;
  if(previous->object) {
   struct bpf_map *existing=bpf_object__find_map_by_name(previous->object,name);
   if(existing)old=fcntl(bpf_map__fd(existing),F_DUPFD_CLOEXEC,3);
   if(existing&&old<0)return -errno;
  } else old=pinned_side_map(previous,name,&owner);
  if(old==-ENOENT)continue; /* A newly introduced field keeps its initializer. */
  if(old<0)return old;
  if(objects) {
   int error=bpf_map__reuse_fd(map,old);close(old);if(error)return error;
   continue;
  }
  int error;
  char *source=NULL;
  if(previous->module){source=strdup(previous->module);error=source?0:-ENOMEM;}
  else error=side_module(owner,&source);
  if(error){close(old);return error;}
  if(!next->side_source)next->side_source=source;else free(source);
  error=bpf_map__reuse_fd(map,old);close(old);if(error)return error;
 }
 return 0;
}
static int pin_path(char *buffer, size_t size, const char *directory, size_t index)
{ return snprintf(buffer,size,"%s/%zu",directory,index) >= (int)size ? -ENAMETOOLONG : 0; }
int rt_component_version_reopen(const char *directory, const char *const *members, size_t count,
                               const char *const *entries, size_t entry_count,
                               struct rt_component_version **out)
{
 struct rt_component_version *v;char path[PATH_MAX];*out = NULL;
 int error = allocate(members,count,entries,entry_count,&v);if (error) return error;
 for (size_t i = 0; i < count; ++i) {
  if (!v->members[i].entry) continue;
  error = pin_path(path,sizeof(path),directory,i);if (error) goto fail;
  v->members[i].fd = bpf_obj_get(path);
  if (v->members[i].fd < 0) {error = v->members[i].fd;goto fail;}
 }
 snprintf(path,sizeof(path),"%s/members",directory);
 int metadata = bpf_obj_get(path);
 if (metadata >= 0) {
  struct bpf_map_info info = {};uint32_t size = sizeof(info);
  error = bpf_map_get_info_by_fd(metadata,&info,&size);
  if (error) {close(metadata);goto fail;}
  for (uint32_t i = 0; i < count; ++i) {
   uint32_t kind;error = bpf_map_lookup_elem(metadata,&i,&kind);if (error) break;
   v->members[i].kind = kind;
  }
  close(metadata);if (error) goto fail;
 } else {
  /* Older pins only represent components whose members are all entries. */
  for (size_t i = 0; i < count; ++i) {
   struct bpf_prog_info info = {};uint32_t size = sizeof(info);
   error = bpf_prog_get_info_by_fd(v->members[i].fd,&info,&size);if (error) goto fail;
   v->members[i].kind = info.type == BPF_PROG_TYPE_NATIVE ? 3 : 0;
   if (info.btf_id) {
    struct btf *types = btf__load_from_kernel_by_id(info.btf_id);
    if (!libbpf_get_error(types)) {
     int id = btf__find_by_name_kind(types,v->members[i].name,BTF_KIND_FUNC);
     if (id > 0) v->members[i].kind = btf_vlen(btf__type_by_id(types,id)) == BTF_FUNC_STATIC ? 2 : 1;
     btf__free(types);
    }
   }
  }
 }
 v->directory = strdup(directory);
 if (!v->directory) {error = -ENOMEM;goto fail;}
 *out = v;return 0;
fail:
 rt_component_version_close(v);return error;
}
int rt_component_version_add_target(struct rt_component_version *v,const char *member,const char *target)
{
 struct member *entry=find_member(v,member);char *name;char **grown;
 if(!entry)return -EINVAL;
 /* A callable table method need not have an independent native text entry. */
 if(!target) {
  
  entry->table_only=1;return 0;
 }
 
 name=strdup(target);if(!name)return -ENOMEM;
 grown=realloc(entry->bindings,(entry->binding_count+1)*sizeof(*grown));
 if(!grown){free(name);return -ENOMEM;}
 entry->bindings=grown;entry->bindings[entry->binding_count++]=name;return 0;
}
static size_t target_count(const struct rt_component_version *v)
{
 size_t count=0;for(size_t i=0;i<v->count;++i)if(v->members[i].entry&&!v->members[i].table_only)
  count+=v->members[i].binding_count?v->members[i].binding_count:1;
 return count;
}
/* Resolve named inline members only. Retain the root type for the kernel
 * check, even when the requested field belongs to an embedded record.
 */
static int resolve_write_path(const struct btf *btf,int root,const char *path,bool cpu,bool links,
                              struct bpf_ebpfos_field_access *row)
{
 const struct btf_type *type=root>0?btf__type_by_id(btf,root):NULL;
 uint64_t offset=0;
 for(;;) {
  size_t length=strcspn(path,".");
  if(!length||!type||!btf_is_struct(type))return -EINVAL;
  unsigned field=btf_vlen(type);
  for(unsigned j=0;j<btf_vlen(type);++j) {
   const char *name=btf__name_by_offset(btf,btf_members(type)[j].name_off);
   if(!name||strlen(name)!=length||memcmp(path,name,length))continue;
   if(field!=btf_vlen(type))return -EINVAL;
   field=j;
  }
  if(field==btf_vlen(type))return -ENOENT;
  unsigned bits=btf_member_bit_offset(type,field);
  if(bits%8||btf_member_bitfield_size(type,field))return -EINVAL;
  int id=btf__resolve_type(btf,btf_members(type)[field].type);
  const struct btf_type *child=id>0?btf__type_by_id(btf,id):NULL;
  /* Only the kernel can authorize a store. A pointer is a leaf, never
   * a path to a second object. Its BTF type field is not a byte size.
   */
  if(child&&btf_is_ptr(child)&&!path[length]) {
   if(!cpu) {
    if(!links||strcmp(btf__name_by_offset(btf,type->name_off),"list_head"))return -EINVAL;
    int target=btf__resolve_type(btf,child->type);
    if(target<=0||btf__type_by_id(btf,target)!=type)return -EINVAL;
   }
   size_t bytes=btf__pointer_size(btf);
   if(bytes!=8||bits/8+bytes>type->size||offset+bits/8>UINT32_MAX)return -EINVAL;
   row->btf_id=root;row->offset=offset+bits/8;row->size=bytes;
   return 0;
  }
  if(!child||(!btf_is_struct(child)&&!btf_is_int(child))||
     bits/8+(uint64_t)child->size>type->size)return -EINVAL;
  offset+=bits/8;
  type=child;
  if(!path[length])break;
  path+=length+1;
 }
 if(!btf_is_int(type)||!type->size||type->size>8||btf_int_offset(type)||
    btf_int_bits(type)!=8*type->size||offset>UINT32_MAX)return -EINVAL;
 row->btf_id=root;row->offset=offset;row->size=type->size;
 return 0;
}

/* Compiler tags carry the original source writes. Resolve their actual
 * kernel object/field before verification and bind the final func_info owner.
 */
static int prepare_writes(struct rt_component_version *v,const char *module)
{
 const struct btf *program=bpf_object__btf(v->object);int tagged=0,error;
 for(uint32_t id=1;id<btf__type_cnt(program);++id) {
  const struct btf_type *type=btf__type_by_id(program,id);
  if(btf_is_decl_tag(type)&&!strncmp(btf__name_by_offset(program,type->name_off),"component.write/",16))tagged=1;
 }
 if(!tagged)return 0;
 if(v->policy!=BPF_POLICY_SAFE) {
  error=bpf_object__prepare(v->object);if(error)return error;
 }
 program=bpf_object__btf(v->object);
 struct btf *base=btf__load_vmlinux_btf(),*native;
 error=libbpf_get_error(base);if(error)return error;
 native=module?btf__load_module_btf(module,base):base;
 error=libbpf_get_error(native);if(error){btf__free(base);return error;}
 for(size_t m=0;m<v->count&&!error;++m) {
  struct member *member=&v->members[m];if(!member->entry||member->kind==3)continue;
  const struct bpf_func_info *info=bpf_program__func_info(member->program);
  uint32_t count=bpf_program__func_info_cnt(member->program);
  for(uint32_t id=1;id<btf__type_cnt(program)&&!error;++id) {
   const struct btf_type *tag=btf__type_by_id(program,id);
   if(!btf_is_decl_tag(tag)||btf_decl_tag(tag)->component_idx!=-1)continue;
   const char *text=btf__name_by_offset(program,tag->name_off);
   if(strncmp(text,"component.write/",16))continue;
   uint32_t owner=count;
   for(uint32_t j=0;j<count;++j)if(info[j].type_id==tag->type)owner=j;
   if(owner==count)continue;
   const char *split=strchr(text+16,'/');
   if(!split||split==text+16||!split[1]||strchr(split+1,'/')){error=-EINVAL;break;}
   char *object=strndup(text+16,split-text-16);if(!object){error=-ENOMEM;break;}
   bool cpu=v->policy==BPF_POLICY_SAFE&&!module&&!strcmp(object,"__percpu_area");
   int variable=btf__find_by_name_kind(native,object,BTF_KIND_VAR);free(object);
   if(variable<0){error=variable;break;}
   const struct btf_type *var=btf__type_by_id(native,variable);
   int record_id=btf__resolve_type(native,var->type);
   struct bpf_ebpfos_field_access row={.func_info_idx=owner};
   error=resolve_write_path(native,record_id,split+1,cpu,v->policy==BPF_POLICY_SAFE&&!module,&row);
   if(error)break;
   struct bpf_ebpfos_field_access *grown=realloc(member->writes,(member->write_count+1)*sizeof(*grown));
   if(!grown){error=-ENOMEM;break;}member->writes=grown;
   member->writes[member->write_count++]=row;
  }
  if(!error&&member->write_count)error=bpf_program__set_ebpfos_field_accesses(member->program,member->writes,member->write_count);
 }
 if(native!=base)btf__free(native);btf__free(base);return error;
}
static int prepare_callables_and_tables(struct rt_component_version *v, const char *module);
static int populate_tables(struct rt_component_version *v);
static int prepare_callable_program(struct bpf_program *program,
 struct bpf_prog_load_opts *opts, long cookie)
{
 struct member *member = (void *)cookie;
 (void)program;
 opts->attach_btf_id = member->field_proto;
 opts->attach_btf_obj_fd = member->field_source;
 return 0;
}
int rt_component_version_set_policy(struct rt_component_version *v, enum bpf_safety_policy policy)
{
 if (policy != BPF_POLICY_SAFE && policy != BPF_POLICY_LIVEPATCH) return -EINVAL;
 v->policy = policy;
 for (size_t i = 0; i < v->count; ++i) {
  if (!v->members[i].program || v->members[i].kind == 3) continue;
  int error = bpf_program__set_safety_policy(v->members[i].program,policy);
  if (error) return error;
 }
 return 0;
}

const char *rt_component_version_boundary_report(const struct rt_component_version *v)
{ return v->boundary_report; }

static int compare_offset(const void *key, const void *record)
{
 uint32_t at = *(const uint32_t *)key, start = ((const struct bpf_func_info *)record)->insn_off;
 return (at > start) - (at < start);
}

static const char *function_name(const struct btf *types, uint32_t id)
{
 const struct btf_type *type = types ? btf__type_by_id(types,id) : NULL;
 return type && btf_is_func(type) ? btf__name_by_offset(types,type->name_off) : NULL;
}

/* The relocated instruction stream includes the subprograms of this root.
 * A catalog import or a matching name alone does not establish a provider. */
static void safe_calls(struct rt_component_version *v, FILE *report, const char *entry,
                       const struct btf *types, const struct bpf_func_info *info, size_t n,
                       const struct bpf_insn *insns, size_t count)
{
 if (!info || libbpf_get_error(info) || !n || info[0].insn_off) {
  fprintf(report,"safe: %s has no function boundaries\n",entry);
  return;
 }
 size_t owner = 0;
 for (size_t pc = 0; pc < count; ++pc) {
  const struct bpf_insn *call = &insns[pc];
  bool callback = call->code == (BPF_LD | BPF_DW | BPF_IMM) && call->src_reg == BPF_PSEUDO_FUNC;
  /* The verifier owns helper, kfunc and dynamic call admission. */
  if (!callback && !(call->code == (BPF_JMP | BPF_CALL) && call->src_reg == BPF_PSEUDO_CALL))
   continue;
  while (owner+1 < n && info[owner+1].insn_off <= pc) ++owner;
  const char *caller = owner ? function_name(types,info[owner].type_id) : entry;
  int64_t dest = (int64_t)pc + 1 + call->imm;
  uint32_t at = dest;
  const struct bpf_func_info *fn = dest >= 0 && (uint64_t)dest < count
   ? bsearch(&at,info,n,sizeof(*info),compare_offset) : NULL;
  const char *target = fn ? function_name(types,fn->type_id) : NULL;
  struct member *member = target ? find_member(v,target) : NULL;
  const char *reason = "unlisted";
  if (member && member->kind == 3) reason = "native";
  else if (member && member->program && (bpf_program__flags(member->program) & BPF_F_TRUSTED_KERNEL))
   reason = "trusted";
  else if (member && (member->kind == 1 || member->kind == 2)) continue;
  fprintf(report,"safe: %s[%zu] verified -> %s: %s -> %s (src=%u off=%d imm=%d)\n",
          entry,pc,reason,caller ?: "?",target ?: "<unresolved>",call->src_reg,call->off,call->imm);
 }
}

static int safe_boundary(struct rt_component_version *v)
{
 size_t length = 0;
 free(v->boundary_report);
 v->boundary_report = NULL;
 FILE *report = open_memstream(&v->boundary_report,&length);
 if (!report) return -errno;
 struct bpf_program *program;
 bpf_object__for_each_program(program,v->object) {
  const char *entry = rt_component_source(bpf_program__section_name(program));
  struct member *member = entry ? find_member(v,entry) : NULL;
  if (!member || !member->entry || member->program != program) {
   fprintf(report,"safe: unlisted or native entry %s\n",bpf_program__section_name(program));
   continue;
  }
  /* The entry and its relocated subprograms share a single load tier.
   * Its wrapper is not a verified caller when the entry itself is trusted. */
  if (bpf_program__flags(program) & BPF_F_TRUSTED_KERNEL) {
   fprintf(report,"safe: trusted entry %s\n",entry);
   continue;
  }
  safe_calls(v,report,entry,bpf_object__btf(v->object),bpf_program__func_info(program),
             bpf_program__func_info_cnt(program),bpf_program__insns(program),
             bpf_program__insn_cnt(program));
 }
 for (size_t i = 0; i < v->count; ++i)
  if (v->members[i].kind == 3) fprintf(report,"safe: native member %s\n",v->members[i].name);
 int failed = ferror(report);
 if (fclose(report) || failed) return -EIO;
 return length ? -EACCES : 0;
}

int rt_component_version_load(struct rt_component_version *v, const char *logs, const char *module)
{
 int error;char path[PATH_MAX];
 if (!v->skeleton) return -EINVAL;
 v->module=strdup(module?module:"");if(!v->module)return -ENOMEM;
 for (size_t i = 0; i < v->count; ++i) if (!v->members[i].entry && v->members[i].kind == 3) {
  char *target = strdup(v->members[i].target);if (!target) return -ENOMEM;
  char *name = strchr(target,':');*name++ = 0;
  struct btf *base = btf__load_vmlinux_btf();error = libbpf_get_error(base);
  if (error) {free(target);return error;}
  struct btf *types = btf__load_module_btf(target,base);error = libbpf_get_error(types);
  if (!error) {
   error = btf__find_by_name_kind(types,name,BTF_KIND_FUNC);
   if (error >= 0 && (uint32_t)error < btf__type_cnt(base)) error = -ENOENT;
   btf__free(types);
  }
  btf__free(base);free(target);if (error < 0) return error;
 }
 error=rt_side_maps_prepare(v->object);if(error)return error;
 error = prepare_callables_and_tables(v,module);if (error) return error;
 for (size_t i = 0; i < v->count; ++i) {
  if (!v->members[i].entry) continue;
  if (v->members[i].field_proto) {
   error = bpf_program__set_prepare_load_fn(v->members[i].program, prepare_callable_program, (long)&v->members[i]);
   if (error) return error;
   continue;
  }
  const char *target=v->members[i].kind!=3&&v->members[i].binding_count?
   v->members[i].bindings[0]:v->members[i].target;
  char *qualified=NULL;
  if(module&&target&&v->members[i].kind!=3&&!strchr(target,':')&&
     asprintf(&qualified,"%s:%s",module,target)<0)return -ENOMEM;
  error = bpf_program__set_attach_target(v->members[i].program,0,qualified?qualified:target);
  free(qualified);
  if (error) return error;
 }
 if (logs) {
  if (mkdir(logs,0700) && errno != EEXIST) return -errno;
  for (size_t i = 0; i < v->count; ++i) {
   if (!v->members[i].entry) continue;
   v->members[i].log = calloc(65536,1);if (!v->members[i].log) return -ENOMEM;
   bpf_program__set_log_buf(v->members[i].program,v->members[i].log,65536);
   /* BPF_LOG_STATS retains verdicts and diagnostics without an instruction
    * trace whose size can turn a successful verification into ENOSPC. */
   bpf_program__set_log_level(v->members[i].program,4);
  }
 }
 if (v->policy == BPF_POLICY_SAFE) {
  error = bpf_object__prepare(v->object);
  if (!error) error = safe_boundary(v);
 }
 if (!error) error = prepare_writes(v,module);
 if(!error)error = bpf_object__load_skeleton(v->skeleton);
 if(!error)error = rt_source_initializers(v->object,v->data,v->skeleton->data_sz);
 for (size_t i = 0; i < v->count; ++i) {
  if (!v->members[i].entry) continue;
  if (!error) v->members[i].fd = bpf_program__fd(v->members[i].program);
  if (logs && !pin_path(path,sizeof(path),logs,i)) {
   FILE *file = fopen(path,"w");
   if (file) {fwrite(v->members[i].log,1,strlen(v->members[i].log),file);fclose(file);}
  }
 }
 if (!error) error = populate_tables(v);
 return error;
}
int rt_component_version_pin(struct rt_component_version *v, const char *directory)
{
 char path[PATH_MAX];size_t i;int error;
 if (mkdir(directory,0700)) return -errno;
 for (i = 0; i < v->count+v->table_count; ++i) {
  if (i < v->count && !v->members[i].entry) continue;
  error = pin_path(path,sizeof(path),directory,i);if (error) break;
  int fd = i < v->count ? v->members[i].fd : v->tables[i-v->count].fd;
  error = bpf_obj_pin(fd,path);if (error) break;
 }
 if (i == v->count+v->table_count) {
  /* Persist verification modes, including native exceptions, for reopen.
   * This metadata map is never read by a component or its call path. */
  int fd = bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_members",4,4,v->count,NULL);
  if (fd < 0) error = fd;
  else {
   for (uint32_t key = 0; key < v->count; ++key) {
    uint32_t kind = v->members[key].kind;
    error = bpf_map_update_elem(fd,&key,&kind,BPF_ANY);if (error) break;
   }
   if (!error) error = bpf_map_freeze(fd);
   if (!error) {snprintf(path,sizeof(path),"%s/members",directory);error = bpf_obj_pin(fd,path);}
   close(fd);
  }
  if (!error) return 0;
 }
 while (i) {--i;if (!pin_path(path,sizeof(path),directory,i)) unlink(path);}
 rmdir(directory);return error;
}
int rt_component_version_unpin(struct rt_component_version *v, const char *directory)
{
 char path[PATH_MAX];int error;
 for (size_t i = 0; i < v->count+v->table_count; ++i) {
  if (i < v->count && !v->members[i].entry) continue;
  error = pin_path(path,sizeof(path),directory,i);if (error) return error;
  if (unlink(path)) return -errno;
 }
 snprintf(path,sizeof(path),"%s/members",directory);
 if (unlink(path) && errno != ENOENT) return -errno;
 return rmdir(directory) ? -errno : 0;
}
size_t rt_component_version_count(const struct rt_component_version *v) {return v->count;}
const char *rt_component_version_member(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].name : NULL;}
int rt_component_version_program(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].fd : -EINVAL;}
int rt_component_version_member_kind(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].kind : -EINVAL;}
int rt_component_version_member_entry(const struct rt_component_version *v, size_t i)
{return i < v->count ? v->members[i].entry : -EINVAL;}
static int entry_programs(const struct rt_component_version *v, int **out)
{
 size_t count = target_count(v);
 int *programs = calloc(count ? count : 1,sizeof(*programs));size_t n = 0;
 if (!programs) return -ENOMEM;
 for (size_t i = 0; i < v->count; ++i) if (v->members[i].entry&&!v->members[i].table_only)
  for(size_t b=0;b<(v->members[i].binding_count?v->members[i].binding_count:1);++b)programs[n++]=v->members[i].fd;
 *out = programs;return 0;
}
static int create_link(struct rt_component_version *v, const char *module, int cgroup, int objects, unsigned int flags, uint64_t process)
{
 struct btf *base = btf__load_vmlinux_btf(), *types = NULL;
 uint32_t *targets = NULL;int btffd = 0, *programs = NULL, error;
 struct bpf_kernel_rule_function *functions = NULL;
 int *sources = NULL;
 error = libbpf_get_error(base);if (error) return error;
 btffd = rt_btf_source_open(module,base,&types);
 if (btffd < 0) {error = btffd;goto done;}

 size_t count = objects ? 0 : target_count(v);
 targets = calloc(count ? count : 1,sizeof(*targets));if (!targets) {error = -ENOMEM;goto done;}
 error = entry_programs(v,&programs);if (error) goto done;
 sources = calloc(v->count ? v->count : 1,sizeof(*sources));
 if (!sources) {error = -ENOMEM;goto done;}
 if (cgroup >= 0 || process) {
  functions = calloc(count ? count : 1,sizeof(*functions));
  if (!functions) {error = -ENOMEM;goto done;}
 }
 size_t n = 0;
 for (size_t i = 0; i < v->count; ++i) if (!objects && v->members[i].entry&&!v->members[i].table_only) {
  struct member *member=&v->members[i];
  struct btf *provider = NULL;
  uint32_t default_target = 0;
  if (cgroup >= 0 || process || !member->binding_count) {
   /* Pins retain the program's actual load provider too. A shared prototype
    * or a same-named Core function cannot supply a module target's identity. */
   struct bpf_prog_info info = {};uint32_t size = sizeof(info);
   error = bpf_prog_get_info_by_fd(member->fd,&info,&size);if (error) goto done;
   sources[i] = rt_btf_source_load(info.attach_btf_obj_id,base,&provider);
   if (sources[i] < 0) {error = sources[i];sources[i] = 0;goto done;}
   default_target = info.attach_btf_id;
  }
  for(size_t b=0;b<(member->binding_count?member->binding_count:1);++b) {
   /* The loaded default already identifies the actual Native FUNC. Source
    * names can differ; pins retain the same ID without another name lookup.
    * Explicit bindings still select every requested target in this scope. */
   int target;
   if (!member->binding_count && (cgroup >= 0 || process)) target = default_target;
   else {
    const char *name;
    if (member->binding_count) name = member->bindings[b];
    else {
     const struct btf *native = provider ? provider : base;
     const struct btf_type *function = btf__type_by_id(native,default_target);
     if (!function || !btf_is_func(function)) {error = -EINVAL;btf__free(provider);goto done;}
     name = btf__name_by_offset(native,function->name_off);
    }
    target = btf__find_by_name_kind((cgroup >= 0 || process) ? (provider ? provider : base) : (types ? types : base),name,BTF_KIND_FUNC);
   }
   if (target < 0) {error = target;btf__free(provider);goto done;}
   targets[n] = target;
   if (functions) functions[n] = (struct bpf_kernel_rule_function){
    .btf_obj_fd=sources[i],.btf_id=target,.prog_fd=member->fd};
   ++n;
  }
  btf__free(provider);
 }
 int *tables = NULL;
 if (v->table_count) {
  tables = calloc(v->table_count,sizeof(*tables));if (!tables) {error = -ENOMEM;goto done;}
  for (size_t i = 0; i < v->table_count; ++i) tables[i] = v->tables[i].fd;
 }
 LIBBPF_OPTS(bpf_link_create_opts, options, .flags = flags,
  .entry.count = count,.entry.target_btf_ids = targets,.entry.prog_fds = programs,
  .entry.operations_count = v->table_count,.entry.operations_fds = tables);
 if (cgroup >= 0 || process) {
  struct bpf_kernel_rule_version version = {.function_count=count,
   .function_btf_ids=(uintptr_t)functions,
   .operations_count=v->table_count,.operations_fds=(uintptr_t)tables};
  error = process ? rt_process_rule_create(process, &version, 1, 0, NULL, 0)
                  : rt_cgroup_rule_create(cgroup, &version, 1, NULL, 0);
  if (error < 0) error = -errno;
 } else error = bpf_link_create(0,btffd,BPF_TRACE_ENTRY,&options);
 free(tables);
done:
 if (sources) for (size_t i = 0; i < v->count; ++i) if (sources[i] > 0) close(sources[i]);
 free(sources);free(functions);
 if (btffd > 0) close(btffd);btf__free(types);btf__free(base);free(targets);free(programs);return error;
}
int rt_component_version_link(struct rt_component_version *v, const char *module)
{ return create_link(v,module,-1,0,0,0); }
int rt_component_version_link_epoch(struct rt_component_version *v, const char *module)
{ return create_link(v,module,-1,0,BPF_F_ENTRY_EPOCH,0); }
int rt_component_version_bind_cgroup(struct rt_component_version *v, const char *directory)
{
 int fd = open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
 if (fd < 0) return -errno;
 int result = create_link(v,NULL,fd,0,0,0);close(fd);return result;
}
int rt_component_version_bind_objects(struct rt_component_version *v, const char *directory)
{
 
 int fd = -1;
 if (directory) {fd = open(directory,O_RDONLY|O_DIRECTORY|O_CLOEXEC);if (fd < 0) return -errno;}
 int result = create_link(v,NULL,fd,1,0,0);if (fd >= 0) close(fd);return result;
}
int rt_component_version_bind_process(struct rt_component_version *v, uint64_t process)
{
 if (!process) return -EINVAL;
 return create_link(v,NULL,-1,0,0,process);
}
static int update_link(struct rt_component_version *v, int link,
 const struct rt_component_version *expected, int migration, int reverse)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 int error = bpf_link_get_info_by_fd(link,&info,&size);if (error) return error;
 
 
 int *programs = NULL, *previous = NULL, *tables = NULL, *old_tables = NULL;
 error = entry_programs(v,&programs);if (error) return error;
 if (expected) {error = entry_programs(expected,&previous);if (error) goto done;}
 if (v->table_count) {
  tables = calloc(v->table_count,sizeof(*tables));old_tables = calloc(v->table_count,sizeof(*old_tables));
  if (!tables || !old_tables) {error = -ENOMEM;goto done;}
  for (size_t i = 0; i < v->table_count; ++i) {
   tables[i] = v->tables[i].fd;
   if (expected) old_tables[i] = expected->tables[i].fd;
  }
 }
 LIBBPF_OPTS(bpf_link_update_opts, options,.flags = expected ? BPF_F_REPLACE : 0,
  .entry.count = info.entry.count,.entry.prog_fds = programs,.entry.old_prog_fds = previous,
  .entry.operations_count = v->table_count,.entry.operations_fds = tables,
  .entry.old_operations_fds = expected ? old_tables : NULL,
  .entry.migration_prog_fd = migration,.entry.reverse_prog_fd = reverse);
 error = bpf_link_update(link,0,&options);
done:
 free(programs);free(previous);free(tables);free(old_tables);return error;
}
int rt_component_version_update(struct rt_component_version *v, int link,
 const struct rt_component_version *expected)
{ return update_link(v,link,expected,0,0); }
int rt_component_version_update_epoch(struct rt_component_version *v, int link,
 const struct rt_component_version *expected, int migration, int reverse)
{ return update_link(v,link,expected,migration,reverse); }
#include "component_epoch.h"
int rt_component_link_epoch_info(int link, uint32_t *flags, uint32_t *migration, uint32_t *reverse)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 int error = bpf_link_get_info_by_fd(link,&info,&size);if (error) return error;
 
 *flags = info.entry.epoch_flags;*migration = info.entry.migration_prog_id;
 *reverse = info.entry.reverse_prog_id;return 0;
}
int rt_component_link_open(const char *pin) {return bpf_obj_get(pin);}
int rt_component_link_pin(int link, const char *pin) {return bpf_obj_pin(link,pin);}
int rt_component_link_detach(int link) {return bpf_link_detach(link);}
int rt_component_rule_update(int link, int program, int expected)
{ return rt_kernel_rule_update(link,program,expected) ? -errno : 0; }
int rt_component_rule_info(int link, uint64_t *epoch, uint32_t *versions,
                           uint32_t *detached, uint32_t *program)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 if (bpf_link_get_info_by_fd(link,&info,&size)) return -errno;
 if (info.type != BPF_LINK_TYPE_KERNEL_RULE) return -EINVAL;
 *epoch=info.kernel_rule.epoch;*versions=info.kernel_rule.versions;
 *detached=info.kernel_rule.detached;*program=info.prog_id;return 0;
}
int rt_component_link_info(int link, uint32_t *targets, uint32_t *programs,
                           uint32_t *count, uint64_t *revision, uint32_t *detached,
                           uint32_t *btf_object_id, uint64_t *cgroup_id)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 info.entry.count = *count;info.entry.target_btf_ids = *count ? (uintptr_t)targets : 0;
 info.entry.prog_ids = *count ? (uintptr_t)programs : 0;
 int error = bpf_link_get_info_by_fd(link,&info,&size);if (error) return error;
 
 *count = info.entry.count;*revision = info.entry.revision;*detached = info.entry.detached;
 *btf_object_id = info.entry.target_btf_obj_id;*cgroup_id = info.entry.cgroup_id;return 0;
}
int rt_component_program_info_with_tier(int fd, uint32_t *id, uint32_t *type, uint32_t *tier)
{
 struct bpf_prog_info info = {};uint32_t size = sizeof(info);
 int error = bpf_prog_get_info_by_fd(fd,&info,&size);if (error) return error;
 if (tier)
  *tier = size >= offsetof(struct bpf_prog_info, tier) + sizeof(info.tier) ? info.tier : UINT32_MAX;
 *id = info.id;*type = info.type;return 0;
}
int rt_component_program_info(int fd, uint32_t *id, uint32_t *type)
{
 return rt_component_program_info_with_tier(fd, id, type, NULL);
}
const char *rt_component_libbpf_version(void) {return libbpf_version_string();}
const char *rt_component_program_type(uint32_t type) {return libbpf_bpf_prog_type_str(type);}

static int add_table(struct rt_component_version *v, const char *marker, const char *name,
                     const char *section, uint64_t offset, const uint32_t *slots, const char *const *fields,
                     const char *const *members, size_t count)
{
 struct operations_table table = {.fd = -1};int error = -ENOMEM;
 table.name = strdup(name);table.section = section ? strdup(section) : NULL;table.offset = offset;
 table.bindings = calloc(count ? count : 1,sizeof(*table.bindings));
 if (!table.name || (section && !table.section) || !table.bindings) goto fail;
 table.count = count;
 for (size_t i = 0; i < count; ++i) {
  table.bindings[i].member = find_member(v,members[i]);
  if (fields) {
   table.bindings[i].field = strdup(fields[i]);if (!table.bindings[i].field) goto fail;
  } else table.bindings[i].slot = slots[i];
  if (!table.bindings[i].member) {error = -ENOENT;goto fail;}
 }
 if (v->object) {
  table.map = bpf_object__find_map_by_name(v->object,marker);
  if (!table.map) {
   char prefixed[PATH_MAX];snprintf(prefixed,sizeof(prefixed),"__ops_%s",marker);
   table.map = bpf_object__find_map_by_name(v->object,prefixed);
  }
  if (!table.map) {
   struct bpf_map *map;size_t markers = 0;
   bpf_object__for_each_map(map,v->object) if (bpf_map__type(map) == BPF_MAP_TYPE_OPERATIONS) ++markers;
   error = markers ? -ENOENT : 1;goto fail;
  }
 } else {
  char path[PATH_MAX];
  error = pin_path(path,sizeof(path),v->directory,v->count+v->table_count);if (error) goto fail;
  table.fd = bpf_obj_get(path);if (table.fd < 0) {error = table.fd == -ENOENT && !v->table_count ? 1 : table.fd;goto fail;}
 }
 struct operations_table *grown = realloc(v->tables,(v->table_count+1)*sizeof(*grown));
 if (!grown) {error = -ENOMEM;goto fail;}
 v->tables = grown;v->tables[v->table_count++] = table;return 0;
fail:
 if (table.fd >= 0) close(table.fd);
 for (size_t i = 0; i < table.count; ++i) free(table.bindings[i].field);
 free(table.name);free(table.section);free(table.bindings);return error;
}
int rt_component_version_add_table(struct rt_component_version *v, const char *name,
 const uint32_t *slots, const char *const *members, size_t count)
{ return add_table(v,name,name,NULL,0,slots,NULL,members,count); }
int rt_component_version_add_table_fields(struct rt_component_version *v, const char *name,
 const char *const *fields, const char *const *members, size_t count)
{ return add_table(v,name,name,NULL,0,NULL,fields,members,count); }

int rt_component_version_add_table_storage(struct rt_component_version *v, const char *marker,
 const char *name, const char *section, uint64_t offset,
 const char *const *fields, const char *const *members, size_t count)
{ return add_table(v,marker,name,section,offset,NULL,fields,members,count); }

static int prepare_callables_and_tables(struct rt_component_version *v, const char *module)
{
 struct bpf_map *map;size_t maps = 0;
 bpf_object__for_each_map(map,v->object) if (bpf_map__type(map) == BPF_MAP_TYPE_OPERATIONS) ++maps;
 bool callable = false;
 for (size_t i = 0; i < v->count; ++i)
  callable |= v->members[i].entry && v->members[i].kind != 3;
 if (!maps && !callable) return 0;
 struct btf *base = btf__load_vmlinux_btf(), *types = NULL;
 int error = libbpf_get_error(base), source = -1;if (error) return error;
 source = rt_btf_source_open(module,base,&types);if (source < 0) {error = source;goto done;}
 struct btf *btf = types ? types : base;
 for (size_t i = 0; i < v->count; ++i) {
  struct member *member = &v->members[i];
  if (!member->entry || member->kind == 3) continue;
  int id = rt_btf_callable_target(btf, bpf_object__btf(v->object),
   member->binding_count ? member->bindings[0] : member->name);
  if (id < 0) continue; /* The ordinary loader still decides an unresolved target. */
  const struct btf_type *function = btf__type_by_id(btf, id);
  char *name = strdup(btf__name_by_offset(btf, function->name_off));
  if (!name) {error = -ENOMEM;goto done;}
  free(member->target);member->target = name;
  if (source>0 && !rt_btf_callable_source(btf,source,id)) {
   /* Reuse the existing load-context handler for the actual Core FUNC,
    * instead of qualifying that function under the supplied module. */
   member->field_proto=id;member->field_source=0;
  }
 }
 for (size_t i = 0; i < v->table_count; ++i) {
  struct operations_table *table = &v->tables[i];
  uint32_t root;
  error = rt_btf_operations_prepare(btf,source,table->name,table->section,table->offset,table->map,&root,&table->size);
  if (error) goto done;
  table->fd = bpf_map__fd(table->map);
  /* Resolve field positions from the actual Linux BTF, not the marker's size. */
  for (size_t b = 0; b < table->count; ++b) {
   char ordinal[16];snprintf(ordinal, sizeof(ordinal), "%u", table->bindings[b].slot);
   uint32_t prototype;
   error = rt_btf_method_slot(btf, root,
    table->bindings[b].field ? table->bindings[b].field : ordinal, &table->bindings[b].slot, &prototype);
   if (error) goto done;
   struct member *member = table->bindings[b].member;
   if (member->entry && member->table_only && member->kind != 3 &&
       rt_btf_callable_target(btf, bpf_object__btf(v->object), member->name) < 0) {
    uint32_t preferred = rt_btf_prefer_method(btf,member->field_proto,prototype,bpf_object__btf(v->object),member->name);
    if (!member->field_proto) {
     int fd = source > 0 ? fcntl(source, F_DUPFD_CLOEXEC, 0) : 0;
     if (fd < 0) {error = -errno;goto done;}
     member->field_source = fd;
    }
    member->field_proto = preferred;
   }
  }
 }
 error = 0;
done:
 if (source > 0) close(source);btf__free(types);btf__free(base);return error;
}
static int populate_tables(struct rt_component_version *v)
{
 for (size_t i = 0; i < v->table_count; ++i) {
  struct operations_table *table = &v->tables[i];
  struct rt_btf_method *methods = calloc(table->count ? table->count : 1,sizeof(*methods));
  if (!methods) return -ENOMEM;
  for (size_t b = 0; b < table->count; ++b)
   methods[b] = (struct rt_btf_method){table->bindings[b].slot, table->bindings[b].member->fd};
  int error = rt_btf_operations_populate(table->fd,table->size,methods,table->count);
  free(methods);if (error) return error;
 }
 return 0;
}
size_t rt_component_version_table_count(const struct rt_component_version *v) {return v->table_count;}
const char *rt_component_version_table_name(const struct rt_component_version *v, size_t i)
{return i < v->table_count ? v->tables[i].name : NULL;}
int rt_component_version_table_fd(const struct rt_component_version *v, size_t i)
{return i < v->table_count ? v->tables[i].fd : -EINVAL;}
int rt_component_map_info(int fd, uint32_t *id, uint32_t *source, uint32_t *type, uint32_t *variable)
{
 struct bpf_map_info info = {};uint32_t size = sizeof(info);
 int error = bpf_map_get_info_by_fd(fd,&info,&size);if (error) return error;
 
 *id = info.id;*source = info.btf_vmlinux_id;*type = info.btf_vmlinux_value_type_id;
 *variable = info.map_extra;return 0;
}
int rt_component_link_tables(int fd, uint32_t *ids, uint32_t *count)
{
 struct bpf_link_info info = {};uint32_t size = sizeof(info);
 info.entry.operations_count = *count;info.entry.operations_ids = *count ? (uintptr_t)ids : 0;
 int error = bpf_link_get_info_by_fd(fd,&info,&size);if (error) return error;
 
 *count = info.entry.operations_count;return 0;
}
