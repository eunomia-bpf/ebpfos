/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_JSON_H
#define EBPFOS_JSON_H

#include <stddef.h>
#include <stdint.h>

enum ebpfos_json_type {
	EBPFOS_JSON_UNDEFINED,
	EBPFOS_JSON_OBJECT,
	EBPFOS_JSON_ARRAY,
	EBPFOS_JSON_STRING,
	EBPFOS_JSON_PRIMITIVE,
};

struct ebpfos_json_token {
	enum ebpfos_json_type type;
	int start;
	int end;
	int parent;
};

struct ebpfos_json {
	const char *text;
	size_t size;
	struct ebpfos_json_token *tokens;
	size_t token_count;
};

int ebpfos_json_parse(struct ebpfos_json *json, const char *text, size_t size,
		      struct ebpfos_json_token *tokens, size_t capacity);
int ebpfos_json_object_get(const struct ebpfos_json *json, int object,
			   const char *key);
size_t ebpfos_json_object_size(const struct ebpfos_json *json, int object);
int ebpfos_json_array_get(const struct ebpfos_json *json, int array,
			  size_t index);
size_t ebpfos_json_array_size(const struct ebpfos_json *json, int array);
int ebpfos_json_string(const struct ebpfos_json *json, int token,
		       char *output, size_t capacity);
int ebpfos_json_string_equal(const struct ebpfos_json *json, int token,
			     const char *value);
int ebpfos_json_bool(const struct ebpfos_json *json, int token, int *value);
int ebpfos_json_u64(const struct ebpfos_json *json, int token, uint64_t *value);
int ebpfos_json_is_null(const struct ebpfos_json *json, int token);

#endif
