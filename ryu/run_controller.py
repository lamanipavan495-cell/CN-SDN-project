#!/usr/bin/env python3
"""
Standalone QoS Controller Launcher - Bypasses broken WSGI
"""
from ryu.base import app_manager
from ryu.controller.ofp_event import EventOFPSwitchFeatures, EventOFPPacketIn 
from ryu.controller.handler import set_ev_cls, CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ipv4, icmp, tcp, udp
import json
import time
import os

LOG_FILE = '../logs/traffic_log.json'

class QoSController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(QoSController, self).__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.priority_map = {
            1: 100,  # ICMP - High
            6: 50,   # TCP - Medium
            17: 10   # UDP - Low
        }
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    @set_ev_cls(EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id, priority=priority, match=match, instructions=inst)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority, match=match, instructions=inst)
        datapath.send_msg(mod)

    def log_traffic(self, src_ip, dst_ip, protocol, priority):
        log_entry = {'timestamp': time.time(), 'src_ip': src_ip, 'dst_ip': dst_ip, 'protocol': protocol, 'priority': priority}
        with open(LOG_FILE, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')

    @set_ev_cls(EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)[0]

        dst, src = eth.dst, eth.src
        dpid = datapath.id
        self.mac_to_port.setdefault(dpid, {})[src] = in_port

        out_port = self.mac_to_port[dpid].get(dst, ofproto.OFPP_FLOOD)
        actions = [parser.OFPActionOutput(out_port)]

        ip_pkt = pkt.get_protocol(ipv4.ipv4)
        if ip_pkt:
            protocol = ip_pkt.proto
            priority = self.priority_map.get(protocol, 1)
            self.log_traffic(ip_pkt.src, ip_pkt.dst, protocol, priority)
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src, ip_proto=protocol)
            self.add_flow(datapath, priority, match, actions, msg.buffer_id)
            if msg.buffer_id == ofproto.OFP_NO_BUFFER:
                return
        else:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src)
            self.add_flow(datapath, 1, match, actions, msg.buffer_id)

        out = parser.OFPPacketOut(datapath=datapath, buffer_id=msg.buffer_id, in_port=in_port, actions=actions, data=msg.data)
        datapath.send_msg(out)

if __name__ == '__main__':
    from ryu.cmd.manager import main as ryumanager_main
    from ryu import cfg
    cfg = cfg.Configuration()
    cfg['disable_python_test'] = True
    app_manager.RyuApp.__init__(QoSController())
    ryumanager_main(cfg)

