// SPDX-License-Identifier: GPL-2.0-only
#include "generated_field_hints.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
#include <fstream>
int main(int argc,char **argv) {
  auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  int cell=btf__add_struct(data,"cell",8);assert(cell>0);
  int rcu=btf__add_type_tag(data,"rcu",cell);
  int cpu=btf__add_type_tag(data,"percpu",rcu);
  int nn=btf__add_type_tag(data,"nonnull",cpu);
  int pointer=btf__add_ptr(data,nn);assert(pointer>0);
  int indirect=btf__add_ptr(data,pointer);assert(indirect>0);
  int word=btf__add_int(data,"word",4,0);assert(word>0);
  int rcuPointer=btf__add_ptr(data,rcu);
  int cpuPointer=btf__add_ptr(data,cpu);
  int array=btf__add_array(data,word,rcuPointer,3);
  int nested=btf__add_array(data,word,array,2);
  int flexible=btf__add_array(data,word,rcuPointer,0);
  int pointerToArray=btf__add_ptr(data,array);
  int cpuArray=btf__add_array(data,word,cpuPointer,4);
  int indirectArray=btf__add_array(data,word,indirect,3);
  int padding=btf__add_array(data,word,word,0);
  int padded=btf__add_struct(data,"padded",8);assert(padded>0);
  assert(!btf__add_field(data,"padding",padding,0,0));
  assert(!btf__add_field(data,"pointer",rcuPointer,0,0));
  int flexOnly=btf__add_struct(data,"flex_only",4);assert(flexOnly>0);
  assert(!btf__add_field(data,"count",word,0,0));
  assert(!btf__add_field(data,"entries",flexible,32,0));
  unsigned size;const void *raw=btf__raw_data(data,&size);assert(raw);
  std::ofstream file(argv[1],std::ios::binary);file.write((const char *)raw,size);file.close();
  ebpfos::BTF image(argv[1]);assert(image.data);
  ebpfos::GeneratedFieldHints hints;
  hints.annotations(image,cell,24,indirect); // Nested qualifiers cannot flatten.
  hints.annotations(image,cell,0,pointer); // Linux qualifiers and image proposal.
  hints.annotations(image,cell,0,pointer); // Repeated writer/view is not a hint.
  hints.add(cell,0,"nonnull",1,4,0,true,"closed_source_writers");
  hints.annotations(image,cell,0,pointer); // Weaker proposal cannot replace proof.
  hints.add(cell,0,"percpu",3,0,1,false,"tool_proposal");
  hints.add(cell,8,"nonnull",3,0,1,false,"tool_proposal");
  hints.annotations(image,cell,32,array,5,7);
  hints.annotations(image,cell,32,array,5,7); // One field, not three hints.
  hints.annotations(image,cell,40,nested,9,11);
  hints.annotations(image,cell,48,flexible,0,1); // No extent is inferred.
  hints.annotations(image,cell,56,pointerToArray);
  hints.annotations(image,cell,64,cpuArray,13,17);
  hints.annotations(image,cell,72,indirectArray);
  hints.annotations(image,padded,0,rcuPointer);
  hints.annotations(image,flexOnly,4,flexible);
  std::string text;llvm::raw_string_ostream out(text);hints.write(out,image);out.flush();
  assert(text.find("\t0\tnonnull\t1\t4\t0\t1\t0\tclosed_source_writers")!=std::string::npos);
  assert(text.find("\t0\tpercpu\t2\t0\t0\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t0\trcu\t2\t0\t0\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t8\tnonnull\t3\t0\t1\t0\t0\ttool_proposal")!=std::string::npos);
  assert(text.find("image_store_obligation")==std::string::npos);
  assert(text.find("\t24\t")==std::string::npos);
  assert(text.find("\t32\trcu\t2\t5\t7\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t40\trcu\t2\t9\t11\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t48\trcu\t2\t0\t1\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t64\tpercpu\t2\t13\t17\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t64\trcu\t2\t13\t17\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t56\t")==std::string::npos);
  assert(text.find("\t72\t")==std::string::npos);
  assert(text.find(std::to_string(padded)+"\tpadded\tpointer\t0\trcu\t")!=std::string::npos);
  assert(text.find(std::to_string(padded)+"\tpadded\tpadding\t")==std::string::npos);
  assert(text.find(std::to_string(flexOnly)+"\tflex_only\tentries\t4\trcu\t")!=std::string::npos);
  llvm::outs()<<text;btf__free(data);
}
