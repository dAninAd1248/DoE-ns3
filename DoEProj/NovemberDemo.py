#!/usr/bin/env python3
# NS_LOG="ReplayMitMApplication=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/MitMReplayTest.py
from ns import ns
import argparse

import sys
# print(sys.argv, "\n\n")

# f"--testArgs={message}",
# f"--FilePath={fileName}",
# f"--Latency={network["latency_ms"]}",
# f"--Jitter={network["jitter_ms"]}",
# f"--PacketLoss={network["packet_loss_percent"]}",
# f"--Bandwidth={network["bandwidth_mbps"]}",
# f"--DataRate={network["dataRate_Mbps"]}",
# f"--Delay={network["Delay_ms"]}"



parser = argparse.ArgumentParser()
parser.add_argument("--testArgs", type=str, default=None)
parser.add_argument("--FilePath", type=str, default="DoEProj/appFileExecutionTestLogs/LogTest.txt")
parser.add_argument("--Latency", type=str)
parser.add_argument("--Jitter", type=str)
parser.add_argument("--PacketLoss", type=float)
parser.add_argument("--Bandwidth", type=str)
parser.add_argument("--DataRate", type=str)
parser.add_argument("--Delay", type=str)




args = parser.parse_args()

ErrorRate = args.PacketLoss

def runTest(RunError,args):

    # ------------------------------------------------
    # 1. Create two nodes
    # ------------------------------------------------
    nodes = ns.NodeContainer()
    nodes.Create(4)

    testArgs = args.testArgs #should name this better. testArgs == the message sent by the senderApp
    FilePath = args.FilePath
    DataRate = args.DataRate + "Mbps"
    delay = args.Delay + "ms"
    


    #this segment below is for making the graph

    # ------------------------------------------------
    # 2. Create point-to-point link
    # ------------------------------------------------

    point_to_point = ns.PointToPointHelper()

    point_to_point.SetDeviceAttribute(
        "DataRate",
        # ns.StringValue("5Mbps")
        ns.StringValue(DataRate)

    )

    point_to_point.SetChannelAttribute(
        "Delay",
        # ns.StringValue("2ms")
        ns.StringValue(delay)

    )

    linkSource2Gateway = ns.NodeContainer()
    linkSource2Gateway.Add(nodes.Get(0))
    linkSource2Gateway.Add(nodes.Get(1))

    devicesS2C = point_to_point.Install(linkSource2Gateway)

    # Node 1 <-> Node 2
    linkController2DigiTwin = ns.NodeContainer()
    linkController2DigiTwin.Add(nodes.Get(1))
    linkController2DigiTwin.Add(nodes.Get(2))

    devicesC2DT = point_to_point.Install(linkController2DigiTwin)

    linkController2PhysTwin = ns.NodeContainer()
    linkController2PhysTwin.Add(nodes.Get(1))
    linkController2PhysTwin.Add(nodes.Get(3))

    devicesC2PT = point_to_point.Install(linkController2PhysTwin)

    mobility = ns.MobilityHelper()
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)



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

    anim = ns.AnimationInterface("DoEProj/NetworkGraphs/NovemberMicroGrid.xml")
                                            #positions(Horizontal,vertical)
    anim.SetConstantPosition(nodes.Get(0), 0.0, 20.0)
    anim.SetConstantPosition(nodes.Get(1), 50.0, 20.0)
    anim.SetConstantPosition(nodes.Get(2), 80.0, 10.0)
    anim.SetConstantPosition(nodes.Get(3), 80.0, 30.0)


    anim.UpdateNodeDescription(nodes.Get(0), "Source")
    anim.UpdateNodeDescription(nodes.Get(1), "Router")
    anim.UpdateNodeDescription(nodes.Get(2), "DigiTwin Controller")
    anim.UpdateNodeDescription(nodes.Get(3), "Microgrid Controller")


#----- apps zone 
    #
    # digi reciver
    #



    digi_port = 4998



    #LoggingPacketSink
    if(testArgs != None): #in case no str message is given
        digi_helper = ns.ApplicationHelper("ns3::APILoggingPacketSink")
        digi_helper.SetAttribute(
                "Protocol",
                ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),)
        digi_helper.SetAttribute(
                "Local",
                ns.AddressValue(
                    ns.InetSocketAddress(ns.Ipv4Address.GetAny(), digi_port).ConvertTo()
            ),
            )
        digi_helper.SetAttribute(
            "FilePath",
            ns.StringValue(FilePath)
        )


        phys_helper = ns.ApplicationHelper("ns3::APILoggingPacketSink")
        phys_helper.SetAttribute(
                "Protocol",
                ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
            )
        phys_helper.SetAttribute(
                "Local",
                ns.AddressValue(
                    ns.InetSocketAddress(ns.Ipv4Address.GetAny(), phys_port).ConvertTo()
            ),
            )
        phys_helper.SetAttribute(
                "FilePath",
                ns.StringValue(FilePath)
            )
    else:
        digi_address = ns.InetSocketAddress( 
        ns.Ipv4Address.GetAny(),
        digi_port).ConvertTo()
        digi_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        digi_address)

        phys_address = ns.InetSocketAddress( 
        ns.Ipv4Address.GetAny(),
        phys_port).ConvertTo()

        phys_helper = ns.PacketSinkHelper(
        "ns3::TcpSocketFactory",
        phys_address)

    digi_app = digi_helper.Install(nodes.Get(2))

    digi_app.Start(ns.Seconds(1.0))
    digi_app.Stop(ns.Seconds(10.0))


    digi_remote_address = ns.InetSocketAddress(
        interfacesCon2DigiTwin.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        digi_port
    ).ConvertTo()





    ###--- phys reciever

    phys_port = 4999
    
    # phys_address = ns.InetSocketAddress( #this is the local one, need a remote one
    #     ns.Ipv4Address.GetAny(),
    #     phys_port
    # ).ConvertTo()

    #LoggingPacketSink
    # if(testArgs!= None):
    #     phys_helper = ns.ApplicationHelper("ns3::APILoggingPacketSink")
    #     phys_helper.SetAttribute(
    #             "Protocol",
    #             ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    #         )
    #     phys_helper.SetAttribute(
    #             "Local",
    #             ns.AddressValue(
    #                 ns.InetSocketAddress(ns.Ipv4Address.GetAny(), phys_port).ConvertTo()
    #         ),
    #         )
    #     phys_helper.SetAttribute(
    #             "FilePath",
    #             ns.StringValue(FilePath)
    #         )
    # else:
    #     phys_address = ns.InetSocketAddress( 
    #     ns.Ipv4Address.GetAny(),
    #     phys_port).ConvertTo()

    #     phys_helper = ns.PacketSinkHelper(
    #     "ns3::TcpSocketFactory",
    #     phys_address)
    phys_app = phys_helper.Install(nodes.Get(3))

    phys_app.Start(ns.Seconds(1.0))
    phys_app.Stop(ns.Seconds(10.0))


    phys_remote_address = ns.InetSocketAddress(
        interfacesCon2PhysTwin.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        phys_port
    ).ConvertTo()
    # ------------------------------------------------
    # 5. TCP MITM receiver
    # ------------------------------------------------

    physTwinPort = 5000
    digiTwinPort = 5001


    con_phys_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        physTwinPort
    ).ConvertTo()

    con_digi_local_address = ns.InetSocketAddress( #this is the local one used for the sink, need a remote one
        ns.Ipv4Address.GetAny(),
        digiTwinPort
    ).ConvertTo()


    # dummy_remote = ns.InetSocketAddress(
    #     ns.Ipv4Address("127.0.0.1"),
    #     65535
    # ).ConvertTo()

    con_sink_helper = ns.ControllerApplicationHelper( 
        "ns3::TcpSocketFactory",
        con_phys_local_address,
        con_digi_local_address,
        digi_remote_address,
        phys_remote_address
        
    )
#ControllerApplicationHelper(const std::string& protocol, const Address& localAddressPhys,const Address& localAddressDigi, const Address& remoteDigiAddress, const Address& remotePhysAddress)

    con_sink_app = con_sink_helper.Install(nodes.Get(1))

    con_sink_app.Start(ns.Seconds(1.0))
    con_sink_app.Stop(ns.Seconds(10.0))


    # ------------------------------------------------
    # 6. TCP sender
    # ------------------------------------------------

    if(testArgs!= None):
        sender_2_Phys_con_remote_address = ns.InetSocketAddress(
            interfacesSou2Con.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
            physTwinPort
        ).ConvertTo()

        senderPhys = ns.StringSenderHelper(sender_2_Phys_con_remote_address)
        # Send 100 KB total
        senderPhys.SetAttribute(
            "Message",
            ns.StringValue(testArgs)
        )

        senderPhys_app = senderPhys.Install(nodes.Get(0))

        senderPhys_app.Start(ns.Seconds(1.0))
        senderPhys_app.Stop(ns.Seconds(10.0))

    # digital sender 

    sender_2_Digi_con_address = ns.InetSocketAddress(
        interfacesSou2Con.GetAddress(1), #remembber, these interfaces have two nodes, so [0,1]
        digiTwinPort
    ).ConvertTo()


    if(testArgs != None):
        senderDigi = ns.StringSenderHelper(sender_2_Digi_con_address)

        # Send 100 KB total
        senderDigi.SetAttribute(
            "Message",
            ns.StringValue(testArgs)
        )

        senderDigi_app = senderDigi.Install(nodes.Get(0))

        senderDigi_app.Start(ns.Seconds(1.0))
        senderDigi_app.Stop(ns.Seconds(10.0))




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

        # point_to_point.EnablePcap("DoEProj/pcapFiles/NovemberDemo/Sender-2-controller", devicesS2C)
        # point_to_point.EnablePcap("DoEProj/pcapFiles/NovemberDemo/Controller-2-DigitalTwin", devicesC2DT)
        # point_to_point.EnablePcap("DoEProj/pcapFiles/NovemberDemo/Controller-2-PhysicalTwin", devicesC2PT)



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

runTest(RunError=False, args=args) #this is were daniel's inputs go
# runTest(RunError=True)


# CPPYY_UNCAUGHT_QUIET=1 NS_LOG="LoggingPacketSink=level_all|prefix_time|prefix_node|prefix_func|prefix_level" ./ns3 run DoEProj/NovemberDemo.py -- --testArgs="Voltage = 50MW. Current = 540MA. Phase = 120MA" --FilePath=DoEProj/appFileExecutionTestLogs/LogTest.txt 