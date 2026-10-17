// SPDX-License-Identifier: GPL-2.0-only
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN
#include <array>
#include <sched.h>

static int maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
static int map_limit(){FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;int n=-1;if(fscanf(f,"%d",&n)!=1)n=-1;fclose(f);return n;}
static int experiment(bool sham,bool reverse){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),requests("/output/requests.csv"),loads("/output/loads.csv"),samples("/output/samples.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";
 requests<<"copy,form,operation,from,to,rc,begin_ns,end_ns,wall_ns\n";loads<<"copy,form,rc,export_id\n";
 samples<<"copy,form,phase,trial,actual_version,page_size,data_address,map_limit,total_maps_before,range_before,range_after,cpu_before,cpu_after,clock_bracket_ns,ordinary_call_ns,setup_ns,teardown_ns,rc,content_errors,remaining_vmas\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin controller CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 struct Body {Candidate c;Loaded manager;rt_entry_request r{};std::string form;};std::array<std::array<Body,2>,3>bodies;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;int nid=btf__find_by_name_kind(native,"is_mergeable_anon_vma",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 3;
 auto source=llvm::MemoryBuffer::getFile("/sites.json");if(!source)return 4;auto parsed=llvm::json::parse((*source)->getBuffer());if(!parsed)return 4;auto ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
 auto invoke=[&](Body &b,int copy,const char *op){unsigned from=b.r.from,to=b.r.to;auto begin=ticks();int rc=request(b.manager,b.r,journal,op);auto end=ticks();requests<<copy<<','<<b.form<<','<<op<<','<<from<<','<<to<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("request succeeds",rc,0);return rc;};
 // All six complete bodies are loaded and all journals are cold-opened in
 // both real and sham boots before any fresh-call measurement.
 for(int copy=0;copy<3;++copy)for(int f=0;f<2;++f){auto &b=bodies[copy][f];auto &c=b.c;b.form=f?"routed-original":"plain-original";c.name="is_mergeable_anon_vma";c.module="mm";c.ip=ip;std::string prefix="/output/copy"+std::to_string(copy)+"-"+b.form;
  c.first=load(f?"/inactive.o":"/original-component.o",c.name.c_str(),"/fields.tsv",prefix);check("real original body admits",c.first.rc,0);if(c.first.fd<0)return 5;
  int id=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC);loads<<copy<<','<<b.form<<','<<c.first.rc<<','<<id<<'\n';if(id<=0)return 6;
  c.first_target=target(c.first,id,prefix);c.second_target=c.first_target;c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.first.fd)};
  b.manager=load("/manager.o",nullptr,nullptr,prefix+"-manager");if(b.manager.fd<0)return 7;b.r.count=1;b.r.entries[0]=c.entry;invoke(b,copy,"open");b.r.operation=5;b.r.probe_address=c.ip;invoke(b,copy,"read-native");c.before[0]=b.r.probe_first;c.before[1]=b.r.probe_second;
 }
 int limit=map_limit();check("map limit available",limit>0,1);
 auto measure=[&](int copy,const std::string &form,const char *phase,unsigned version){
  for(unsigned trial=0;trial<63;++trial){auto begin=ticks();auto a=arena();int setup_rc=mprotect(a.p+a.page,a.page,PROT_READ);auto setup=ticks()-begin;check("readonly setup succeeds",setup_rc,0);if(setup_rc)return false;
   int before=mapping_count(a.p,a.page),total=maps(),cpu_before=sched_getcpu();auto empty_begin=ticks();auto empty_end=ticks();auto call_begin=ticks();int rc=mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE);auto call_end=ticks();int cpu_after=sched_getcpu();
   int bad=a.p[0]!=17||a.p[a.page]!=29||a.p[2*a.page]!=43,after=mapping_count(a.p,a.page);auto teardown_begin=ticks();int unmap=munmap(a.area,5*a.page);auto teardown=ticks()-teardown_begin;int remaining=mapping_count(a.p,a.page);
   check("matched three input VMAs",before,3);check("total maps available",total>0,1);check("ordinary call succeeds",rc,0);check("one original output VMA",after,1);check("content preserved",bad,0);check("CPU before",cpu_before,0);check("CPU after",cpu_after,0);check("unmap succeeds",unmap,0);check("all mappings released",remaining,0);
   samples<<copy<<','<<form<<','<<phase<<','<<trial<<','<<version<<','<<a.page<<','<<(uintptr_t)a.p<<','<<limit<<','<<total<<','<<before<<','<<after<<','<<cpu_before<<','<<cpu_after<<','<<empty_end-empty_begin<<','<<call_end-call_begin<<','<<setup<<','<<teardown<<','<<rc<<','<<bad<<','<<remaining<<'\n';
  }
  samples.flush();return true;
 };
 for(int copy=0;copy<3;++copy){std::array<int,2>order=(bool(copy%2)^reverse)?std::array<int,2>{1,0}:std::array<int,2>{0,1};
  for(int f:order){auto &b=bodies[copy][f];measure(copy,b.form,"native-before",0);
   if(!sham){b.r.operation=1;b.r.from=b.r.state;b.r.to=1;invoke(b,copy,"link");}
   check("actual selected entry",code(b.manager,b.r,journal,bytes,b.c,sham?0:1,b.form+"-selected"),1);if(!errors)measure(copy,b.form,"form",sham?0:1);
   if(!sham){b.r.operation=4;b.r.from=b.r.state;b.r.to=0;invoke(b,copy,"restore-native");}
   check("actual native entry",code(b.manager,b.r,journal,bytes,b.c,0,b.form+"-restored"),1);measure(copy,b.form,"native-after",0);
  }
 }
 for(int copy=0;copy<3;++copy)for(auto &b:bodies[copy]){b.r.operation=3;invoke(b,copy,"release");close(b.c.first);close(b.manager);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"clock\":\"CLOCK_MONOTONIC\",\"sham\":"<<sham<<",\"reverse\":"<<reverse<<"}";return errors?10:0;
}
int main(int argc,char **argv){if(argc!=3)return 2;bool sham=!strcmp(argv[1],"sham"),reverse=!strcmp(argv[2],"reverse");if((!sham&&strcmp(argv[1],"active"))||(!reverse&&strcmp(argv[2],"forward")))return 2;int rc=experiment(sham,reverse);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;}
