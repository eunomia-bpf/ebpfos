/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_COMPLETE_SELECTION_H
#define RT_COMPLETE_SELECTION_H
// Selection completeness is independent of admission or semantic compatibility.
// An explicitly complete unit refuses before publication if any member fails.
static int rt_complete_selection(const llvm::json::Object &command,
 const std::string &operation,bool &required){
 required=false;
 if(!command.get("require_all"))return 0;
 auto value=command.getBoolean("require_all");
 if(!value||(operation!="link"&&operation!="link_all"&&operation!="unlink"))return -EINVAL;
 required=*value;return 0;
}
#endif
