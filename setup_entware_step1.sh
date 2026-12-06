#!/bin/bash
echo "benjaminBayombe@001" | sudo -S mkdir -p /volume1/@Entware/opt
echo "benjaminBayombe@001" | sudo -S rm -rf /opt
echo "benjaminBayombe@001" | sudo -S mkdir /opt
echo "benjaminBayombe@001" | sudo -S ln -sf /volume1/@Entware/opt /opt
ls -la /opt
echo "STEP1_DONE"
