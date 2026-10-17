// SPDX-License-Identifier: GPL-2.0-only
#define main rt_ondemand_unused_main
#include "../ondemand_switch.cpp"
#undef main
#include "../task_views_client.h"
#include <atomic>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <time.h>
extern "C" unsigned long compact(unsigned long,unsigned long,unsigned long,unsigned long);
extern "C" unsigned long segregated(unsigned long,unsigned long,unsigned long,unsigned long);
struct Shared {std::atomic<unsigned> ready{0},go{0},selected[2]{{0},{0}},arrived[2]{{0},{0}},written[2]{{0},{0}};};
static unsigned long long now(){timespec t{};clock_gettime(CLOCK_MONOTONIC_RAW,&t);return t.tv_sec*1000000000ull+t.tv_nsec;}
static int chosen(unsigned group,unsigned phase){return phase==0?-1:phase==1?group:phase==2?(group?1:-1):1-group;}
static unsigned long hint(int v,unsigned long a,unsigned long n,unsigned long flags){return v<0?(a&~4095UL):v?segregated(a,n,3,flags):compact(a,n,3,flags);}
static int worker(unsigned group,const int views[2],Shared *s,int backing,bool oracle,bool observed){
 setpgid(0,0);std::string prefix="/output/g"+std::to_string(group);
 std::ofstream checks(prefix+".checks.csv"),journal(prefix+".journal.csv"),cost(prefix+".cost.csv");
 checks<<"pid,pgid,group,phase,version,case,length,input,expected,result,errno,pass\n";
 journal<<"pid,group,phase,operation,result\n";cost<<"pid,group,phase,version,sample,calls,total_ns,pass\n";
 Loaded manager{};if(!oracle){manager=load("/task-manager.o",nullptr,nullptr,prefix+".manager");if(manager.rc)return 2;}
 int errors=0;unsigned *kept=nullptr;unsigned own=0; ++s->ready;while(!s->go.load())usleep(100);
 for(unsigned phase=0;phase<4;++phase){
  int v=chosen(group,phase);int rc=oracle?0:rt_task_view_select(manager.object,v<0?-1:views[v]);
  journal<<getpid()<<','<<group<<','<<phase<<",select,"<<rc<<'\n';errors+=rc!=0;
  s->selected[group]=phase+1;while(s->selected[1-group].load()<phase+1)usleep(100);
  // The previous mapping remains valid when its creator changes versions.
  if(kept){bool pass=kept[group]==own;checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",retained,0,0,0,0,0,"<<pass<<'\n';errors+=!pass;munmap(kept,4096);kept=nullptr;}
  for(unsigned n=0;n<12;++n){
   unsigned long len=(3+n%7)*4096UL;
   unsigned long raw=0x4000000000UL+group*0x10000000UL+phase*0x1000000UL+n*0x400000UL+0x12345;
   unsigned long expected=hint(v,raw,len,MAP_SHARED),argument=oracle?expected:raw;
   errno=0;auto result=syscall(SYS_mmap,argument,len,3,MAP_SHARED,backing,0);int e=errno;
   bool pass=(unsigned long)result==expected;
   if(result!=-1){auto *p=(unsigned*)result;unsigned value=group*100000+phase*100+n+1;p[8+group]=value;pass&=p[8+group]==value;pass&=!munmap(p,len);}
   errors+=!pass;checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",placement,"<<len<<','<<raw<<','<<expected<<','<<result<<','<<e<<','<<pass<<'\n';
  }
  // Map the very same shmem object at different version-selected addresses.
  unsigned long raw=0x5000000000UL+group*0x10000000UL+phase*0x1000000UL+0x12345;
  auto expected=hint(v,raw,4096,MAP_SHARED);errno=0;auto result=syscall(SYS_mmap,oracle?expected:raw,4096,3,MAP_SHARED,backing,0);int e=errno;
  bool pass=(unsigned long)result==expected;
  if(result!=-1){kept=(unsigned*)result;own=group*100+phase+1;kept[group]=own;}
  s->written[group]=phase+1;while(s->written[1-group].load()<phase+1)usleep(100);
  if(kept)pass&=kept[1-group]==((1-group)*100+phase+1);
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",shared,"<<4096<<','<<raw<<','<<expected<<','<<result<<','<<e<<','<<pass<<'\n';errors+=!pass;
  // Preserve explicit fixed addresses and native failures; invalid selection
  // must not replace the current version or disturb existing shared objects.
  if(!oracle){rc=rt_task_view_select(manager.object,999999);journal<<getpid()<<','<<group<<','<<phase<<",bad-fd,"<<rc<<'\n';errors+=rc!=-EBADF;}
  errno=0;result=syscall(SYS_mmap,raw,4096,3,MAP_SHARED,backing,1);e=errno;pass=result==-1&&e==EINVAL;
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",bad-offset,4096,"<<raw<<",-1,"<<result<<','<<e<<','<<pass<<'\n';errors+=!pass;
  errno=0;result=syscall(SYS_mmap,oracle&&v>=0?hint(v,raw+0x400000UL,4096,MAP_SHARED|MAP_FIXED_NOREPLACE):raw+0x400000UL,4096,3,MAP_SHARED|MAP_FIXED_NOREPLACE,backing,0);e=errno;
  // Both policies align NOREPLACE hints while preserving MAP_FIXED itself.
  pass=v<0?(result==-1&&e==EINVAL):(unsigned long)result==hint(v,raw+0x400000UL,4096,MAP_SHARED|MAP_FIXED_NOREPLACE);
  if(result!=-1)pass&=!munmap((void*)result,4096);
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",noreplace,4096,"<<(raw+0x400000UL)<<','<<(v<0?~0UL:hint(v,raw+0x400000UL,4096,MAP_SHARED|MAP_FIXED_NOREPLACE))<<','<<result<<','<<e<<','<<pass<<'\n';errors+=!pass;
  errno=0;result=syscall(SYS_mmap,(unsigned long)kept,4096,3,MAP_SHARED|MAP_FIXED_NOREPLACE,backing,0);e=errno;
  pass=result==-1&&e==EEXIST&&kept&&kept[group]==own;
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",occupied,4096,"<<(unsigned long)kept<<",-1,"<<result<<','<<e<<','<<pass<<'\n';errors+=!pass;
  errno=0;result=syscall(SYS_mmap,raw,4096,3,MAP_SHARED|MAP_FIXED,backing,0);e=errno;pass=result==-1&&e==EINVAL;
  checks<<getpid()<<','<<getpgrp()<<','<<group<<','<<phase<<','<<v<<",unaligned-fixed,4096,"<<raw<<",-1,"<<result<<','<<e<<','<<pass<<'\n';errors+=!pass;
  if(!observed){
   // Only a small automatic sample; all allocation calls execute normally.
   unsigned long sample=0x6000000000UL+group*0x10000000UL+phase*0x1000000UL+0x12345;
   unsigned long argument=oracle?hint(v,sample,12288,MAP_SHARED):sample;
   for(unsigned n=0;n<32;++n){bool ok=true;auto start=now();
    for(unsigned k=0;k<4;++k){auto p=syscall(SYS_mmap,argument,12288,3,MAP_SHARED,backing,0);ok&=p!=-1;if(p!=-1)ok&=!munmap((void*)p,12288);}
    auto elapsed=now()-start;cost<<getpid()<<','<<group<<','<<phase<<','<<v<<','<<n<<",4,"<<elapsed<<','<<ok<<'\n';errors+=!ok;
   }
  }
  checks.flush();cost.flush();journal.flush();s->arrived[group]=phase+1;while(s->arrived[1-group].load()<phase+1)usleep(100);
 }
 int rc=oracle?0:rt_task_view_select(manager.object,-1);journal<<getpid()<<','<<group<<",4,restore,"<<rc<<'\n';errors+=rc!=0;
 if(kept){errors+=kept[group]!=own;errors+=munmap(kept,4096)!=0;}close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=3)return 2;bool oracle=!strcmp(argv[1],"native"),observed=!strcmp(argv[2],"observed");
 const char *name="__x64_sys_mmap";int views[2]={-1,-1},errors=0,counts=-1;Loaded manager{};std::vector<unsigned> ids;std::vector<bpf_object*> observers;std::vector<bpf_link*> links;
 std::ofstream admission("/output/admission.csv");admission<<"version,load_rc,compiled_id,native_id,target\n";
 if(!oracle){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;auto *btf=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(btf))return 4;
  for(unsigned v=0;v<2;++v){std::string prefix="/output/v"+std::to_string(v),file="/v"+std::to_string(v)+".o";auto p=load(file.c_str(),name,"/fields.tsv",prefix);
   int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),name,BTF_KIND_FUNC),nid=btf__find_by_name_kind(btf,name,BTF_KIND_FUNC);auto address=cid>0?target(p,cid,prefix):0;
   admission<<v<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<'\n';admission.flush();if(p.rc||cid<0||nid<0||!address)return 5;
   bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 6;ids.push_back(info.id);
   if(observed){auto *o=bpf_object__open_file("/observer.o",nullptr);if(libbpf_get_error(o))return 7;
    if(counts>=0&&bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"calls"),counts))return 8;
    bpf_map *m;bpf_object__for_each_map(m,o){size_t n=0;auto *data=bpf_map__initial_value(m,&n);if(data&&bpf_map__is_internal(m)&&n==sizeof(v))bpf_map__set_initial_value(m,&v,n);}
    auto *b=bpf_object__next_program(o,nullptr);int rc=bpf_program__set_attach_target(b,p.fd,name);if(!rc)rc=bpf_object__load(o);if(rc)return 9;
    auto *link=bpf_program__attach(b);if(libbpf_get_error(link))return 10;links.push_back(link);observers.push_back(o);if(counts<0)counts=dup(bpf_map__fd(bpf_object__find_map_by_name(o,"calls")));
   }
   rt_task_request r{};r.operation=1;r.count=1;r.generation=v+10;r.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};views[v]=rt_task_view_request(manager.object,&r);close(p);if(views[v]<0)return 11;
  }btf__free(btf);
 }
 int fd=syscall(SYS_memfd_create,"mixed-placement",0);if(fd<0||ftruncate(fd,2*1024*1024))return 12;
 auto *s=new(mmap(nullptr,sizeof(Shared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))Shared{};pid_t children[2];
 for(unsigned g=0;g<2;++g){children[g]=fork();if(!children[g])_exit(worker(g,views,s,fd,oracle,observed)?13:0);if(children[g]<0)return 14;}
 for(unsigned n=0;s->ready.load()!=2;++n){if(n>100000)return 15;usleep(100);}s->go=1;
 for(auto pid:children){int status=0;if(waitpid(pid,&status,0)!=pid||!WIFEXITED(status)||WEXITSTATUS(status))++errors;}
 for(auto *link:links)bpf_link__destroy(link);
 std::ofstream calls("/output/observed.csv");calls<<"pid,slot,calls\n";
 if(counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}::close(counts);}
 for(auto *o:observers)bpf_object__close(o);for(int v:views)if(v>=0)::close(v);close(manager);::close(fd);
 std::ofstream released("/output/released.csv");released<<"program_id,released\n";for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}released<<id<<','<<gone<<'\n';errors+=!gone;}
 std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,observed\n"<<errors<<",2,1,2,"<<observed<<'\n';return errors?1:0;
}
