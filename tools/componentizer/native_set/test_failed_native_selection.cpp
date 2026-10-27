// SPDX-License-Identifier: GPL-2.0-only
#include "failed_native_selection.h"
#include <iostream>
#include <fstream>
#include <llvm/Support/Program.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/FileSystem.h>
using namespace ebpfos::native_set;
int main(int argc,char **argv) {
  if(argc!=1 && argc!=3)return 2;
  List catalog;
  catalog.entries.emplace("plain",Row{"NATIVE_FUNCTION",{"plain","plain","KF_DESTRUCTIVE"}});
  catalog.entries.emplace("inline",Row{"NATIVE_INLINE_FUNCTION",{"inline","inline","KF_SLEEPABLE"}});
  catalog.entries.emplace("trampoline",Row{"NATIVE_STATIC_CALL",{"static_source","trampoline","ops","method","KF_RCU_PROTECTED"}});
  catalog.sources={{"plain","plain"},{"alias","plain"},{"inline","inline"},{"static_source","trampoline"}};
  catalog.inlineSources.insert("inline");
  catalog.contracts={{"NATIVE_ARG",{"plain","0","arg:trusted"}},
                     {"NATIVE_POINTEE_TAG",{"inline","0","user"}}};
  catalog.directives={{"NATIVE_PROTOTYPE",{"plain"}}};
  unsigned errors=0,checks=0;
  auto check=[&](const char *name,bool success){++checks;errors+=!success;std::cout<<name<<','<<success<<'\n';};
  auto selected=selectFailedNativeFunctions(catalog,{"plain","absent"});
  check("failed_only",selected.sources.size()==1 && selected.sources.count("plain") && selected.entries.size()==1);
  check("no_new_native_entry",!selected.sources.count("absent") && !selected.entries.count("absent"));
  check("flags_retained",selected.entries.at("plain").arguments.back()=="KF_DESTRUCTIVE");
  check("only_selected_contracts",selected.contracts.size()==1 && selected.contracts[0].arguments[2]=="arg:trusted");
  check("prototypes_retained",selected.directives.size()==1 && selected.directives[0].arguments[0]=="plain");
  auto inlined=selectFailedNativeFunctions(catalog,{"inline"});
  check("whole_function_native",inlined.entries.at("inline").macro=="NATIVE_FUNCTION" && inlined.inlineSources.empty());
  check("inline_contracts_retained",inlined.contracts.size()==1 && inlined.contracts[0].arguments[2]=="user" &&
        inlined.entries.at("inline").arguments.back()=="KF_SLEEPABLE");
  auto aliases=selectFailedNativeFunctions(catalog,{"alias","plain"});
  check("aliases_share_native_entry",aliases.entries.size()==1 && aliases.sources.size()==2 &&
        aliases.sources.at("alias")==aliases.sources.at("plain"));
  auto oneAlias=selectFailedNativeFunctions(catalog,{"alias"});
  check("compiled_source_not_selected",oneAlias.sources.size()==1 && !oneAlias.sources.count("plain") &&
        oneAlias.entries.at("plain").arguments[0]=="alias");
  auto statics=selectFailedNativeFunctions(catalog,{"static_source"});
  check("static_call_contract_retained",statics.entries.at("trampoline").macro=="NATIVE_STATIC_CALL" &&
        statics.entries.at("trampoline").arguments==catalog.entries.at("trampoline").arguments);
  check("empty_failure_set",selectFailedNativeFunctions(catalog,{}).entries.empty());
  check("catalog_unchanged",catalog.entries.at("inline").macro=="NATIVE_INLINE_FUNCTION" &&
        catalog.entries.at("plain").arguments[0]=="plain" && catalog.contracts.size()==2 && catalog.sources.size()==4);
  if(argc==3) {
    std::string root=argv[2];llvm::sys::fs::create_directories(root);
    auto path=[&](const char *name){return root+"/"+name;};
    auto write=[&](const char *name,const std::string &text){std::ofstream(path(name))<<text;};
    std::string rows=R"({"function":"root","compiled":true,"compiler_stage":"compiled"}
{"function":"leaf","compiled":false,"compiler_stage":"assembly-requirements"}
{"function":"absent","compiled":false,"compiler_stage":"assembly-requirements"}
{"function":"indirect","compiled":false,"compiler_stage":"types"}
{"function":"other_root","compiled":true,"compiler_stage":"compiled"}
)";
    std::string graph="function\tcallees\tnative_callees\nroot\tleaf,indirect,absent\tleaf\nleaf\t\t\nabsent\t\t\nindirect\t\t\nother_root\t\t\n";
    std::string cohorts=R"({"old":["root","leaf","missing"],"current":["root"]})";
    write("catalog.def","NATIVE_INLINE_FUNCTION(leaf, leaf, KF_DESTRUCTIVE)\nNATIVE_ARG(leaf, 0, \"arg:trusted\")\nNATIVE_FUNCTION(indirect, indirect, KF_SLEEPABLE)\n");
    struct Case {const char *name;std::string rows,graph,cohorts;int rc;};
    std::vector<Case> cases{
      {"class_and_frozen_selection",rows,graph,cohorts,0},
      {"malformed_terminal","invalid",graph,cohorts,2},
      {"duplicate_terminal",rows+rows,graph,cohorts,2},
      {"invalid_compiled_flag","{\"function\":\"root\",\"compiled\":0,\"compiler_stage\":\"compiled\"}\n",graph,cohorts,2},
      {"empty_terminal","",graph,cohorts,2},
      {"incomplete_graph",rows,"function\tcallees\nroot\tleaf\n",cohorts,2},
      {"invalid_graph_header",rows,"function\twrong\nroot\tleaf\n",cohorts,2},
      {"invalid_frozen",rows,graph,"[]",2},
    };
    for(const auto &test:cases) {
      write("terminal.jsonl",test.rows);write("graph.tsv",test.graph);write("frozen.json",test.cohorts);
      write("output.def","previous selection\n");
      std::vector<std::string> args{argv[1],"--failed-functions","assembly-requirements",path("terminal.jsonl"),path("catalog.def"),path("output.def"),path("graph.tsv"),path("frozen.json")};
      std::vector<llvm::StringRef> refs(args.begin(),args.end());
      std::string stdoutPath=path("stdout.json"),stderrPath=path("stderr.txt");
      std::vector<std::optional<llvm::StringRef>> redirects{llvm::StringRef(),stdoutPath,stderrPath};
      int rc=llvm::sys::ExecuteAndWait(argv[1],refs,std::nullopt,redirects,10);
      check(test.name,rc==test.rc);
      auto output=llvm::MemoryBuffer::getFile(path("output.def"));
      if(test.rc) {
        check("failed_selection_keeps_previous_output",output && (*output)->getBuffer()=="previous selection\n");
        continue;
      }
      auto report=llvm::MemoryBuffer::getFile(stdoutPath);
      auto parsed=report?llvm::json::parse((*report)->getBuffer()):llvm::Expected<llvm::json::Value>(llvm::createStringError(llvm::inconvertibleErrorCode(),"missing report"));
      auto *object=parsed?parsed->getAsObject():nullptr;
      check("assembly_class_only",object && object->getInteger("selected_class_functions")==2 &&
        object->getInteger("declared_native_candidates")==1 && object->getInteger("missing_native_declarations")==1);
      check("native_calls_are_positive_only",object && object->getInteger("checked_native_call_edges_from_compiled_functions")==1);
      auto *users=object?object->getArray("dependency_users"):nullptr;
      auto *dependencies=users && users->size()==1?(*users)[0].getAsObject()->getArray("failed_dependencies"):nullptr;
      check("code_values_remain_obligations",dependencies && dependencies->size()==3);
      check("no_C_function_promoted_native",output && !(*output)->getBuffer().contains("indirect") &&
        (*output)->getBuffer().contains("NATIVE_FUNCTION(\"leaf\", \"leaf\", \"KF_DESTRUCTIVE\")"));
      if(!parsed)llvm::consumeError(parsed.takeError());
    }
  }
  std::cout<<"COMPLETED,"<<checks<<",errors,"<<errors<<'\n';return errors?1:0;
}
