#!/bin/bash
echo '=== SDN QoS Demo Setup ==='
source sdn_311/bin/activate
cd ryu
python3 qos_controller.py &
sleep 5
cd ../mininet
sudo python3 topology.py

