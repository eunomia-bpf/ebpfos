// SPDX-License-Identifier: GPL-2.0-only
// Cold verification/publication diagnostics; never select or invoke a body.
#define main rt_ondemand_unused_main
#include "ondemand_switch.cpp"
#undef main
#include "task_views_client.h"

static int program_present(unsigned id)
{
 int fd=bpf_prog_get_fd_by_id(id);
 if(fd>=0){::close(fd);return 1;}
 return errno==ENOENT?0:-errno;
}
static bool program_gone(unsigned id)
{
 for(unsigned i=0;i<5000;++i){int state=program_present(id);if(!state)return true;if(state<0)return false;usleep(1000);}
 return false;
}
int main()
{
 auto bytes=llvm::MemoryBuffer::getFile("/components.json");if(!bytes)return 2;
 auto parsed=llvm::json::parse((*bytes)->getBuffer());if(!parsed)return 2;
 auto *rows=parsed->getAsArray();if(!rows||rows->empty())return 2;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
 auto manager=load("/task-manager.o",nullptr,nullptr,"/output/task-manager");if(manager.rc)return 3;
 std::ofstream out("/output/load-context.csv");
 out<<"case,function,context,load_rc,program_type,publication_attempted,publication_rc,lease_while_view,graph_gone,errors\n";
 unsigned errors=0;
 for(auto &value:*rows){
  auto *row=value.getAsObject();if(!row)return 2;
  auto name=row->getString("function"),object=row->getString("object"),table=row->getString("fields");
  if(!name||!object||!table)return 2;
  auto label_name=row->getString("case");
  std::string case_name=label_name?label_name->str():name->str();
  for(auto context:{LoadContext::native_entry,LoadContext::syscall}){
   std::string label=context==LoadContext::syscall?"syscall":"native-entry";
   std::string prefix="/output/"+case_name+"-"+label;
   auto p=load(object->str().c_str(),name->str().c_str(),table->str().c_str(),prefix,16<<20,context);
   int load_rc=p.rc,type=-1,published=-1,attempted=0,leased=-1,gone=-1;unsigned id=0,local=0;
   if(!p.rc){
    bpf_prog_info info{};unsigned size=sizeof(info);
    if(bpf_obj_get_info_by_fd(p.fd,&info,&size))++local;
    else{id=info.id;type=info.type;}
    int cid=btf__find_by_name_kind(bpf_object__btf(p.object),name->str().c_str(),BTF_KIND_FUNC);
    int nid=btf__find_by_name_kind(native,name->str().c_str(),BTF_KIND_FUNC);
    if(cid<0||nid<0)++local;
    else{
     rt_task_request request{};request.operation=1;request.count=1;request.generation=800+id;
     request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};
     attempted=1;published=rt_task_view_request(manager.object,&request);
    }
   }
   close(p);
   if(id){
    if(published>=0){leased=program_present(id);if(leased!=1)++local;::close(published);}
    gone=program_gone(id);if(!gone)++local;
   }
   out<<case_name<<','<<name->str()<<','<<label<<','<<load_rc<<','<<type<<','<<attempted<<',';
   if(attempted)out<<published;
   out<<','<<leased<<','<<gone<<','<<local<<'\n';out.flush();errors+=local;
  }
 }
 close(manager);btf__free(native);return errors?1:0;
}
