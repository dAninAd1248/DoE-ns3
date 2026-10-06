#!/usr/bin/env python3
import cppyy
from ns import ns
ns.RngSeedManager.SetSeed(42)
ns.RngSeedManager.SetRun(1)

def runTest(RunError, ErrorRate=0.2):
    # ------------------------------------------------
    # 1. Create nodes: Source -> MITM 1 / MITM 2 -> Receiver
    # ------------------------------------------------

    nodes = ns.NodeContainer()
    nodes.Create(4)
    source = nodes.Get(0)
    mitm1 = nodes.Get(1)
    mitm2 = nodes.Get(2)
    receiver = nodes.Get(3)


    # ------------------------------------------------
    # 2. Point-to-point links between nodes
    # ------------------------------------------------

    point_to_point = ns.PointToPointHelper()
    point_to_point.SetDeviceAttribute("DataRate", ns.StringValue("5Mbps"))
    point_to_point.SetChannelAttribute("Delay", ns.StringValue("2ms"))

    # Source <-> MITM 1
    link_source_mitm1 = ns.NodeContainer()
    link_source_mitm1.Add(source)
    link_source_mitm1.Add(mitm1)
    devices_source_mitm1 = point_to_point.Install(link_source_mitm1)

    # Source <-> MITM 2
    link_source_mitm2 = ns.NodeContainer()
    link_source_mitm2.Add(source)
    link_source_mitm2.Add(mitm2)
    devices_source_mitm2 = point_to_point.Install(link_source_mitm2) 

    # MITM 1 <-> Receiver
    link_mitm1_receiver = ns.NodeContainer()
    link_mitm1_receiver.Add(mitm1)
    link_mitm1_receiver.Add(receiver)
    devices_mitm1_receiver = point_to_point.Install(link_mitm1_receiver) 

    # MITM 2 <-> Receiver
    link_mitm2_receiver = ns.NodeContainer()
    link_mitm2_receiver.Add(mitm2)
    link_mitm2_receiver.Add(receiver)
    devices_mitm2_receiver = point_to_point.Install(link_mitm2_receiver)


    # ------------------------------------------------
    # 3. Install Mobility & TCP/IP stack
    # ------------------------------------------------

    mobility = ns.MobilityHelper()
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)

    anim = ns.AnimationInterface("DoEProj/NetworkGraphs/mitm-interpolation-animation.xml")
    anim.SetConstantPosition(source, 0.0, 20.0)
    anim.SetConstantPosition(mitm1, 40.0, 10.0)
    anim.SetConstantPosition(mitm2, 40.0, 30.0)
    anim.SetConstantPosition(receiver, 100.0, 20.0)

    anim.UpdateNodeDescription(source, "Source")
    anim.UpdateNodeDescription(mitm1, "MITM 1")
    anim.UpdateNodeDescription(mitm2, "MITM 2")
    anim.UpdateNodeDescription(receiver, "Receiver")

    internet = ns.InternetStackHelper()
    internet.Install(nodes)


    # ------------------------------------------------
    # 4. Assign IP addresses
    # ------------------------------------------------

    address = ns.Ipv4AddressHelper()

    address.SetBase(ns.Ipv4Address("10.1.1.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesSourceToMitm1 = address.Assign(devices_source_mitm1)

    address.SetBase(ns.Ipv4Address("10.1.2.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesSourceToMitm2 = address.Assign(devices_source_mitm2)

    address.SetBase(ns.Ipv4Address("10.1.3.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesMitm1ToReceiver = address.Assign(devices_mitm1_receiver)

    address.SetBase(ns.Ipv4Address("10.1.4.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesMitm2ToReceiver = address.Assign(devices_mitm2_receiver)

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()

    # TCP receiver on Receiver node
    remote_port = 6000
    victim_port = 6000
    # remote_sink_address = ns.InetSocketAddress(ns.Ipv4Address.GetAny(), remote_port).ConvertTo()
    # sink_helper = ns.PacketSinkHelper("ns3::TcpSocketFactory", remote_sink_address)
    sink_helper = ns.ApplicationHelper("ns3::LoggingPacketSink")
    sink_helper.SetAttribute(
        "Protocol",
        ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    )
    sink_helper.SetAttribute(
        "Local",
        ns.AddressValue(
            ns.InetSocketAddress(ns.Ipv4Address.GetAny(), victim_port).ConvertTo()
    ),
)


    sink_app = sink_helper.Install(receiver)
    sink_app.Start(ns.Seconds(1.0))
    sink_app.Stop(ns.Seconds(40.0))


    # ------------------------------------------------
    # 5. MITM Applications (MITM 1 & MITM 2 forwarding)
    # ------------------------------------------------

    mitm_port = 5000

    mitm_local_address = ns.InetSocketAddress(ns.Ipv4Address.GetAny(), mitm_port).ConvertTo()

    receiver_target_address1 = ns.InetSocketAddress(
        interfacesMitm1ToReceiver.GetAddress(1), remote_port
    ).ConvertTo()

    receiver_target_address2 = ns.InetSocketAddress(
        interfacesMitm2ToReceiver.GetAddress(1), remote_port
    ).ConvertTo()

    mitm1_helper = ns.replayAttackHelper(
        "ns3::TcpSocketFactory", mitm_local_address, receiver_target_address1
    )
    # RemoteA/RemoteB are identical here, so disable the app's own 5s toggle;
    # the Python-driven 10s interface toggle below is the only switch that matters.
    # mitm1_helper.SetAttribute("SwitchInterval", ns.TimeValue(ns.Seconds(100.0)))
    mitm1_app = mitm1_helper.Install(mitm1)
    mitm1_app.Start(ns.Seconds(1.0))
    mitm1_app.Stop(ns.Seconds(40.0))



    mitm2_helper = ns.ApplicationHelper("ns3::MitmByteFillApplication")
    mitm2_helper.SetAttribute("Local", ns.AddressValue(mitm_local_address))
    mitm2_helper.SetAttribute("Remote", ns.AddressValue(receiver_target_address2))
    mitm2_app = mitm2_helper.Install(mitm2)
    mitm2_app.Start(ns.Seconds(1.0))
    mitm2_app.Stop(ns.Seconds(40.0))


    # ------------------------------------------------
    # Toggle interface state via Source's Ipv4 stack every 10s
    # ------------------------------------------------

    ipv4_source = source.GetObject[ns.Ipv4]()
    if_index_m1 = ipv4_source.GetInterfaceForDevice(devices_source_mitm1.Get(0))
    if_index_m2 = ipv4_source.GetInterfaceForDevice(devices_source_mitm2.Get(0))

    is_m1_active = True
    ipv4_source.SetDown(if_index_m2)

    def toggle_mitm():
        nonlocal is_m1_active
        
        now = ns.Simulator.Now().GetSeconds()
        if now >= 40.0:
            return
        
        if is_m1_active:
            ipv4_source.SetDown(if_index_m1)
            ipv4_source.SetUp(if_index_m2)
            is_m1_active = False
        else:
            ipv4_source.SetDown(if_index_m2)
            ipv4_source.SetUp(if_index_m1)
            is_m1_active = True
            
        ns.Ipv4GlobalRoutingHelper.RecomputeRoutingTables()
        schedule_next_toggle()

    def schedule_next_toggle():
        next_time = ns.Simulator.Now().GetSeconds() + 10.0

        if next_time >= 40.0:
            return
        cb = cppyy.gbl.std.function['void()'](toggle_mitm)
        ns.Simulator.Schedule(ns.Seconds(10.0), cb)

    schedule_next_toggle()


    # ------------------------------------------------
    # 6. TCP senders on Source (one per MITM path; only the one whose
    #    interface is up can actually deliver, so traffic follows the toggle)
    # ------------------------------------------------

    sender1 = ns.ApplicationHelper("ns3::LoggingBulkSendApplication")
    sender1.SetAttribute(
        "Protocol",
        ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    )
    sender1.SetAttribute(
        "Remote",
        ns.AddressValue(
            ns.InetSocketAddress( interfacesSourceToMitm1.GetAddress(1), mitm_port).ConvertTo()
        ),
    )
    # sender1.SetAttribute("MaxBytes", ns.UintegerValue(4096))
    # sender1.SetAttribute("SendSize", ns.UintegerValue(512))
    sender1_app = sender1.Install(source)

    # sender1 = ns.BulkSendHelper("ns3::TcpSocketFactory", remote_address1)
    # sender1.SetAttribute("MaxBytes", ns.UintegerValue(0))

    # sender1_app = BulkSendHelper1.Install(source)
    sender1_app.Start(ns.Seconds(2.0))
    sender1_app.Stop(ns.Seconds(40.0))

    sender2 = ns.ApplicationHelper("ns3::LoggingBulkSendApplication")
    sender2.SetAttribute(
        "Protocol",
        ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    )
    sender2.SetAttribute(
        "Remote",
        ns.AddressValue(
            ns.InetSocketAddress( interfacesSourceToMitm2.GetAddress(1), mitm_port).ConvertTo()
        ),
    )
    # sender2.SetAttribute("MaxBytes", ns.UintegerValue(4096))
    # sender2.SetAttribute("SendSize", ns.UintegerValue(512))
    sender2_app = sender2.Install(source)
    sender2_app.Start(ns.Seconds(2.0))
    sender2_app.Stop(ns.Seconds(40.0))


    # ------------------------------------------------
    # 7. Run simulation
    # ------------------------------------------------
    ns.Simulator.Stop(ns.Seconds(40.0))


    if (RunError == False):
        print("Starting Noiseless TCP MITM 4-node dual MitM simulation...")

        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-Sender-2-MitM1-Noiseless", devices_source_mitm1)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-MitM1-2-Receiver-With-Noiseless", devices_mitm1_receiver)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-Sender-2-Mitm2-Noiseless", devices_source_mitm2)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-MitM2-2-Receiver-Noiseless", devices_mitm2_receiver)

        ns.Simulator.Run()

        print("Noiseless TCP dual MITM simulation finished.")
        ns.Simulator.Destroy()
    else:
        print("Starting Noisy TCP MITM 4-node dual MitM simulation...")

        error_mode_Sen_2_man1 = ns.CreateObject[ns.RateErrorModel]() 
        error_mode_Man1_2_Rec =  ns.CreateObject[ns.RateErrorModel]()
        error_mode_Sen_2_man2 =  ns.CreateObject[ns.RateErrorModel]()
        error_mode_Man2_2_Rec = ns.CreateObject[ns.RateErrorModel]()

        error_mode_Sen_2_man1.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Sen_2_man1.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )# <--- to make a note, if this is not set, the error model assumes its default behavior
        #that is, it runs the error rate on every single byte in the packet. If one is wrong, the whole packet gets dropped
        #   This is bad for our big packets, so we use set unit to set a less aggressive behaviorm

        #   The the above method sets our error unit to the packet, rather than the individual byte. Which is pr
        
        #ask prof which one is better


        #we put these at the end of each "path". Which is good, cause our traffic goes one way

        devices_source_mitm1.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_man1)
        )

        #-----  this is getting confusing, separating them
        # error_mode_Man_2_Rec = ns.CreateObject[ns.RateErrorModel]()

        error_mode_Man1_2_Rec.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Man1_2_Rec.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )


        devices_mitm1_receiver.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Man1_2_Rec)
        )

        #-- sender to man2
        error_mode_Sen_2_man2.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Sen_2_man2.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )


        devices_source_mitm2.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_man2)
        )

        #-

        error_mode_Man2_2_Rec.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate))

        error_mode_Man2_2_Rec.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )

        devices_mitm2_receiver.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Man2_2_Rec)
        )

        # devices_mitm1_receiver

        # devices_mitm2_receiver

        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-Sender-2-MitM1-With-{round(ErrorRate * 100,2)}%-Error", devices_source_mitm1)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-MitM1-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices_mitm1_receiver)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-Sender-2-Mitm2-With-{round(ErrorRate * 100,2)}%-Error", devices_source_mitm2)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/dual-mitm-tcp-replay-attack-MitM2-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices_mitm2_receiver)

        print("Starting Noisy TCP simulation...")



        ns.Simulator.Run()

        print("Noisy TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())
        ns.Simulator.Destroy()
        print("Simulator destroyed successfully")
    return


#mitm 1 has replay
runTest(RunError=False)

runTest(RunError=True, ErrorRate=0.01)

runTest(RunError=True, ErrorRate=0.05)

runTest(RunError=True, ErrorRate=0.1)

runTest(RunError=True, ErrorRate=0.2)


