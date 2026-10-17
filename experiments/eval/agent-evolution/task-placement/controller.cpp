// SPDX-License-Identifier: GPL-2.0-only
#define main existing_rt_main
#include "../../../rt-live/ondemand_switch.cpp"
#undef main
#include "../../../rt-live/task_views_client.h"
#include <array>
#include <sched.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
extern "C" unsigned long compact(unsigned long,unsigned long,unsigned long,unsigned long);
extern "C" unsigned long segregated(unsigned long,unsigned long,unsigned long,unsigned long);
static uint64_t clock_ns(){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int total_maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
static int map_limit(){FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;int n=-1;if(fscanf(f,"%d",&n)!=1)n=-1;fclose(f);return n;}
static int experiment(bool reverse){
 alarm(180);int errors=0;std::ofstream checks("/output/checks.csv"),admissions("/output/admission.csv"),selection("/output/selection.csv"),samples("/output/samples.csv"),releases("/output/released.csv");
 checks<<"check,actual,expected,passed\n";admissions<<"copy,policy,load_rc,compiled_id,native_id,target,program_id,view_fd,load_ns,publish_ns\n";
 selection<<"copy,policy,form,descriptor,rc,begin_ns,end_ns,wall_ns\n";
 samples<<"copy,policy,form,case,trial,compiled,pid,cpu_before,cpu_after,page_size,raw_hint,expected_hint,argument,length,prot,flags,offset,backing_fd,map_limit,total_maps_before,total_maps_after,result,errno,content_errors,unmap_rc,remaining_maps,clock_bracket_ns,ordinary_operation_ns,teardown_ns\n";
 releases<<"program_id,released\n";auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);check("pin CPU0",sched_setaffinity(0,sizeof(affinity),&affinity),0);
 auto manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 2;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;int nid=btf__find_by_name_kind(native,"__x64_sys_mmap",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 4;
 std::array<std::array<int,2>,3>views;std::vector<unsigned>ids;
 for(int copy=0;copy<3;++copy)for(int policy=0;policy<2;++policy){
  auto prefix="/output/copy"+std::to_string(copy)+"-policy"+std::to_string(policy);auto file="/v"+std::to_string(policy)+".o";auto begin=clock_ns();auto p=load(file.c_str(),"__x64_sys_mmap","/fields.tsv",prefix);auto load_ns=clock_ns()-begin;check("real policy admits",p.rc,0);if(p.rc)return 5;
  int cid=btf__find_by_name_kind(bpf_object__btf(p.object),"__x64_sys_mmap",BTF_KIND_FUNC);if(cid<=0)return 6;auto address=target(p,cid,prefix);
  bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 7;ids.push_back(info.id);
  rt_task_request r{};r.operation=1;r.count=1;r.generation=10+2*copy+policy;r.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};begin=clock_ns();views[copy][policy]=rt_task_view_request(manager.object,&r);auto publish_ns=clock_ns()-begin;
  admissions<<copy<<','<<policy<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<','<<info.id<<','<<views[copy][policy]<<','<<load_ns<<','<<publish_ns<<'\n';admissions.flush();close(p);if(views[copy][policy]<0)return 8;
 }
 int backing=syscall(SYS_memfd_create,"wk-matched-placement",0);if(backing<0||ftruncate(backing,2*1024*1024))return 9;
 // Materialize the same backing pages before all forms. Faulting and content
 // checks remain outside the ordinary mapping-operation timer.
 auto *seed=(unsigned char*)mmap(nullptr,2*1024*1024,3,MAP_SHARED,backing,0UL);if(seed==MAP_FAILED)return 10;
 for(size_t i=0;i<2*1024*1024;i+=4096)seed[i]=17;seed[2*1024*1024-1]=43;check("seed unmap",munmap(seed,2*1024*1024),0);
 const int limit=map_limit();check("map limit available",limit>0,1);auto page=sysconf(_SC_PAGESIZE);check("native page size",page,4096);
 for(int copy=0;copy<3&&!errors;++copy){auto order=(bool(copy%2)^reverse)?std::array<int,2>{1,0}:std::array<int,2>{0,1};
  for(int policy:order){auto adjust=policy?segregated:compact;
   for(const std::string form:{"native-policy-before","compiled-policy","native-prepared","native-policy-after"}){
    bool compiled=form=="compiled-policy",prepared=form=="native-prepared";int descriptor=compiled?views[copy][policy]:-1;auto begin=clock_ns();int rc=rt_task_view_select(manager.object,descriptor);auto end=clock_ns();selection<<copy<<','<<policy<<','<<form<<','<<descriptor<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';selection.flush();check("task select",rc,0);if(rc)break;
    for(unsigned which=0;which<3;++which)for(unsigned trial=0;trial<31;++trial){
     auto len=std::array<unsigned long,3>{3*4096,7*4096,511*4096}[which];unsigned long raw=0x4000000000UL+which*0x400000UL+0x12345,expected=adjust(raw,len,3,MAP_SHARED);int maps_before=total_maps(),cpu_before=sched_getcpu();auto empty_begin=clock_ns(),empty_end=clock_ns();
     // Native-prepared isolates the already-adjusted syscall. Native-policy
     // includes native policy computation inside the same operation bracket
     // that includes the inlined compiled policy in compiled-policy.
     unsigned long argument=prepared?expected:raw;errno=0;auto start=clock_ns();if(!compiled&&!prepared)argument=adjust(raw,len,3,MAP_SHARED);
     auto result=syscall(SYS_mmap,argument,len,3,MAP_SHARED,backing,0UL);auto finish=clock_ns();int saved_errno=errno,cpu_after=sched_getcpu(),maps_after=total_maps(),bad=0;
     if(result!=-1){auto *p=(unsigned char*)result;bad=p[0]!=17||p[len-4096]!=17;p[0]=29;bad|=p[0]!=29;p[0]=17;}
     auto teardown_begin=clock_ns();int unmap=result==-1?-1:munmap((void*)result,len);auto teardown_ns=clock_ns()-teardown_begin;int remaining=total_maps();
     check("exact adjusted address",(unsigned long)result==expected,1);check("different from native raw-floor address",expected!=(raw&~4095UL),1);check("ordinary mmap errno",saved_errno,0);check("shared content",bad,0);check("mapping released",unmap,0);check("total VMA count restored",remaining,maps_before);check("CPU before",cpu_before,0);check("CPU after",cpu_after,0);
     samples<<copy<<','<<policy<<','<<form<<','<<which<<','<<trial<<','<<compiled<<','<<getpid()<<','<<cpu_before<<','<<cpu_after<<','<<page<<','<<raw<<','<<expected<<','<<argument<<','<<len<<",3,"<<MAP_SHARED<<",0,"<<backing<<','<<limit<<','<<maps_before<<','<<maps_after<<','<<result<<','<<saved_errno<<','<<bad<<','<<unmap<<','<<remaining<<','<<empty_end-empty_begin<<','<<finish-start<<','<<teardown_ns<<'\n';
    }samples.flush();
   }
  }
 }
 check("restore native",rt_task_view_select(manager.object,-1),0);for(auto &pair:views)for(int view:pair)::close(view);close(manager);::close(backing);
 for(auto id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}releases<<id<<','<<gone<<'\n';check("graph released",gone,1);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"clock\":\"CLOCK_MONOTONIC\",\"pid\":"<<getpid()<<"}";return errors?11:0;
}
int main(int argc,char **argv){if(argc!=2||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse")))return 2;return experiment(!strcmp(argv[1],"reverse"));}
