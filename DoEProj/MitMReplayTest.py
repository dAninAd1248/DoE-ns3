#!/usr/bin/env python3
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/MitMReplayTest.py
from ns import ns


# ------------------------------------------------
# 1. Create two nodes
# ------------------------------------------------
def runTest(RunError, ErrorRate=0.2):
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


    #ima put the error rate to add a metric, seems pretty technical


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
    victim_port = 4999

    sink_address = ns.InetSocketAddress( #this is the local one, need a remote one
        ns.Ipv4Address.GetAny(),
        4999
    ).ConvertTo()

    #LoggingPacketSink

    sink_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        sink_address

    )

    # victim_sink = ns.ApplicationHelper("ns3::LoggingPacketSink")
    # victim_sink.SetAttribute(
    #     "Protocol",
    #     ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    # )
    # victim_sink.SetAttribute(
    #     "Local",
    #     ns.AddressValue(
    #         ns.InetSocketAddress(ns.Ipv4Address.GetAny(), victim_port).ConvertTo()
    #     ),
    # )


    # sink_app = victim_sink.Install(nodes.Get(2))
    sink_app = sink_helper.Install(nodes.Get(2))

    sink_app.Start(ns.Seconds(1.0))
    sink_app.Stop(ns.Seconds(10.0))


    victim_remote_address = ns.InetSocketAddress(
        interfacesMitM2Rec.GetAddress(1),
        4999
    ).ConvertTo()
    # ------------------------------------------------
    # 5. TCP MITM receiver
    # ------------------------------------------------

    portMan = 5000

    MitM_sink_address = ns.InetSocketAddress( #this is the local one, need a remote one
        ns.Ipv4Address.GetAny(),
        portMan
    ).ConvertTo()


    # dummy_remote = ns.InetSocketAddress(
    #     ns.Ipv4Address("127.0.0.1"),
    #     65535
    # ).ConvertTo()
    # reciverAddress = ns.InetSocketAddress(
    #     interfacesMitM2Rec.GetAddress(1),
    #     port
    # ).ConvertTo()
    MitM_sink_helper = ns.replayAttackHelper(
        "ns3::TcpSocketFactory",
        MitM_sink_address,
        victim_remote_address
    )


    MitM_sink_app = MitM_sink_helper.Install(nodes.Get(1))

    MitM_sink_app.Start(ns.Seconds(1.0))
    MitM_sink_app.Stop(ns.Seconds(10.0))


    # ------------------------------------------------
    # 6. TCP sender
    # ------------------------------------------------
    # senPort = 5001
    # remote_address = ns.InetSocketAddress(
    #     interfacesSen2MitM.GetAddress(1),
    #     senPort
    # ).ConvertTo()

    sender_remote_address = ns.InetSocketAddress(
        interfacesSen2MitM.GetAddress(1),
        5000
    ).ConvertTo()

    sender = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        sender_remote_address
    )

    # Send 100 KB total
    sender.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(100_000)
    )

    sender_app = sender.Install(nodes.Get(0))

    sender_app.Start(ns.Seconds(1.0))
    sender_app.Stop(ns.Seconds(10.0))




    #---error rates

    # error_model = ns.RateErrorModel()

    # error_model.SetAttribute(
    #     "ErrorUnit",
    #     ns.EnumValue(ns.RateErrorModel.ERROR_UNIT_PACKET)
    # )



    # ------------------------------------------------
    # 7. Run simulation
    # ------------------------------------------------

    ns.Simulator.Stop(ns.Seconds(10.0))

    if(RunError == False):

        print("Starting Noisless TCP simulation...")

        point_to_point.EnablePcap("tcp-replay-attack-Sender-2-MitM-No-Error", devices01)
        point_to_point.EnablePcap("tcp-replay-attack-MitM-2-Receiver-No-Error", devices12)


        ns.Simulator.Run()

        print("Noiseless TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())
        ns.Simulator.Destroy()


    else:

        error_mode_Sen_2_man = ns.CreateObject[ns.RateErrorModel]()

        error_mode_Sen_2_man.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Sen_2_man.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )# <--- to make a note, if this is not set, the error model assumes its default behavior
        #that is, it runs the error rate on every single byte in the packet. If one is wrong, the whole packet gets dropped
        #   This is bad for our big packets, so we use set unit to set a less aggressive behaviorm

        #   The the above method sets our error unit to the packet, rather than the individual byte. Which is pr
        
        #ask prof which one is better


        #we put these at the end of each "path". Which is good, cause our traffic goes one way

        devices01.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_man)
        )


        # error_mode_Man_2_Rec = ns.CreateObject[ns.RateErrorModel]()

        # error_mode_Man_2_Rec.SetAttribute(
        #     "ErrorRate",
        #     ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        # )

        # error_mode_Man_2_Rec.SetUnit(
        #     ns.RateErrorModel.ERROR_UNIT_PACKET
        # )


        devices12.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_man)
        )

        point_to_point.EnablePcap(f"CHECKtcp-replay-attack-Sender-2-MitM-With-{round(ErrorRate * 100,2)}%-Error", devices01)
        point_to_point.EnablePcap(f"tcp-replay-attack-MitM-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices12)


        print("Starting Noisy TCP simulation...")



        ns.Simulator.Run()

        print("Noisy TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())
        ns.Simulator.Destroy()
    return

runTest(RunError=False)
runTest(RunError=True)