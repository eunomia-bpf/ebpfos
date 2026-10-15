// SPDX-License-Identifier: GPL-2.0-only
// Guest diagnostics transport requests to the compiled C preparation journal.
struct OwnerCandidate {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;btf *native_types=nullptr;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob batch,journals[8],oracle;ebpfos_tracing_set baseline[8]={};
 bpf_object *objects[5]={},*observer=nullptr;bpf_link *observer_link=nullptr;
 int retained=-1;struct stat retained_info={};
 std::ofstream operations{"/output/owner-operations.csv"},programs{"/output/owner-programs.csv"},history{"/output/owner-candidate-history.csv"},counts{"/output/owner-counts.csv"},cases_out{"/output/owner-cases.csv"},times{"/output/owner-times.csv"};
 explicit OwnerCandidate(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,fd,id,type,btf_target,slots,functions,jit_bytes\n";
  history<<"stage,result,epoch,count,recovering,failure,cleanup_error,other_journals_unchanged\n";
  cases_out<<"trial,index,expected_uid,expected_gid,actual_uid,actual_gid,retained_identity\n";times<<"trial,cases,elapsed_ns\n";
  counts<<"trial,entered,completed,zero,nonzero,busybox,bad,execution\n";
  need(!mkdir("/tmp/rt-owner",0700)&&!mount("tracefs","/tmp/rt-owner","tracefs",0,nullptr),"mount candidate tracefs");
  retained=open("/tmp/rt-owner/tracing_on",O_RDONLY|O_CLOEXEC);need(retained>=0&&!fstat(retained,&retained_info),"retain native owner inode");
 }

 ebpfos_program_batch read_batch(){ebpfos_program_batch b={};batch.read(&b,sizeof(b));return b;}
 void capture(const char *stage,int result){ebpfos_tracing_set current[8]={};for(unsigned i=0;i<8;++i)journals[i].read(&current[i],sizeof(current[i]));bool same=!memcmp(current,baseline,sizeof(current));need(same,"candidate preparation preserves eight journals");auto b=read_batch();history<<stage<<','<<result<<','<<b.epoch<<','<<b.count<<','<<b.recovering<<','<<b.failure<<','<<b.cleanup_error<<','<<same<<'\n';history.flush();}
 void object(unsigned index,unsigned number,const char *entry,const char *target_name){
  std::string path="/component"+std::to_string(number)+".o";auto *o=objects[index]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(o)&&!bpf_object__prepare(o),"candidate object prepare");auto *p=bpf_object__find_program_by_name(o,entry);int target=btf__find_by_name_kind(native_types,target_name,BTF_KIND_FUNC);need(p&&target>0,"actual candidate BTF entry");
  state->description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(o)),bpf_program__func_info_cnt(p),0,2,0};state->attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(state->description.instructions<=2048&&state->description.functions<=64,"candidate load bounds");memcpy(state->instructions,bpf_program__insns(p),state->description.instructions*sizeof(bpf_insn));memcpy(state->functions,bpf_program__func_info(p),state->description.functions*sizeof(bpf_func_info));
  ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(number)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"candidate original field authority");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(p);access.func_info_cnt=bpf_program__func_info_cnt(p);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(o),&access,authority),"candidate source writer contract");state->count=access.ebpfos_field_access_cnt;need(state->count>0&&state->count<=128,"candidate source fields bounded");memcpy(state->fields,access.ebpfos_field_accesses,state->count*sizeof(state->fields[0]));ebpfos_field_authority_close(authority);
 }
 int load(unsigned epoch,const char *label){std::vector<char> log(32<<20);state->description.log_size=log.size();state->description.log_user_address=(unsigned long long)log.data();write();int result=invoke(-1,20,0,0,epoch);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log.data();return result;}
 void info(unsigned v,int fd){bpf_prog_info p={};unsigned size=sizeof(p);need(!bpf_obj_get_info_by_fd(fd,&p,&size),"prepared prefix program info");programs<<v<<",set_normalized_timespec64-unpublished,"<<fd<<','<<p.id<<','<<p.type<<','<<p.attach_btf_id<<','<<p.xlated_prog_len/8<<','<<p.nr_func_info<<','<<p.jited_prog_len<<'\n';programs.flush();}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  native_types=types;state=&memory;write=transport;invoke=command;std::vector<char> log(32<<20);
  // Both guests observe the original native writer. Refused candidates are
  // never attached or invoked; these counts are not compiled-source credit.
  observer=bpf_object__open_file("/component17.o",nullptr);need(!libbpf_get_error(observer),"owner native observer open");bpf_program *p;bpf_object__for_each_program(p,observer)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"rt_owner_observe"));p=bpf_object__find_program_by_name(observer,"rt_owner_observe");need(p,"owner native observer");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int result=bpf_object__load(observer);std::ofstream("/output/owner-native-verifier.log")<<log.data();need(!result,"owner native observer load");bpf_program__set_log_buf(p,nullptr,0);oracle.locate(observer,bpf_object__find_map_by_name(observer,".data.owner"),".data.owner","owner",sizeof(Observation));observer_link=bpf_program__attach_trace(p);need(!libbpf_get_error(observer_link),"owner native observer attach");
  if(!compiled)return;
  batch.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_owner_candidates",sizeof(ebpfos_program_batch));
  const char *names[]={"rt_native_set","rt_secondary_set","rt_allocator_set","rt_wait_set","rt_fault_set","rt_sigabi_set","rt_tracefs_set","rt_timestamp_set"};
  for(unsigned i=0;i<8;++i){journals[i].locate(manager,bpf_object__find_map_by_name(manager,".data"),".data",names[i],sizeof(ebpfos_tracing_set));journals[i].read(&baseline[i],sizeof(baseline[i]));}
  object(0,17,"rt_owner","set_tracefs_inode_owner");int refused=load(0,"owner-entry-v1-refused");auto b=read_batch();need(refused==-EACCES&&b.epoch==1&&!b.count&&!b.recovering&&b.failure==-EACCES&&!b.cleanup_error,"invalid containing-object candidate refuses safely");capture("empty-refusal",refused);
  object(1,15,"rt_timestamp","set_normalized_timespec64");int first=load(1,"owner-prefix-v1");need(first>=0,"valid original timestamp prefix one");info(1,first);capture("prefix-v1",first);
  object(2,16,"rt_timestamp","set_normalized_timespec64");int second=load(2,"owner-prefix-v2");need(second>=0,"valid original timestamp prefix two");info(2,second);capture("prefix-v2",second);
  auto saved=read_batch();int stale=invoke(-1,21,0,0,2);b=read_batch();need(stale==-ESTALE&&!memcmp(&saved,&b,sizeof(b)),"stale inverse preserves prepared prefix");capture("stale-prefix-release",stale);info(1,first);info(2,second);
  object(3,18,"rt_owner","set_tracefs_inode_owner");refused=load(3,"owner-entry-v2-refused");b=read_batch();need(refused==-EACCES&&b.epoch==4&&!b.count&&!b.recovering&&b.failure==-EACCES&&!b.cleanup_error,"containing-object refusal reverses prepared prefix");
  for(int fd:{first,second}){errno=0;need(fcntl(fd,F_GETFD)<0&&errno==EBADF,"actual failed preparation closes accepted descriptors");}capture("prefix-refusal",refused);
  // A later preparation has a new epoch even if Linux reuses a descriptor.
  object(4,15,"rt_timestamp","set_normalized_timespec64");int later=load(4,"owner-later-prefix");need(later>=0,"later preparation survives previous refusal");info(3,later);capture("later-prefix",later);saved=read_batch();stale=invoke(-1,21,0,0,3);b=read_batch();need(stale==-ESTALE&&!memcmp(&saved,&b,sizeof(b)),"late inverse cannot close new candidate");capture("stale-later-release",stale);info(3,later);
  need(!invoke(-1,21,0,0,5),"release later unpublished preparation");b=read_batch();errno=0;need(b.epoch==6&&!b.count&&!b.recovering&&!b.cleanup_error&&fcntl(later,F_GETFD)<0&&errno==EBADF,"later candidate inverse completes");capture("later-release",0);
  for(unsigned i:{0U,3U}){Blob unused;unused.locate(objects[i],bpf_object__find_map_by_name(objects[i],".data.owner"),".data.owner","owner",sizeof(Observation));Observation value={};unused.read(&value,sizeof(value));Observation zero={};need(!memcmp(&value,&zero,sizeof(value)),"refused owner candidate never executes");}
 }
 void workload(unsigned trial,const char *prefix="owner-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"owner BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/owner-workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"owner BusyBox completion");
 }
 void cases(unsigned trial){
  auto start=Clock::now();
  // Root ownership changes are inherited lazily by ordinary tracefs inodes.
  // Explicit inode changes set Linux's UID/GID override flags independently.
  const unsigned base=1000+trial*10;
  need(!chown("/tmp/rt-owner",base,base+1),"set real tracefs root owner");
  for(unsigned i=0;i<6;++i){unsigned uid=base,gid=base+1;
   if(i==1)need(!chown("/tmp/rt-owner/tracing_on",base+2,(gid_t)-1),"set explicit tracefs uid");
   if(i==2)need(!chown("/tmp/rt-owner",base+4,base+5),"change inherited root uid gid");
   if(i==3)need(!chown("/tmp/rt-owner/tracing_on",(uid_t)-1,base+3),"set explicit tracefs gid");
   if(i==4)need(!chown("/tmp/rt-owner",base+6,base+7),"change root with explicit child owner");
   // Each trial begins with flags already explicit after the preceding trial;
   // restore the child intentionally, then test independent flag persistence.
   if(i==0&&trial)need(!chown("/tmp/rt-owner/tracing_on",base,base+1),"reset explicit child owner");
   if(i>=1)uid=base+2;
   if(i>=2)gid=base+5;
   if(i>=3)gid=base+3;
   // After trial zero the child's GID override is already set. Linux keeps it.
   if(trial&&i<3)gid=base+1;
   struct stat st={};need(!fstat(retained,&st),"read actual tracefs owner fields");bool identity=st.st_dev==retained_info.st_dev&&st.st_ino==retained_info.st_ino;
   need(identity&&st.st_uid==uid&&st.st_gid==gid,"exact live tracefs uid gid");
   cases_out<<trial<<','<<i<<','<<uid<<','<<gid<<','<<st.st_uid<<','<<st.st_gid<<','<<identity<<'\n';cases_out.flush();
  }
  times<<trial<<",6,"<<ns(start)<<'\n';times.flush();
 }

 void snapshot(unsigned trial){Observation x={};oracle.read(&x,sizeof(x));need(x.entered==x.completed&&x.entered==x.zero&&!x.nonzero&&!x.bad,"original native owner observer completes");counts<<trial<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.bad<<",original_native\n";counts.flush();}
 void finish(){snapshot(8);if(compiled){auto b=read_batch();need(b.epoch==6&&!b.count&&!b.recovering&&!b.cleanup_error,"unpublished preparation remains removed");}close(retained);bpf_link__destroy(observer_link);bpf_object__close(observer);for(auto *o:objects)bpf_object__close(o);}
};
