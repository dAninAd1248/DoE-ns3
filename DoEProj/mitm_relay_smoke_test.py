#!/usr/bin/env python3
# NS_LOG="LoggingBulkSendApplication=level_info:LoggingPacketSink=level_info" \
# ./ns3 run DoEProj/mitm_relay_smoke_test.py
import os

from ns import ns

USE_BYTE_FILL_MITM = True
USE_PCAP = True
DATA_DIR = "data"

if USE_PCAP:
    os.makedirs(DATA_DIR, exist_ok=True)

nodes = ns.NodeContainer()
nodes.Create(3)
source = nodes.Get(0)
mitm = nodes.Get(1)
victim = nodes.Get(2)

point_to_point = ns.PointToPointHelper()
point_to_point.SetDeviceAttribute("DataRate", ns.StringValue("5Mbps"))
point_to_point.SetChannelAttribute("Delay", ns.StringValue("2ms"))

source_mitm = ns.NodeContainer()
source_mitm.Add(source)
source_mitm.Add(mitm)
devices_source_mitm = point_to_point.Install(source_mitm)

mitm_victim = ns.NodeContainer()
mitm_victim.Add(mitm)
mitm_victim.Add(victim)
devices_mitm_victim = point_to_point.Install(mitm_victim)

internet = ns.InternetStackHelper()
internet.Install(nodes)

address = ns.Ipv4AddressHelper()
address.SetBase(ns.Ipv4Address("10.1.1.0"), ns.Ipv4Mask("255.255.255.0"))
source_mitm_interfaces = address.Assign(devices_source_mitm)
address.SetBase(ns.Ipv4Address("10.1.2.0"), ns.Ipv4Mask("255.255.255.0"))
mitm_victim_interfaces = address.Assign(devices_mitm_victim)
ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()

# Create the animation interface after the devices exist so it can attach to
# their packet trace sources.
anim = ns.AnimationInterface("DoEProj/NetworkGraphs/relay-animation.xml")
anim.EnablePacketMetadata()
anim.SetConstantPosition(source, 0.0, 20.0)
anim.SetConstantPosition(mitm, 50.0, 20.0)
anim.SetConstantPosition(victim, 100.0, 20.0)
anim.UpdateNodeDescription(source, "Source")
anim.UpdateNodeDescription(mitm, "MITM")
anim.UpdateNodeDescription(victim, "Victim")

victim_port = 6000
victim_sink = ns.ApplicationHelper("ns3::LoggingPacketSink")
victim_sink.SetAttribute(
    "Protocol",
    ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
)
victim_sink.SetAttribute(
    "Local",
    ns.AddressValue(
        ns.InetSocketAddress(ns.Ipv4Address.GetAny(), victim_port).ConvertTo()
    ),
)
victim_apps = victim_sink.Install(victim)
victim_apps.Start(ns.Seconds(1))
victim_apps.Stop(ns.Seconds(5))

relay_type = (
    "ns3::MitmByteFillApplication"
    if USE_BYTE_FILL_MITM
    else "ns3::MitmTcpRelayApplication"
)
relay_helper = ns.ApplicationHelper(relay_type)
relay_helper.SetAttribute(
    "Local",
    ns.AddressValue(ns.InetSocketAddress(ns.Ipv4Address.GetAny(), 5000).ConvertTo()),
)
relay_helper.SetAttribute(
    "Remote",
    ns.AddressValue(
        ns.InetSocketAddress(mitm_victim_interfaces.GetAddress(1), victim_port).ConvertTo()
    ),
)
relay_apps = relay_helper.Install(mitm)
relay = relay_apps.Get(0)
relay.SetStartTime(ns.Seconds(1))
relay.SetStopTime(ns.Seconds(5))

sender = ns.ApplicationHelper("ns3::LoggingBulkSendApplication")
sender.SetAttribute(
    "Protocol",
    ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
)
sender.SetAttribute(
    "Remote",
    ns.AddressValue(
        ns.InetSocketAddress(source_mitm_interfaces.GetAddress(1), 5000).ConvertTo()
    ),
)
sender.SetAttribute("MaxBytes", ns.UintegerValue(4096))
sender.SetAttribute("SendSize", ns.UintegerValue(512))
sender_apps = sender.Install(source)
sender_apps.Start(ns.Seconds(2))
sender_apps.Stop(ns.Seconds(5))

ns.Simulator.Stop(ns.Seconds(5))
if USE_PCAP:
    point_to_point.EnablePcapAll(
        os.path.join(DATA_DIR, "mitm-relay"),
        True,
    )
ns.Simulator.Run()
received = victim_apps.Get(0).GetTotalRx()
ns.Simulator.Destroy()

print(f"relay received packets: {relay.GetReceivedPackets()}")
print(f"relay forwarded packets: {relay.GetForwardedPackets()}")
print(f"victim received bytes: {received}")

assert relay.GetReceivedPackets() > 0
assert relay.GetForwardedPackets() > 0
assert received == 4096
