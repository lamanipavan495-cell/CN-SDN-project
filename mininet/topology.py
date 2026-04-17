#!/usr/bin/env python3
"""
Mininet Topology for SDN QoS Priority Controller
Custom topology: 1 switch, 4 hosts
"""

import os

from mininet.net import Mininet
from mininet.node import Controller, RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink


def cleanup_mininet():
    """Remove stale Mininet state before creating a new topology."""
    info('*** Cleaning up stale Mininet state\n')
    os.system('mn -c > /dev/null 2>&1')


def create_topology():
    """Create custom Mininet topology"""
    cleanup_mininet()
    net = Mininet(controller=RemoteController, link=TCLink)

    info('*** Adding controller\n')
    c0 = net.addController('c0', controller=RemoteController, ip='127.0.0.1', port=6653)

    info('*** Adding switch\n')
    s1 = net.addSwitch('s1')

    info('*** Adding hosts\n')
    h1 = net.addHost('h1', ip='10.0.0.1')
    h2 = net.addHost('h2', ip='10.0.0.2')
    h3 = net.addHost('h3', ip='10.0.0.3')
    h4 = net.addHost('h4', ip='10.0.0.4')

    info('*** Creating links\n')
    net.addLink(h1, s1)
    net.addLink(h2, s1)
    net.addLink(h3, s1)
    net.addLink(h4, s1)

    info('*** Starting network\n')
    net.build()
    c0.start()
    s1.start([c0])

    info('*** Starting iperf server on h4\n')
    h4.cmd('iperf -s -p 5001 &')

    info('*** Running CLI\n')
    CLI(net)

    info('*** Stopping network\n')
    net.stop()

if __name__ == '__main__':
    setLogLevel('info')
    create_topology()