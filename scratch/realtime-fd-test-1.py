#!/usr/bin/env python3

import subprocess

from ns import ns


def attach_to_bridge(device, bridge):
    """
    Attach an ns-3-created Linux TAP device to an existing
    Linux bridge.
    """
    subprocess.run(
        [
            "ip",
            "link",
            "set",
            device,
            "master",
            bridge,
        ],
        check=True,
    )

    subprocess.run(
        [
            "ip",
            "link",
            "set",
            device,
            "up",
        ],
        check=True,
    )


def main():

    # ============================================================
    # REAL-TIME SIMULATION
    # ============================================================

    ns.GlobalValue.Bind(
        "SimulatorImplementationType",
        ns.StringValue("ns3::RealtimeSimulatorImpl")
    )

    ns.GlobalValue.Bind(
        "ChecksumEnabled",
        ns.BooleanValue(True)
    )


    # ============================================================
    # NODES
    #
    # node_a:
    #   FdNetDevice -> tap-a -> Linux appA
    #   CSMA        -> router
    #
    # router:
    #   CSMA -> node_a
    #   CSMA -> node_b
    #
    # node_b:
    #   FdNetDevice -> tap-b -> Linux appB
    #   CSMA        -> router
    # ============================================================

    nodes = ns.NodeContainer()
    nodes.Create(3)

    node_a = nodes.Get(0)
    router = nodes.Get(1)
    node_b = nodes.Get(2)


    # ============================================================
    # INTERNET STACK
    # ============================================================

    internet = ns.InternetStackHelper()
    internet.Install(nodes)


    # ============================================================
    # NODE A <-> ROUTER
    # ============================================================

    csma_a = ns.CsmaHelper()

    csma_a.SetChannelAttribute(
        "DataRate",
        ns.StringValue("100Mbps")
    )

    csma_a.SetChannelAttribute(
        "Delay",
        ns.TimeValue(ns.MicroSeconds(100))
    )

    a_router_nodes = ns.NodeContainer()
    a_router_nodes.Add(node_a)
    a_router_nodes.Add(router)

    a_router_devices = csma_a.Install(
        a_router_nodes
    )


    # ============================================================
    # ROUTER <-> NODE B
    # ============================================================

    csma_b = ns.CsmaHelper()

    csma_b.SetChannelAttribute(
        "DataRate",
        ns.StringValue("100Mbps")
    )

    csma_b.SetChannelAttribute(
        "Delay",
        ns.TimeValue(ns.MicroSeconds(100))
    )

    router_b_nodes = ns.NodeContainer()
    router_b_nodes.Add(router)
    router_b_nodes.Add(node_b)

    router_b_devices = csma_b.Install(
        router_b_nodes
    )


    # ============================================================
    # SIMULATED NETWORK ADDRESSES
    #
    # 10.10.3.0/24
    #
    #   Node A = 10.10.3.1
    #   Router = 10.10.3.2
    #
    # 10.10.4.0/24
    #
    #   Router = 10.10.4.1
    #   Node B = 10.10.4.2
    # ============================================================

    address = ns.Ipv4AddressHelper()

    address.SetBase(
        ns.Ipv4Address("10.10.3.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    a_router_interfaces = address.Assign(
        a_router_devices
    )


    address.SetBase(
        ns.Ipv4Address("10.10.4.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    router_b_interfaces = address.Assign(
        router_b_devices
    )


    # ============================================================
    # TAP A -> FdNetDevice
    #
    # IMPORTANT:
    #
    # TapFdNetDeviceHelper creates tap-a itself.
    #
    # We do NOT create tap-a with "ip tuntap add".
    # ============================================================

    tap_a_helper = ns.TapFdNetDeviceHelper()

    tap_a_helper.SetDeviceName(
        "tap-a"
    )

    #
    # No SetTapIpv4Address() here.
    #
    # Linux must NOT own 10.10.1.254.
    #
    # The 10.10.1.254 address belongs to the ns-3 FdNetDevice.
    #

    tap_a_devices = tap_a_helper.Install(
        node_a
    )

    tap_a_device = tap_a_devices.Get(0)


    # ============================================================
    # TAP B -> FdNetDevice
    # ============================================================

    tap_b_helper = ns.TapFdNetDeviceHelper()

    tap_b_helper.SetDeviceName(
        "tap-b"
    )

    tap_b_devices = tap_b_helper.Install(
        node_b
    )

    tap_b_device = tap_b_devices.Get(0)


    # ============================================================
    # CONNECT THE NS-3-CREATED TAP DEVICES TO LINUX BRIDGES
    # ============================================================

    attach_to_bridge(
        "tap-a",
        "br-a"
    )

    attach_to_bridge(
        "tap-b",
        "br-b"
    )


    # ============================================================
    # ASSIGN IP ADDRESSES TO THE NS-3 FdNetDevices
    #
    # TAP A:
    #
    #   Linux App A = 10.10.1.1
    #   ns-3 Node A = 10.10.1.254
    #
    # TAP B:
    #
    #   Linux App B = 10.10.2.1
    #   ns-3 Node B = 10.10.2.254
    # ============================================================

    tap_address = ns.Ipv4AddressHelper()

    tap_address.SetBase(
        ns.Ipv4Address("10.10.1.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    tap_a_interface = tap_address.Assign(
        tap_a_devices
    )


    tap_address.SetBase(
        ns.Ipv4Address("10.10.2.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    tap_b_interface = tap_address.Assign(
        tap_b_devices
    )


    # ============================================================
    # ROUTING
    # ============================================================

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()


    # ============================================================
    # PRINT CONFIGURATION
    # ============================================================

    print()
    print("==============================================")
    print("NS-3 REAL-TIME FDNETDEVICE TEST")
    print("==============================================")

    print()
    print("Linux App A:")
    print("  10.10.1.1")

    print()
    print("ns-3 Node A:")
    print("  TAP/FdNetDevice:",
          tap_a_interface.GetAddress(0))
    print("  Router link:",
          a_router_interfaces.GetAddress(0))

    print()
    print("ns-3 Router:")
    print("  Left:",
          a_router_interfaces.GetAddress(1))
    print("  Right:",
          router_b_interfaces.GetAddress(0))

    print()
    print("ns-3 Node B:")
    print("  Router link:",
          router_b_interfaces.GetAddress(1))
    print("  TAP/FdNetDevice:",
          tap_b_interface.GetAddress(0))

    print()
    print("Linux App B:")
    print("  10.10.2.1")

    print()
    print("Linux:")
    print("  tap-a -> br-a -> appA")
    print("  tap-b -> br-b -> appB")

    print()
    print("Simulation duration: 300 seconds")
    print("==============================================")
    print()


    # ============================================================
    # RUN
    # ============================================================

    ns.Simulator.Stop(
        ns.Seconds(300)
    )

    ns.Simulator.Run()

    ns.Simulator.Destroy()

    print()
    print("Simulation finished.")


if __name__ == "__main__":
    main()