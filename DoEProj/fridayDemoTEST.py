#!/usr/bin/env python3
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/MitMReplayTest.py
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/fridayDemoTEST.py
from ns import ns


# ------------------------------------------------
# 1. Create two nodes
# ------------------------------------------------
def runTest(RunError, ErrorRate=0.2):
    nodes = ns.NodeContainer()
    nodes.Create(4)

    #this segment below is for making the graph
    anim = ns.AnimationInterface("DoEProj/NetworkGraphs/mitm-animation.xml")

    anim.SetConstantPosition(nodes.Get(0), 0.0, 20.0)
    anim.SetConstantPosition(nodes.Get(1), 50.0, 20.0)
    anim.SetConstantPosition(nodes.Get(2), 100.0, 20.0)
    anim.SetConstantPosition(nodes.Get(3), 100.0, 20.0)


    anim.UpdateNodeDescription(nodes.Get(0), "Source")
    anim.UpdateNodeDescription(nodes.Get(1), "Controller")
    anim.UpdateNodeDescription(nodes.Get(2), "DigiTwin")
    anim.UpdateNodeDescription(nodes.Get(3), "PhysTwin")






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

    linkSource2Controller = ns.NodeContainer()
    linkSource2Controller.Add(nodes.Get(0))
    linkSource2Controller.Add(nodes.Get(1))

    devicesS2C = point_to_point.Install(linkSource2Controller)

    # Node 1 <-> Node 2
    linkController2DigiTwin = ns.NodeContainer()
    linkController2DigiTwin .Add(nodes.Get(1))
    linkController2DigiTwin .Add(nodes.Get(2))

    devicesC2DT = point_to_point.Install(linkController2DigiTwin)

    linkController2PhysTwin = ns.NodeContainer()
    linkController2PhysTwin .Add(nodes.Get(1))
    linkController2PhysTwin .Add(nodes.Get(3))

    devicesC2PT = point_to_point.Install(linkController2PhysTwin)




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

    interfacesSou2Con = address.Assign(devicesS2C)

    address.SetBase(
        ns.Ipv4Address("10.1.2.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfacesCon2DigiTwin = address.Assign(devicesC2DT)

    address.SetBase(
        ns.Ipv4Address("10.1.3.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfacesCon2PhysTwin = address.Assign(devicesC2PT)

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables() #this is to help controller with its multiple connections



#----- apps zone 
    #
    # TCP reciver
    #
    digi_port = 4999
    phys_port = 4998

    digi_address = ns.InetSocketAddress( #this is the local one, need a remote one
        ns.Ipv4Address.GetAny(),
        digi_port
    ).ConvertTo()

    phys_address = ns.InetSocketAddress(
        ns.Ipv4Address.GetAny(),
        phys_port
    ).ConvertTo()

    #LoggingPacketSink

    digi_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        digi_address

    )


    phys_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        phys_address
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
    digi_app = digi_helper.Install(nodes.Get(2))
    phys_app = phys_helper.Install(nodes.Get(3))

    digi_app.Start(ns.Seconds(1.0))
    digi_app.Stop(ns.Seconds(10.0))

    phys_app.Start(ns.Seconds(1.0))
    phys_app.Stop(ns.Seconds(10.0))


    digi_remote_address = ns.InetSocketAddress(
        interfacesCon2DigiTwin.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        4999
    ).ConvertTo()

    phys_remote_address = ns.InetSocketAddress(
        interfacesCon2PhysTwin.GetAddress(1),
        4998
    ).ConvertTo()  
    # ------------------------------------------------
    # 5. TCP MITM receiver
    # ------------------------------------------------

    portMan = 5000


    victim_remote_address = ns.InetSocketAddress(
        interfacesCon2DigiTwin.GetAddress(1),
        4999
    ).ConvertTo()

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

    portPhys = 5001

    MitM_phys_sink_address = ns.InetSocketAddress(
        ns.Ipv4Address.GetAny(),
        portPhys
    ).ConvertTo()

    MitM_phys_sink_helper = ns.replayAttackHelper(
        "ns3::TcpSocketFactory",
        MitM_phys_sink_address,
        phys_remote_address
    )

    MitM_phys_sink_app = MitM_phys_sink_helper.Install(nodes.Get(1))

    MitM_phys_sink_app.Start(ns.Seconds(1.0))
    MitM_phys_sink_app.Stop(ns.Seconds(10.0))


    # ------------------------------------------------
    # 6. TCP sender
    # ------------------------------------------------
    # Sebas code

    # Controller IP address for the sender to target
    controller_ip = interfacesSou2Con.GetAddress(1)


    # TCP sender must send packets to its respective twins depending on its port

    # Sender 1: Digi Twin (Port 5000)

    # Telling the controller where to send its packets to the Digi Twin
    sender_digi_remote_address = ns.InetSocketAddress(
        controller_ip,
        5000
    ).ConvertTo()

    sender_digi = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        sender_digi_remote_address
    )
    # Send 100 KB total
    sender_digi.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(100_000)
    )

    sender_digi_app = sender_digi.Install(nodes.Get(0))

    sender_digi_app.Start(ns.Seconds(1.0))
    sender_digi_app.Stop(ns.Seconds(10.0))

    
    #Sender 2: Physical Twin (Port 5001)

    # Telling the controller where to send its packets to the Physical Twin
    sender_phys_remote_address = ns.InetSocketAddress(
        controller_ip,
        5001
    ).ConvertTo()


    sender_phys = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        sender_phys_remote_address
    )
    # Send 100 KB total
    sender_phys.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(100_000)
    )

    sender_phys_app = sender_phys.Install(nodes.Get(0))

    sender_phys_app.Start(ns.Seconds(1.0))
    sender_phys_app.Stop(ns.Seconds(10.0))

    # senPort = 5001
    # remote_address = ns.InetSocketAddress(
    #     interfacesSen2MitM.GetAddress(1),
    #     senPort
    # ).ConvertTo()


    
    # sender_remote_address = ns.InetSocketAddress(
    #     interfacesSen2MitM.GetAddress(1),
    #     5000
    # ).ConvertTo()

    # sender = ns.BulkSendHelper(
    #     "ns3::TcpSocketFactory",
    #     sender_remote_address
    # )

    # # Send 100 KB total
    # sender.SetAttribute(
    #     "MaxBytes",
    #     ns.UintegerValue(100_000)
    # )

    # sender_app = sender.Install(nodes.Get(0))

    # sender_app.Start(ns.Seconds(1.0))
    # sender_app.Stop(ns.Seconds(10.0))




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

        point_to_point.EnablePcap("tcp-replay-attack-Sender-2-MitM-No-Error", devicesS2C)
        point_to_point.EnablePcap("tcp-replay-attack-MitM-2-Receiver-No-Error", devicesC2DT)


        ns.Simulator.Run()

        digi_bytes = digi_app.Get(0).GetTotalRx()
        phys_bytes = phys_app.Get(0).GetTotalRx()
        print(f"[TEST] Bytes received on DigiTwin (port {digi_port}): {digi_bytes}")
        print(f"[TEST] Bytes received on PhysTwin (port {phys_port}): {phys_bytes}")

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

        devicesS2C.Get(1).SetAttribute(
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


        devicesC2DT.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_man)
        )

        point_to_point.EnablePcap(f"CHECKtcp-replay-attack-Sender-2-MitM-With-{round(ErrorRate * 100,2)}%-Error", devicesS2C)
        point_to_point.EnablePcap(f"tcp-replay-attack-MitM-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devicesC2DT)


        print("Starting Noisy TCP simulation...")



        ns.Simulator.Run()

        print("Noisy TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())
        ns.Simulator.Destroy()
    return

runTest(RunError=False)
runTest(RunError=True)