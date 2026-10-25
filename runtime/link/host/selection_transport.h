/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SELECTION_TRANSPORT_H
#define RT_SELECTION_TRANSPORT_H
// Optional cold transport diagnostics, using actual kernel map permissions.
// Candidate preparation/composition still use the healthy manager. Only the
// selection request uses this temporary copy, whose program bytes are unchanged.
struct RtSelectionTransport {
 Loaded owned; bpf_object *control;int error=0;
 RtSelectionTransport(const llvm::json::Object &command,const char *path,
                      Loaded &healthy,const std::string &prefix):control(healthy.object){
  auto *option=command.get("selection_transport");if(!option)return;
  auto mode=option->getAsString();
  if(!mode||(*mode!="frozen"&&*mode!="write-only")){error=-EINVAL;return;}
  auto op=command.getString("op").value_or("");
  if(op!="link"&&op!="link_all"&&op!="unlink"&&op!="rollback"){error=-EINVAL;return;}
  owned=load(path,nullptr,nullptr,prefix,16<<20,LoadContext::syscall,
             "task_requests",*mode=="write-only"?BPF_F_WRONLY:0);
  error=owned.rc;
  int map=error?-1:bpf_object__find_map_fd_by_name(owned.object,"task_requests");
  if(!error&&*mode=="frozen"&&bpf_map_freeze(map))error=-errno;
  std::ofstream(prefix+".transport.csv")<<"mode,map_flags,prepare_errno\n"
   <<mode->str()<<','<<(map<0?0:bpf_map__map_flags(bpf_object__find_map_by_name(owned.object,"task_requests")))<<','<<error<<'\n';
  if(!error)control=owned.object;
 }
 ~RtSelectionTransport(){close(owned);}
};
#endif
