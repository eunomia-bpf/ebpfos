// SPDX-License-Identifier: GPL-2.0-only
// Preserve both independent body loads even when cold task publication refuses.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
int main(int argc,char **argv){
 if(argc!=2)return 2;std::string root=argv[1];auto manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 4;
 int nid=btf__find_by_name_kind(native,root.c_str(),BTF_KIND_FUNC);if(nid<0)return 5;
 std::ofstream rows("/output/probe.csv");rows<<"version,function,load_rc,compiled_id,native_id,task_publication_rc\n";
 for(unsigned version=0;version<2;++version){std::string prefix="/output/v"+std::to_string(version),file="/v"+std::to_string(version)+".o";auto p=load(file.c_str(),root.c_str(),"/fields.tsv",prefix,16<<20,LoadContext::native_entry);
  int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),root.c_str(),BTF_KIND_FUNC),publication=-999;
  if(!p.rc&&cid>0){rt_task_request request{};request.operation=1;request.count=1;request.generation=910+version;request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};publication=rt_task_view_request(manager.object,&request);if(publication>=0)::close(publication);}
  rows<<version<<','<<root<<','<<p.rc<<','<<cid<<','<<nid<<','<<publication<<'\n';rows.flush();close(p);
 }btf__free(native);close(manager);return 0;
}
