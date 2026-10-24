#!/bin/sh
/bin/busybox insmod /rt_revoke_hold.ko || exit 1
exec "$@"
