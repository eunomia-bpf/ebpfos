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
  std::string text;llvm::raw_string_ostream out(text);hints.write(out,image);out.flush();
  assert(text.find("\t0\tnonnull\t1\t4\t0\t1\t0\tclosed_source_writers")!=std::string::npos);
  assert(text.find("\t0\tpercpu\t2\t0\t0\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t0\trcu\t2\t0\t0\t0\t0\tlinux_type_tag")!=std::string::npos);
  assert(text.find("\t8\tnonnull\t3\t0\t1\t0\t0\ttool_proposal")!=std::string::npos);
  assert(text.find("image_store_obligation")==std::string::npos);
  assert(text.find("\t24\t")==std::string::npos);
  llvm::outs()<<text;btf__free(data);
}
