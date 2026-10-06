#!/usr/bin/env python3
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/MitMReplayTest.py
from ns import ns


# ------------------------------------------------
# 1. Create two nodes
# ------------------------------------------------

nodes = ns.NodeContainer()
nodes.Create(3)

#this segment below is for making the graph
anim = ns.AnimationInterface("DoEProj/NetworkGraphs/mitm-animation.xml")

anim.SetConstantPosition(nodes.Get(0), 0.0, 20.0)
anim.SetConstantPosition(nodes.Get(1), 50.0, 20.0)
anim.SetConstantPosition(nodes.Get(2), 100.0, 20.0)

anim.UpdateNodeDescription(nodes.Get(0), "Source")
anim.UpdateNodeDescription(nodes.Get(1), "MITM")
anim.UpdateNodeDescription(nodes.Get(2), "Victim")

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

link01 = ns.NodeContainer()
link01.Add(nodes.Get(0))
link01.Add(nodes.Get(1))

devices01 = point_to_point.Install(link01)

# Node 1 <-> Node 2
link12 = ns.NodeContainer()
link12.Add(nodes.Get(1))
link12.Add(nodes.Get(2))

devices12 = point_to_point.Install(link12)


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

interfacesSen2MitM = address.Assign(devices01)

address.SetBase(
    ns.Ipv4Address("10.1.2.0"),
    ns.Ipv4Mask("255.255.255.0")
)

interfacesMitM2Rec = address.Assign(devices12)

ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables() #this is to help MitM with its multiple connections

#
# TCP reciver
#
port = 4999

sink_address = ns.InetSocketAddress( #this is the local one, need a remote one
    ns.Ipv4Address.GetAny(),
    port
).ConvertTo()



sink_helper = ns.PacketSinkHelper(
    "ns3::TcpSocketFactory",
    sink_address

)

sink_app = sink_helper.Install(nodes.Get(2))

sink_app.Start(ns.Seconds(1.0))
sink_app.Stop(ns.Seconds(10.0))



# ------------------------------------------------
# 5. TCP MITM receiver
# ------------------------------------------------

port = 5000

MitM_sink_address = ns.InetSocketAddress( #this is the local one, need a remote one
    ns.Ipv4Address.GetAny(),
    port
).ConvertTo()


# dummy_remote = ns.InetSocketAddress(
#     ns.Ipv4Address("127.0.0.1"),
#     65535
# ).ConvertTo()

reciverAddress = ns.InetSocketAddress(
    interfacesMitM2Rec.GetAddress(1),
    port
).ConvertTo()
MitM_sink_helper = ns.replayAttackHelper(
    "ns3::TcpSocketFactory",
    MitM_sink_address,
    reciverAddress
)


MitM_sink_app = MitM_sink_helper.Install(nodes.Get(1))

MitM_sink_app.Start(ns.Seconds(1.0))
MitM_sink_app.Stop(ns.Seconds(10.0))


# ------------------------------------------------
# 6. TCP sender
# ------------------------------------------------

remote_address = ns.InetSocketAddress(
    interfacesSen2MitM.GetAddress(1),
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

point_to_point.EnablePcap("tcp-replay-attack-Sender-2-MitM", devices01)
point_to_point.EnablePcap("tcp-replay-attack-MitM-2-Receiver", devices12)


ns.Simulator.Run()

print("TCP simulation finished.")

ns.Simulator.Destroy()

#
# devices01 = point_to_point.Install(link01)

# # Node 1 <-> Node 2
# link12 = ns.NodeContainer()
# link12.Add(nodes.Get(1))
# link12.Add(nodes.Get(2))

# devices12 = point_to_point.Install(link12)