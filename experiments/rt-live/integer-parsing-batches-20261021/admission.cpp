// SPDX-License-Identifier: GPL-2.0-only
// Admission diagnostic only: no native entry is bound and no body is invoked.
#define main rt_existing_controller_main
#include "../ondemand_switch.cpp"
#undef main
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 auto text=llvm::MemoryBuffer::getFile(argv[1]);if(!text)return 3;
 auto value=llvm::json::parse((*text)->getBuffer());if(!value)return 4;
 auto *rows=value->getAsArray();if(!rows)return 5;
 bool header=access("/output/member-admissions.csv",F_OK)!=0;
 std::ofstream summary("/output/member-admissions.csv",std::ios::app);
 if(header)summary<<"function,load_rc,descriptor_open,descriptor_closed\n";
 bool failed=false;
 for(auto &value:*rows){
  auto *row=value.getAsObject();if(!row)return 6;
  auto name=row->getString("function"),object=row->getString("object"),table=row->getString("fields");
  if(!name||!object||!table)return 7;
  std::string prefix="/output/member-"+name->str()+"-"+std::to_string(getpid());
  auto candidate=load(object->str().c_str(),nullptr,table->str().c_str(),prefix,16<<20,LoadContext::syscall);
  int rc=candidate.rc,fd=candidate.fd;close(candidate);
  errno=0;bool closed=fd>=0&&fcntl(fd,F_GETFD)==-1&&errno==EBADF;
  summary<<name->str()<<','<<rc<<','<<(fd>=0)<<','<<closed<<'\n';summary.flush();
  if(rc||fd<0||!closed)failed=true;
 }
 if(failed)return 8;
 summary.close();execl("/console","/console",static_cast<char *>(nullptr));return 9;
}
