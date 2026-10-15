// SPDX-License-Identifier: GPL-2.0-only
// Observations and syscall transport; publication remains compiled C.
struct AnonMember {
 Observation retired={};unsigned retired_version=0;bool has_retired=false;
 bool compiled;Blob observations[2],signals[2],trace[2],sides[2],oracle;
 bpf_object *native=nullptr;bpf_link *links[2]={};
 struct Release {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
 std::ofstream counts{"/output/anon-counts.csv"},side_counts{"/output/anon-sides.csv"},gates{"/output/anon-gates.csv"};
 explicit AnonMember(bool enabled):compiled(enabled){counts<<"trial,version,entered,completed,zero,nonzero,busybox,held_entered,held_completed,first,last,work,bad\n";side_counts<<"trial,version,direction,entered,completed,zero,nonzero\n";gates<<"trial,version,mask,pending,task,parent,progress,seen,cpu,bad\n";}
 void component(unsigned v,bpf_object *object,const unsigned long long *ids){
  Blob settings;settings.locate(object,bpf_object__find_map_by_name(object,".data.anon_setting"),".data.anon_setting","anon_tids",64);settings.write(ids,64);
  signals[v].locate(object,bpf_object__find_map_by_name(object,".data.anon_signals"),".data.anon_signals","anon_signal_masks",64);unsigned long long masks[8];for(auto &m:masks)m=1ULL<<(SIGRTMAX-1);signals[v].write(masks,sizeof(masks));
  observations[v].locate(object,bpf_object__find_map_by_name(object,".data.anon"),".data.anon","anon",sizeof(Observation));trace[v].locate(object,bpf_object__find_map_by_name(object,".data.anon_trace"),".data.anon_trace","anon_release_trace",8*sizeof(Release));sides[v].locate(object,bpf_object__find_map_by_name(object,".data.anon_sides"),".data.anon_sides","anon_sides",64);
 }
 void prepare(){
  if(compiled)return;native=bpf_object__open_file("/component1.o",nullptr);need(!libbpf_get_error(native),"member native observer object");
  std::vector<char> log[2]={std::vector<char>(16<<20),std::vector<char>(16<<20)};unsigned index=0;bpf_program *p;
  bpf_object__for_each_program(p,native){bool selected=!strcmp(bpf_program__name(p),"rt_anon_native_enter")||!strcmp(bpf_program__name(p),"rt_anon_native_exit");bpf_program__set_autoload(p,selected);if(selected){bpf_program__set_log_buf(p,log[index].data(),log[index].size());bpf_program__set_log_level(p,2);++index;}}
  need(index==2,"two member native observers");int result=bpf_object__load(native);index=0;bpf_object__for_each_program(p,native)if(bpf_program__autoload(p)){std::ofstream(std::string("/output/")+bpf_program__name(p)+"-verifier.log")<<log[index].data();bpf_program__set_log_buf(p,nullptr,0);++index;}need(!result,"member native observer load");
  oracle.locate(native,bpf_object__find_map_by_name(native,".data.anon"),".data.anon","anon",sizeof(Observation));sides[0].locate(native,bpf_object__find_map_by_name(native,".data.anon_sides"),".data.anon_sides","anon_sides",64);index=0;bpf_object__for_each_program(p,native)if(bpf_program__autoload(p)){links[index]=bpf_program__attach_trace(p);need(!libbpf_get_error(links[index]),"member native observer attach");++index;}
 }
 Observation read(unsigned v){Observation x={};(compiled?observations[v]:oracle).read(&x,sizeof(x));return x;}
 void retire(unsigned v){if(compiled){retired=read(v);retired_version=v;has_retired=true;}}
 static unsigned segments(volatile unsigned char *area,bool middle_readonly){
  // Read complete procfs output and compare relative mapping boundaries and
  // page permissions; independent boots need not choose the same addresses.
  char text[32768];unsigned used=0;int fd=open("/proc/self/maps",O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
  while(used<sizeof(text)-1){long n=::read(fd,text+used,sizeof(text)-1-used);if(n<0){close(fd);return 0;}if(!n)break;used+=(unsigned)n;}
  char extra;long more=::read(fd,&extra,1);close(fd);if(more)return 0;text[used]=0;
  auto hex=[](char c)->unsigned{return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:16;};
  unsigned count=0,covered=0;auto start=(unsigned long long)area;const char *line=text;
  while(*line){const char *end=strchr(line,'\n');if(!end)end=text+used;const char *p=line;unsigned long long low=0,high=0;while(p<end&&hex(*p)<16)low=low*16+hex(*p++);if(p<end&&*p++=='-'){while(p<end&&hex(*p)<16)high=high*16+hex(*p++);while(p<end&&*p==' ')++p;
    if(low<start+6*4096&&high>start){if(end-p<4||p[0]!='r'||p[2]!='-'||p[3]!='p')return 0;++count;for(unsigned page=0;page<6;++page)if(low<=start+page*4096&&high>start+page*4096){char wanted=middle_readonly&&(page==2||page==3)?'-':'w';if(p[1]!=wanted)return 0;covered|=1U<<page;}}
   }line=*end?end+1:end;
  }
  return covered==63?count:0;
 }
 void cases(unsigned trial){
  std::ofstream out("/output/anon-fork-"+std::to_string(trial)+".csv");out<<"trial,index,child_status,parent_content,child_remap_segments,child_restored_segments,parent_split_segments,parent_restored_segments,unmap\n";
  for(unsigned i=0;i<8;++i){auto *area=(volatile unsigned char *)mmap(nullptr,6*4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);need(area!=MAP_FAILED,"member fork mapping");for(unsigned page=0;page<6;++page)area[page*4096]=(unsigned char)(17+page+i);
   int report[2];need(!pipe2(report,O_CLOEXEC),"member topology report pipe");pid_t child=fork();need(child>=0,"member fork caller");if(!child){close(report[0]);if(munmap((void *)(area+2*4096),2*4096))_exit(8);auto *middle=mmap((void *)(area+2*4096),2*4096,PROT_READ|PROT_WRITE,MAP_FIXED|MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(middle!=(void *)(area+2*4096))_exit(8);unsigned topology[2]={segments(area,false),0};if(topology[0]!=3)_exit(8);area[2*4096]=91;area[3*4096]=92;if(mprotect((void *)(area+2*4096),2*4096,PROT_READ)||mprotect((void *)(area+2*4096),2*4096,PROT_READ|PROT_WRITE))_exit(8);for(unsigned page:{0U,1U,4U,5U})if(area[page*4096]!=(unsigned char)(17+page+i))_exit(8);topology[1]=segments(area,false);if(topology[1]!=3||area[2*4096]!=91||area[3*4096]!=92||::write(report[1],topology,sizeof(topology))!=sizeof(topology)||munmap((void *)area,6*4096))_exit(8);close(report[1]);_exit(0);}
   close(report[1]);int status=0;need(waitpid(child,&status,0)==child&&!status,"member fork child exact bytes and topology");unsigned topology[2]={};need(::read(report[0],topology,sizeof(topology))==sizeof(topology),"member complete topology report");close(report[0]);need(!mprotect((void *)(area+2*4096),2*4096,PROT_READ),"parent split for topology");unsigned split=segments(area,true);need(!mprotect((void *)(area+2*4096),2*4096,PROT_READ|PROT_WRITE),"parent restore for topology");unsigned restored=segments(area,false);need(split==3&&restored==1,"exact parent split and merge topology");bool same=true;for(unsigned page=0;page<6;++page)same=same&&area[page*4096]==(unsigned char)(17+page+i);int result=munmap((void *)area,6*4096);need(same&&!result,"member fork parent state preserved");out<<trial<<','<<i<<','<<status<<','<<same<<','<<topology[0]<<','<<topology[1]<<','<<split<<','<<restored<<','<<result<<'\n';
  }
 }
 void snapshot(unsigned trial){
  for(unsigned v=0;v<(compiled?2U:1U);++v){auto x=read(v);need(x.entered==x.completed&&x.entered==x.zero+x.nonzero&&!x.bad,"member calls and results conserved");counts<<trial<<','<<(compiled?v+1:0)<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';unsigned long long values[8]={};sides[v].read(values,sizeof(values));for(unsigned d=0;d<2;++d){auto *r=values+4*d;need(r[0]==r[1]&&r[0]==r[2]+r[3],"member direction calls conserved");side_counts<<trial<<','<<(compiled?v+1:0)<<','<<d<<','<<r[0]<<','<<r[1]<<','<<r[2]<<','<<r[3]<<'\n';}}
  if(compiled&&has_retired){auto now=read(retired_version);need(!memcmp(&now,&retired,sizeof(now)),"retired original member never executes");}
  counts.flush();side_counts.flush();
 }
 void gate(unsigned v,unsigned trial){Release rows[8]={};trace[v].read(rows,sizeof(rows));auto r=rows[trial];auto x=read(v);need(r.seen==1&&r.cpu==1&&r.progress>0&&r.progress<8388608&&!x.bad,"helper hold explicitly released");gates<<trial<<','<<v+1<<','<<r.mask<<','<<r.pending<<','<<r.task<<','<<r.parent<<','<<r.progress<<','<<r.seen<<','<<r.cpu<<','<<x.bad<<'\n';gates.flush();}
 void finish(Blob &journal){
  Observation before[2]={read(0),compiled?read(1):Observation{}};ebpfos_tracing_set set={};if(compiled)journal.read(&set,sizeof(set));
  pid_t child=fork();need(child>=0,"member absent BusyBox fork");if(!child){int fd=open("/output/anon-absent.stdout",O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"member absent BusyBox completes");bool stopped=true;if(compiled){for(unsigned v=0;v<2;++v){auto now=read(v);stopped=stopped&&!memcmp(&now,&before[v],sizeof(now));}need(stopped&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"source entry inverse retires original member");}
  std::ofstream("/output/anon-removal.csv")<<"state,epoch,member_counters_stopped\n"<<set.state<<','<<set.epoch<<','<<stopped<<'\n';snapshot(8);for(auto *link:links)bpf_link__destroy(link);bpf_object__close(native);
 }
};
