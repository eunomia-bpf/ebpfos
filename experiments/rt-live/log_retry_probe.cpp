// SPDX-License-Identifier: GPL-2.0-only
// Exercise the real cold loader. No loaded source program is invoked or linked.
#define main rt_ondemand_main
#ifndef RT_LOADER_SOURCE
#define RT_LOADER_SOURCE "ondemand_switch.cpp"
#endif
#include RT_LOADER_SOURCE
#undef main

int main(int argc, char **argv)
{
 if (argc != 2) return 2;
 auto input = llvm::MemoryBuffer::getFile(argv[1]);
 if (!input) return 2;
 auto parsed = llvm::json::parse((*input)->getBuffer());
 if (!parsed || !parsed->getAsArray()) return 2;
 std::ofstream results("/output/load-controls.csv");
 results << "case,expected_rc,load_rc,program_fd,jited_bytes,functions,matched\n";
 int errors = 0;
 for (auto &item : *parsed->getAsArray()) {
  auto *row = item.getAsObject();
  if (!row) return 2;
  auto name = row->getString("name"), object = row->getString("object");
  auto table = row->getString("fields"), native = row->getString("native");
  auto expected = row->getInteger("expected"), capacity = row->getInteger("log_bytes");
  if (!name || !object || !table || !native || !expected || !capacity) return 2;
  std::string prefix = "/output/" + name->str();
#ifdef RT_OLD_LOG_LOADER
  Loaded source = load(object->str().c_str(), native->str().c_str(),
                       table->str().c_str(), prefix);
#else
  Loaded source = load(object->str().c_str(), native->str().c_str(),
                       table->str().c_str(), prefix, *capacity);
#endif
  bpf_prog_info info{};
  unsigned size = sizeof(info);
  bool matched = source.rc == *expected;
  if (!source.rc) {
   matched &= source.fd >= 0 && !bpf_obj_get_info_by_fd(source.fd, &info, &size) &&
              info.jited_prog_len != 0 && info.nr_func_info != 0;
   int id = btf__find_by_name_kind(bpf_object__btf(source.object),
                                  native->str().c_str(), BTF_KIND_FUNC);
   if (id > 0) target(source, id, prefix);
  } else {
   matched &= source.fd < 0;
  }
  results << name->str() << ',' << *expected << ',' << source.rc << ',' << source.fd << ','
          << info.jited_prog_len << ',' << info.nr_func_info << ',' << matched << '\n';
  results.flush();errors += !matched;close(source);
 }
 return errors ? 1 : 0;
}
