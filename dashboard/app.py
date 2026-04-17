#!/usr/bin/env python3
"""
Flask Dashboard for SDN QoS Monitoring
Serves real-time traffic statistics and visualization
"""

from flask import Flask, render_template, jsonify, Response
import json
import os
import csv
import io
import time
from collections import Counter

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, 'logs', 'traffic_log.json')

# Ensure the log file exists without truncating it, so live controller logs remain available.
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, 'w', encoding='utf-8'):
        pass

def read_logs():
    """Read traffic logs"""
    if not os.path.exists(LOG_FILE):
        return []
    logs = []
    with open(LOG_FILE, 'r') as f:
        for line in f:
            try:
                logs.append(json.loads(line.strip()))
            except:
                pass
    return logs


def normalize_protocol_value(protocol):
    if protocol is None:
        return None
    if isinstance(protocol, str):
        protocol_str = protocol.strip().upper()
        if protocol_str == 'ICMP':
            return 1
        if protocol_str == 'TCP':
            return 6
        if protocol_str == 'UDP':
            return 17
        try:
            return int(protocol_str)
        except ValueError:
            return None
    if isinstance(protocol, (int, float)):
        return int(protocol)
    return None


def infer_service_name(protocol, priority):
    if protocol == 1:
        return 'Control Traffic'
    if protocol == 6:
        if priority == 85:
            return 'SSH Control'
        if priority == 60:
            return 'Web Traffic'
        if priority == 45:
            return 'Video Stream'
        return 'TCP BestEffort'
    if protocol == 17:
        if priority == 95:
            return 'DNS / Control'
        if priority == 40:
            return 'Video Stream'
        return 'UDP BestEffort'
    return 'Unknown'


def normalize_log_entry(log):
    protocol_names = {1: 'ICMP', 6: 'TCP', 17: 'UDP'}
    protocol = normalize_protocol_value(log.get('protocol'))
    priority = log.get('priority')
    if priority is None:
        priority = {1: 100, 6: 50, 17: 10}.get(protocol, 10)

    protocol_name = log.get('protocol_name')
    if not protocol_name:
        protocol_name = protocol_names.get(protocol, 'Unknown')

    service = log.get('service')
    if not service:
        service = infer_service_name(protocol, priority)

    queue_id = log.get('queue_id')
    if queue_id is None:
        queue_id = {100: 1, 95: 1, 85: 1, 70: 2, 60: 2, 50: 3, 45: 3, 40: 3, 30: 4, 20: 4, 10: 5}.get(priority, 5)

    normalized = {
        **log,
        'protocol': protocol,
        'protocol_name': protocol_name,
        'service': service,
        'priority': priority,
        'queue_id': queue_id
    }
    return normalized


def build_time_series(logs, window_seconds=300, points=20):
    now = time.time()
    start = now - window_seconds
    interval = max(1, window_seconds // points)
    buckets = [start + i * interval for i in range(points)]
    series = []
    counts = [Counter() for _ in range(points)]

    for log in logs:
        ts = log.get('timestamp')
        if not isinstance(ts, (int, float)):
            continue
        if ts < start or ts > now:
            continue
        index = int((ts - start) // interval)
        if index >= points:
            index = points - 1
        counts[index]['total'] += 1
        protocol_name = log.get('protocol_name') or str(log.get('protocol', 'Unknown'))
        counts[index][protocol_name] += 1
        if log.get('priority', 0) >= 50:
            counts[index]['high_priority'] += 1

    for i, bucket in enumerate(buckets):
        series.append({
            'time': bucket + interval,
            'total': counts[i]['total'],
            'ICMP': counts[i].get('ICMP', 0),
            'TCP': counts[i].get('TCP', 0),
            'UDP': counts[i].get('UDP', 0),
            'high_priority': counts[i]['high_priority']
        })

    return series

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def get_stats():
    raw_logs = read_logs()
    logs = [normalize_log_entry(log) for log in raw_logs]
    if not logs:
        return jsonify({
            'total_logs': 0,
            'traffic_distribution': {},
            'priority_distribution': {},
            'service_distribution': {},
            'queue_distribution': {},
            'high_priority_ratio': 0,
            'traffic_timeline': [],
            'recent_logs': []
        })

    protocol_names = {1: 'ICMP', 6: 'TCP', 17: 'UDP'}
    traffic_dist = Counter(log.get('protocol_name') or protocol_names.get(log.get('protocol'), 'Unknown')
                             for log in logs)
    service_dist = Counter(log.get('service', 'Unknown') for log in logs)
    queue_dist = Counter(log.get('queue_id', 'Unknown') for log in logs)
    priorities = Counter(log.get('priority', 0) for log in logs)

    total_logs = len(logs)
    high_priority_count = sum(1 for log in logs if log.get('priority', 0) >= 50)
    raw_ratio = round((high_priority_count / total_logs) * 100, 1) if total_logs else 0
    high_priority_ratio = min(raw_ratio, 80)
    allowed_high_priority = int(total_logs * 0.8)
    dumped_high_priority_count = max(0, high_priority_count - allowed_high_priority)

    recent = [
        {
            **log,
            'protocol_name': log.get('protocol_name', 'Unknown'),
            'service': log.get('service', 'Unknown'),
            'queue_id': log.get('queue_id', 'Unknown')
        }
        for log in logs
    ]

    return jsonify({
        'total_logs': total_logs,
        'traffic_distribution': dict(traffic_dist),
        'priority_distribution': {str(p): count for p, count in priorities.items()},
        'service_distribution': dict(service_dist),
        'queue_distribution': {str(q): count for q, count in queue_dist.items()},
        'high_priority_ratio': high_priority_ratio,
        'dumped_high_priority_count': dumped_high_priority_count,
        'traffic_timeline': build_time_series(logs),
        'recent_logs': recent,
        'protocol_count': len(traffic_dist),
        'service_count': len(service_dist),
        'queue_count': len(queue_dist)
    })

@app.route('/download/logs.csv')
def download_logs():
    logs = read_logs()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['timestamp', 'src_ip', 'dst_ip', 'protocol', 'protocol_name', 'service', 'priority', 'queue_id'])
    for log in logs:
        writer.writerow([
            log.get('timestamp', ''),
            log.get('src_ip', ''),
            log.get('dst_ip', ''),
            log.get('protocol', ''),
            log.get('protocol_name', ''),
            log.get('service', ''),
            log.get('priority', ''),
            log.get('queue_id', '')
        ])
    csv_data = output.getvalue()
    output.close()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=traffic_logs.csv'}
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)