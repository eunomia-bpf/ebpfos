// SPDX-License-Identifier: GPL-2.0-only
// Staged beside the frozen parent controller and RT loader by prepare.py.
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN

struct PressureArena {size_t page,size;unsigned char *area;unsigned regions;};
struct PressureCommand {char phase;unsigned regions;};
struct PressureSample {
 int pid,completed,first_errno,data_errors,range_before,range_after,total_before,total_after,limit;
 uint64_t elapsed;
};
static int pressure_limit(){int value=0;FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;if(fscanf(f,"%d",&value)!=1)value=-1;fclose(f);return value;}
static int set_pressure_limit(int value){FILE *f=fopen("/proc/sys/vm/max_map_count","w");if(!f)return -1;bool bad=fprintf(f,"%d\n",value)<0;if(fclose(f))bad=true;return bad?-1:0;}
static int pressure_maps(PressureArena &a,int &total){
 FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];unsigned long low,high;int range=0;total=0;
 while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&low,&high)==2){++total;if(low<(uintptr_t)a.area+a.size&&high>(uintptr_t)a.area)++range;}
 bool bad=ferror(f);fclose(f);return bad?-1:range;
}
static unsigned char *pressure_page(PressureArena &a,unsigned i){return a.area+(5*size_t(i)+1)*a.page;}
static PressureArena pressure_arena(unsigned regions){
 PressureArena a{};a.regions=regions;a.page=sysconf(_SC_PAGESIZE);a.size=5*size_t(regions)*a.page;
 a.area=(unsigned char*)mmap(nullptr,a.size,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(a.area==MAP_FAILED)_exit(40);
 for(unsigned i=0;i<regions;++i){auto *p=pressure_page(a,i);if(mprotect(p,3*a.page,PROT_READ|PROT_WRITE))_exit(41);p[0]=17+(i&15);p[a.page]=29;p[2*a.page]=43;}
 return a;
}
static PressureSample pressure_sample(PressureArena &a,bool execute){
 PressureSample s{};s.pid=getpid();s.limit=pressure_limit();s.range_before=pressure_maps(a,s.total_before);auto start=ticks();
 if(execute)for(unsigned i=0;i<a.regions;++i){auto *p=pressure_page(a,i);if(mprotect(p+a.page,a.page,PROT_READ)||mprotect(p+a.page,a.page,PROT_READ|PROT_WRITE)){s.first_errno=errno;break;}++s.completed;}
 s.elapsed=ticks()-start;s.range_after=pressure_maps(a,s.total_after);
 for(unsigned i=0;i<a.regions;++i){auto *p=pressure_page(a,i);if(p[0]!=17+(i&15)||p[a.page]!=29||p[2*a.page]!=43)++s.data_errors;}
 return s;
}
static void pressure_worker(int commands,int reports){
 PressureArena a{};PressureCommand command{};
 while(read(commands,&command,sizeof(command))==sizeof(command)){
  if(command.phase=='X')break;
  if(command.phase=='A')a=pressure_arena(command.regions);
  PressureSample s=pressure_sample(a,command.phase!='A'&&command.phase!='F');
  if(command.phase=='F'){if(munmap(a.area,a.size))_exit(42);s.range_after=pressure_maps(a,s.total_after);}
  if(write(reports,&s,sizeof(s))!=sizeof(s))_exit(43);
 }
 _exit(0);
}

static int pressure_experiment(bool oracle){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),samples("/output/pressure.csv"),decisions("/output/decision.csv"),loads("/output/loads.csv"),limits("/output/limits.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";loads<<"body,rc\n";
 samples<<"case,phase,version,pid,regions,completed_pairs,first_errno,data_errors,vmas_before,vmas_after,total_before,total_after,map_limit,duration_ns\n";
 decisions<<"case,keep,version,complete_pairs,first_errno,extra_region_vmas,maximum_extra_vmas,reason\n";
 limits<<"case,original_limit,requested_limit,readback_limit,selected_initial_maps,control_initial_maps,requested_headroom\n";
 auto check=[&](const char *name,int actual,int expected){checks<<name<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 Candidate c{};c.name="is_mergeable_anon_vma";c.module="mm";Loaded manager;rt_entry_request r{};
 if(!oracle){
  auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
  manager=load("/manager.o",nullptr,nullptr,"/output/manager");loads<<"manager,"<<manager.rc<<'\n';if(manager.fd<0)return 3;
  c.first=load("/inactive.o",c.name.c_str(),"/fields.tsv","/output/inactive");c.second=load("/active.o",c.name.c_str(),"/fields.tsv","/output/active");loads<<"inactive,"<<c.first.rc<<"\nactive,"<<c.second.rc<<'\n';loads.flush();
  if(c.first.fd<0||c.second.fd<0)return 4;
  int nid=btf__find_by_name_kind(native,c.name.c_str(),BTF_KIND_FUNC),a=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),b=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);check("same compiled export",a,b);if(nid<=0||a<=0||errors)return 5;
  c.entry={unsigned(nid),unsigned(a),unsigned(c.first.fd),unsigned(c.second.fd)};c.first_target=target(c.first,a,"/output/inactive");c.second_target=target(c.second,b,"/output/active");
  auto input=llvm::MemoryBuffer::getFile("/sites.json");if(!input)return 6;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed)return 6;c.ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
  r.count=1;r.entries[0]=c.entry;int opened=request(manager,r,journal,"open");check("open checked component",opened,0);if(opened)return 7;
  r.operation=5;r.probe_address=c.ip;check("read native entry",request(manager,r,journal,"native"),0);c.before[0]=r.probe_first;c.before[1]=r.probe_second;
  auto faulty=load("/faulty.o",c.name.c_str(),"/faulty-fields.tsv","/output/faulty");loads<<"faulty,"<<faulty.rc<<'\n';check("faulty body refuses",faulty.rc,-13);close(faulty);btf__free(native);
 }
 auto select=[&](unsigned version,const std::string &label){if(oracle)return;if(r.state!=int(version)){r.operation=1;r.from=r.state;r.to=version;check("switch code",request(manager,r,journal,label),0);}check("entry target",code(manager,r,journal,bytes,c,version,label),1);};
 int commands[2],reports[2];if(pipe(commands)||pipe(reports))return 8;
 pid_t control=fork();if(!control){::close(commands[1]);::close(reports[0]);pressure_worker(commands[0],reports[1]);}
 check("control held",control>1,1);::close(commands[0]);::close(reports[1]);
 int original_limit=pressure_limit();check("mapping limit available",original_limit>0,1);
 struct Case {const char *name;unsigned regions,headroom;};
 for(auto spec:{Case{"low-headroom",8,8},Case{"reserve-headroom",32,24},Case{"large-map-count",512,512}}){
  PressureArena arena{};
  auto sample=[&](char phase){
   PressureCommand command{phase,spec.regions};check("send workload",write(commands[1],&command,sizeof(command)),sizeof(command));
   if(phase=='A')arena=pressure_arena(spec.regions);
   PressureSample result[2]={pressure_sample(arena,phase!='A'&&phase!='F'),{}};
   if(phase=='F'){check("selected unmap",munmap(arena.area,arena.size),0);result[0].range_after=pressure_maps(arena,result[0].total_after);}
   check("receive workload",read(reports[0],&result[1],sizeof(PressureSample)),sizeof(PressureSample));
   for(unsigned i=0;i<2;++i){auto &s=result[i];check("held worker PID",s.pid,i?control:1);check("content preserved",s.data_errors,0);check("actual syscall error",s.first_errno,0);
    if(phase!='A'&&phase!='F')check("all protection pairs complete",s.completed,spec.regions);
    if(phase=='F')check("all arena VMAs released",s.range_after,0);
    samples<<spec.name<<','<<phase<<','<<(oracle?0:r.state)<<','<<s.pid<<','<<spec.regions<<','<<s.completed<<','<<s.first_errno<<','<<s.data_errors<<','<<s.range_before<<','<<s.range_after<<','<<s.total_before<<','<<s.total_after<<','<<s.limit<<','<<s.elapsed<<'\n';
   }
   samples.flush();return std::make_pair(result[0],result[1]);
  };
  select(1,std::string(spec.name)+"-setup-original");auto setup=sample('A');int cap=std::max(setup.first.total_after,setup.second.total_after)+spec.headroom;
  check("set guest mapping limit",set_pressure_limit(cap),0);check("read guest mapping limit",pressure_limit(),cap);
  limits<<spec.name<<','<<original_limit<<','<<cap<<','<<pressure_limit()<<','<<setup.first.total_after<<','<<setup.second.total_after<<','<<spec.headroom<<'\n';
  auto baseline=sample('B');select(2,std::string(spec.name)+"-propose");auto proposed=sample('P');
  int extra=proposed.first.range_after-baseline.first.range_after;
  bool keep=!oracle&&proposed.first.completed==int(spec.regions)&&!proposed.first.first_errno&&!proposed.first.data_errors&&extra<=0;
  decisions<<spec.name<<','<<keep<<','<<(oracle?0:keep?2:1)<<','<<proposed.first.completed<<','<<proposed.first.first_errno<<','<<extra<<",0,availability and zero additional region VMAs under pressure\n";
  select(keep?2:1,std::string(spec.name)+(keep?"-keep":"-rollback"));auto decided=sample('D');
  check("unselected retains original range",proposed.second.range_after,baseline.second.range_after);
  if(!keep)check("rollback ordinary calls repair range",decided.first.range_after,baseline.first.range_after);
  select(1,std::string(spec.name)+"-restore-original");auto repaired=sample('R');check("same retained range repaired",repaired.first.range_after,baseline.first.range_after);
  check("restore guest mapping limit",set_pressure_limit(original_limit),0);check("mapping limit restored",pressure_limit(),original_limit);sample('F');
 }
 if(!oracle){r.operation=4;check("restore native before exit",request(manager,r,journal,"restore"),0);check("native bytes restored",code(manager,r,journal,bytes,c,0,"restore"),1);}
 PressureCommand stop{'X',0};write(commands[1],&stop,sizeof(stop));int status=0;check("wait held control",waitpid(control,&status,0),control);check("control clean exit",status,0);::close(commands[1]);::close(reports[0]);
 close(c.first);close(c.second);close(manager);std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"held_processes\":2}";return errors?10:0;
}
int main(int argc,char **argv){
 bool native=false;for(int i=1;i<argc;++i){if(!strcmp(argv[i],"native"))native=true;else return 2;}
 int rc=pressure_experiment(native);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}
 if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;
}
