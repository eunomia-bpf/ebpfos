/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COMMAND_CATALOG_H
#define RT_COMMAND_CATALOG_H
// A catalog offers candidates; it never certifies a load or changes a binding.
// Loaded candidates and rollback leases do not borrow this temporary JSON.
struct RtCommandCatalog {
 std::unique_ptr<llvm::json::Value> replacement;
 const llvm::json::Array *rows;
 int error=0;
 RtCommandCatalog(const llvm::json::Object &command,const llvm::json::Array &initial):rows(&initial){
  auto *value=command.get("catalog");if(!value)return;
  auto path=value->getAsString();if(!path){error=-EINVAL;return;}
  auto bytes=llvm::MemoryBuffer::getFile(*path);if(!bytes){error=-bytes.getError().value();return;}
  auto parsed=llvm::json::parse((*bytes)->getBuffer());if(!parsed||!parsed->getAsArray()){error=-EINVAL;return;}
  replacement=std::make_unique<llvm::json::Value>(std::move(*parsed));rows=replacement->getAsArray();
 }
 bool supplied()const{return bool(replacement);}
};
// An unreadable/invalid offer is a request refusal, not a native-entry failure.
static llvm::json::Array rt_catalog_request_refusals(const llvm::json::Object &command,int result){
 llvm::json::Array rows;if(auto *names=command.getArray("functions"))for(auto &value:*names)if(auto name=value.getAsString())
  rows.push_back(llvm::json::Object{{"function",name->str()},{"errno",result},{"reason","runtime_refusal"},{"stage","catalog"},{"applied",false}});
 return rows;
}
// Unemitted catalogue rows are never candidates. Carry their preparation
// diagnosis alongside the unchanged live refusal; it grants no load authority.
static void rt_catalog_preparation_details(llvm::json::Object &out,const llvm::json::Object *row){
 if(!row||row->getString("status")=="emitted")return;
 if(auto reason=row->getString("reason"))out["preparation_reason"]=reason->str();
 if(auto stage=row->getString("stage"))out["preparation_stage"]=stage->str();
}
#endif
