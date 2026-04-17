#!/usr/bin/env python3
import argparse
import json
import time
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, 'logs', 'traffic_log.json')
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

protocols = [
    (1, '10.0.0.1', '10.0.0.2'),
    (6, '10.0.0.2', '10.0.0.1'),
    (17, '10.0.0.3', '10.0.0.4'),
]


def generate_entry(protocol, src, dst):
    priority = {1: 100, 6: 50, 17: 10}[protocol]
    return {
        'timestamp': time.time(),
        'src_ip': src,
        'dst_ip': dst,
        'protocol': protocol,
        'priority': priority
    }


def main(continuous=False):
    print('Starting demo traffic generator...')
    with open(LOG_FILE, 'a') as f:
        if continuous:
            print('Running in continuous mode. Press Ctrl+C to stop.')
            while True:
                for protocol, src, dst in protocols:
                    entry = generate_entry(protocol, src, dst)
                    f.write(json.dumps(entry) + '\n')
                    f.flush()
                    print(json.dumps(entry))
                    time.sleep(0.5)
        else:
            for protocol, src, dst in protocols * 10:
                entry = generate_entry(protocol, src, dst)
                f.write(json.dumps(entry) + '\n')
                f.flush()
                print(json.dumps(entry))
                time.sleep(0.1)

    print('Demo logs written. Refresh dashboard at http://localhost:5000')
    print(f'Wrote logs to {LOG_FILE}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate demo traffic log entries for the dashboard.')
    parser.add_argument('--continuous', action='store_true', help='Keep generating demo traffic events until interrupted.')
    args = parser.parse_args()
    main(continuous=args.continuous)

