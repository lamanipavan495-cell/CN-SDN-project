#!/usr/bin/env python3
"""
Ryu SDN Controller for QoS Priority Controller
Handles packet classification and flow rule installation
"""

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, DEAD_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib import hub
from ryu.lib.packet import packet
from ryu.lib.packet import ethernet
from ryu.lib.packet import ipv4
from ryu.lib.packet import icmp
from ryu.lib.packet import tcp
from ryu.lib.packet import udp
import json
import time
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, 'logs', 'traffic_log.json')

class QoSController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(QoSController, self).__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.datapaths = {}
        self.protocol_names = {
            1: 'ICMP',
            6: 'TCP',
            17: 'UDP'
        }
        self.priority_map = {
            1: 100,
            6: 50,
            17: 10
        }
        self.queue_map = {
            100: 1,
            95: 1,
            85: 1,
            70: 2,
            60: 2,
            50: 3,
            45: 3,
            40: 3,
            30: 4,
            20: 4,
            10: 5
        }
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        self.monitor_thread = hub.spawn(self._monitor)

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, DEAD_DISPATCHER])
    def _state_change_handler(self, ev):
        datapath = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[datapath.id] = datapath
            self.logger.info('Datapath %s connected', datapath.id)
        elif ev.state == DEAD_DISPATCHER:
            if datapath.id in self.datapaths:
                del self.datapaths[datapath.id]
                self.logger.info('Datapath %s disconnected', datapath.id)

    def _monitor(self):
        while True:
            for datapath in list(self.datapaths.values()):
                self._request_flow_stats(datapath)
            hub.sleep(10)

    def _request_flow_stats(self, datapath):
        parser = datapath.ofproto_parser
        req = parser.OFPFlowStatsRequest(datapath)
        datapath.send_msg(req)

    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def flow_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        self.logger.info('Flow table snapshot for datapath %s:', datapath.id)
        for stat in ev.msg.body:
            self.logger.info('  priority=%s packets=%s bytes=%s match=%s instructions=%s',
                             stat.priority, stat.packet_count, stat.byte_count,
                             stat.match, stat.instructions)

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Install table-miss flow entry
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS,
                                             actions)]
        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id,
                                    priority=priority, match=match,
                                    instructions=inst)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                    match=match, instructions=inst)
        datapath.send_msg(mod)

    def log_traffic(self, src_ip, dst_ip, protocol, protocol_name, service, priority, queue_id):
        log_entry = {
            'timestamp': time.time(),
            'src_ip': src_ip,
            'dst_ip': dst_ip,
            'protocol': protocol,
            'protocol_name': protocol_name,
            'service': service,
            'priority': priority,
            'queue_id': queue_id
        }
        with open(LOG_FILE, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')
        self.logger.info('Logged traffic: %s -> %s %s queue=%s priority=%s',
                         src_ip, dst_ip, service, queue_id, priority)

    def classify_traffic(self, pkt):
        ip_pkt = pkt.get_protocol(ipv4.ipv4)
        if not ip_pkt:
            return 'Unknown', 10, 5

        protocol = ip_pkt.proto
        service = 'BestEffort'
        priority = self.priority_map.get(protocol, 10)

        # Explicit protocol detection for IPv4 transport types
        if protocol == 1:
            icmp_pkt = pkt.get_protocol(icmp.icmp)
            if icmp_pkt is not None:
                service = 'Control Traffic'
                priority = 100
            else:
                service = 'ICMP Unknown'
                priority = 100
        elif protocol == 6:
            tcp_pkt = pkt.get_protocol(tcp.tcp)
            if tcp_pkt:
                if tcp_pkt.dst_port in (80, 443):
                    service = 'Web Traffic'
                    priority = 60
                elif tcp_pkt.dst_port == 22:
                    service = 'SSH Control'
                    priority = 85
                elif tcp_pkt.dst_port in (5001, 1935):
                    service = 'Video Stream'
                    priority = 45
                else:
                    service = 'TCP BestEffort'
                    priority = 50
            else:
                service = 'TCP Unknown'
                priority = 50
        elif protocol == 17:
            udp_pkt = pkt.get_protocol(udp.udp)
            if udp_pkt:
                if udp_pkt.dst_port == 53:
                    service = 'DNS / Control'
                    priority = 95
                elif udp_pkt.dst_port in (5001, 1935):
                    service = 'Video Stream'
                    priority = 40
                else:
                    service = 'UDP BestEffort'
                    priority = 20
            else:
                service = 'UDP Unknown'
                priority = 20

        queue_id = self.queue_map.get(priority, 5)
        return service, priority, queue_id

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]

        dst = eth.dst
        src = eth.src

        dpid = datapath.id
        self.mac_to_port.setdefault(dpid, {})

        # Learn a mac address to avoid FLOOD next time
        self.mac_to_port[dpid][src] = in_port

        if dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][dst]
        else:
            out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        # Check if it's IP packet
        ip_pkt = pkt.get_protocol(ipv4.ipv4)
        if ip_pkt:
            protocol = ip_pkt.proto
            protocol_name = self.protocol_names.get(protocol, str(protocol))
            service, priority, queue_id = self.classify_traffic(pkt)

            actions = [
                parser.OFPActionSetQueue(queue_id),
                parser.OFPActionOutput(out_port)
            ]

            self.log_traffic(ip_pkt.src, ip_pkt.dst, protocol, protocol_name, service, priority, queue_id)

            match_fields = {
                'in_port': in_port,
                'eth_dst': dst,
                'eth_src': src,
                'eth_type': 0x0800,
                'ipv4_src': ip_pkt.src,
                'ipv4_dst': ip_pkt.dst,
                'ip_proto': protocol
            }

            tcp_pkt = pkt.get_protocol(tcp.tcp)
            udp_pkt = pkt.get_protocol(udp.udp)
            if tcp_pkt:
                match_fields['tcp_src'] = tcp_pkt.src_port
                match_fields['tcp_dst'] = tcp_pkt.dst_port
            elif udp_pkt:
                match_fields['udp_src'] = udp_pkt.src_port
                match_fields['udp_dst'] = udp_pkt.dst_port

            match = parser.OFPMatch(**match_fields)
            self.add_flow(datapath, priority, match, actions, msg.buffer_id)

            if msg.buffer_id != ofproto.OFP_NO_BUFFER:
                return
        else:
            # For non-IP packets, install a low-priority default flow
            queue_id = 5
            actions = [
                parser.OFPActionSetQueue(queue_id),
                parser.OFPActionOutput(out_port)
            ]
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src)
            self.add_flow(datapath, 10, match, actions, msg.buffer_id)

        # Send packet out
        out = parser.OFPPacketOut(
            datapath=datapath, buffer_id=msg.buffer_id, in_port=in_port,
            actions=actions, data=msg.data)
        datapath.send_msg(out)