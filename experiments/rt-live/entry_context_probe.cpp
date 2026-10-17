// SPDX-License-Identifier: GPL-2.0-only
// Reuse the actual authority loader and journal transport; never switch a fixture.
#define main rt_ondemand_main
#include "ondemand_switch.cpp"
#undef main

int main(int argc, char **argv)
{
 if (argc != 3) return 2;
 auto input = llvm::MemoryBuffer::getFile(argv[1]);
 if (!input) return 2;
 auto parsed = llvm::json::parse((*input)->getBuffer());
 if (!parsed || !parsed->getAsArray()) return 2;
 auto *native = btf__parse("/sys/kernel/btf/vmlinux", nullptr);
 if (libbpf_get_error(native)) return 2;
 std::ofstream journal("/output/context-journal.csv");
 journal << "step,transport_rc,result,active_version,descriptor,recovery\n";
 std::ofstream results("/output/context-controls.csv");
 results << "case,load_rc,second_load_rc,manager_load_rc,cold_rc,expected_cold_rc,state,descriptor,closed,matched\n";
 int errors = 0;
 for (auto &item : *parsed->getAsArray()) {
  auto *row = item.getAsObject();
  if (!row) return 2;
  auto name = row->getString("name"), object = row->getString("object");
  auto function = row->getString("function");
  auto second_object = row->getString("second_object");
  auto table = row->getString("fields");
  auto expected = row->getInteger("expected");
  if (!name || !object || !table) return 2;
  std::string symbol = function ? function->str() : "randomize_page";
  int native_id = btf__find_by_name_kind(native, symbol.c_str(), BTF_KIND_FUNC);
  if (native_id <= 0) return 2;
  std::string label = name->str();
  Loaded source = load(object->str().c_str(), symbol.c_str(), table->str().c_str(),
                       "/output/" + label);
  Loaded second;
  int second_rc = -999, manager_rc = -999, cold = -999, state = -1, descriptor = -1, closed = -1;
  bool matched = false;
  if (!source.rc) {
   if (second_object) {
    second = load(second_object->str().c_str(), symbol.c_str(), table->str().c_str(),
                  "/output/" + label + "-second");
    second_rc = second.rc;
   } else second_rc = 0;
   int compiled = btf__find_by_name_kind(bpf_object__btf(source.object),
                                        symbol.c_str(), BTF_KIND_FUNC);
   if (compiled > 0) target(source, compiled, "/output/" + label);
   Loaded manager = load(argv[2], nullptr, nullptr, "/output/" + label + "-manager");
   manager_rc = manager.rc;
   if (compiled > 0 && !second_rc && !manager.rc) {
    rt_entry_request request_value{};
    request_value.count = 1;
    request_value.entries[0] = {unsigned(native_id), unsigned(compiled),
                                unsigned(source.fd), unsigned(second_object ? second.fd : source.fd)};
    cold = request(manager, request_value, journal, label + "-open");
    state = request_value.state;descriptor = request_value.descriptor;
    if (!cold) {
     request_value.operation = 3;
     closed = request(manager, request_value, journal, label + "-close");
     matched = (!expected || !*expected) && state == 0 && descriptor >= 0 && !closed &&
               request_value.state == -1 && request_value.descriptor == -1;
    } else {
     matched = (!expected || cold == *expected) && state == -1 && descriptor == -1;
    }
   }
   close(manager);
  }
  results << label << ',' << source.rc << ',' << second_rc << ',' << manager_rc << ',' << cold << ',' << (expected ? *expected : -999) << ','
          << state << ',' << descriptor << ',' << closed << ',' << matched << '\n';
  results.flush();errors += !matched;close(second);close(source);
 }
 btf__free(native);
 return errors ? 1 : 0;
}
