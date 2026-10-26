// SPDX-License-Identifier: GPL-2.0-only
struct object {long value;};
struct operations {_Bool (*method)(struct object *,long);};
long plain(struct operations *owner,struct object *object,long value) {
 return owner->method(object,value) ? object->value+3:object->value-5;
}
