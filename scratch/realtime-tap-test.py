#!/usr/bin/env python3

from ns import ns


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
    # CREATE NODES
    #
    #   node 0 = App A side
    #   node 1 = Router
    #   node 2 = App B side
    # ============================================================

    nodes = ns.NodeContainer()
    nodes.Create(3)

    node_a = nodes.Get(0)
    router = nodes.Get(1)
    node_b = nodes.Get(2)


    # ============================================================
    # INSTALL INTERNET STACK
    # ============================================================

    internet = ns.InternetStackHelper()
    internet.Install(nodes)


    # ============================================================
    # CSMA: NODE A <-> ROUTER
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

    nodes_a = ns.NodeContainer()
    nodes_a.Add(node_a)
    nodes_a.Add(router)

    devices_a = csma_a.Install(nodes_a)


    # ============================================================
    # CSMA: ROUTER <-> NODE B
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

    nodes_b = ns.NodeContainer()
    nodes_b.Add(router)
    nodes_b.Add(node_b)

    devices_b = csma_b.Install(nodes_b)


    # ============================================================
    # IPv4 ADDRESSING
    #
    # A side:
    #
    #   Node A       10.10.1.254
    #   Router       10.10.1.253
    #
    # B side:
    #
    #   Router       10.10.2.253
    #   Node B       10.10.2.254
    # ============================================================

    address = ns.Ipv4AddressHelper()

    address.SetBase(
        ns.Ipv4Address("10.10.1.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfaces_a = address.Assign(devices_a)


    address.SetBase(
        ns.Ipv4Address("10.10.2.0"),
        ns.Ipv4Mask("255.255.255.0")
    )

    interfaces_b = address.Assign(devices_b)


    # ============================================================
    # PRINT ADDRESSES
    # ============================================================

    print()
    print("==========================================")
    print("NS-3 NETWORK CONFIGURATION")
    print("==========================================")

    print(
        "Node A       :",
        interfaces_a.GetAddress(0)
    )

    print(
        "Router left  :",
        interfaces_a.GetAddress(1)
    )

    print(
        "Router right :",
        interfaces_b.GetAddress(0)
    )

    print(
        "Node B       :",
        interfaces_b.GetAddress(1)
    )

    print("==========================================")
    print()


    # ============================================================
    # ROUTING
    #
    # Populate ns-3 routing tables automatically.
    # ============================================================

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()


    # ============================================================
    # TAP-A
    #
    # Linux side:
    #
    #   appA namespace
    #       |
    #     veth-a
    #       |
    #     br-a
    #       |
    #     tap-a
    #
    # ns-3 side:
    #
    #     Node A
    #
    # tap-a must already exist.
    #
    # UseBridge is used because tap-a is a member of a Linux
    # bridge.
    # ============================================================

    tap_a = ns.TapBridgeHelper()

    tap_a.SetAttribute(
        "Mode",
        ns.StringValue("UseBridge")
    )

    tap_a.SetAttribute(
        "DeviceName",
        ns.StringValue("tap-a")
    )

    tap_a.Install(
        node_a,
        devices_a.Get(0)
    )


    # ============================================================
    # TAP-B
    # ============================================================

    tap_b = ns.TapBridgeHelper()

    tap_b.SetAttribute(
        "Mode",
        ns.StringValue("UseBridge")
    )

    tap_b.SetAttribute(
        "DeviceName",
        ns.StringValue("tap-b")
    )

    tap_b.Install(
        node_b,
        devices_b.Get(1)
    )


    # ============================================================
    # STATUS
    # ============================================================

    print()
    print("==========================================")
    print("REAL-TIME NS-3 SIMULATION")
    print("==========================================")
    print()
    print("Linux TAP devices:")
    print("  tap-a -> ns-3 Node A")
    print("  tap-b -> ns-3 Node B")
    print()
    print("Application A:")
    print("  10.10.1.1")
    print()
    print("ns-3 Node A:")
    print("  10.10.1.254")
    print()
    print("ns-3 Router:")
    print("  10.10.1.253")
    print("  10.10.2.253")
    print()
    print("ns-3 Node B:")
    print("  10.10.2.254")
    print()
    print("Application B:")
    print("  10.10.2.1")
    print()
    print("Simulation time: 300 seconds")
    print("==========================================")
    print()


    # ============================================================
    # RUN
    # ============================================================

    ns.Simulator.Stop(
        ns.Seconds(300.0)
    )

    ns.Simulator.Run()

    ns.Simulator.Destroy()

    print()
    print("Simulation finished.")


if __name__ == "__main__":
    main()