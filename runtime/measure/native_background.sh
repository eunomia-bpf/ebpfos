/bin/busybox mkdir -p /dev/pts
if ! /bin/busybox awk '$5=="/dev/pts" && / - devpts / {found=1} END {exit !found}' /proc/self/mountinfo; then
 /bin/busybox mount -t devpts devpts /dev/pts
fi
/bin/busybox awk '$5=="/dev/pts" {print}' /proc/self/mountinfo > /output/devpts-background.txt
exec /native-pressure
