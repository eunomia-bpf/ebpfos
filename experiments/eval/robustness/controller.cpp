// SPDX-License-Identifier: GPL-2.0-only
#define main shared_entry_controller_main
#include "../../rt-live/ondemand_switch.cpp"
#undef main
#include <sys/mman.h>
static bool permissions(void *address,const char *wanted) {
 FILE *map=fopen("/proc/self/maps","r");if(!map)return false;
 char line[512],flags[8];unsigned long start,end;bool correct=false;
 while(fgets(line,sizeof(line),map))
  if(sscanf(line,"%lx-%lx %7s",&start,&end,flags)==3 &&
     (unsigned long)address>=start && (unsigned long)address<end) {
   correct=!strncmp(flags,wanted,3);break;
  }
 fclose(map);return correct;
}
static int exercise() {
 constexpr size_t n=3*4096;auto *p=(unsigned char *)mmap(nullptr,n,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(p==MAP_FAILED)return 1;
 for(unsigned i=0;i<128;++i){p[0]=i;p[4096]=i^0x5a;p[8192]=255-i;
  if(mprotect(p+4096,4096,PROT_READ)||!permissions(p+4096,"r--"))return 2;
  if(p[4096]!=(unsigned char)(i^0x5a))return 3;
  if(mprotect(p+4096,4096,PROT_READ|PROT_WRITE)||!permissions(p+4096,"rw-"))return 2;
  if(p[0]!=(unsigned char)i||p[8192]!=(unsigned char)(255-i))return 3;
 }
 return munmap(p,n)?4:0;
}
static int workload(std::ofstream &out,const char *phase,const char *mode) {
 int rc=exercise();
 out<<phase<<','<<mode<<','<<rc<<",128,256,256,384\n";out.flush();return rc;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 if(!strcmp(argv[1],"--native")) {
  std::ofstream out("/output/workload.csv");
  out<<"phase,mode,rc,iterations,mprotect_calls,permission_checks,byte_checks\n";
  int errors=0;
  for(const char *phase:{"healthy","out-of-bounds","null","endless-loop","unowned-field","wrong-return","restored"})
   errors+=workload(out,phase,"native")!=0;
  std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<"}\n";return errors?1:0;
 }
 auto input=llvm::MemoryBuffer::getFile(argv[1]);if(!input)return 2;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray()||parsed->getAsArray()->size()!=1)return 2;
 auto &row=(*parsed->getAsArray())[0];auto *o=row.getAsObject();if(!o)return 2;
 Candidate c{};c.name=o->getString("function")->str();c.module="mm";auto object=o->getString("object")->str(),table=o->getString("fields")->str();c.ip=*o->getObject("site")->getInteger("trace_address");
 std::ofstream journal("/output/journal.csv"),patches("/output/entry-bytes.csv"),out("/output/faults.csv"),checks("/output/checks.csv"),work("/output/workload.csv");
 work<<"phase,mode,rc,iterations,mprotect_calls,permission_checks,byte_checks\n";
 journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,binding_dump\n";
 out<<"fault,load_rc,active_before,active_after,entry_matched,work_rc,calls_before,calls_after,iterations,mprotect_calls,permission_checks,byte_checks\n";
 checks<<"check,passed\n";
 int errors=0;auto check=[&](const char *name,bool ok){checks<<name<<','<<ok<<'\n';checks.flush();errors+=!ok;return ok;};
 c.first=load(object.c_str(),c.name.c_str(),table.c_str(),"/output/healthy");if(!check("healthy-load",!c.first.rc))return 3;
 c.second=c.first;
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 3;
 int native=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC),compiled=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC);
 if(native<=0||compiled<=0)return 3;
 c.entry={unsigned(native),unsigned(compiled),unsigned(c.first.fd),unsigned(c.first.fd)};c.first_target=target(c.first,compiled,"/output/healthy");c.second_target=c.first_target;btf__free(types);
 auto manager=load("/manager.o",nullptr,nullptr,"/output/manager");if(!check("manager-load",!manager.rc))return 3;
 rt_entry_request r{};r.count=1;r.entries[0]=c.entry;if(!check("open",request(manager,r,journal,"open")==0))return 3;
 r.operation=5;r.probe_address=c.ip;if(!check("native-bytes",request(manager,r,journal,"native-bytes")==0))return 3;c.before[0]=r.probe_first;c.before[1]=r.probe_second;
 r.operation=1;r.from=0;r.to=1;if(!check("publish-healthy",request(manager,r,journal,"publish-healthy")==0))return 3;
 if(!check("healthy-entry",code(manager,r,journal,patches,c,1,"healthy")))return 3;
 auto *counter=bpf_object__open_file("/hits.o",nullptr);if(libbpf_get_error(counter))return 3;
 auto *p=bpf_object__next_program(counter,nullptr);int rc=bpf_program__set_attach_target(p,c.first.fd,c.name.c_str());if(!rc)rc=bpf_object__load(counter);auto *link=rc?nullptr:bpf_program__attach(p);if(!check("counter",!rc&&!libbpf_get_error(link)))return 3;
 int map=bpf_object__find_map_fd_by_name(counter,"hits");auto calls=[&](){unsigned key=0;__u64 value=0;check("counter-read",!bpf_map_lookup_elem(map,&key,&value));return value;};
 check("positive-work",workload(work,"healthy","compiled")==0);
 for(const char *control:{"array-control","null-control"}) {
  auto accepted=load((std::string("/")+control+".o").c_str(),c.name.c_str(),table.c_str(),std::string("/output/")+control);
  check(control,accepted.rc==0);close(accepted);
 }
 for(const char *fault:{"out-of-bounds","null","endless-loop","unowned-field","wrong-return"}) {
  unsigned before=r.state;auto cb=calls();
  auto rejected=load((std::string("/")+fault+".o").c_str(),c.name.c_str(),table.c_str(),std::string("/output/")+fault);
  int load_rc=rejected.rc;close(rejected);
  bool matched=code(manager,r,journal,patches,c,1,fault);int work_rc=workload(work,fault,"compiled");auto ca=calls();
  check("fault-rejected",load_rc<0);check("selection-unchanged",r.state==before&&before==1);check("entry-unchanged",matched);check("post-refusal-work",work_rc==0);check("resident-called",ca>cb);
  out<<fault<<','<<load_rc<<','<<before<<','<<r.state<<','<<matched<<','<<work_rc<<','<<cb<<','<<ca<<",128,256,256,384\n";out.flush();
 }
 bpf_link__destroy(link);bpf_object__close(counter);
 r.operation=4;check("restore",request(manager,r,journal,"restore")==0);check("native-restored",code(manager,r,journal,patches,c,0,"restored"));check("native-work",workload(work,"restored","native")==0);
 r.operation=3;check("close",request(manager,r,journal,"close")==0);close(manager);close(c.first);
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<"}\n";return errors?1:0;
}
