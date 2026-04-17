# SDN QoS Priority Controller with Real-Time Monitoring Dashboard

## Project Overview
This project implements a simple SDN QoS system using Mininet, Ryu, and a Flask dashboard.
Traffic is classified by protocol and assigned QoS priority/queue values, while a web dashboard displays live protocol distribution, priority charts, service counts, and recent logged flows.

## Repository Structure

- `ryu/`
  - `qos_controller.py`: Ryu SDN controller logic with QoS classification, flow installation, and traffic logging.
  - `run_controller.py`, `standalone_controller.py`: helper controller scripts (existing project files).

- `mininet/`
  - `topology.py`: custom Mininet topology with one Open vSwitch and four hosts.

- `dashboard/`
  - `app.py`: Flask backend serving the dashboard and JSON stats.
  - `templates/index.html`: dashboard UI with Chart.js and live filtering.

- `logs/`
  - `traffic_log.json`: runtime traffic log file used by the dashboard.

- `generate_demo_data.py`
  - generates demo traffic log entries for testing the dashboard.

- `run.sh`
  - launch script to start Ryu, Mininet, and the dashboard together.

- `docs/README.md`
  - project documentation.

## Requirements

- Linux environment or WSL on Windows
- Python 3.6+ (project uses Python 3.11 in `sdn_311`)
- Mininet installed
- Ryu installed
- Flask installed

### Recommended setup

If you have the included virtual environment folder `sdn_311`:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
source sdn_311/bin/activate
pip install -r requirements.txt
```

If Flask is missing, install it inside the activated env:

```bash
python3 -m pip install flask
```

## How to Run

### Option 1: Manually run each component

1. Start the Ryu controller:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project/ryu
ryu-manager --ofp-tcp-listen-port 6653 qos_controller.py
```

2. Start Mininet in another terminal:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project/mininet
sudo python3 topology.py
```

3. Start the dashboard in a third terminal:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project/dashboard
python3 app.py
```

4. Open the dashboard in your browser:

```text
http://localhost:5000
```

### Option 2: Use `run.sh`

From the project root:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
chmod +x run.sh
./run.sh
```

> Note: `run.sh` starts Ryu, Mininet, and dashboard together, but it assumes `ryu-manager` and `python3` are available in your shell environment. If these are only available in `sdn_311`, activate the env first.

## Dashboard / Logging Behavior

- The dashboard reads `logs/traffic_log.json` and preserves existing traffic logs instead of truncating them on restart.
- The backend normalizes protocol values to:
  - `ICMP` = 1
  - `TCP` = 6
  - `UDP` = 17
- The dashboard now auto-refreshes every 2 seconds and also refreshes when the browser tab regains focus.
- Click a protocol bar in the protocol chart to filter the Recent Traffic Log by that protocol.
- The Recent Traffic Log shows all available log entries from the log file.
- The dashboard now uses a bar chart for protocol distribution instead of a donut.
- QoS Priority Ratio is capped at `80%` in the UI.
- If the raw ratio exceeds `80%`, the dashboard also reports how many high-priority values were dumped due to the cap.
- The dashboard also provides a CSV download at `/download/logs.csv`.

## QoS Logic in `ryu/qos_controller.py`

- Packets are classified by IPv4 protocol and port.
- Priority mapping:
  - ICMP → 100
  - TCP → 50 (or higher for SSH/video/web)
  - UDP → 10 to 95 depending on service
- Queue assignment is derived from priority values.
- The controller installs flow entries using `OFPActionSetQueue` and normal packet output.

## Mininet Topology

- Single Open vSwitch `s1`
- Four hosts: `h1`, `h2`, `h3`, `h4`
- Hosts are assigned IPs `10.0.0.1` through `10.0.0.4`
- Uses a remote controller at `127.0.0.1:6653`

## Generate Demo Traffic

To append demo traffic logs for dashboard testing:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
python3 generate_demo_data.py
```

To generate traffic continuously until you stop it:

```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
python3 generate_demo_data.py --continuous
```

This writes entries to `logs/traffic_log.json` using the existing demo protocol distribution.

## Troubleshooting

- `ModuleNotFoundError: No module named 'flask'`
  - Activate the virtual environment and install Flask:
    ```bash
    source sdn_311/bin/activate
    python3 -m pip install flask
    ```

- `ryu-manager: command not found`
  - Make sure Ryu is installed or use the virtual environment executable.

- `pingall` fails in Mininet
  - Ensure Ryu and Mininet use the same controller port `6653`.
  - Start the controller before starting the topology.

- `app.py` file not found
  - Run the dashboard from the `dashboard/` folder:
    ```bash
    cd dashboard
    python3 app.py
    ```

## Commands Summary

### Activate env
```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
source sdn_311/bin/activate
```

### Start Ryu
```bash
cd ryu
ryu-manager --ofp-tcp-listen-port 6653 qos_controller.py
```

### Start Mininet
```bash
cd mininet
sudo python3 topology.py
```

### Start Dashboard
```bash
cd dashboard
python3 app.py
```

### Generate demo logs
```bash
cd /mnt/c/Users/laman/OneDrive/Desktop/CN2nd\ project
python3 generate_demo_data.py
```

### Download logs
Open in browser:

```text
http://localhost:5000/download/logs.csv
```

## Notes

- The project is designed to run with the controller on port `6653`.
- The dashboard refreshes every 5 seconds and shows real-time log updates.
- Use `sudo ovs-ofctl dump-flows s1` to inspect OVS flow rules.
