#!/usr/bin/env python3
import socket
import struct
import threading
import time
import json
import os

LOG_FILE = '../logs/traffic_log.json'
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

class SimpleQoSController:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(('0.0.0.0', 6653))
        self.sock.listen(5)
        self.mac_to_port = {}
        self.priority_map = {1: 100, 6: 50, 17: 10}
        print('QoS Controller listening on :6653')

    def log_traffic(self, src_ip, dst_ip, protocol, priority):
        log_entry = {'timestamp': time.time(), 'src_ip': src_ip, 'dst_ip': dst_ip, 'protocol': protocol, 'priority': priority}
        with open(LOG_FILE, 'a') as f:
            f.write(json.dumps(log_entry) + '\\n')

    def handle_client(self, conn, addr):
        print(f'Controller connected from {addr}')
        while True:
            data = conn.recv(4096)
            if not data:
                break
            # Simple echo for hello/features (Mininet connects)
            conn.send(data)
        conn.close()

    def run(self):
        while True:
            conn, addr = self.sock.accept()
            client_thread = threading.Thread(target=self.handle_client, args=(conn, addr))
            client_thread.daemon = True
            client_thread.start()

if __name__ == '__main__':
    controller = SimpleQoSController()
    controller.run()

