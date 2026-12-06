#!/bin/sh
kill -9 $(ps aux | grep -E 'opkg|wget.*entware' | grep -v grep | awk '{print $2}') 2>/dev/null
sleep 1
rm -f /opt/tmp/opkg.lock 2>/dev/null
rm -rf /opt/tmp/opkg-* 2>/dev/null
echo "Cleaned up"
ps aux | grep -E 'opkg|wget' | grep -v grep
