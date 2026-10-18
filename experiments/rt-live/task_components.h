/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_COMPONENTS_H
#define RT_TASK_COMPONENTS_H
/* Cold native bootstrap loader, after the ordinary independent-object loader.
 * Every version is an immutable set of independently verified exports. Names
 * resolve through the actual loaded/native BTF; no function-specific glue or
 * caller address enters the request. The kernel checks each callable contract.
 * This does not infer shared-state semantic compatibility from an ABI match. */
#include "task_views_client.h"
struct rt_task_component_program {
 unsigned version,slot,id;
 std::string function;
 bpf_object *observer=nullptr;
 bpf_link *link=nullptr;
 unsigned compiled_id=0,native_id=0;
 uint64_t entry=0;
};
struct rt_task_component_views {
 std::vector<int> views;
 std::vector<rt_task_component_program> programs;
 int counts=-1;
 bool admission_started=false;
 int open(Loaded &manager,const char *manifest,bool observed,bool refusal_control=false,unsigned observe_from=2,LoadContext context=LoadContext::native_entry){
  return open_range(manager,manifest,0,~0u,observed,refusal_control,observe_from,context);
 }
 // Append only the requested immutable views; ordinary calls are unchanged.
 // A filled slot is never overwritten or silently replaced.
 int open_range(Loaded &manager,const char *manifest,unsigned first,unsigned count,bool observed,bool refusal_control=false,unsigned observe_from=2,LoadContext context=LoadContext::native_entry){
  auto bytes=llvm::MemoryBuffer::getFile(manifest);if(!bytes)return -ENOENT;
  auto parsed=llvm::json::parse((*bytes)->getBuffer());if(!parsed)return -EINVAL;
  auto *versions=parsed->getAsArray();if(!versions||versions->empty())return -EINVAL;
  if(first>=versions->size()||!count)return -EINVAL;
  if(count==~0u)count=versions->size()-first;
  if(count>versions->size()-first)return -EINVAL;
  if(!views.empty()&&views.size()!=versions->size())return -EINVAL;
  if(views.empty())views.resize(versions->size(),-1);
  for(unsigned v=first;v<first+count;++v)if(views[v]>=0)return -EEXIST;
  auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);int rc=libbpf_get_error(native);if(rc)return rc;
  bool initial=!admission_started;admission_started=true;
  std::ofstream admission("/output/admission.csv",initial?std::ios::out:std::ios::app);if(initial)admission<<"version,function,slot,load_rc,compiled_id,native_id,target\n";
  std::ofstream controls("/output/view-refusals.csv",initial?std::ios::out:std::ios::app);if(initial)controls<<"version,exports,invalid_index,result\n";
  for(unsigned v=first;v<first+count;++v){
   auto *rows=(*versions)[v].getAsArray();
   if(!rows||rows->empty()||rows->size()>RT_TASK_EXPORTS){rc=-EINVAL;break;}
   rt_task_request request{};request.operation=1;request.count=rows->size();request.generation=300+v;
   std::vector<Loaded> loaded;
   for(unsigned f=0;f<rows->size();++f){
    auto *row=(*rows)[f].getAsObject();if(!row){rc=-EINVAL;break;}
    auto name=row->getString("function"),object=row->getString("object"),fields=row->getString("fields");
    if(!name||!object||!fields){rc=-EINVAL;break;}
    std::string prefix="/output/v"+std::to_string(v)+"-f"+std::to_string(f);
    auto p=load(object->str().c_str(),name->str().c_str(),fields->str().c_str(),prefix,16<<20,context);loaded.push_back(p);
    int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),name->str().c_str(),BTF_KIND_FUNC),nid=btf__find_by_name_kind(native,name->str().c_str(),BTF_KIND_FUNC);
    auto address=cid>0?target(p,cid,prefix):0;unsigned slot=v*RT_TASK_EXPORTS+f;
    admission<<v<<','<<name->str()<<','<<slot<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<'\n';admission.flush();
    if(p.rc||cid<0||nid<0||!address){rc=p.rc?p.rc:-EPROTOTYPE;break;}
    bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size)){rc=-errno;break;}
    programs.push_back({v,slot,info.id,name->str()});
    programs.back().compiled_id=cid;programs.back().native_id=nid;programs.back().entry=address;
    request.sources[f]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};
    if(observed&&v>=observe_from){
     rc=observe_program(programs.back(),p.fd);if(rc)break;
    }
   }
   if(!rc&&refusal_control&&request.count>1){
    auto invalid=request;invalid.sources[1].compiled_function=0;
    int refused=rt_task_view_request(manager.object,&invalid);
    controls<<v<<','<<request.count<<",1,"<<refused<<'\n';controls.flush();
    if(refused>=0){::close(refused);rc=-EPROTO;}
    else if(refused!=-EPROTOTYPE)rc=refused;
   }
   if(!rc){int fd=rt_task_view_request(manager.object,&request);if(fd<0)rc=fd;else views[v]=fd;}
   for(auto &p:loaded)close(p);
   if(rc)break;
  }
  btf__free(native);return rc;
 }
 // Admit independent candidate views without holding eligible neighbors behind
 // a refusal. A failed candidate publishes nothing and releases only its own
 // temporary records. The native syscall remains in each derived table.
 int open_eligible_range(Loaded &manager,const char *manifest,unsigned first,unsigned count=~0u,
  LoadContext context=LoadContext::native_entry){
  auto bytes=llvm::MemoryBuffer::getFile(manifest);if(!bytes)return -ENOENT;
  auto parsed=llvm::json::parse((*bytes)->getBuffer());if(!parsed)return -EINVAL;
  auto *versions=parsed->getAsArray();
  if(!versions||first>=versions->size()||!count)return -EINVAL;
  if(count==~0u)count=versions->size()-first;
  if(count>versions->size()-first)return -EINVAL;
  if(!views.empty()&&views.size()!=versions->size())return -EINVAL;
  for(unsigned v=first;v<first+count;++v)if(!views.empty()&&views[v]>=0)return -EEXIST;
  std::ofstream outcomes("/output/component-intake.csv");
  outcomes<<"version,result,eligible,class\n";unsigned accepted=0;
  for(unsigned v=first;v<first+count;++v){
   size_t before=programs.size();int rc=open_range(manager,manifest,v,1,false,false,0,context);
   if(rc){
    for(size_t i=before;i<programs.size();++i){auto &p=programs[i];
     if(p.link)bpf_link__destroy(p.link);
     if(p.observer)bpf_object__close(p.observer);
    }
    programs.resize(before);
    if(v<views.size()&&views[v]>=0){::close(views[v]);views[v]=-1;}
   }else ++accepted;
   const char *kind=!rc?"linked":rc==-ENOENT?"missing_native_entry":
    rc==-EPROTOTYPE||rc==-ENOTUNIQ||rc==-EINVAL?"entry_check":"runtime_refusal";
   outcomes<<v<<','<<rc<<','<<!rc<<','<<kind<<'\n';outcomes.flush();
  }
  return accepted?0:-ENODATA;
 }
 // Cold observation can live in a different descriptor table from the tested
 // tasks. The caller must retain the source views/tasks while reopening IDs.
 // On error, detach partial observations before retrying. This adds no
 // ownership to ordinary component calls.
 int attach_observers(){
  for(auto &p:programs){
   if(p.link)continue;
   int fd=bpf_prog_get_fd_by_id(p.id);if(fd<0)return -errno;
   int rc=observe_program(p,fd);::close(fd);if(rc)return rc;
  }
  return 0;
 }
private:
 int observe_program(rt_task_component_program &record,int fd){
  // Clean a previous failed attach before retrying its owned object.
  if(record.observer){bpf_object__close(record.observer);record.observer=nullptr;}
  auto *o=bpf_object__open_file("/observer.o",nullptr);int rc=libbpf_get_error(o);if(rc)return rc;record.observer=o;
  if(counts>=0){rc=bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"calls"),counts);if(rc)return rc;}
  unsigned slot=record.slot;
  bpf_map *m;bpf_object__for_each_map(m,o){size_t n=0;auto *data=bpf_map__initial_value(m,&n);if(data&&bpf_map__is_internal(m)&&n==sizeof(slot))bpf_map__set_initial_value(m,&slot,n);}
  auto *b=bpf_object__next_program(o,nullptr);rc=bpf_program__set_attach_target(b,fd,record.function.c_str());if(!rc)rc=bpf_object__load(o);if(rc)return rc;
  record.link=bpf_program__attach(b);rc=libbpf_get_error(record.link);if(rc){record.link=nullptr;return rc;}
  if(counts<0){counts=dup(bpf_map__fd(bpf_object__find_map_by_name(o,"calls")));if(counts<0)return -errno;}
  return 0;
 }
public:
 void detach(unsigned version){
  for(auto &p:programs)if(p.version==version){
   if(p.link){bpf_link__destroy(p.link);p.link=nullptr;}
   if(p.observer){bpf_object__close(p.observer);p.observer=nullptr;}
  }
 }
 void detach_observers(){for(const auto &p:programs)detach(p.version);}
 void close_producers(){for(int fd:views)if(fd>=0)::close(fd);views.clear();}
 int alive(const rt_task_component_program &p){
  int fd=bpf_prog_get_fd_by_id(p.id);if(fd>=0){::close(fd);return 1;}return errno==ENOENT?0:-errno;
 }
 ~rt_task_component_views(){detach_observers();close_producers();if(counts>=0)::close(counts);}
};
#endif
