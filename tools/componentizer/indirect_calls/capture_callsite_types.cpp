// SPDX-License-Identifier: GPL-2.0-only
// Preserve a C call's declared type before optimization erases its container.
// The captured unit supplies debug types only; none of its bodies is imported.
#include "../btf_image_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MD5.h"
#include "llvm/Support/SHA256.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/ADT/StringExtras.h"
#include <algorithm>
using namespace llvm;
static std::unique_ptr<MemoryBuffer> read(StringRef path) {
  auto input=MemoryBuffer::getFile(path);if(!input)report_fatal_error("cannot read call-type input");
  return std::move(*input);
}
static json::Value parse(StringRef path) {
  auto value=json::parse(read(path)->getBuffer());
  if(!value)report_fatal_error(Twine(toString(value.takeError())));return std::move(*value);
}
static void write(StringRef path,StringRef text) {
  std::error_code error;raw_fd_ostream out(path,error);if(error)report_fatal_error("cannot write call types");out<<text;
}
static void write(StringRef path,json::Value value) {
  std::string text;raw_string_ostream out(text);out<<formatv("{0:2}\n",value);write(path,StringRef(text));
}
static std::string md5(StringRef path) {
  MD5 hash;hash.update(read(path)->getBuffer());MD5::MD5Result result;hash.final(result);
  SmallString<32> text;MD5::stringifyResult(result,text);return text.str().str();
}
static bool samePrototype(ebpfos::ImageTypes &types,unsigned a,unsigned b) {
  std::set<std::pair<unsigned,unsigned>> seen;if(!types.image.sameGraph(a,b,seen))return false;
  auto *x=types.image.type(a),*y=types.image.type(b);
  for(unsigned i=0;i<btf_vlen(x);++i) {
    StringRef left=btf__name_by_offset(types.image.data,btf_params(x)[i].name_off),
      right=btf__name_by_offset(types.image.data,btf_params(y)[i].name_off);
    if((left.contains("__") || right.contains("__")) && left!=right)return false;
  }
  return true;
}
int main(int argc,char **argv) {
  if(argc==6 && StringRef(argv[1])=="--resolve") {
    LLVMContext context;SMDiagnostic error;auto module=getLazyIRFileModule(argv[2],error,context,true);
    if(!module)return 2;if(auto e=module->materializeMetadata())return 2;
    ebpfos::ImageTypes types(argv[3],module->getDataLayout());auto manifest=parse(argv[4]);
    auto *object=manifest.getAsObject();auto *calls=object ? object->getArray("calls") : nullptr;if(!calls)return 2;
    std::map<std::string,SmallVector<DIType *,2>> descriptions;
    for(auto &global:module->globals()) {
      SmallVector<DIGlobalVariableExpression *,2> debug;global.getDebugInfo(debug);
      for(auto *value:debug)if(!value->getExpression()->getNumElements())
        descriptions[value->getVariable()->getName().str()].push_back(value->getVariable()->getType());
    }
    unsigned matched=0;
    for(auto &value:*calls) {
      auto *call=value.getAsObject();auto name=call ? call->getString("capture") : std::nullopt;if(!name)return 2;
      auto found=descriptions.find(name->str());unsigned prototype=0;
      if(found!=descriptions.end() && found->second.size()==1) {
        DIType *type=found->second[0];
        while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
          if(alias->getTag()!=dwarf::DW_TAG_typedef && alias->getTag()!=dwarf::DW_TAG_const_type &&
             alias->getTag()!=dwarf::DW_TAG_volatile_type && alias->getTag()!=dwarf::DW_TAG_restrict_type)break;
          type=alias->getBaseType();
        }
        auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
        auto *signature=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits()==module->getDataLayout().getPointerSizeInBits() ? dyn_cast_or_null<DISubroutineType>(pointer->getBaseType()) : nullptr;
        if(signature)for(unsigned id:types.image.find(BTF_KIND_FUNC_PROTO,"")) {
          std::set<std::pair<unsigned,DIType *>> seen;
          if(!types.describes(id,signature,seen,true,true))continue;
          if(prototype && !samePrototype(types,prototype,id)){prototype=0;break;}
          if(!prototype)prototype=id;
        }
      }
      (*call)["prototype"]=prototype;matched+=bool(prototype);
    }
    __u32 bytes=0;auto *data=btf__raw_data(types.image.data,&bytes);
    (*object)["source_btf_sha256"]=toHex(SHA256::hash(ArrayRef(static_cast<const uint8_t *>(data),bytes)),true);
    auto count=calls->size();write(argv[5],std::move(manifest));
    outs()<<"captures="<<count<<" matched="<<matched<<'\n';return 0;
  }
  if(argc!=8 || StringRef(argv[1])!="--rewrite")return 2;
  std::string text=read(argv[2])->getBuffer().str();auto ast=parse(argv[3]);
  auto *roots=ast.getAsArray();if(!roots && !ast.getAsObject())return 2;
  struct Line {uint64_t offset;std::string file;unsigned line;};std::vector<Line> lines;
  std::string current=argv[2];unsigned number=1;
  for(uint64_t at=0;at<text.size();) {
    auto end=text.find('\n',at);if(end==std::string::npos)end=text.size();StringRef line(text.data()+at,end-at);
    lines.push_back({at,current,number++});
    if(line.consume_front("# ")) {
      unsigned next=0;if(!line.consumeInteger(10,next)) {
        line=line.ltrim();auto last=line.rfind('"');
        if(line.starts_with("\"") && last>0)if(auto path=json::parse(line.take_front(last+1)))
          if(auto file=path->getAsString()){current=file->str();number=next;}
      }
    }
    at=end+1;
  }
  struct Edit {uint64_t begin,end;std::string name;};std::vector<Edit> edits;json::Array calls;
  auto location=[](json::Object *node,StringRef key)->json::Object * {
    auto *range=node ? node->getObject("range") : nullptr;return range ? range->getObject(key) : nullptr;
  };
  auto offset=[&](json::Object *node,StringRef key)->std::optional<uint64_t> {
    auto *value=location(node,key);auto n=value ? value->getInteger("offset") : std::nullopt;
    return n && *n>=0 ? std::optional<uint64_t>(*n) : std::nullopt;
  };
  auto direct=[](json::Object *node) {
    while(node) {
      if(auto *decl=node->getObject("referencedDecl"))return decl->getString("kind")=="FunctionDecl";
      auto kind=node->getString("kind");auto *inner=node->getArray("inner");
      if((kind!="ImplicitCastExpr" && kind!="ParenExpr") || !inner || inner->size()!=1)break;
      node=(*inner)[0].getAsObject();
    }
    return false;
  };
  std::function<void(json::Value &,StringRef)> visit=[&](json::Value &value,StringRef scope) {
    auto *node=value.getAsObject();if(!node)return;
    if(node->getString("kind")=="FunctionDecl")if(auto name=node->getString("name"))scope=*name;
    auto *inner=node->getArray("inner");
    if(node->getString("kind")=="CallExpr" && inner && !inner->empty() && !scope.empty()) {
      auto *callee=(*inner)[0].getAsObject();auto begin=offset(callee,"begin"),end=offset(callee,"end"),callAt=offset(node,"begin");
      auto *last=location(callee,"end");auto length=last ? last->getInteger("tokLen") : std::nullopt;
      if(!direct(callee) && begin && end && callAt && length && *length>0 && *end<=text.size() &&
         uint64_t(*length)<=text.size()-*end && *begin<=*end) {
        auto line=std::upper_bound(lines.begin(),lines.end(),*callAt,
          [](uint64_t at,const Line &line){return at<line.offset;});
        if(line!=lines.begin()) {
          --line;StringRef file=line->file,prefix=argv[4];
          if(file.consume_front(prefix) && file.consume_front("/")) {
            bool overlap=llvm::any_of(edits,[&](auto &e){return *begin<e.end && *end+*length>e.begin;});
            if(!overlap) {
              std::string name="__ebpfos_callsite_type_"+std::to_string(calls.size());
              calls.push_back(json::Object{{"capture",name},{"file",(Twine(argv[5])+"/"+file).str()},
                {"source_md5",md5(line->file)},{"function",scope},{"line",line->line},
                {"column",*callAt-line->offset+1}});
              edits.push_back({*begin,*end+uint64_t(*length),name});
            }
          }
        }
      }
    }
    if(inner)for(auto &child:*inner)visit(child,scope);
  };
  if(roots)for(auto &root:*roots)visit(root,"");else visit(ast,"");
  std::sort(edits.begin(),edits.end(),[](auto &a,auto &b){return a.begin>b.begin;});
  for(auto &edit:edits) {
    auto expression=text.substr(edit.begin,edit.end-edit.begin);
    text.replace(edit.begin,edit.end-edit.begin,"({ static __typeof__(("+expression+")) "+edit.name+
      " __attribute__((used)); ("+expression+"); })");
  }
  write(argv[6],StringRef(text));auto count=calls.size();
  write(argv[7],json::Object{{"calls",std::move(calls)}});outs()<<"captures="<<count<<'\n';return 0;
}
