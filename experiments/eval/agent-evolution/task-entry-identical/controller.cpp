// SPDX-License-Identifier: GPL-2.0-only
#define WK_AGENT_CONTROLLER_LIBRARY
#include "../task-agent/controller.cpp"
#undef WK_AGENT_CONTROLLER_LIBRARY

// All three code versions receive the exact same already aligned argument.
// There is no native-side policy computation inside the syscall timer.
static int identical(bool reverse,bool sham){
 alarm(120);int errors=0;
 std::ofstream checks("/output/checks.csv"),samples("/output/samples.csv"),admissions("/output/admissions.csv"),requests("/output/requests.csv"),releases("/output/releases.csv");
 checks<<"check,actual,expected,passed\n";
 samples<<"position,copy,form,version,case,trial,pid,cpu_before,cpu_after,argument,length,prot,flags,backing_fd,offset,maps_before,maps_active,maps_after,result,errno,content_errors,unmap_rc,empty_ns,begin_ns,end_ns,syscall_ns,unmap_ns\n";
 admissions<<"copy,version,load_rc,compiled_id,native_id,target,program_id,view_fd,load_ns,publish_ns\n";
 requests<<"position,copy,form,version,descriptor,rc,begin_ns,end_ns,wall_ns\n";
 releases<<"program_id,released\n";
 auto check=[&](const char*name,long actual,long expected){checks<<name<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 auto manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 2;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;int nid=btf__find_by_name_kind(native,"__x64_sys_mmap",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 4;
 std::array<std::array<int,2>,3>views;std::vector<unsigned>ids;
 for(int copy=0;copy<3;++copy)for(int version=0;version<2;++version){
  auto prefix="/output/copy"+std::to_string(copy)+"-version"+std::to_string(version),file="/v"+std::to_string(version)+".o";auto begin=stamp();auto p=load(file.c_str(),"__x64_sys_mmap","/fields.tsv",prefix);auto load_ns=stamp()-begin;check("real body admits",p.rc,0);if(p.rc)return 5;
  int cid=btf__find_by_name_kind(bpf_object__btf(p.object),"__x64_sys_mmap",BTF_KIND_FUNC);if(cid<=0)return 6;auto address=target(p,cid,prefix);bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 7;ids.push_back(info.id);
  rt_task_request r{};r.operation=1;r.count=1;r.generation=300+2*copy+version;r.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};begin=stamp();int view=rt_task_view_request(manager.object,&r);auto publish_ns=stamp()-begin;views[copy][version]=view;
  admissions<<copy<<','<<version<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<','<<info.id<<','<<view<<','<<load_ns<<','<<publish_ns<<'\n';admissions.flush();close(p);if(view<0)return 8;
 }
 int backing=syscall(SYS_memfd_create,"identical-entry-inputs",0);if(backing<0||ftruncate(backing,2*1024*1024))return 9;
 auto *seed=(unsigned char*)mmap(nullptr,2*1024*1024,3,MAP_SHARED,backing,0);if(seed==MAP_FAILED)return 10;
 for(unsigned i=0;i<2*1024*1024;i+=4096)seed[i]=17;check("seed unmap",munmap(seed,2*1024*1024),0);
 for(int position=0;position<3&&!errors;++position){int copy=reverse?2-position:position;auto order=(bool(position%2)^reverse)?std::array<int,2>{1,0}:std::array<int,2>{0,1};
  std::array<int,4>schedule{-1,order[0],order[1],-1};
  for(int form=0;form<4;++form){int label=schedule[form],version=sham?-1:label,descriptor=version<0?-1:views[copy][version];auto begin=stamp();int rc=rt_task_view_select(manager.object,descriptor);auto end=stamp();
   requests<<position<<','<<copy<<','<<form<<','<<version<<','<<descriptor<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';check("select actual task version",rc,0);if(rc)break;
   for(int which=0;which<3;++which)for(int trial=0;trial<31;++trial){
    unsigned long length=std::array<unsigned long,3>{12288,28672,2093056}[which],argument=0x4000000000UL+which*0x400000UL;
    check("proposal leaves argument unchanged",segregated(argument,length,3,MAP_SHARED)==argument,1);
    int before=maps(),cpu_before=sched_getcpu();auto empty_begin=stamp(),empty_end=stamp();errno=0;auto start=stamp();
    auto result=eval_native_mmap(argument,length,3,MAP_SHARED,backing,0);auto finish=stamp();int saved_errno=errno,cpu_after=sched_getcpu(),active=maps(),bad=0;
    if(result!=-1){auto*p=(unsigned char*)result;bad=p[0]!=17||p[length-4096]!=17;p[0]=29;bad|=p[0]!=29;p[0]=17;}
    auto unmap_begin=stamp();int unmap=result==-1?-1:munmap((void*)result,length);auto unmap_ns=stamp()-unmap_begin;int after=maps();
    check("exact address",(unsigned long)result==argument,1);check("mmap errno",saved_errno,0);check("content preserved",bad,0);check("munmap succeeds",unmap,0);check("VMA restored",after,before);check("one VMA added",active,before+1);check("CPU before",cpu_before,0);check("CPU after",cpu_after,0);check("clock advances",finish>start,1);
    samples<<position<<','<<copy<<','<<form<<','<<version<<','<<which<<','<<trial<<','<<getpid()<<','<<cpu_before<<','<<cpu_after<<','<<argument<<','<<length<<",3,"<<MAP_SHARED<<','<<backing<<",0,"<<before<<','<<active<<','<<after<<','<<result<<','<<saved_errno<<','<<bad<<','<<unmap<<','<<empty_end-empty_begin<<','<<start<<','<<finish<<','<<finish-start<<','<<unmap_ns<<'\n';
   }samples.flush();checks.flush();requests.flush();
  }
 }
 check("restore native",rt_task_view_select(manager.object,-1),0);for(auto&pair:views)for(int view:pair)::close(view);close(manager);::close(backing);
 for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"sham\":"<<sham<<",\"clock\":\"CLOCK_MONOTONIC\",\"pid\":"<<getpid()<<"}";return errors?11:0;
}
int main(int argc,char**argv){if(argc!=3||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse"))||(strcmp(argv[2],"active")&&strcmp(argv[2],"sham")))return 2;return identical(!strcmp(argv[1],"reverse"),!strcmp(argv[2],"sham"));}
