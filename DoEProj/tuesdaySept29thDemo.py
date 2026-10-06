#!/usr/bin/env python3
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/MitMReplayTest.py
from networkx import nodes

from ns import ns


# ------------------------------------------------
# 1. Create two nodes
# ------------------------------------------------
def runTest(RunError, ErrorRate=0.2):
    nodes = ns.NodeContainer()
    nodes.Create(6)

    print("Created nodes:")
    sender = nodes.Get(0)
    gateway = nodes.Get(1)
    router = nodes.Get(2)
    digiTwin = nodes.Get(3)
    microGrid = nodes.Get(4)
    misc = nodes.Get(4)
    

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

    linkSource2Gateway = ns.NodeContainer()

    linkSource2Gateway.Add(sender)
    linkSource2Gateway.Add(gateway)

    devicesS2G = point_to_point.Install(linkSource2Gateway)


    linkGateway2Router = ns.NodeContainer()
    
    linkGateway2Router.Add(gateway)
    linkGateway2Router.Add(router)

    devicesG2R = point_to_point.Install(linkGateway2Router)

    # Node 1 <-> Node 2
    linkRouter2DigiTwin = ns.NodeContainer()
    linkRouter2DigiTwin.Add(router)
    linkRouter2DigiTwin.Add(digiTwin)

    devicesR2DT = point_to_point.Install(linkRouter2DigiTwin)

    linkRouter2MicroGrid = ns.NodeContainer()
    linkRouter2MicroGrid.Add(router)
    linkRouter2MicroGrid.Add(microGrid)

    devicesR2MG = point_to_point.Install(linkRouter2MicroGrid)


    # linkRouter2Misc = ns.NodeContainer()
    # linkRouter2Misc.Add(router)
    # linkRouter2Misc.Add(misc)

    # devicesC2M = point_to_point.Install(linkRouter2Misc) ### ill leave this for thursday's showcase since i also want to do custom packet routing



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

    interfacesSou2Gate = address.Assign(devicesS2G)

    address.SetBase(
        ns.Ipv4Address("10.1.2.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfacesGate2Router = address.Assign(devicesG2R)

    address.SetBase(
        ns.Ipv4Address("10.1.3.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfacesRoute2MicroGrid = address.Assign(devicesR2MG)

    address.SetBase(
        ns.Ipv4Address("10.1.4.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfacesRoute2DigiTwin = address.Assign(devicesR2DT)

    # address.SetBase(
    #     ns.Ipv4Address("10.1.5.0"),
    #     ns.Ipv4Mask("255.255.255.0")
    # )

    # interfacesRoute2DigiTwin = address.Assign(devicesR2M) #for the misc node

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables() #this is to help Router with its multiple connections

    mobility = ns.MobilityHelper()
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)

    anim = ns.AnimationInterface("DoEProj/NetworkGraphs/microGridSept29thDemo.xml")

    anim.SetConstantPosition(sender, 0.0, 20.0)
    anim.SetConstantPosition(gateway, 25.0, 20.0)
    anim.SetConstantPosition(router, 50.0, 20.0)
    anim.SetConstantPosition(digiTwin, 100.0, 10.0)
    anim.SetConstantPosition(microGrid, 100.0, 30.0)
    # anim.SetConstantPosition(misc, 100.0, 50.0)




    anim.UpdateNodeDescription(sender, "Source")
    anim.UpdateNodeDescription(gateway, "Gateway")
    anim.UpdateNodeDescription(router, "Router")
    anim.UpdateNodeDescription(digiTwin, "DigiTwin")
    anim.UpdateNodeDescription(microGrid, "MicroGrid")
    # anim.UpdateNodeDescription(misc, "Misc. services")




#----- apps zone 
    #
    # digi reciver
    #
    digi_port = 4998

    digi_address = ns.InetSocketAddress( #this is the local one, need a remote one
        ns.Ipv4Address.GetAny(),
        digi_port
    ).ConvertTo()

    #LoggingPacketSink

    digi_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        digi_address

    )
    digi_app = digi_helper.Install(digiTwin)

    digi_app.Start(ns.Seconds(1.0))
    digi_app.Stop(ns.Seconds(10.0))


    digi_remote_address = ns.InetSocketAddress(
        interfacesRoute2DigiTwin.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        digi_port
    ).ConvertTo()




    ###--- microGrid reciever

    microGrid_port = 4999
    
    microGrid_address = ns.InetSocketAddress( #this is the local one, need a remote one
        ns.Ipv4Address.GetAny(),
        microGrid_port
    ).ConvertTo()

    #LoggingPacketSink

    microGrid_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        microGrid_address

    )

    microGrid_app = microGrid_helper.Install(microGrid)

    microGrid_app.Start(ns.Seconds(1.0))
    microGrid_app.Stop(ns.Seconds(10.0))


    microGrid_remote_address = ns.InetSocketAddress(
        interfacesRoute2MicroGrid.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        microGrid_port
    ).ConvertTo()
    # ------------------------------------------------
    # 5. TCP MITM receiver
    # ------------------------------------------------

    localRouterMicroGridPort = 5000
    localRouterdigiTwinPort = 5001


    router_microGrid_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        localRouterMicroGridPort
    ).ConvertTo()

    router_digi_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        localRouterdigiTwinPort
    ).ConvertTo()


 

    router_sink_helper = ns.ControllerApplicationHelper( 
        "ns3::TcpSocketFactory",
        router_microGrid_local_address,
        router_digi_local_address,
        microGrid_remote_address,
        digi_remote_address
    )
#RouterApplicationHelper(const std::string& protocol, const Address& localAddressPhys,const Address& localAddressDigi, const Address& remoteDigiAddress, const Address& remotePhysAddress)

    router_sink_app = router_sink_helper.Install(router)

    router_sink_app.Start(ns.Seconds(1.0))
    router_sink_app.Stop(ns.Seconds(10.0))


    # ------------------------------------------------
    # Setting up the gateway
    # ------------------------------------------------

    gateway_2_router_microGrid_remote_address = ns.InetSocketAddress(
        interfacesGate2Router.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        localRouterMicroGridPort
    ).ConvertTo()


    gateway_2_Digi_router_address = ns.InetSocketAddress(
        interfacesGate2Router.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        localRouterdigiTwinPort
    ).ConvertTo()


    localGatewayMicroGridPort = 5000
    localGatewaydigiTwinPort = 5001


    gateway_microGrid_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        localGatewayMicroGridPort
    ).ConvertTo()

    gateway_digi_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        localGatewaydigiTwinPort
    ).ConvertTo()


 

    gateway_sink_helper = ns.ControllerApplicationHelper( 
        "ns3::TcpSocketFactory",
        gateway_microGrid_local_address,
        gateway_digi_local_address,
        gateway_2_router_microGrid_remote_address,
        gateway_2_Digi_router_address
    )

    gateway_sink_app = gateway_sink_helper.Install(gateway)

    gateway_sink_app.Start(ns.Seconds(1.0))
    gateway_sink_app.Stop(ns.Seconds(10.0))




    #--------------------
    # set up the source
    #--------------------


    sender_2_Gateway_microGrid_remote_address = ns.InetSocketAddress(
        interfacesSou2Gate.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        localGatewayMicroGridPort
    ).ConvertTo()



    sender_2_Gateway_digiTwin_remote_address = ns.InetSocketAddress(
        interfacesSou2Gate.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        localGatewaydigiTwinPort
    ).ConvertTo()

    #The microgrid part on the gateway

    sender2gateway2microGridHelper = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        sender_2_Gateway_microGrid_remote_address
    )

    # Send 100 KB total
    sender2gateway2microGridHelper.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(100_000)
    )

    gateway2router2microGrid_app = sender2gateway2microGridHelper.Install(sender)

    gateway2router2microGrid_app.Start(ns.Seconds(1.0))
    gateway2router2microGrid_app.Stop(ns.Seconds(10.0))

    #The digital part on the gateway


    sender2gateway2digiTwinHelper = ns.BulkSendHelper(
        "ns3::TcpSocketFactory",
        sender_2_Gateway_digiTwin_remote_address
    )

    # Send 100 KB total
    sender2gateway2digiTwinHelper.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(100_000)
    )

    sender2gateway2digiTwinApp = sender2gateway2digiTwinHelper.Install(sender)

    sender2gateway2digiTwinApp.Start(ns.Seconds(1.0))
    sender2gateway2digiTwinApp.Stop(ns.Seconds(10.0))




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

        point_to_point.EnablePcap("DoEProj/pcapFiles/microGridTuesdayDemo/Sender-2-Gateway", devicesS2G)
        point_to_point.EnablePcap("DoEProj/pcapFiles/microGridTuesdayDemo/Gateway-2-Router", devicesG2R)
        point_to_point.EnablePcap("DoEProj/pcapFiles/microGridTuesdayDemo/Router-2-DigitalTwin", devicesR2DT)
        point_to_point.EnablePcap("DoEProj/pcapFiles/microGridTuesdayDemo/Router-2-MicroGrid", devicesR2MG)



        ns.Simulator.Run()

        print("Noiseless TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())


        ns.Simulator.Destroy()


    # else:

    #     error_mode_Sen_2_man = ns.CreateObject[ns.RateErrorModel]()

    #     error_mode_Sen_2_man.SetAttribute(
    #         "ErrorRate",
    #         ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
    #     )

    #     error_mode_Sen_2_man.SetUnit(
    #         ns.RateErrorModel.ERROR_UNIT_PACKET
    #     )# <--- to make a note, if this is not set, the error model assumes its default behavior
    #     #that is, it runs the error rate on every single byte in the packet. If one is wrong, the whole packet gets dropped
    #     #   This is bad for our big packets, so we use set unit to set a less aggressive behaviorm

    #     #   The the above method sets our error unit to the packet, rather than the individual byte. Which is pr
        
    #     #ask prof which one is better


    #     #we put these at the end of each "path". Which is good, cause our traffic goes one way

    #     devices01.Get(1).SetAttribute(
    #         "ReceiveErrorModel",
    #         ns.PointerValue(error_mode_Sen_2_man)
    #     )


    #     # error_mode_Man_2_Rec = ns.CreateObject[ns.RateErrorModel]()

    #     # error_mode_Man_2_Rec.SetAttribute(
    #     #     "ErrorRate",
    #     #     ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
    #     # )

    #     # error_mode_Man_2_Rec.SetUnit(
    #     #     ns.RateErrorModel.ERROR_UNIT_PACKET
    #     # )


    #     devices12.Get(1).SetAttribute(
    #         "ReceiveErrorModel",
    #         ns.PointerValue(error_mode_Sen_2_man)
    #     )

    #     point_to_point.EnablePcap(f"CHECKtcp-replay-attack-Sender-2-MitM-With-{round(ErrorRate * 100,2)}%-Error", devices01)
    #     point_to_point.EnablePcap(f"tcp-replay-attack-MitM-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices12)


    #     print("Starting Noisy TCP simulation...")



    #     ns.Simulator.Run()

    #     print("Noisy TCP simulation finished.")
    #     print("Ended at:", ns.Simulator.Now().GetSeconds())
    #     ns.Simulator.Destroy()
    return

runTest(RunError=False)