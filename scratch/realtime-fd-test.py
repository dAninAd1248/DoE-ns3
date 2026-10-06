#!/usr/bin/env python3

import subprocess
import sys
from ns import ns


sys.stdout.reconfigure(line_buffering=True)


def attach_to_bridge(device, bridge):
    """Attach an existing Linux interface to a Linux bridge."""
    subprocess.run(
        ["sudo", "ip", "link", "set", device, "master", bridge],
        check=True,
    )

    subprocess.run(
        ["sudo", "ip", "link", "set", device, "up"],
        check=True,
    )


def main():

    # ============================================================
    # Real-time simulation configuration
    # ============================================================

    ns.GlobalValue.Bind(
        "SimulatorImplementationType",
        ns.StringValue("ns3::RealtimeSimulatorImpl")
    )

    ns.GlobalValue.Bind(
        "ChecksumEnabled",
        ns.BooleanValue(True),
    )

    # ============================================================
    # Create nodes
    #
    # node_a  = ns-3 endpoint connected to appA
    # router  = simulated router
    # node_b  = ns-3 endpoint connected to appB
    # ============================================================

    nodes = ns.NodeContainer()
    nodes.Create(3)

    node_a = nodes.Get(0)
    router = nodes.Get(1)
    node_b = nodes.Get(2)

    # ============================================================
    # Install Internet stack
    # ============================================================

    internet = ns.InternetStackHelper()
    internet.Install(nodes)

    # ============================================================
    # Simulated link:
    #
    # node_a <----> router
    #
    # 10.10.3.0/24
    # node_a = 10.10.3.1
    # router = 10.10.3.2
    # ============================================================

    csma_a = ns.CsmaHelper()

    csma_a.SetChannelAttribute(
        "DataRate",
        ns.StringValue("100Mbps"),
    )

    csma_a.SetChannelAttribute(
        "Delay",
        ns.TimeValue(ns.MicroSeconds(100)),
    )

    a_router_nodes = ns.NodeContainer()
    a_router_nodes.Add(node_a)
    a_router_nodes.Add(router)

    a_router_devices = csma_a.Install(a_router_nodes)

    address = ns.Ipv4AddressHelper()

    address.SetBase(
        ns.Ipv4Address("10.10.3.0"),
        ns.Ipv4Mask("255.255.255.0"),
        ns.Ipv4Address("0.0.0.1"),
    )

    a_router_interfaces = address.Assign(a_router_devices)

    # ============================================================
    # Simulated link:
    #
    # router <----> node_b
    #
    # 10.10.4.0/24
    # router = 10.10.4.1
    # node_b = 10.10.4.2
    # ============================================================

    csma_b = ns.CsmaHelper()

    csma_b.SetChannelAttribute(
        "DataRate",
        ns.StringValue("100Mbps"),
    )

    csma_b.SetChannelAttribute(
        "Delay",
        ns.TimeValue(ns.MicroSeconds(100)),
    )

    router_b_nodes = ns.NodeContainer()
    router_b_nodes.Add(router)
    router_b_nodes.Add(node_b)

    router_b_devices = csma_b.Install(router_b_nodes)

    address.SetBase(
        ns.Ipv4Address("10.10.4.0"),
        ns.Ipv4Mask("255.255.255.0"),
        ns.Ipv4Address("0.0.0.1"),
    )

    router_b_interfaces = address.Assign(router_b_devices)

    # ============================================================
    # TAP/FdNetDevice for node A
    #
    # Linux side:
    #     tap-a = 10.10.1.253/24
    #
    # ns-3 side:
    #     FdNetDevice = 10.10.1.254/24
    # ============================================================

    tap_a_helper = ns.TapFdNetDeviceHelper()

    tap_a_helper.SetDeviceName("tap-a")

    tap_a_helper.SetTapIpv4Address(
        ns.Ipv4Address("10.10.1.253")
    )

    tap_a_helper.SetTapIpv4Mask(
        ns.Ipv4Mask("255.255.255.0")
    )

    tap_a_devices = tap_a_helper.Install(node_a)

    # ============================================================
    # TAP/FdNetDevice for node B
    #
    # Linux side:
    #     tap-b = 10.10.2.253/24
    #
    # ns-3 side:
    #     FdNetDevice = 10.10.2.254/24
    # ============================================================

    tap_b_helper = ns.TapFdNetDeviceHelper()

    tap_b_helper.SetDeviceName("tap-b")

    tap_b_helper.SetTapIpv4Address(
        ns.Ipv4Address("10.10.2.253")
    )

    tap_b_helper.SetTapIpv4Mask(
        ns.Ipv4Mask("255.255.255.0")
    )

    tap_b_devices = tap_b_helper.Install(node_b)

    # ============================================================
    # Attach the TAP devices created by ns-3 to the Linux bridges
    #
    # Linux topology:
    #
    # appA namespace
    #      |
    #    veth-a
    #      |
    #    br-a
    #      |
    #    tap-a
    #
    # and similarly for appB
    # ============================================================

    attach_to_bridge("tap-a", "br-a")
    attach_to_bridge("tap-b", "br-b")

    # ============================================================
    # Assign the ns-3-side TAP/FdNetDevice addresses
    #
    # IMPORTANT:
    # The third argument to SetBase() specifies the first host
    # address allocated.
    #
    # Therefore:
    #
    # 10.10.1.0/24 + base 0.0.0.254 -> 10.10.1.254
    # 10.10.2.0/24 + base 0.0.0.254 -> 10.10.2.254
    # ============================================================

    tap_address = ns.Ipv4AddressHelper()

    tap_address.SetBase(
        ns.Ipv4Address("10.10.1.0"),
        ns.Ipv4Mask("255.255.255.0"),
        ns.Ipv4Address("0.0.0.254"),
    )

    tap_a_interface = tap_address.Assign(tap_a_devices)

    tap_address.SetBase(
        ns.Ipv4Address("10.10.2.0"),
        ns.Ipv4Mask("255.255.255.0"),
        ns.Ipv4Address("0.0.0.254"),
    )

    tap_b_interface = tap_address.Assign(tap_b_devices)

    # ============================================================
    # Populate global routing tables
    # ============================================================

    ns.Ipv4GlobalRoutingHelper.PopulateRoutingTables()

    # ============================================================
    # Print addresses so we can verify the topology
    # ============================================================

    print()
    print("==============================================")
    print("ns-3 real-time FdNetDevice emulation")
    print("==============================================")
    print()
    print("TAP A:")
    print("  Linux TAP:  10.10.1.253/24")
    print("  ns-3 node:  10.10.1.254/24")
    print()
    print("TAP B:")
    print("  Linux TAP:  10.10.2.253/24")
    print("  ns-3 node:  10.10.2.254/24")
    print()
    print("Simulated link A:")
    print("  node_a:     10.10.3.1")
    print("  router:     10.10.3.2")
    print()
    print("Simulated link B:")
    print("  router:     10.10.4.1")
    print("  node_b:     10.10.4.2")
    print()
    print("==============================================")
    print()

    # ============================================================
    # Run the real-time simulation
    # ============================================================

    ns.Simulator.Stop(
        ns.Seconds(300)
    )

    ns.Simulator.Run()

    ns.Simulator.Destroy()


if __name__ == "__main__":
    main()