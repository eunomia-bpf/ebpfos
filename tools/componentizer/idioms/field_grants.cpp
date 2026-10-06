// SPDX-License-Identifier: GPL-2.0-only
// Resolve explicit publisher permissions; this is not ownership inference.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static std::vector<std::string> cells(const std::string &line)
{
    std::vector<std::string> result;
    std::stringstream stream(line);
    std::string cell;
    while (std::getline(stream, cell, '\t')) result.push_back(cell);
    return result;
}

struct Field { unsigned offset, size; };
static std::vector<Field> member(const btf *image, unsigned id,
                                 const std::string &name, unsigned base = 0)
{
    id = btf__resolve_type(image, id);
    const auto *type = btf__type_by_id(image, id);
    std::vector<Field> matches;
    if (!type || !btf_is_struct(type)) return matches;
    for (unsigned i = 0; i < btf_vlen(type); ++i) {
        auto &field = btf_members(type)[i];
        auto bits = btf_member_bit_offset(type, i);
        std::string spelling = btf__name_by_offset(image, field.name_off);
        if (bits % 8 || btf_member_bitfield_size(type, i)) continue;
        if (spelling.empty()) {
            auto nested = member(image, field.type, name, base + bits / 8);
            matches.insert(matches.end(), nested.begin(), nested.end());
        } else if (spelling == name) {
            int scalar = btf__resolve_type(image, field.type);
            const auto *value = btf__type_by_id(image, scalar);
            int width = btf__resolve_size(image, field.type);
            if (value && (btf_is_int(value) || btf_is_enum(value) || btf_is_enum64(value)) &&
                (width == 1 || width == 2 || width == 4 || width == 8))
                matches.push_back({base + bits / 8, unsigned(width)});
        }
    }
    return matches;
}

int main(int argc, char **argv)
{
    if (argc != 5) {
        std::cerr << "usage: field-grants IMAGE BUILD.tsv PERMISSIONS.tsv DIRECTORY\n";
        return 2;
    }
    btf *image = btf__parse(argv[1], nullptr);
    if (libbpf_get_error(image)) return 1;
    int result = 0;
    try {
        std::ifstream table(argv[2]), permissions(argv[3]);
        std::string line;
        if (!std::getline(table, line)) throw std::runtime_error("missing build table");
        auto header = cells(line);
        unsigned idColumn = header.size(), functionColumn = header.size();
        for (unsigned i = 0; i < header.size(); ++i) {
            if (header[i] == "id") idColumn = i;
            if (header[i] == "function") functionColumn = i;
        }
        std::map<std::string, unsigned> roots;
        while (std::getline(table, line)) {
            auto row = cells(line);
            roots.emplace(row.at(functionColumn), std::stoul(row.at(idColumn)));
        }
        if (!std::getline(permissions, line) || line != "function\targument\tfield")
            throw std::runtime_error("permission columns: function argument field");
        if (std::filesystem::exists(argv[4]) && !std::filesystem::is_empty(argv[4]))
            throw std::runtime_error("declaration directory must be empty (stale authority)");
        std::filesystem::create_directories(argv[4]);
        std::ofstream report(std::filesystem::path(argv[4]) / "resolved.tsv");
        report << "id\tfunction\tbtf_id\tfield\toffset\tsize\n";
        std::map<unsigned, std::vector<std::pair<unsigned, Field>>> grants;
        while (std::getline(permissions, line)) {
            auto permission = cells(line);
            if (permission.size() != 3) throw std::runtime_error("invalid permission row");
            auto root = roots.at(permission[0]);
            unsigned function = 0;
            for (unsigned i = 1; i < btf__type_cnt(image); ++i) {
                const auto *type = btf__type_by_id(image, i);
                if (btf_is_func(type) && permission[0] == btf__name_by_offset(image, type->name_off)) {
                    if (function) throw std::runtime_error("ambiguous function");
                    function = i;
                }
            }
            if (!function) throw std::runtime_error("missing function");
            const auto *prototype = btf__type_by_id(image, btf__type_by_id(image, function)->type);
            auto argument = std::stoul(permission[1]);
            if (argument >= btf_vlen(prototype)) throw std::runtime_error("argument out of range");
            auto pointerId = btf__resolve_type(image, btf_params(prototype)[argument].type);
            const auto *pointer = btf__type_by_id(image, pointerId);
            if (!pointer || !btf_is_ptr(pointer)) throw std::runtime_error("argument is not a pointer");
            auto typeId = btf__resolve_type(image, pointer->type);
            auto fields = member(image, typeId, permission[2]);
            if (fields.size() != 1) throw std::runtime_error("missing/ambiguous scalar field");
            auto field = fields.front();
            grants[root].push_back({unsigned(typeId), field});
            report << root << '\t' << permission[0] << '\t' << typeId << '\t'
                   << permission[2] << '\t' << field.offset << '\t' << field.size << '\n';
        }
        if (permissions.bad() || !report) throw std::runtime_error("permission I/O error");
        for (auto &[id, fields] : grants) {
            std::ofstream output(std::filesystem::path(argv[4]) / (std::to_string(id) + ".tsv"));
            for (auto [type, field] : fields)
                output << type << '\t' << field.offset << '\t' << field.size << '\n';
            if (!output) throw std::runtime_error("grant I/O error");
        }
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n'; result = 1;
    }
    btf__free(image);
    return result;
}
