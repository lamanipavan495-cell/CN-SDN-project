# SDN QoS Priority Controller with Real-Time Monitoring Dashboard

## Project Overview
This project implements a Software-Defined Networking (SDN) system that prioritizes network traffic using QoS rules and provides real-time monitoring through a web dashboard.

## Architecture
- **Mininet**: Network topology simulation
- **Ryu Controller**: SDN control plane with QoS logic
- **Monitoring**: JSON-based logging of traffic events
- **Dashboard**: Flask web app with Chart.js visualization

## Prerequisites
- Linux environment (WSL on Windows recommended)
- Python 3.6+
- Mininet
- Ryu SDN Controller
- Flask

## Installation
```bash
pip install -r requirements.txt
# Install Mininet and Ryu separately
sudo apt-get install mininet
pip install ryu
```

## Usage

### 1. Start Ryu Controller
```bash
cd ryu
ryu-manager qos_controller.py
```

### 2. Start Mininet Topology
```bash
cd mininet
sudo python3 topology.py
```

### 3. Start Dashboard
```bash
cd dashboard
python3 app.py
```

### 4. Run Tests
```bash
cd tests
python3 performance_test.py
```

## QoS Logic
- ICMP (Protocol 1): High Priority (100)
- TCP (Protocol 6): Medium Priority (50)
- UDP (Protocol 17): Low Priority (10)

## Testing Scenarios
1. Normal traffic: No prioritization
2. QoS enabled: Priority-based forwarding

## Performance Metrics
- Latency (ping RTT)
- Throughput (iperf bandwidth)
- Packet statistics

## Dashboard Features
- Real-time traffic distribution charts
- Priority level visualization
- Recent traffic logs table
- Automatic updates every 5 seconds

## Flow Rule Verification
```bash
sudo ovs-ofctl dump-flows s1
```

## Expected Results
- ICMP traffic shows lower latency
- UDP traffic experiences higher delays
- Dashboard reflects priority differences in real-time

## Project Structure
```
├── mininet/          # Network topology scripts
├── ryu/             # SDN controller code
├── dashboard/       # Web dashboard (Flask + HTML)
├── logs/            # Traffic logs and results
├── tests/           # Performance testing scripts
└── docs/            # Documentation
```

## Viva Points
- SDN architecture explanation
- Flow rule match-action logic
- QoS priority implementation
- Performance measurement techniques
- Dashboard integration

## Bonus Features
- WebSocket real-time updates
- Alert system for congestion
- Before/after QoS comparison graphs
- Wireshark packet capture integration