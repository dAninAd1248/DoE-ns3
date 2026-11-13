from ns import ns


nodes = ns.NodeContainer()
nodes.Create(2)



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


internet = ns.InternetStackHelper()
internet.Install(nodes)


devices = point_to_point.Install(nodes)

address = ns.Ipv4AddressHelper()

address.SetBase(
    ns.Ipv4Address("10.1.1.0"),
    ns.Ipv4Mask("255.255.255.0")
)

interfaces = address.Assign(devices)







port = 5000
remote = ns.InetSocketAddress(
    interfaces.GetAddress(1), #this is to send the next node
    port
).ConvertTo()

senderHelper = ns.StringSenderHelper(remote)

senderHelper.SetAttribute(
    "Message",
    ns.StringValue("Hello from my ns-3 application!")
)

senderApp = senderHelper.Install(nodes.Get(0))



sink_address = ns.InetSocketAddress(
    ns.Ipv4Address.GetAny(),
    port
).ConvertTo()

sink_helper = ns.ApplicationHelper("ns3::LoggingPacketSink")
sink_helper.SetAttribute(
        "Protocol",
        ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    )
sink_helper.SetAttribute(
        "Local",
        ns.AddressValue(
            ns.InetSocketAddress(ns.Ipv4Address.GetAny(), port).ConvertTo()
    ),
    )
sink_app = sink_helper.Install(nodes.Get(1))

sink_app.Start(ns.Seconds(1.0))
sink_app.Stop(ns.Seconds(10.0))

senderApp.Start(ns.Seconds(1.0))
senderApp.Stop(ns.Seconds(10.0))
ns.Simulator.Run()
ns.Simulator.Destroy()
print("We done")
