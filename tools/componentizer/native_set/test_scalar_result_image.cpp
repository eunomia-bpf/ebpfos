// SPDX-License-Identifier: GPL-2.0-only
// One real-image ABI family: original native oracle versus registered result
// adapters called by a stock-verified BPF program. This emits test code only.
#include "../btf_image_types.h"
#include "scalar_result_calls.h"
#include <fstream>
#include <cstdarg>
#include <cstdio>
using namespace llvm;
struct Types {
 ebpfos::BTF &image;std::string text;btf_dump *dump;
 explicit Types(ebpfos::BTF &b):image(b) {
  dump=btf_dump__new(b.data,[](void *p,const char *format,va_list args){
   va_list copy;va_copy(copy,args);int size=vsnprintf(nullptr,0,format,copy);va_end(copy);
   std::vector<char> buffer(size+1);vsnprintf(buffer.data(),buffer.size(),format,args);
   static_cast<std::string *>(p)->append(buffer.data(),size);
  },&text,nullptr);
 }
 ~Types(){btf_dump__free(dump);}
 std::string declaration(unsigned id,const std::string &name) {
  auto start=text.size();btf_dump_emit_type_decl_opts options{};options.sz=sizeof(options);options.field_name=name.c_str();
  if(btf_dump__emit_type_decl(dump,id,&options))report_fatal_error("C declaration failed");
  auto result=text.substr(start);text.resize(start);return result;
 }
};
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 ebpfos::ImageTypes types(argv[1],DataLayout("e-p:64:64"));if(!types.image.data)return 3;
 Types generator(types.image);std::ifstream names(argv[2]);std::string name;
 std::string declarations,oracle,cases,negative,unbounded;unsigned operation=0;
 while(std::getline(names,name)) {
  if(name.empty())continue;auto ids=types.image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return 4;
  auto *proto=types.image.type(types.image.type(ids[0])->type);SmallVector<unsigned,2> fields;
  if(!proto || !btf_is_func_proto(proto) || !ebpfos::native_set::scalarResultFields(types,proto->type,fields))return 4;
  if(btf_dump__dump_type(generator.dump,types.image.type(ids[0])->type))return 4;
  declarations+="extern "+generator.declaration(types.image.type(ids[0])->type,name)+";\n";
  std::string local,physical,logical;std::vector<std::string> words;unsigned input=0;
  for(unsigned i=0;i<btf_vlen(proto);++i) {
   unsigned id=btf_params(proto)[i].type;auto *t=types.image.type(types.image.strip(id));
   if(i)logical+=", ";auto var="p"+std::to_string(i);logical+=var;
   local+=generator.declaration(id,var)+" = ";
   auto source="sample->inputs["+std::to_string(input)+"]";
   SmallVector<unsigned,2> members;
   if(ebpfos::native_set::scalarResultFields(types,id,members)) {
    local+="{"+source+", sample->inputs["+std::to_string(input+1)+"]};\n";
    for(unsigned field=0;field<2;++field) {
     if(input+field)physical+=", ";
     auto word=var+"."+btf__name_by_offset(types.image.data,btf_members(t)[field].name_off);
     physical+=word;words.push_back(word);
    }
    input+=2;
   } else {
    if(!t || (!btf_is_int(t) && !btf_is_enum(t) && !btf_is_enum64(t)) || !t->size || t->size>8)return 4;
    local+=source+";\n";if(input)physical+=", ";physical+=var;words.push_back(var);++input;
   }
  }
  if(input>4)return 4;
  std::string helper="__ebpfos_native_result_"+name;
  std::string domain;
  auto helpers=types.image.find(BTF_KIND_FUNC,helper);
  if(helpers.size()==1)for(unsigned id=1;auto *tag=types.image.type(id);++id) {
   if(!btf_is_decl_tag(tag) || tag->type!=helpers[0])continue;
   StringRef text=btf__name_by_offset(types.image.data,tag->name_off);
   if(!text.consume_front("arg:max:"))continue;
   unsigned argument=btf_decl_tag(tag)->component_idx;uint64_t maximum;
   if(argument>=input || text.getAsInteger(10,maximum) || maximum==UINT64_MAX)return 4;
   domain+=words[argument]+" = (unsigned long long)"+words[argument]+" % "+std::to_string(maximum+1)+"ULL;\n";
  }
  cases+="case "+std::to_string(operation)+": {\n"+local+domain;
  negative+="case "+std::to_string(operation)+": {\n"+local+domain;
  unbounded+="case "+std::to_string(operation)+": {\n"+local;
  oracle+="case "+std::to_string(operation)+": {\n"+local+domain;
  // The result type and both field names come from the actual original BTF.
  auto *result=types.image.type(types.image.strip(proto->type));
  std::string resultDecl=generator.declaration(proto->type,"value");
  oracle+=resultDecl+" = "+name+"("+logical+");\n";
  cases+=resultDecl+" = {0};\n"+helper+"("+physical+(physical.empty()?"":", ")+"&value);\n";
  negative+=resultDecl+" = {0};\n"+helper+"("+physical+(physical.empty()?"":", ")+
      "(__typeof__(&value))((char *)&value + 512));\n";
  unbounded+=resultDecl+" = {0};\n"+helper+"("+physical+(physical.empty()?"":", ")+"&value);\n";
  for(unsigned field=0;field<2;++field) {
   auto assignment="sample->output["+std::to_string(field)+"] = value."+
       btf__name_by_offset(types.image.data,btf_members(result)[field].name_off)+";\n";
   oracle+=assignment;cases+=assignment;negative+=assignment;unbounded+=assignment;
  }
  oracle+="return 0;}\n";cases+="return 0;}\n";negative+="return 0;}\n";unbounded+="return 0;}\n";
  // Use exact original scalar field types for the helper's physical words.
  std::string prototype="extern void "+helper+"(";unsigned word=0;
  for(unsigned i=0;i<btf_vlen(proto);++i) {
   unsigned id=btf_params(proto)[i].type;SmallVector<unsigned,2> members;
   if(!ebpfos::native_set::scalarResultFields(types,id,members))members.push_back(id);
   for(unsigned member:members) {if(word)prototype+=", ";prototype+=generator.declaration(member,"a"+std::to_string(word));++word;}
  }
  if(word)prototype+=", ";prototype+=generator.declaration(proto->type,"*result")+") __ksym;\n";
  declarations+=prototype;++operation;
 }
 if(!names.eof() || !operation)return 5;
 std::string output(argv[3]);
 std::string sample="struct record_family_sample { unsigned long long inputs[4], output[2]; unsigned operation, next; };\n";
 std::ofstream(output+"/family-types.h")<<generator.text<<sample;
 std::ofstream host(output+"/oracle.c");host<<"#include \"family-types.h\"\n#define __ksym\n"<<declarations
  <<"unsigned record_family_count(void){return "<<operation<<";}\nint record_family_expected(struct record_family_sample *sample){switch(sample->operation){\n"<<oracle<<"default:return 1;}}\n";
 auto emit=[&](const char *file,const std::string &body){std::ofstream bpf(output+file);bpf<<"#include <linux/bpf.h>\n#include \"family-types.h\"\n"
  <<"#define SEC(n) __attribute__((section(n),used))\n#define __ksym __attribute__((section(\".ksyms\")))\n"<<declarations
  <<"struct { int (*type)[BPF_MAP_TYPE_ARRAY]; int (*max_entries)[1]; unsigned *key; struct record_family_sample *value; } samples SEC(\".maps\");\n"
  <<"static void *(*lookup)(const void *,const void *)=(void *)BPF_FUNC_map_lookup_elem;\n"
  <<"SEC(\"syscall\") int compare_records(void *ctx){unsigned key=0;struct record_family_sample *sample=lookup(&samples,&key);if(!sample)return 1;\n"
  <<"unsigned long long state=sample->inputs[3];if(!state)state=0x123456789abcdefULL;\n"
  <<"#pragma unroll\nfor(unsigned word=0;word<4;++word){state^=state<<13;state^=state>>7;state^=state<<17;sample->inputs[word]=state;}\n"
  <<"sample->operation=sample->next;sample->next=sample->operation=="<<operation-1<<"?0:sample->operation+1;switch(sample->operation){\n"
  <<body<<"default:return 1;}}\nchar _license[] SEC(\"license\")=\"GPL\";\n";
 };
 emit("/family.bpf.c",cases);emit("/family-negative.bpf.c",negative);
 emit("/family-unbounded.bpf.c",unbounded);
 return 0;
}
