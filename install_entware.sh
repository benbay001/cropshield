#!/bin/bash
echo "benjaminBayombe@001" | sudo -S bash -c '
rm -rf /volume1/@Entware/opt
mkdir -p /volume1/@Entware/opt
rm -f /opt
ln -sf /volume1/@Entware/opt /opt
cd /
wget -O - https://bin.entware.net/armv7sf-k3.2/installer/generic.sh | /bin/sh
'