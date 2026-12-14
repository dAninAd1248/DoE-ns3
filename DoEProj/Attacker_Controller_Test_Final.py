# NS_LOG="ControllerAttackerApplication=level_info" ./ns3 run DoEProj/Attacker_Controller_Test.py > data/controller_log.txt 2>&1
#!/usr/bin/env python3
import cppyy
import argparse
import os
import sys
import shutil
import subprocess
from pathlib import Path


from wcnps.analyze_duplicate_tcp_payloads import analyze_pcap
from ns import ns
ns.RngSeedManager.SetSeed(42)
ns.RngSeedManager.SetRun(1)

parser = argparse.ArgumentParser()
parser.add_argument("--testArgs", type=str, default=None)
parser.add_argument("--FilePath", type=str, default="DoEProj/capstoneLogs/LogTest.txt")
parser.add_argument("--Latency", type=str, default=None)  #this one is unused for now (i think this one is calculated by the tiemr I implemented last tiem)
parser.add_argument("--Jitter", type=str, default=None)  #this one is unused for now
parser.add_argument("--PacketLoss", type=float, default=None)  #this one is unused for now
parser.add_argument("--Bandwidth", type=str)  #this one is unused for now
parser.add_argument("--DataRate", type=str)
parser.add_argument("--Delay", type=str)
parser.add_argument("--MaxData_MB", type=int, default=200)
parser.add_argument("--SwitchTimerSec", type=int, default=5)
parser.add_argument( "--MessageCount",type=int,default=1)
parser.add_argument("--MessageIntervalSec",type=float,default=1.0)
parser.add_argument("--SimTime",type=int,default=40)


def str_to_bool(value):
    normalizedVal = value.strip().lower()
    if normalizedVal == "true":
        return True
    elif normalizedVal == "false":
        return False
    else:
        print(f"Received {value} as value")
        raise argparse.ArgumentTypeError("Expected true or false")
    
    
parser.add_argument("--ReplayAttack", type=str_to_bool, default=True)
parser.add_argument("--ReplayAmount", type=int, default=9)
parser.add_argument("--BytefillAttack", type=str_to_bool, default=True)

args = parser.parse_args()

animation_setting = os.environ.get("NS3_ENABLE_ANIMATION", "yes").strip().lower()
if animation_setting not in {"1", "true", "yes", "on", "0", "false", "no", "off"}:
    raise ValueError(
        "NS3_ENABLE_ANIMATION must be yes/no, true/false, on/off, or 1/0"
    )
animation_enabled = animation_setting in {"1", "true", "yes", "on"}



def recordNetworkMetrics(pcap_files, FilePath, duration):

    tshark = shutil.which("tshark")

    if tshark is None:
        raise RuntimeError("TShark not found")

    total_bytes = 0
    total_qualifying_frames = 0
    total_varying_frames = 0
    duplicate_varying_frames = 0

    for pcap in pcap_files:

        # Reuse existing duplication analysis
        (
            _,
            varying_duplicate_groups,
            qualifying_frame_count,
            varying_frame_count
        ) = analyze_pcap(Path(pcap), tshark)

        total_qualifying_frames += qualifying_frame_count
        total_varying_frames += varying_frame_count

        duplicate_varying_frames += sum(
            len(occurrences)
            for _, occurrences in varying_duplicate_groups
        )

        # Calculate TCP payload throughput
        result = subprocess.check_output(
            [
                tshark,
                "-n",
                "-r", str(pcap),
                "-Y", "tcp.dstport == 6000 && tcp.len > 0",
                "-T", "fields",
                "-e", "tcp.len"
            ],
            text=True
        )

        total_bytes += sum(
            int(line)
            for line in result.splitlines()
            if line.strip()
        )

    throughput_bps = (total_bytes * 8) / duration
    throughput_kbps = throughput_bps / 1000

    duplication_rate = (
        duplicate_varying_frames / total_varying_frames * 100
        if total_varying_frames > 0
        else 0.0
    )

    # Append metrics to the existing message-age file
    with open(FilePath, "a") as file:

        file.write("\n--- Network Metrics ---\n")
        file.write(f"TCP Payload Bytes: {total_bytes}\n")
        file.write(f"Throughput: {throughput_kbps:.6f} kbps\n")
        file.write(f"Qualifying Frames: {total_qualifying_frames}\n")
        file.write(f"Varying Payload Frames: {total_varying_frames}\n")
        file.write(f"Duplicate Varying Frames: {duplicate_varying_frames}\n")
        file.write(f"Duplication Rate: {duplication_rate:.2f}%\n")

def runTest(RunError,args, FilePath, ErrorRate, strMessage, Attack1=True, Attack2=True):
    # ------------------------------------------------
    # 1. Create nodes: Source -> MITM 1 / MITM 2 -> Receiver
    # ------------------------------------------------

    testArgs = args.testArgs #str e
    FilePath = FilePath
    DataRate = args.DataRate + "Mbps"
    delay = args.Delay + "ms"
    MaxData_MB = args.MaxData_MB
    SwitchTimer = args.SwitchTimerSec
    simTime = args.SimTime
    appStopSimTime = simTime - 2
    
    

    nodes = ns.NodeContainer()
    nodes.Create(5)
    source = nodes.Get(0)
    AttackerController = nodes.Get(1)
    mitm1 = nodes.Get(2)
    mitm2 = nodes.Get(3)
    receiver = nodes.Get(4)


    # ------------------------------------------------
    # 2. Point-to-point links between nodes
    # ------------------------------------------------

    point_to_point = ns.PointToPointHelper()
    point_to_point.SetDeviceAttribute("DataRate", ns.StringValue(DataRate))
    point_to_point.SetChannelAttribute("Delay", ns.StringValue(delay))

    # Source <-> Controller

    link_source_Cont = ns.NodeContainer()
    link_source_Cont.Add(source)
    link_source_Cont.Add(AttackerController)
    devices_source_Cont = point_to_point.Install(link_source_Cont)

    # Controller <-> MITM 1
    link_cont_mitm1 = ns.NodeContainer()
    link_cont_mitm1.Add(AttackerController)
    link_cont_mitm1.Add(mitm1)
    devices_cont_mitm1 = point_to_point.Install(link_cont_mitm1)

    # Controller <-> MITM 2
    link_cont_mitm2 = ns.NodeContainer()
    link_cont_mitm2.Add(AttackerController)
    link_cont_mitm2.Add(mitm2)
    devices_cont_mitm2 = point_to_point.Install(link_cont_mitm2) 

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


    internet = ns.InternetStackHelper()
    internet.Install(nodes)


    # ------------------------------------------------
    # 4. Assign IP addresses
    # ------------------------------------------------

    address = ns.Ipv4AddressHelper()

    address.SetBase(ns.Ipv4Address("10.1.1.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesSourceToCont= address.Assign(devices_source_Cont)

    address.SetBase(ns.Ipv4Address("10.1.2.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesContToMitm1 = address.Assign(devices_cont_mitm1)

    address.SetBase(ns.Ipv4Address("10.1.3.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesContToMitm2 = address.Assign(devices_cont_mitm2)

    address.SetBase(ns.Ipv4Address("10.1.4.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesMitm1ToReceiver = address.Assign(devices_mitm1_receiver)

    address.SetBase(ns.Ipv4Address("10.1.5.0"), ns.Ipv4Mask("255.255.255.0"))
    interfacesMitm2ToReceiver = address.Assign(devices_mitm2_receiver)

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()


    mobility = ns.MobilityHelper()
    mobility.SetMobilityModel("ns3::ConstantPositionMobilityModel")
    mobility.Install(nodes)

    if animation_enabled:
        anim = ns.AnimationInterface(
            "DoEProj/NetworkGraphs/Attacker-Controller-animation.xml"
        )
        anim.SetConstantPosition(source, 0.0, 20.0)
        anim.SetConstantPosition(AttackerController, 20.0, 20.0)
        anim.SetConstantPosition(mitm1, 40.0, 10.0)
        anim.SetConstantPosition(mitm2, 40.0, 30.0)
        anim.SetConstantPosition(receiver, 100.0, 20.0)

        anim.UpdateNodeDescription(source, "Source")
        anim.UpdateNodeDescription(AttackerController, "Attacker Controller")
        anim.UpdateNodeDescription(mitm1, "MITM 1")
        anim.UpdateNodeDescription(mitm2, "MITM 2")
        anim.UpdateNodeDescription(receiver, "Receiver")

    # TCP receiver on Receiver node
    victim_port = 6000
    # remote_sink_address = ns.InetSocketAddress(ns.Ipv4Address.GetAny(), remote_port).ConvertTo()
    # sink_helper = ns.PacketSinkHelper("ns3::TcpSocketFactory", remote_sink_address)
    sink_helper = ns.ApplicationHelper("ns3::LoggingPacketSink") #this is the one i made to keep track of the latency
    sink_helper.SetAttribute(
        "Protocol",
        ns.TypeIdValue(ns.TcpSocketFactory.GetTypeId()),
    )
    sink_helper.SetAttribute(
        "Local",
        ns.AddressValue(
            ns.InetSocketAddress(ns.Ipv4Address.GetAny(), victim_port).ConvertTo()
    )
    )
    sink_helper.SetAttribute(
    "EnableSeqTsSizeHeader",
    ns.BooleanValue(True)
    )
    
    sink_helper.SetAttribute(
                "FilePath",
                ns.StringValue(FilePath)
            ),



    receiver_app = sink_helper.Install(receiver)
    receiver_app.Start(ns.Seconds(1.0))
    receiver_app.Stop(ns.Seconds(appStopSimTime))


    # ------------------------------------------------
    # 5. MITM Applications (MITM 1 & MITM 2 forwarding)
    # ------------------------------------------------

    mitm_port = 5000

    mitm_local_address = ns.InetSocketAddress(ns.Ipv4Address.GetAny(), mitm_port).ConvertTo()

    receiver_target_address1 = ns.InetSocketAddress(
        interfacesMitm1ToReceiver.GetAddress(1), victim_port
    ).ConvertTo()

    receiver_target_address2 = ns.InetSocketAddress(
        interfacesMitm2ToReceiver.GetAddress(1), victim_port
    ).ConvertTo()

    if Attack1:
        mitm1_helper = ns.replayAttackHelper(
            "ns3::TcpSocketFactory", mitm_local_address, receiver_target_address1
        )
        mitm1_helper.SetAttribute("numPacketResent", ns.UintegerValue(args.ReplayAmount))
    else:
        mitm1_helper = ns.ApplicationHelper("ns3::MitmTcpRelayApplication")
        mitm1_helper.SetAttribute("Local", ns.AddressValue(mitm_local_address))
        mitm1_helper.SetAttribute("Remote", ns.AddressValue(receiver_target_address1))

    if Attack2:
        mitm2_helper = ns.ApplicationHelper("ns3::MitmByteFillApplication")
        mitm2_helper.SetAttribute("Local", ns.AddressValue(mitm_local_address))
        mitm2_helper.SetAttribute("Remote", ns.AddressValue(receiver_target_address2))
    else:
        mitm2_helper = ns.ApplicationHelper("ns3::MitmTcpRelayApplication")
        mitm2_helper.SetAttribute("Local", ns.AddressValue(mitm_local_address))
        mitm2_helper.SetAttribute("Remote", ns.AddressValue(receiver_target_address2))

    mitm1_app = mitm1_helper.Install(mitm1)
    mitm1_app.Start(ns.Seconds(1.0))
    mitm1_app.Stop(ns.Seconds(appStopSimTime))
    #mitm1_app.Stop(ns.Seconds(38.0))

    mitm2_app = mitm2_helper.Install(mitm2)
    mitm2_app.Start(ns.Seconds(1.0))
    mitm2_app.Stop(ns.Seconds(appStopSimTime))




    # ------------------------------------------------
    # 7. Attacker Controller
    # ------------------------------------------------
    controllerPort = 4950
    localControllerAddress = ns.InetSocketAddress(ns.Ipv4Address.GetAny(), controllerPort).ConvertTo()
    mitm1_remote_address =  ns.InetSocketAddress(
            interfacesContToMitm1.GetAddress(1), mitm_port
    ).ConvertTo()

    mitm2_remote_address =  ns.InetSocketAddress(
            interfacesContToMitm2.GetAddress(1), mitm_port
    ).ConvertTo()

    AttackerControllerHelper = ns.AttackControllerHelper("ns3::TcpSocketFactory", localControllerAddress, mitm1_remote_address, mitm2_remote_address, 5)
    # Begin both attacks after 100 KB total

    AttackerControllerHelper.SetAttribute(
        "MaxBytes",
        ns.UintegerValue(MaxData_MB * 1_000_000)
    )
    AttackerControllerHelper.SetAttribute(
        "SwitchTimer",
        ns.UintegerValue(SwitchTimer)
    )

    controllerApp = AttackerControllerHelper.Install(AttackerController)
    controllerApp.Start(ns.Seconds(1.0))
    controllerApp.Stop(ns.Seconds(appStopSimTime))

    # ------------------------------------------------
    # 8. TCP senders on Source 
    # ------------------------------------------------

    controllerAddress= ns.InetSocketAddress( interfacesSourceToCont.GetAddress(1), controllerPort).ConvertTo()
    sender1 = ns.StringSenderHelper(controllerAddress)
    # Send 100 KB total
    sender1.SetAttribute(
        "Message",
        ns.StringValue(testArgs)
    )

    sender1.SetAttribute(
        "MessageCount",
        ns.UintegerValue(args.MessageCount)
    )

    sender1.SetAttribute(
        "MessageInterval",
        ns.TimeValue(
            ns.Seconds(args.MessageIntervalSec)
        )
    )

    sender1_app = sender1.Install(nodes.Get(0))

    sender1_app.Start(ns.Seconds(1.0))
    sender1_app.Stop(ns.Seconds(appStopSimTime))


    # ------------------------------------------------
    # 7. Run simulation
    # ------------------------------------------------
    ns.Simulator.Stop(ns.Seconds(simTime))
    pcap_dir = Path("DoEProj/pcapFiles/AttackerController")

    suffix = (
        f"-With-{round(ErrorRate * 100, 2)}%-Error"
        if RunError
        else ""
    )

    receiver_id = receiver.GetId()

    device1_id = devices_mitm1_receiver.Get(1).GetIfIndex()
    device2_id = devices_mitm2_receiver.Get(1).GetIfIndex()

    receiver_pcaps = [
    pcap_dir / f"MitM1-2-Receiver{suffix}-{receiver_id}-{device1_id}.pcap",

    pcap_dir / f"MitM2-2-Receiver{suffix}-{receiver_id}-{device2_id}.pcap"
    ]
    if (RunError == False):
        print("Starting Noiseless TCP MITM 5-node controller led MitM simulation...")

        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Source-controller", devices_source_Cont)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Controller-MitM1", devices_cont_mitm1)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Controller-MitM2", devices_cont_mitm2)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/MitM1-2-Receiver", devices_mitm1_receiver)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/MitM2-2-Receiver", devices_mitm2_receiver)

        ns.Simulator.Run()

        print("Noiseless simulation finished.")
        ns.Simulator.Destroy()
    else:
        print(f"Starting Noisy TCP MITM dual MitM simulation with {ErrorRate}% error rate...")

        error_mode_Sen_2_Cont = ns.CreateObject[ns.RateErrorModel]() 
        error_mode_Cont_2_man1 = ns.CreateObject[ns.RateErrorModel]()
        error_mode_Cont_2_man2 = ns.CreateObject[ns.RateErrorModel]()
        error_mode_Man1_2_Rec =  ns.CreateObject[ns.RateErrorModel]()
        error_mode_Man2_2_Rec = ns.CreateObject[ns.RateErrorModel]()

        #sen 2 controller
        error_mode_Sen_2_Cont.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Sen_2_Cont.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )# <--- to make a note, if this is not set, the error model assumes its default behavior
        #that is, it runs the error rate on every single byte in the packet. If one is wrong, the whole packet gets dropped
        #   This is bad for our big packets, so we use set unit to set a less aggressive behaviorm

        #   The the above method sets our error unit to the packet, rather than the individual byte. Which is pr
        
        #ask prof which one is better


        #we put these at the end of each "path". Which is good, cause our traffic goes one way

        devices_source_Cont.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Sen_2_Cont)
        )

        #-----  this is getting confusing, separating them
        # error_mode_Man_2_Rec = ns.CreateObject[ns.RateErrorModel]()

        #controller 2 man1

        error_mode_Cont_2_man1.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )
        error_mode_Cont_2_man1.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )

        devices_cont_mitm1.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Cont_2_man1)
        )

        #-- Controller to man2
        error_mode_Cont_2_man2.SetAttribute(
            "ErrorRate",
            ns.DoubleValue(ErrorRate) #0.01 is too much, to the point of nothing reaching MitM
        )

        error_mode_Cont_2_man2.SetUnit(
            ns.RateErrorModel.ERROR_UNIT_PACKET
        )


        devices_cont_mitm2.Get(1).SetAttribute(
            "ReceiveErrorModel",
            ns.PointerValue(error_mode_Cont_2_man2)
        )

        #man1 2 reciver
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


        #-man 2 reciver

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


        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Source-controller-With-{round(ErrorRate * 100,2)}%-Error", devices_source_Cont)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Controller-MitM1-With-{round(ErrorRate * 100,2)}%-Error", devices_cont_mitm1)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/Controller-MitM2-With-{round(ErrorRate * 100,2)}%-Error", devices_cont_mitm2)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/MitM1-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices_mitm1_receiver)
        point_to_point.EnablePcap(f"DoEProj/pcapFiles/AttackerController/MitM2-2-Receiver-With-{round(ErrorRate * 100,2)}%-Error", devices_mitm2_receiver)

        #mitm1 has replay, #mitm2 has bytefill
        print("Starting Noisy TCP simulation...")



        ns.Simulator.Run()

        print("Noisy TCP simulation finished.")
        print("Ended at:", ns.Simulator.Now().GetSeconds())
        ns.Simulator.Destroy()
        print("Simulator destroyed successfully")
    return receiver_pcaps

# runTest(RunError=False, FilePath=f"DoEProj/wcnps/Logs/NoAttack/MessageLifelogNoErrorNoAttack.txt", Attack1=False, Attack2=False)
# runTest(RunError=True, ErrorRate=0.01, FilePath=f"DoEProj/wcnps/Logs/NoAttack/MessageLife0.01ErrNoAttack.txt", Attack1=False, Attack2=False)
# runTest(RunError=True, ErrorRate=0.05, FilePath=f"DoEProj/wcnps/Logs/NoAttack/MessageLife0.05ErrNoAttack.txt", Attack1=False, Attack2=False)
# runTest(RunError=True, ErrorRate=0.1, FilePath=f"DoEProj/wcnps/Logs/NoAttack/MessageLife0.1ErrNoAttack.txt", Attack1=False, Attack2=False)
# runTest(RunError=True, ErrorRate=0.2, FilePath=f"DoEProj/wcnps/Logs/NoAttack/MessageLife0.2ErrNoAttacky.txt", Attack1=False, Attack2=False)
#mitm 1 has replay

ErrorRate = args.PacketLoss

if(ErrorRate == 0):
    runError = False
else:
    runError = True

pcap_files = runTest(
    RunError=runError,
    ErrorRate=ErrorRate,
    strMessage=args.testArgs,
    args=args,
    FilePath=args.FilePath,
    Attack1=args.ReplayAttack,
    Attack2=args.BytefillAttack
)

recordNetworkMetrics(
    pcap_files,
    args.FilePath,
    40.0
)# runTest(RunError=True, ErrorRate=0.01, FilePath=f"DoEProj/wcnps/Logs/Replay/MessageLife0.01ErrOnlyReplay.txt", Attack1=True, Attack2=False)
# runTest(RunError=True, ErrorRate=0.05, FilePath=f"DoEProj/wcnps/Logs/Replay/MessageLife0.05ErrOnlyReplay.txt", Attack1=True, Attack2=False)
# runTest(RunError=True, ErrorRate=0.1, FilePath=f"DoEProj/wcnps/Logs/Replay/MessageLife0.1ErrOnlyReplay.txt", Attack1=True, Attack2=False)
# runTest(RunError=True, ErrorRate=0.2, FilePath=f"DoEProj/wcnps/Logs/Replay/MessageLife0.2ErrOnlyReplay.txt", Attack1=True, Attack2=False)

# runTest(RunError=False, FilePath=f"DoEProj/wcnps/Logs/ByteFill/MessageLifelogNoErrorByteFill.txt", Attack1=False, Attack2=True)
# runTest(RunError=True, ErrorRate=0.01, FilePath=f"DoEProj/wcnps/Logs/ByteFill/MessageLife0.01ErrByteFill.txt", Attack1=False, Attack2=True)
# runTest(RunError=True, ErrorRate=0.05, FilePath=f"DoEProj/wcnps/Logs/ByteFill/MessageLife0.05ErrByteFill.txt", Attack1=False, Attack2=True)
# runTest(RunError=True, ErrorRate=0.1, FilePath=f"DoEProj/wcnps/Logs/ByteFill/MessageLife0.1ErrByteFill.txt", Attack1=False, Attack2=True)
# runTest(RunError=True, ErrorRate=0.2, FilePath=f"DoEProj/wcnps/Logs/ByteFill/MessageLife0.2ErrByteFill.txt", Attack1=False, Attack2=True)




# runTest(RunError=True, ErrorRate=0.01)

# runTest(RunError=True, ErrorRate=0.05)

# runTest(RunError=True, ErrorRate=0.1)

# runTest(RunError=True, ErrorRate=0.2)




#Check the MITM 2 socket. Its not working