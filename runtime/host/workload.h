/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_LINK_WORKLOAD_H
#define RT_LINK_WORKLOAD_H
// Common synchronous workload stage. Task-selected children inherit the caller's
// immutable view; this does not remotely change another task's selection.
static llvm::json::Object rt_link_exec(const llvm::json::Object &command,const std::string &directory){
 auto *input=command.getArray("argv");if(!input||input->empty())return llvm::json::Object{{"op","exec"},{"errno",-EINVAL}};
 std::vector<std::string> arguments;for(auto &v:*input){auto s=v.getAsString();if(!s)return llvm::json::Object{{"op","exec"},{"errno",-EINVAL}};arguments.push_back(s->str());}
 auto output=command.getString("stdout").value_or("/output/workload.stdout").str();
 int destination=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY|O_CLOEXEC,0600);if(destination<0)return llvm::json::Object{{"op","exec"},{"errno",-errno}};
 int rc=rt_workload_subreaper();if(rc){::close(destination);return llvm::json::Object{{"op","exec"},{"errno",rc}};}
 pid_t child=fork();if(!child){setpgid(0,0);if(dup2(destination,1)<0)_exit(126);::close(destination);
  std::vector<char*> argv;for(auto &s:arguments)argv.push_back(s.data());argv.push_back(nullptr);execvp(argv[0],argv.data());_exit(127);}
 ::close(destination);if(child<0)return llvm::json::Object{{"op","exec"},{"errno",-errno}};
 setpgid(child,child);int status=0;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
 std::ofstream lifecycle(directory+"/workload-lifecycle.csv",std::ios::app);
 auto record=[&](const char *event,pid_t pid,int value,int error){lifecycle<<event<<','<<pid<<','<<value<<','<<error<<'\n';lifecycle.flush();};
 record("leader-reaped",child,status,waited==child?0:errno);
 auto drain=rt_workload_drain(child,waited!=child||!WIFEXITED(status)||WEXITSTATUS(status),record);
 bool ok=waited==child&&WIFEXITED(status)&&!WEXITSTATUS(status)&&drain.complete&&!drain.failed;
 return llvm::json::Object{{"op","exec"},{"errno",ok?0:-ECHILD},{"pid",int64_t(child)},{"wait_status",status},{"children_drained",drain.complete},{"stdout",output}};
}
#endif
