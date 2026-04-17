#!/bin/bash
# Run script for SDN QoS Project

echo "Starting SDN QoS Priority Controller..."

# Start Ryu Controller in background
echo "Starting Ryu Controller..."
cd ryu
ryu-manager --ofp-tcp-listen-port 6653 qos_controller.py &
RYU_PID=$!

# Wait a bit
sleep 2

# Start Mininet
echo "Starting Mininet Topology..."
cd ../mininet
sudo python3 topology.py &
MININET_PID=$!

# Wait
sleep 2

# Start Dashboard
echo "Starting Dashboard..."
cd ../dashboard
python3 app.py &
DASHBOARD_PID=$!

echo "All components started."
echo "Dashboard available at http://localhost:5000"
echo "Press Ctrl+C to stop all"

# Wait for interrupt
trap "kill $RYU_PID $MININET_PID $DASHBOARD_PID; exit" INT
wait