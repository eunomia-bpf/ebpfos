// SPDX-License-Identifier: GPL-2.0-only
/* Generate the cut's native-call and field-write authority from exact-image BTF. */
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <ctype.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <tuple>
#include <vector>
#include "../../ownership/btf_model.h"

struct import {
	char *name;
	unsigned sites;
	unsigned btf_id;
	unsigned btf_matches;
	unsigned admitted_roots;
	unsigned denied_roots;
	const char *status;
	unsigned flags;
};

enum {
	RETURN_RCU = 1,
	ARGUMENT_RCU = 2,
	ARGUMENT_WRITES = 4,
};

struct argument_write { unsigned argument, offset, bytes; };

static bool bounded_writes(const struct btf *btf, const struct btf_type *proto,
                          const std::vector<argument_write> &writes);

static int by_name(const void *left, const void *right)
{
	return strcmp(((const struct import *)left)->name,
		      ((const struct import *)right)->name);
}

static const struct btf_type *qualified(const struct btf *btf, unsigned id,
					bool *is_const, bool *is_rcu,
					bool *is_foreign)
{
	const struct btf_type *type = btf__type_by_id(btf, id);
	while (type && (btf_is_typedef(type) || btf_is_const(type) ||
		       btf_is_volatile(type) || btf_is_restrict(type) ||
		       btf_is_type_tag(type))) {
		if (btf_is_const(type)) *is_const = true;
		if (btf_is_type_tag(type)) {
			const char *tag = btf__name_by_offset(btf, type->name_off);
			if (!strcmp(tag, "rcu")) *is_rcu = true;
			else *is_foreign = true;
		}
		type = btf__type_by_id(btf, type->type);
	}
	return type;
}

static bool suffix(const char *name, const char *ending)
{
	size_t length = strlen(name), tail = strlen(ending);
	return length >= tail && !strcmp(name + length - tail, ending);
}

static bool sized_argument(const struct btf *btf,
			   const struct btf_type *proto, unsigned index)
{
	const struct btf_param *args = btf_params(proto);
	const struct btf_type *size;
	bool is_const = false, is_rcu = false, is_foreign = false;
	const char *name;
	int width;
	if (index + 1 >= btf_vlen(proto)) return false;
	name = btf__name_by_offset(btf, args[index + 1].name_off);
	if (!name || (!suffix(name, "__sz") && !suffix(name, "__szk")))
		return false;
	size = qualified(btf, args[index + 1].type, &is_const, &is_rcu,
			 &is_foreign);
	width = btf__resolve_size(btf, args[index + 1].type);
	return size && !is_foreign && !is_rcu &&
		(btf_is_int(size) || btf_is_enum(size) || btf_is_enum64(size)) &&
		width >= 1 && width <= 8;
}

static bool bounded_buffer(const struct btf *btf,
			   const struct btf_type *proto, unsigned index,
			   const struct btf_type *pointer,
			   const struct btf_type *pointee)
{
	const struct btf_param *args = btf_params(proto);
	const char *name = btf__name_by_offset(btf, args[index].name_off);
	if (!(btf_is_int(pointee) || btf_is_enum(pointee) ||
	      btf_is_void(pointee))) return false;
	/* One scalar pointee does not bound an array or string read. */
	if (sized_argument(btf, proto, index)) return true;
	return name && suffix(name, "__str") && btf_is_int(pointee) &&
		btf__resolve_size(btf, pointer->type) == 1;
}

static const char *classify(const struct btf *btf, const struct btf_type *proto,
			    bool pointer_tags_present, bool read_only_body,
			    const std::vector<argument_write> &writes,
			    unsigned *flags)
{
	const struct btf_type *result;
	bool is_const = false, is_rcu = false, is_foreign = false;
	int width;
	if (!proto || !btf_is_func_proto(proto)) return "invalid_proto";
	if (btf_vlen(proto) > 5) return "wide_abi";
	bool argument_writes = !writes.empty() && bounded_writes(btf, proto, writes);
	if (!writes.empty() && !argument_writes) return "unbounded_argument_write";
	if (argument_writes) *flags |= ARGUMENT_WRITES;
	/* BTF type ID zero is void, including a void function result. */
	result = proto->type ? qualified(btf, proto->type, &is_const,
					   &is_rcu, &is_foreign) : NULL;
	if (proto->type && (!result || is_foreign)) return "foreign_pointer";
	if (result && btf_is_ptr(result)) {
		if (!pointer_tags_present) return "missing_pointer_tags";
		const struct btf_type *pointee = qualified(btf, result->type,
					&is_const, &is_rcu, &is_foreign);
		if (!pointee || is_foreign) return "foreign_pointer";
		if (!is_rcu || !btf_is_struct(pointee))
			return "pointer_return_needs_lifetime";
		*flags |= RETURN_RCU; /* Emit KF_RET_NULL | KF_RCU_PROTECTED. */
	} else if (result && !(btf_is_int(result) ||
				      btf_is_enum(result) ||
				      btf_is_enum64(result)))
		return "unsupported_return";
	if (proto->type && !btf_is_ptr(result)) {
		width = btf__resolve_size(btf, proto->type);
		if (width < 1 || width > 8) return "unsupported_return";
	}
	const struct btf_param *args = btf_params(proto);
	for (unsigned i = 0; i < btf_vlen(proto); i++) {
		const struct btf_type *arg;
		is_const = is_rcu = is_foreign = false;
		arg = qualified(btf, args[i].type, &is_const, &is_rcu,
				&is_foreign);
		if (!arg || is_foreign) return "foreign_pointer";
		if (btf_is_ptr(arg)) {
			bool pointer_rcu = is_rcu;
			if (!pointer_tags_present) return "missing_pointer_tags";
			is_const = is_rcu = false;
			const struct btf_type *pointee = qualified(btf, arg->type,
						&is_const, &is_rcu, &is_foreign);
			pointer_rcu |= is_rcu;
			if (!pointee || is_foreign ||
			    (pointer_rcu && !btf_is_struct(pointee)))
				return "foreign_pointer";
			/* Read-only closures or bounded scalar argument stores are proven
			 * by LLVM. The latter also require trusted kernel arguments. */
			if (!is_const && !read_only_body && !argument_writes)
				return "mutable_pointer_needs_effect";
			if (btf_is_struct(pointee)) {
				if (pointer_rcu) *flags |= ARGUMENT_RCU;
			} else if (!bounded_buffer(btf, proto, i, arg, pointee)) {
				return "pointer_needs_size_or_type";
			}
		} else {
			if (is_rcu) return "foreign_pointer";
			width = btf__resolve_size(btf, args[i].type);
			if (!(btf_is_int(arg) || btf_is_enum(arg) ||
			      btf_is_enum64(arg)) || width < 1 || width > 8)
				return "unsupported_argument";
		}
	}
	/* A void result says nothing about effects. A zero-argument unlock,
	 * scheduler or IRQ operation would otherwise appear safe to expose as a
	 * plain kfunc, losing the stock verifier's pairing constraints. */
	return proto->type || read_only_body || argument_writes ? "eligible" :
		"void_return_needs_effect";
}

static bool scalar_storage(const struct btf *btf, unsigned id, unsigned offset, unsigned bytes)
{
	const struct btf_type *type = btf__type_by_id(btf, id);
	while (type && (btf_is_typedef(type) || btf_is_restrict(type)))
		type = btf__type_by_id(btf, type->type);
	if (!type) return false;
	if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) return true;
	if (btf_is_array(type)) {
		unsigned element = btf_array(type)->type;
		int size = btf__resolve_size(btf, element);
		if (size <= 0) return false;
		for (unsigned pos = offset; pos < offset + bytes;) {
			unsigned part = std::min(offset + bytes - pos,
				static_cast<unsigned>(size) - pos % size);
			if (!scalar_storage(btf, element, pos % size, part)) return false;
			pos += part;
		}
		return true;
	}
	if (!btf_is_struct(type) && !btf_is_union(type)) return false;
	for (unsigned i = 0; i < btf_vlen(type); ++i) {
		const struct btf_member &member = btf_members(type)[i];
		unsigned start = btf_member_bit_offset(type, i) / 8;
		int size = btf__resolve_size(btf, member.type);
		if (size <= 0) return false;
		unsigned low = std::max(offset, start);
		unsigned high = std::min(offset + bytes, start + size);
		if (low < high && !scalar_storage(btf, member.type, low - start, high - low))
			return false;
	}
	// Padding carries no reference; every overlapping field must be scalar.
	return true;
}

static bool bounded_writes(const struct btf *btf, const struct btf_type *proto,
                          const std::vector<argument_write> &writes)
{
	for (const auto &write : writes) {
		if (write.argument >= btf_vlen(proto) ||
		    (write.bytes != 1 && write.bytes != 2 && write.bytes != 4 && write.bytes != 8))
			return false;
		bool is_const = false, is_rcu = false, is_foreign = false;
		const struct btf_type *pointer = qualified(btf,
			btf_params(proto)[write.argument].type, &is_const, &is_rcu, &is_foreign);
		if (!pointer || !btf_is_ptr(pointer) || is_rcu || is_foreign) return false;
		is_const = false;
		const struct btf_type *pointee = qualified(btf, pointer->type,
			&is_const, &is_rcu, &is_foreign);
		if (!pointee || !btf_is_struct(pointee) || is_const || is_rcu || is_foreign)
			return false;
		int size = btf__resolve_size(btf, pointer->type);
		if (size <= 0 || write.offset >= static_cast<unsigned>(size) ||
		    write.bytes > static_cast<unsigned>(size) - write.offset) return false;
		if (!scalar_storage(btf, pointer->type, write.offset, write.bytes)) return false;
	}
	return true;
}

static int by_priority(const void *left, const void *right)
{
	const struct import *a = static_cast<const struct import *>(left);
	const struct import *b = static_cast<const struct import *>(right);
	if (a->admitted_roots != b->admitted_roots)
		return a->admitted_roots < b->admitted_roots ? 1 : -1;
	if (a->denied_roots != b->denied_roots)
		return a->denied_roots < b->denied_roots ? 1 : -1;
	if (a->sites != b->sites) return a->sites < b->sites ? 1 : -1;
	return strcmp(a->name, b->name);
}

static int identifier(const char *name)
{
	if (!name[0] || !(isalpha((unsigned char)name[0]) || name[0] == '_'))
		return 0;
	for (const unsigned char *p = (const unsigned char *)name + 1; *p; p++)
		if (!(isalnum(*p) || *p == '_')) return 0;
	return 1;
}

struct context_effect {
	std::string name;
	std::string argument;
	const struct btf_type *pointee;
};

static bool context_pointer(const struct btf *btf, const struct btf_type *function,
			    const std::string &argument, context_effect *effect,
			    bool require_name = true)
{
	const struct btf_type *proto = btf__type_by_id(btf, function->type);
	bool is_const = false, is_rcu = false, is_foreign = false;
	if (!proto || !btf_is_func_proto(proto) || proto->type ||
	    btf_vlen(proto) != 1 ||
	    (require_name &&
	     argument != btf__name_by_offset(btf, btf_params(proto)[0].name_off)))
		return false;
	const struct btf_type *pointer = qualified(btf, btf_params(proto)[0].type,
						 &is_const, &is_rcu, &is_foreign);
	if (!pointer || !btf_is_ptr(pointer) || is_const || is_rcu || is_foreign)
		return false;
	const struct btf_type *pointee = qualified(btf, pointer->type, &is_const,
						 &is_rcu, &is_foreign);
	if (!pointee || !btf_is_struct(pointee) || !pointee->size ||
	    is_const || is_rcu || is_foreign ||
	    !identifier(btf__name_by_offset(btf, pointee->name_off)))
		return false;
	effect->pointee = pointee;
	return true;
}

/* The source header's context attributes are attached to BTF FUNC records.
 * A void acquire gets a typed return token; KF_ACQUIRE/KF_RELEASE then make
 * the stock verifier enforce release on every path after call-site lowering.
 */
static int emit_context_pairs(const char *image, const char *bindings_path,
			      const char *definitions_path, const char *ids_path,
			      const char *report_path, const char *effect_image)
{
	std::ifstream bindings(bindings_path);
	std::string line;
	std::set<std::string> imported;
	if (!bindings || !std::getline(bindings, line) ||
	    (line != "id\tcallee\tbinding" &&
	     line != "id\tcallee\tbinding\tnative_address")) return 1;
	while (std::getline(bindings, line)) {
		size_t first = line.find('\t'), second = line.find('\t', first + 1);
		if (first == std::string::npos || second == std::string::npos) return 1;
		size_t third = line.find('\t', second + 1);
		if (line.substr(second + 1, third - second - 1) == "native_candidate")
			imported.insert(line.substr(first + 1, second - first - 1));
	}
	if (bindings.bad()) return 1;
	struct btf *btf = btf__parse_elf(image, NULL);
	if (libbpf_get_error(btf)) return 1;
	struct btf *effects = effect_image ? btf__parse_elf(effect_image, NULL) : btf;
	if (libbpf_get_error(effects)) return 1;
	std::map<std::string, std::vector<const struct btf_type *>> runtime_functions;
	for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
		const struct btf_type *function = btf__type_by_id(btf, id);
		if (function && btf_is_func(function))
			runtime_functions[btf__name_by_offset(btf, function->name_off)].push_back(function);
	}
	/* pahole can select an untagged declaration for an instrumented image.
	 * Its native prototype must still match the tagged source image. */
	std::unique_ptr<e2::BtfModel> source_model, runtime_model;
	if (effect_image) {
		source_model = std::make_unique<e2::BtfModel>(effect_image);
		runtime_model = std::make_unique<e2::BtfModel>(image);
	}
	std::map<std::string, context_effect> acquires, releases;
	for (unsigned id = 1; id < btf__type_cnt(effects); ++id) {
		const struct btf_type *tag = btf__type_by_id(effects, id);
		if (!tag || !btf_is_decl_tag(tag) ||
		    btf_decl_tag(tag)->component_idx != -1) continue;
		const char *spelling = btf__name_by_offset(effects, tag->name_off);
		const char *role = NULL;
		if (!strncmp(spelling, "context_acquire:", 16))
			role = "context_acquire:";
		else if (!strncmp(spelling, "context_release:", 16))
			role = "context_release:";
		if (!role) continue;
		const struct btf_type *function = btf__type_by_id(effects, tag->type);
		if (!function || !btf_is_func(function)) continue;
		const char *name = btf__name_by_offset(effects, function->name_off);
		if (!identifier(name) || !imported.count(name)) continue;
		context_effect effect = {name, spelling + strlen(role), NULL};
		if (!context_pointer(effects, function, effect.argument, &effect)) continue;
		auto runtime = runtime_functions.find(name);
		if (runtime == runtime_functions.end() || runtime->second.size() != 1) continue;
		const struct btf_type *runtime_function = runtime->second.front();
		context_effect runtime_effect = {name, effect.argument, NULL};
		if (!context_pointer(btf, runtime_function, effect.argument,
				     &runtime_effect, false) ||
		    (effect_image && source_model->shape(function->type) !=
				    runtime_model->shape(runtime_function->type))) continue;
		effect.pointee = runtime_effect.pointee;
		(role[8] == 'a' ? acquires : releases)[name] = effect;
	}
	std::ofstream definitions(definitions_path), ids(ids_path), report(report_path);
	if (!definitions || !ids || !report) return 1;
	report << "acquire\trelease\tpointer_type\n";
	unsigned emitted = 0;
	for (const auto &[name, acquire] : acquires) {
		size_t marker = name.rfind("lock");
		if (marker == std::string::npos) continue;
		std::string release_name = name.substr(0, marker) + "unlock" +
					   name.substr(marker + 4);
		auto found = releases.find(release_name);
		if (found == releases.end() ||
		    found->second.pointee != acquire.pointee ||
		    found->second.argument != acquire.argument) continue;
		const char *type = btf__name_by_offset(btf, acquire.pointee->name_off);
		/* This tracing hook cannot call a potentially sleeping lock. The
		 * pinned kernel's raw spinlock type has non-sleeping operations;
		 * other annotated context types need a separate sleepability proof. */
		if (strcmp(type, "raw_spinlock")) continue;
		if (effect_image) {
			auto source_layout = source_model->layouts.find(type);
			auto runtime_layout = runtime_model->layouts.find(type);
			if (source_layout == source_model->layouts.end() ||
			    runtime_layout == runtime_model->layouts.end() ||
			    source_layout->second.size() != 1 ||
			    runtime_layout->second.size() != 1 ||
			    source_layout->second.front().version !=
			    runtime_layout->second.front().version) continue;
		}
		std::string getter = "bpf_ebpfos_import_acquire_" + name;
		std::string putter = "bpf_ebpfos_import_release_" + release_name;
		/* The generated TU declares both native functions again. Carry the
		 * source BTF effect tags onto those declarations so pahole cannot
		 * choose an untagged declaration for the final FUNC record. */
		definitions << "extern void " << name << "(struct " << type
			    << " *) __attribute__((btf_decl_tag(\"context_acquire:"
			    << acquire.argument << "\")));\n"
			    << "extern void " << release_name << "(struct " << type
			    << " *) __attribute__((btf_decl_tag(\"context_release:"
			    << found->second.argument << "\")));\n"
			    << "__bpf_kfunc struct " << type << " *" << getter
			    << "(struct " << type << " *object)\n{\n\t" << name
			    << "(object);\n\treturn object;\n}\n"
			    << "__bpf_kfunc void " << putter << "(struct " << type
			    << " *object)\n{\n\t" << release_name << "(object);\n}\n";
		ids << "BTF_ID_FLAGS(func, " << getter << ", KF_ACQUIRE)\n"
		    << "BTF_ID_FLAGS(func, " << putter << ", KF_RELEASE)\n";
		report << name << '\t' << release_name << "\tstruct " << type << "\n";
		++emitted;
	}
	fprintf(stderr, "btf_context_pairs=%u\n", emitted);
	if (effect_image) btf__free(effects);
	btf__free(btf);
	return definitions && ids && report ? 0 : 1;
}

static std::vector<std::string> cells(const std::string &line)
{
	std::vector<std::string> result;
	size_t start = 0, end;
	do {
		end = line.find('\t', start);
		result.push_back(line.substr(start, end - start));
		start = end == std::string::npos ? end : end + 1;
	} while (end != std::string::npos);
	return result;
}

static size_t column(const std::vector<std::string> &header, const char *name)
{
	auto found = std::find(header.begin(), header.end(), name);
	if (found == header.end()) {
		fprintf(stderr, "missing table column %s\n", name);
		exit(1);
	}
	return found - header.begin();
}

static bool number(const std::string &value, unsigned *result)
{
	char *end;
	unsigned long parsed = strtoul(value.c_str(), &end, 10);
	if (value.empty() || *end || parsed > UINT_MAX) return false;
	*result = parsed;
	return true;
}

static bool contains_id(const std::string &list, unsigned id)
{
	std::string target = std::to_string(id);
	size_t start = 0, end;
	do {
		end = list.find(',', start);
		if (list.substr(start, end - start) == target) return true;
		start = end == std::string::npos ? end : end + 1;
	} while (end != std::string::npos);
	return false;
}

static int emit_fields(const struct btf *btf, const char *image_path, const char *functions_path,
		       const char *ownership_path, const char *output_path,
		       const char *program_type, const char *load_dir)
{
	e2::BtfModel model(image_path, e2::elfPointerSize(image_path));
	std::map<std::string, std::set<std::string>> versions;
	for (const auto &[name, layouts] : model.layouts)
		for (const auto &layout : layouts) versions[name].insert(layout.version);
	std::filesystem::path directory;
	if (load_dir) {
		directory = load_dir;
		std::error_code error;
		bool exists = std::filesystem::exists(directory, error);
		bool ready = !error &&
			(exists ? std::filesystem::is_directory(directory, error) &&
				  std::filesystem::is_empty(directory, error) :
				  std::filesystem::create_directories(directory, error));
		if (!ready || error) {
			fprintf(stderr, "field declaration directory must be empty: %s\n",
				load_dir);
			return 1;
		}
	}
	std::ifstream functions(functions_path), ownership(ownership_path);
	std::ofstream output(output_path);
	std::string line;
	if (!functions || !ownership || !output ||
	    !std::getline(functions, line)) return 1;
	auto header = cells(line);
	size_t fid = column(header, "id"), fname = column(header, "function");
	size_t source = column(header, "source"), unit = column(header, "unit");
	std::map<std::pair<std::string, std::string>, std::vector<unsigned>> writers;
	while (std::getline(functions, line)) {
		auto row = cells(line);
		unsigned id;
		if (row.size() != header.size() || !number(row[fid], &id)) return 1;
		if (row[unit].empty()) continue;
		std::string path = row[source];
		if (path.compare(0, 11, "kernel-src/") == 0) path.erase(0, 11);
		writers[{row[fname], path}].push_back(id);
	}
	std::map<std::string, std::vector<unsigned>> structures;
	for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (type && btf_is_struct(type))
			structures[btf__name_by_offset(btf, type->name_off)].push_back(id);
	}
	if (!std::getline(ownership, line)) return 1;
	header = cells(line);
	auto object_type = column(header, "object_type");
	auto version = column(header, "type_version");
	auto field = column(header, "field");
	auto owner = column(header, "owning_component");
	auto status = column(header, "status");
	auto candidate = column(header, "candidate_component");
	auto bit_offset = column(header, "bits_offset");
	auto bitfield_size = column(header, "bitfield_size");
	auto type_ids = column(header, "btf_type_ids");
	auto functions_column = column(header, "writer_functions");
	auto sources_column = column(header, "writer_sources");
	using Field = std::tuple<unsigned, std::string, std::string, std::string,
				 unsigned, std::string, std::string, unsigned, unsigned,
				 std::string>;
	std::set<Field> rows;
	std::map<unsigned, std::set<std::string>> program_owners;
	while (std::getline(ownership, line)) {
		auto row = cells(line);
		unsigned bits;
		if (row.size() != header.size()) return 1;
		if ((row[status] != "single_source_candidate" &&
		     row[status] != "owned") || row[owner].empty() ||
		    versions[row[object_type]] != std::set<std::string>{row[version]} ||
		    row[owner] != row[candidate] ||
		    row[owner] != "struct:" + row[object_type] ||
		    row[sources_column].find(',') != std::string::npos ||
		    row[bitfield_size] != "0" ||
		    !number(row[bit_offset], &bits) || bits % 8) continue;
		std::vector<std::pair<unsigned, unsigned>> matches;
		for (unsigned id : structures[row[object_type]]) {
			const struct btf_type *type = btf__type_by_id(btf, id);
			for (unsigned i = 0; i < btf_vlen(type); ++i) {
				const struct btf_member &member = btf_members(type)[i];
				if (row[field] != btf__name_by_offset(btf, member.name_off) ||
				    btf_member_bit_offset(type, i) != bits ||
				    btf_member_bitfield_size(type, i) ||
				    !contains_id(row[type_ids], member.type)) continue;
				bool is_const = false, is_rcu = false, is_foreign = false;
				const struct btf_type *member_type = qualified(
					btf, member.type, &is_const, &is_rcu, &is_foreign);
				int size = btf__resolve_size(btf, member.type);
				if (!member_type || is_foreign ||
				    !(btf_is_int(member_type) || btf_is_enum(member_type) ||
				      btf_is_enum64(member_type)) ||
				    (size != 1 && size != 2 && size != 4 && size != 8) ||
				    bits / 8 + size > type->size) continue;
				matches.emplace_back(id, size);
			}
		}
		if (matches.empty()) continue;
		size_t start = 0, end;
		do {
			end = row[functions_column].find(',', start);
			std::string name = row[functions_column].substr(start, end - start);
			for (unsigned id : writers[{name, row[sources_column]}]) {
				for (const auto &[btf_id, size] : matches)
					rows.emplace(id, name, program_type, row[owner],
						btf_id, row[version], row[field],
						bits / 8, size, row[status]);
				program_owners[id].insert(row[owner]);
			}
			start = end == std::string::npos ? end : end + 1;
		} while (end != std::string::npos);
	}
	output << "id\tfunction\tprogram_type\tcomponent\ttype_btf_id\t"
		  "type_version\tfield\toffset\tsize\townership_status\n";
	size_t emitted = 0;
	std::map<unsigned, std::set<std::tuple<unsigned, unsigned, unsigned>>> grants;
	for (const auto &[id, name, type, component, btf_id, hash, member, off, size,
		       ownership_status] : rows) {
		if (program_owners[id].size() != 1) continue;
		output << id << '\t' << name << '\t' << type << '\t' << component
		       << '\t' << btf_id << '\t' << hash << '\t' << member << '\t'
		       << off << '\t' << size << '\t' << ownership_status << '\n';
		if (ownership_status == "owned") grants[id].emplace(btf_id, off, size);
		++emitted;
	}
	if (load_dir) {
		std::ofstream index(directory / "programs.tsv");
		if (!index) return 1;
		index << "id\tdeclarations\n";
		for (const auto &[id, fields] : grants) {
			auto name = std::to_string(id) + ".tsv";
			auto path = directory / name;
			std::ofstream file(path);
			if (!file) return 1;
			for (const auto &[btf_id, off, size] : fields)
				file << btf_id << '\t' << off << '\t' << size << '\n';
			if (!file) return 1;
			index << id << '\t' << name << '\n';
		}
		if (!index) return 1;
	}
	fprintf(stderr, "field_candidates=%zu multiple_owner_programs=%zu\n",
		emitted, std::count_if(program_owners.begin(), program_owners.end(),
			[](const auto &entry) { return entry.second.size() != 1; }));
	return output ? 0 : 1;
}

static std::set<std::string> source_bodies(const char *functions_path)
{
	std::ifstream functions(functions_path);
	std::string line;
	if (!functions || !std::getline(functions, line)) {
		fprintf(stderr, "cannot read split function table\n");
		exit(1);
	}
	auto header = cells(line);
	size_t name = column(header, "function");
	std::set<std::string> bodies;
	while (std::getline(functions, line)) {
		auto row = cells(line);
		if (row.size() != header.size()) {
			fprintf(stderr, "malformed split function table\n");
			exit(1);
		}
		bodies.insert(row[name]);
	}
	return bodies;
}

static std::set<std::string> non_sleeping_bodies(const char *path)
{
	std::ifstream input(path);
	std::set<std::string> names;
	std::string name;
	if (!input) {
		fprintf(stderr, "cannot read matching-image non-sleeping functions\n");
		exit(1);
	}
	while (std::getline(input, name)) {
		if (!identifier(name.c_str())) {
			fprintf(stderr, "invalid non-sleeping function name\n");
			exit(1);
		}
		names.insert(name);
	}
	return names;
}

static std::map<std::string, std::vector<argument_write>> argument_write_bodies(const char *path)
{
	std::ifstream input(path);
	std::map<std::string, std::vector<argument_write>> writes;
	std::string line;
	if (!input || !std::getline(input, line) ||
	    line != "symbol\targument\toffset\tbytes") {
		fprintf(stderr, "cannot read matching-image argument effects\n"); exit(1);
	}
	while (std::getline(input, line)) {
		auto row = cells(line);
		argument_write write;
		if (row.size() != 4 || !identifier(row[0].c_str()) ||
		    !number(row[1], &write.argument) || !number(row[2], &write.offset) ||
		    !number(row[3], &write.bytes)) {
			fprintf(stderr, "invalid argument effect row\n"); exit(1);
		}
		writes[row[0]].push_back(write);
	}
	return writes;
}

static int emit_provider_targets(const char *coverage_path,
				 const char *bindings_path, const char *functions_path,
				 const char *output_path)
{
	std::ifstream coverage(coverage_path), bindings(bindings_path);
	std::ofstream output(output_path);
	std::string line;
	if (!coverage || !bindings || !output || !std::getline(coverage, line))
		return 1;
	auto header = cells(line);
	auto name = column(header, "function");
	auto verified_column = std::find(header.begin(), header.end(), "verified");
	auto accepted_column = std::find(header.begin(), header.end(), "accepted");
	if (verified_column == header.end() && accepted_column == header.end()) {
		fprintf(stderr, "provider coverage lacks guest verdict\n");
		return 1;
	}
	size_t verdict = (verified_column != header.end() ? verified_column :
			  accepted_column) - header.begin();
	bool accepted = verified_column == header.end();
	auto compiled_column = std::find(header.begin(), header.end(), "bpf_codegen");
	size_t compiled = compiled_column - header.begin();
	std::set<std::string> providers;
	while (std::getline(coverage, line)) {
		auto row = cells(line);
		if (row.size() != header.size()) return 1;
		/* A successful guest load already proves an object was built. */
		if (row[verdict] == (accepted ? "1" : "pass") &&
		    (compiled == header.size() || row[compiled] == "pass"))
			providers.insert(row[name]);
	}
	std::set<unsigned> viable_roots;
	if (functions_path) {
		std::ifstream functions(functions_path);
		if (!functions || !std::getline(functions, line)) return 1;
		header = cells(line);
		auto id = column(header, "id"), unit = column(header, "unit");
		while (std::getline(functions, line)) {
			auto row = cells(line);
			unsigned root;
			if (row.size() != header.size() || !number(row[id], &root))
				return 1;
			if (!row[unit].empty()) viable_roots.insert(root);
		}
		if (functions.bad()) return 1;
	}
	if (!std::getline(bindings, line)) return 1;
	header = cells(line);
	auto id = column(header, "id");
	auto callee = column(header, "callee");
	auto binding = column(header, "binding");
	std::set<std::pair<unsigned, std::string>> targets;
	while (std::getline(bindings, line)) {
		auto row = cells(line);
		unsigned root;
		if (row.size() != header.size() || !number(row[id], &root)) return 1;
		if (!providers.count(row[callee]) ||
		    (functions_path && !viable_roots.count(root))) continue;
		if (row[binding] == "native_candidate" ||
		    row[binding] == "compiled_missing_btf" ||
		    row[binding] == "compiled_denied_kfunc" ||
		    row[binding] == "compiled_abi_fallback")
			targets.emplace(root, row[callee]);
	}
	output << "id\tcallee\n";
	for (const auto &[root, callee_name] : targets)
		output << root << '\t' << callee_name << '\n';
	fprintf(stderr, "verified_providers=%zu provider_target_edges=%zu\n",
		providers.size(), targets.size());
	return !coverage.bad() && !bindings.bad() && output ? 0 : 1;
}

static int emit_btf_functions(const char *image, const char *path)
{
	struct btf *btf = btf__parse_elf(image, NULL);
	if (libbpf_get_error(btf)) return 1;
	std::ofstream output(path);
	if (!output) return 1;
	for (unsigned id = 1; id < btf__type_cnt(btf); ++id) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		if (type && btf_is_func(type))
			output << btf__name_by_offset(btf, type->name_off) << '\n';
	}
	btf__free(btf);
	return output ? 0 : 1;
}

int main(int argc, char **argv)
{
	if ((argc == 7 || (argc == 9 && !strcmp(argv[7], "--effect-btf"))) &&
	    !strcmp(argv[1], "--context-pairs"))
		return emit_context_pairs(argv[2], argv[3], argv[4], argv[5], argv[6],
					  argc == 9 ? argv[8] : NULL);
	if (argc == 4 && !strcmp(argv[1], "--btf-functions"))
		return emit_btf_functions(argv[2], argv[3]);
	if ((argc == 5 || argc == 6) && !strcmp(argv[1], "--provider-targets"))
		return emit_provider_targets(argv[2], argv[3],
					     argc == 6 ? argv[4] : NULL,
					     argv[argc - 1]);
	if (argc == 8 && !strcmp(argv[1], "--field-declarations")) {
		if (strcmp(argv[7], "SYSCALL") &&
		    strcmp(argv[7], "RAW_TRACEPOINT") &&
		    strcmp(argv[7], "TRACING")) return 2;
		struct btf *field_btf = btf__parse_elf(argv[2], NULL);
		if (libbpf_get_error(field_btf)) return 1;
		int result = emit_fields(field_btf, argv[2], argv[3], argv[4],
					 argv[5], argv[7], argv[6]);
		btf__free(field_btf);
		return result;
	}
	struct import *imports = NULL;
	size_t count = 0, capacity = 0, admitted = 0;
	bool pointer_tags_present = false;
	struct btf *btf;
	FILE *manifest, *output, *report;
	char *line = NULL;
	size_t line_size = 0;
	char *end;
	unsigned long max_entries;
	const char *priority_path = NULL, *functions_path = NULL;
	const char *ownership_path = NULL, *fields_path = NULL;
	const char *field_load_dir = NULL;
	const char *fallback_path = NULL;
	const char *non_sleeping_path = NULL;
	const char *argument_writes_path = NULL;
	const char *program_type = "SYSCALL";
	if (argc < 6) {
		fprintf(stderr, "usage: %s vmlinux bindings.tsv output.inc report.tsv max_entries [priority.tsv] [--functions functions.tsv --ownership field-ownership.tsv --fields-out fields.tsv --field-load-dir DIR --fallback-targets targets.tsv --non-sleeping-functions names.txt --argument-writes writes.tsv --program-type SYSCALL|RAW_TRACEPOINT|TRACING]\n", argv[0]);
		fprintf(stderr, "       %s --field-declarations vmlinux functions.tsv ownership.tsv fields.tsv load-dir SYSCALL|RAW_TRACEPOINT|TRACING\n", argv[0]);
		return 2;
	}
	int option = 6;
	if (option < argc && strncmp(argv[option], "--", 2))
		priority_path = argv[option++];
	for (; option < argc; option += 2) {
		if (option + 1 == argc) return 2;
		if (!strcmp(argv[option], "--functions")) functions_path = argv[option + 1];
		else if (!strcmp(argv[option], "--ownership")) ownership_path = argv[option + 1];
		else if (!strcmp(argv[option], "--fields-out")) fields_path = argv[option + 1];
		else if (!strcmp(argv[option], "--field-load-dir")) field_load_dir = argv[option + 1];
		else if (!strcmp(argv[option], "--fallback-targets")) fallback_path = argv[option + 1];
		else if (!strcmp(argv[option], "--non-sleeping-functions")) non_sleeping_path = argv[option + 1];
		else if (!strcmp(argv[option], "--argument-writes")) argument_writes_path = argv[option + 1];
		else if (!strcmp(argv[option], "--program-type")) program_type = argv[option + 1];
		else return 2;
	}
	if ((!!ownership_path != !!fields_path) ||
	    (field_load_dir && !fields_path) ||
	    ((ownership_path || fallback_path) && !functions_path) ||
	    (strcmp(program_type, "SYSCALL") &&
	     strcmp(program_type, "RAW_TRACEPOINT") &&
	     strcmp(program_type, "TRACING"))) return 2;
	std::set<std::string> non_sleeping = non_sleeping_path ?
		non_sleeping_bodies(non_sleeping_path) : std::set<std::string>{};
	auto argument_writes = argument_writes_path ? argument_write_bodies(argument_writes_path) :
		std::map<std::string, std::vector<argument_write>>{};
	max_entries = strtoul(argv[5], &end, 10);
	if (!*argv[5] || *end || !max_entries || max_entries > 256) return 2;
	btf = btf__parse_elf(argv[1], NULL);
	if (libbpf_get_error(btf)) return 1;
	manifest = fopen(argv[2], "r");
	output = fopen(argv[3], "w");
	report = fopen(argv[4], "w");
	if (!manifest || !output || !report || getline(&line, &line_size, manifest) < 0)
		return 1;
	std::vector<std::pair<unsigned, std::string>> binding_sites;
	while (getline(&line, &line_size, manifest) >= 0) {
		char *save = NULL, *name, *binding;
		char *unit = strtok_r(line, "\t", &save);
		name = strtok_r(NULL, "\t", &save);
		binding = strtok_r(NULL, "\t\r\n", &save);
		if (!name || !binding || strcmp(binding, "native_candidate") ||
		    !identifier(name)) continue;
		unsigned id;
		if (!unit || !number(unit, &id)) return 1;
		binding_sites.emplace_back(id, name);
		if (count == capacity) {
			capacity = capacity ? capacity * 2 : 128;
			imports = static_cast<struct import *>(realloc(imports, capacity * sizeof(*imports)));
			if (!imports) return 1;
		}
		imports[count++] = { .name = strdup(name), .sites = 1,
				     .btf_id = 0, .btf_matches = 0,
				     .admitted_roots = 0, .denied_roots = 0,
				     .status = NULL, .flags = 0 };
	}
	qsort(imports, count, sizeof(*imports), by_name);
	size_t unique = 0;
	for (size_t i = 0; i < count; i++) {
		if (unique && !strcmp(imports[unique - 1].name, imports[i].name)) {
			imports[unique - 1].sites++;
			free(imports[i].name);
		} else {
			imports[unique++] = imports[i];
		}
	}
	if (priority_path) {
		FILE *priority = fopen(priority_path, "r");
		if (!priority || getline(&line, &line_size, priority) < 0)
			return 1;
		while (getline(&line, &line_size, priority) >= 0) {
			char *save = NULL, *name = strtok_r(line, "\t", &save);
			char *admitted = strtok_r(NULL, "\t", &save);
			char *denied = strtok_r(NULL, "\t\r\n", &save);
			struct import key, *match;
			if (!name || !admitted || !denied) return 1;
			key.name = name;
			match = static_cast<struct import *>(bsearch(&key, imports, unique,
								 sizeof(*imports), by_name));
			if (!match) continue;
			match->admitted_roots = strtoul(admitted, NULL, 10);
			match->denied_roots = strtoul(denied, NULL, 10);
		}
		fclose(priority);
	}
	for (unsigned id = 1; id < btf__type_cnt(btf); id++) {
		const struct btf_type *type = btf__type_by_id(btf, id);
		struct import key, *match;
		if (type && btf_is_type_tag(type)) pointer_tags_present = true;
		if (!type || !btf_is_func(type)) continue;
		key.name = (char *)btf__name_by_offset(btf, type->name_off);
		match = static_cast<struct import *>(bsearch(&key, imports, unique,
							 sizeof(*imports), by_name));
		if (match) { match->btf_id = id; match->btf_matches++; }
	}
	/* Select by observed cut sites within the kernel's existing per-hook
	 * capacity; a single set does not increase that capacity. */
	std::map<std::string, bool> registered;
	for (size_t i = 0; i < unique; i++) {
		const struct btf_type *function = btf__type_by_id(btf, imports[i].btf_id);
		const struct btf_type *proto = function ? btf__type_by_id(btf, function->type) : NULL;
		imports[i].status = imports[i].btf_matches == 1 ?
			classify(btf, proto, pointer_tags_present,
				 non_sleeping.count(imports[i].name),
				 argument_writes[imports[i].name],
				 &imports[i].flags) : "ambiguous_or_missing_btf";
	}
	qsort(imports, unique, sizeof(*imports), by_priority);
	fprintf(report, "symbol\tsites\tbtf_id\tstatus\tflags\tadmitted_roots\tdenied_roots\n");
	fprintf(output, "/* Generated from exact-image cut bindings and BTF. */\n");
	for (size_t i = 0; i < unique; i++) {
		const char *status = imports[i].status;
		if (!strcmp(status, "eligible") &&
		    strcmp(program_type, "SYSCALL") &&
		    (strcmp(program_type, "TRACING") ||
		     (!non_sleeping.count(imports[i].name) &&
		      !(imports[i].flags & ARGUMENT_WRITES))))
			status = "program_type_not_registered";
		else if (!strcmp(status, "eligible") && admitted == max_entries)
			status = "deferred_capacity";
		fprintf(report, "%s\t%u\t%u\t%s\t%u\t%u\t%u\n", imports[i].name,
			imports[i].sites, imports[i].btf_id, status, imports[i].flags,
			imports[i].admitted_roots, imports[i].denied_roots);
		if (strcmp(status, "eligible")) continue;
		registered[imports[i].name] = true;
		fprintf(output, "BTF_ID_FLAGS(func, %s, %s%s%s)\n",
			imports[i].name,
			!strcmp(program_type, "SYSCALL") ? "KF_SLEEPABLE" : "0",
			imports[i].flags & RETURN_RCU ?
			" | KF_RET_NULL | KF_RCU_PROTECTED" : "",
			imports[i].flags & ARGUMENT_RCU ? " | KF_RCU" : "");
		admitted++;
	}
	fprintf(stderr, "imports=%zu registered_typed=%zu\n",
		unique, admitted);
	if (fallback_path) {
		std::ofstream fallback(fallback_path);
		if (!fallback) return 1;
		auto bodies = source_bodies(functions_path);
		std::set<std::pair<unsigned, std::string>> targets;
		for (const auto &[id, name] : binding_sites)
			if (bodies.count(name) && !registered.count(name))
				targets.emplace(id, name);
		fallback << "id\tcallee\n";
		for (const auto &[id, name] : targets)
			fallback << id << '\t' << name << '\n';
		if (!fallback) return 1;
		fprintf(stderr, "source_fallback_edges=%zu\n", targets.size());
	}
	for (size_t i = 0; i < unique; i++) free(imports[i].name);
	if (ownership_path && emit_fields(btf, argv[1], functions_path, ownership_path,
					fields_path, program_type, field_load_dir)) return 1;
	free(imports); free(line); btf__free(btf);
	fclose(manifest); fclose(output); fclose(report);
	return 0;
}
