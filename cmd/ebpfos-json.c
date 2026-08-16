// SPDX-License-Identifier: MIT
#include "ebpfos-json.h"

#include <errno.h>
#include <limits.h>
#include <string.h>

static int allocate_token(struct ebpfos_json *json, size_t capacity,
			  enum ebpfos_json_type type, int start, int parent)
{
	struct ebpfos_json_token *token;

	if (json->token_count >= capacity)
		return -1;
	token = &json->tokens[json->token_count++];
	token->type = type;
	token->start = start;
	token->end = -1;
	token->parent = parent;
	return (int)(json->token_count - 1U);
}

struct json_parser {
	struct ebpfos_json *json;
	size_t capacity;
	size_t position;
	unsigned int depth;
};

static void skip_space(struct json_parser *parser)
{
	while (parser->position < parser->json->size &&
	       strchr(" \t\r\n", parser->json->text[parser->position]))
		parser->position++;
}

static int parse_string(struct json_parser *parser, int parent)
{
	struct ebpfos_json *json = parser->json;
	size_t cursor = parser->position + 1U;
	int token = allocate_token(json, parser->capacity, EBPFOS_JSON_STRING,
				   (int)cursor, parent);

	if (token < 0)
		return -1;
	for (; cursor < json->size; cursor++) {
		unsigned char byte = (unsigned char)json->text[cursor];

		if (byte == '"') {
			json->tokens[token].end = (int)cursor;
			parser->position = cursor + 1U;
			return token;
		}
		if (byte < 0x20U)
			return -1;
		if (byte != '\\')
			continue;
		cursor++;
		if (cursor >= json->size ||
		    !strchr("\"\\/bfnrtu", json->text[cursor]))
			return -1;
		if (json->text[cursor] == 'u') {
			unsigned int index;

			for (index = 0; index < 4; index++) {
				char digit;

				cursor++;
				if (cursor >= json->size)
					return -1;
				digit = json->text[cursor];
				if (!((digit >= '0' && digit <= '9') ||
				      (digit >= 'a' && digit <= 'f') ||
				      (digit >= 'A' && digit <= 'F')))
					return -1;
			}
		}
	}
	return -1;
}

static int primitive_delimiter(char byte)
{
	return byte == ' ' || byte == '\t' || byte == '\r' || byte == '\n' ||
	       byte == ',' || byte == ']' || byte == '}';
}

static int valid_json_number(const char *text, size_t length)
{
	size_t cursor = 0;

	if (cursor < length && text[cursor] == '-')
		cursor++;
	if (cursor >= length)
		return 0;
	if (text[cursor] == '0') {
		cursor++;
	} else {
		if (text[cursor] < '1' || text[cursor] > '9')
			return 0;
		while (cursor < length && text[cursor] >= '0' && text[cursor] <= '9')
			cursor++;
	}
	if (cursor < length && text[cursor] == '.') {
		cursor++;
		if (cursor >= length || text[cursor] < '0' || text[cursor] > '9')
			return 0;
		while (cursor < length && text[cursor] >= '0' && text[cursor] <= '9')
			cursor++;
	}
	if (cursor < length && (text[cursor] == 'e' || text[cursor] == 'E')) {
		cursor++;
		if (cursor < length && (text[cursor] == '+' || text[cursor] == '-'))
			cursor++;
		if (cursor >= length || text[cursor] < '0' || text[cursor] > '9')
			return 0;
		while (cursor < length && text[cursor] >= '0' && text[cursor] <= '9')
			cursor++;
	}
	return cursor == length;
}

static int parse_primitive(struct json_parser *parser, int parent)
{
	struct ebpfos_json *json = parser->json;
	size_t cursor = parser->position;
	size_t start = cursor;
	int literal;
	int token;

	while (cursor < json->size && !primitive_delimiter(json->text[cursor])) {
		unsigned char byte = (unsigned char)json->text[cursor];

		if (byte < 0x20U || byte == ':' || byte == '"' || byte == '\\' ||
		    byte == '[' || byte == '{')
			return -1;
		cursor++;
	}
	literal = (cursor - start == 4U &&
		   !memcmp(json->text + start, "true", 4)) ||
		  (cursor - start == 5U &&
		   !memcmp(json->text + start, "false", 5)) ||
		  (cursor - start == 4U &&
		   !memcmp(json->text + start, "null", 4));
	if (cursor == start ||
	    (!literal && !valid_json_number(json->text + start, cursor - start)))
		return -1;
	token = allocate_token(json, parser->capacity, EBPFOS_JSON_PRIMITIVE,
			       (int)start, parent);
	if (token < 0)
		return -1;
	json->tokens[token].end = (int)cursor;
	parser->position = cursor;
	return token;
}

static int parse_value(struct json_parser *parser, int parent);

static int key_has_escape(const struct ebpfos_json *json, int token)
{
	return memchr(json->text + json->tokens[token].start, '\\',
		      (size_t)(json->tokens[token].end -
			       json->tokens[token].start)) != NULL;
}

static int parse_object(struct json_parser *parser, int parent)
{
	struct ebpfos_json *json = parser->json;
	int object = allocate_token(json, parser->capacity, EBPFOS_JSON_OBJECT,
				    (int)parser->position, parent);

	if (object < 0 || ++parser->depth > 64U)
		return -1;
	parser->position++;
	skip_space(parser);
	if (parser->position < json->size && json->text[parser->position] == '}')
		goto close;
	for (;;) {
		int key;

		if (parser->position >= json->size ||
		    json->text[parser->position] != '"')
			return -1;
		key = parse_string(parser, object);
		if (key < 0 || key_has_escape(json, key))
			return -1;
		skip_space(parser);
		if (parser->position >= json->size ||
		    json->text[parser->position] != ':')
			return -1;
		parser->position++;
		skip_space(parser);
		if (parse_value(parser, object) < 0)
			return -1;
		skip_space(parser);
		if (parser->position >= json->size)
			return -1;
		if (json->text[parser->position] == '}')
			break;
		if (json->text[parser->position] != ',')
			return -1;
		parser->position++;
		skip_space(parser);
	}
close:
	parser->position++;
	json->tokens[object].end = (int)parser->position;
	parser->depth--;
	return object;
}

static int parse_array(struct json_parser *parser, int parent)
{
	struct ebpfos_json *json = parser->json;
	int array = allocate_token(json, parser->capacity, EBPFOS_JSON_ARRAY,
				   (int)parser->position, parent);

	if (array < 0 || ++parser->depth > 64U)
		return -1;
	parser->position++;
	skip_space(parser);
	if (parser->position < json->size && json->text[parser->position] == ']')
		goto close;
	for (;;) {
		if (parse_value(parser, array) < 0)
			return -1;
		skip_space(parser);
		if (parser->position >= json->size)
			return -1;
		if (json->text[parser->position] == ']')
			break;
		if (json->text[parser->position] != ',')
			return -1;
		parser->position++;
		skip_space(parser);
	}
close:
	parser->position++;
	json->tokens[array].end = (int)parser->position;
	parser->depth--;
	return array;
}

static int parse_value(struct json_parser *parser, int parent)
{
	if (parser->position >= parser->json->size)
		return -1;
	switch (parser->json->text[parser->position]) {
	case '{':
		return parse_object(parser, parent);
	case '[':
		return parse_array(parser, parent);
	case '"':
		return parse_string(parser, parent);
	default:
		return parse_primitive(parser, parent);
	}
}

static int keys_equal(const struct ebpfos_json *json, size_t first,
		      size_t second)
{
	size_t first_size = (size_t)(json->tokens[first].end -
				     json->tokens[first].start);
	size_t second_size = (size_t)(json->tokens[second].end -
				      json->tokens[second].start);

	return first_size == second_size &&
	       !memcmp(json->text + json->tokens[first].start,
		       json->text + json->tokens[second].start, first_size);
}

static int reject_duplicate_keys(const struct ebpfos_json *json)
{
	size_t object;

	for (object = 0; object < json->token_count; object++) {
		size_t first;

		if (json->tokens[object].type != EBPFOS_JSON_OBJECT)
			continue;
		for (first = object + 1U; first < json->token_count;) {
			size_t second;

			while (first < json->token_count &&
			       json->tokens[first].parent != (int)object)
				first++;
			if (first >= json->token_count)
				break;
			if (json->tokens[first].type != EBPFOS_JSON_STRING ||
			    first + 1U >= json->token_count ||
			    json->tokens[first + 1U].parent != (int)object)
				return -1;
			second = first + 2U;
			while (second < json->token_count) {
				while (second < json->token_count &&
				       json->tokens[second].parent != (int)object)
					second++;
				if (second >= json->token_count)
					break;
				if (json->tokens[second].type != EBPFOS_JSON_STRING ||
				    second + 1U >= json->token_count ||
				    json->tokens[second + 1U].parent != (int)object)
					return -1;
				if (keys_equal(json, first, second))
					return -1;
				second += 2U;
			}
			first += 2U;
		}
	}
	return 0;
}

int ebpfos_json_parse(struct ebpfos_json *json, const char *text, size_t size,
		      struct ebpfos_json_token *tokens, size_t capacity)
{
	struct json_parser parser = {
		.json = json,
		.capacity = capacity,
	};

	if (!json || !text || !tokens || !capacity || size > INT_MAX) {
		errno = EINVAL;
		return -1;
	}
	json->text = text;
	json->size = size;
	json->tokens = tokens;
	json->token_count = 0;
	skip_space(&parser);
	if (parse_value(&parser, -1) != 0)
		goto invalid;
	skip_space(&parser);
	if (parser.position != size || reject_duplicate_keys(json))
		goto invalid;
	return 0;

invalid:
	errno = EINVAL;
	return -1;
}

static int direct_child(const struct ebpfos_json *json, int token, int parent)
{
	return token >= 0 && (size_t)token < json->token_count &&
	       json->tokens[token].parent == parent;
}

int ebpfos_json_string_equal(const struct ebpfos_json *json, int token,
			     const char *value)
{
	const struct ebpfos_json_token *candidate;
	size_t length;

	if (!json || !value || token < 0 || (size_t)token >= json->token_count)
		return 0;
	candidate = &json->tokens[token];
	if (candidate->type != EBPFOS_JSON_STRING)
		return 0;
	length = (size_t)(candidate->end - candidate->start);
	return strlen(value) == length &&
	       !memcmp(json->text + candidate->start, value, length);
}

int ebpfos_json_object_get(const struct ebpfos_json *json, int object,
			   const char *key)
{
	int found = -1;
	size_t index;

	if (!json || !key || object < 0 || (size_t)object >= json->token_count ||
	    json->tokens[object].type != EBPFOS_JSON_OBJECT)
		return -1;
	for (index = (size_t)object + 1U; index < json->token_count; index++) {
		if (!direct_child(json, (int)index, object))
			continue;
		if (json->tokens[index].type != EBPFOS_JSON_STRING ||
		    index + 1U >= json->token_count ||
		    !direct_child(json, (int)index + 1, object))
			return -1;
		if (ebpfos_json_string_equal(json, (int)index, key)) {
			if (found >= 0)
				return -1;
			found = (int)index + 1;
		}
		index++;
	}
	return found;
}

size_t ebpfos_json_object_size(const struct ebpfos_json *json, int object)
{
	size_t children = 0;
	size_t index;

	if (!json || object < 0 || (size_t)object >= json->token_count ||
	    json->tokens[object].type != EBPFOS_JSON_OBJECT)
		return 0;
	for (index = (size_t)object + 1U; index < json->token_count; index++)
		if (json->tokens[index].parent == object)
			children++;
	return children / 2U;
}

size_t ebpfos_json_array_size(const struct ebpfos_json *json, int array)
{
	size_t count = 0;
	size_t index;

	if (!json || array < 0 || (size_t)array >= json->token_count ||
	    json->tokens[array].type != EBPFOS_JSON_ARRAY)
		return 0;
	for (index = (size_t)array + 1U; index < json->token_count; index++)
		if (direct_child(json, (int)index, array))
			count++;
	return count;
}

int ebpfos_json_array_get(const struct ebpfos_json *json, int array,
			  size_t wanted)
{
	size_t count = 0;
	size_t index;

	if (!json || array < 0 || (size_t)array >= json->token_count ||
	    json->tokens[array].type != EBPFOS_JSON_ARRAY)
		return -1;
	for (index = (size_t)array + 1U; index < json->token_count; index++) {
		if (!direct_child(json, (int)index, array))
			continue;
		if (count++ == wanted)
			return (int)index;
	}
	return -1;
}

int ebpfos_json_string(const struct ebpfos_json *json, int token,
		       char *output, size_t capacity)
{
	const struct ebpfos_json_token *value;
	size_t length;

	if (!json || !output || !capacity || token < 0 ||
	    (size_t)token >= json->token_count)
		return -1;
	value = &json->tokens[token];
	if (value->type != EBPFOS_JSON_STRING)
		return -1;
	length = (size_t)(value->end - value->start);
	if (length >= capacity || memchr(json->text + value->start, '\\', length))
		return -1;
	memcpy(output, json->text + value->start, length);
	output[length] = '\0';
	return 0;
}

static int primitive_equal(const struct ebpfos_json *json, int token,
			   const char *value)
{
	const struct ebpfos_json_token *candidate;
	size_t length;

	if (!json || !value || token < 0 || (size_t)token >= json->token_count)
		return 0;
	candidate = &json->tokens[token];
	if (candidate->type != EBPFOS_JSON_PRIMITIVE)
		return 0;
	length = (size_t)(candidate->end - candidate->start);
	return strlen(value) == length &&
	       !memcmp(json->text + candidate->start, value, length);
}

int ebpfos_json_bool(const struct ebpfos_json *json, int token, int *value)
{
	if (!value)
		return -1;
	if (primitive_equal(json, token, "true"))
		*value = 1;
	else if (primitive_equal(json, token, "false"))
		*value = 0;
	else
		return -1;
	return 0;
}

int ebpfos_json_u64(const struct ebpfos_json *json, int token, uint64_t *value)
{
	const struct ebpfos_json_token *candidate;
	uint64_t result = 0;
	int index;

	if (!json || !value || token < 0 || (size_t)token >= json->token_count)
		return -1;
	candidate = &json->tokens[token];
	if (candidate->type != EBPFOS_JSON_PRIMITIVE ||
	    candidate->start >= candidate->end ||
	    (candidate->end - candidate->start > 1 &&
	     json->text[candidate->start] == '0'))
		return -1;
	for (index = candidate->start; index < candidate->end; index++) {
		unsigned int digit;

		if (json->text[index] < '0' || json->text[index] > '9')
			return -1;
		digit = (unsigned int)(json->text[index] - '0');
		if (result > (UINT64_MAX - digit) / 10U)
			return -1;
		result = result * 10U + digit;
	}
	*value = result;
	return 0;
}

int ebpfos_json_is_null(const struct ebpfos_json *json, int token)
{
	return primitive_equal(json, token, "null");
}
