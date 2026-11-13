#!/usr/bin/env python3
from ns import ns


# ------------------------------------------------
# 1. Create two nodes
# ------------------------------------------------

nodes = ns.NodeContainer()
nodes.Create(2)


# ------------------------------------------------
# 2. Create point-to-point link
# ------------------------------------------------

point_to_point = ns.PointToPointHelper()

point_to_point.SetDeviceAttribute(
    "DataRate",
    ns.StringValue("5Mbps")
)

point_to_point.SetChannelAttribute(
    "Delay",
    ns.StringValue("2ms")
)

devices = point_to_point.Install(nodes)


# ------------------------------------------------
# 3. Install TCP/IP stack
# ------------------------------------------------

internet = ns.InternetStackHelper()
internet.Install(nodes)


# ------------------------------------------------
# 4. Assign IP addresses
# ------------------------------------------------

address = ns.Ipv4AddressHelper()

address.SetBase(
    ns.Ipv4Address("10.1.1.0"),
    ns.Ipv4Mask("255.255.255.0")
)

interfaces = address.Assign(devices)


# ------------------------------------------------
# 5. TCP receiver
# ------------------------------------------------

port = 5000

sink_address = ns.InetSocketAddress(
    ns.Ipv4Address.GetAny(),
    port
).ConvertTo()

sink_helper = ns.PacketSinkHelper(
    "ns3::TcpSocketFactory",
    sink_address
)

sink_app = sink_helper.Install(nodes.Get(1))

sink_app.Start(ns.Seconds(1.0))
sink_app.Stop(ns.Seconds(10.0))


# ------------------------------------------------
# 6. TCP sender
# ------------------------------------------------

remote_address = ns.InetSocketAddress(
    interfaces.GetAddress(1),
    port
).ConvertTo()

sender = ns.BulkSendHelper(
    "ns3::TcpSocketFactory",
    remote_address
)

# Send 100 KB total
sender.SetAttribute(
    "MaxBytes",
    ns.UintegerValue(100_000)
)

sender_app = sender.Install(nodes.Get(0))

sender_app.Start(ns.Seconds(2.0))
sender_app.Stop(ns.Seconds(10.0))


# ------------------------------------------------
# 7. Run simulation
# ------------------------------------------------

ns.Simulator.Stop(ns.Seconds(10.0))

print("Starting TCP simulation...")

# point_to_point.EnablePcapAll("tcp-demo")

ns.Simulator.Run()

print("TCP simulation finished.")

ns.Simulator.Destroy()