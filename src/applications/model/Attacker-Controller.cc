#include "Attacker-Controller.h"
#include "replay-attack-MitM.h"

#include "ns3/address-utils.h"
#include "ns3/boolean.h"
#include "ns3/data-rate.h"
#include "ns3/inet-socket-address.h"
#include "ns3/inet6-socket-address.h"
#include "ns3/ipv4-packet-info-tag.h"
#include "ns3/ipv6-packet-info-tag.h"
#include "ns3/log.h"
#include "ns3/node.h"
#include "ns3/nstime.h"
#include "ns3/packet-socket-address.h"
#include "ns3/packet.h"
#include "ns3/pointer.h"
#include "ns3/random-variable-stream.h"
#include "ns3/simulator.h"
#include "ns3/socket-factory.h"
#include "ns3/socket.h"
#include "ns3/string.h"
#include "ns3/tcp-socket-factory.h"
#include "ns3/tcp-socket.h"
#include "ns3/trace-source-accessor.h"
#include "ns3/type-id.h"
#include "ns3/udp-socket-factory.h"
#include "ns3/uinteger.h"

#include "packet-sink.h"

#include <cstdint>
#include <iostream>
#include <vector>
#include <unistd.h>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("ControllerAttackerApplication");

NS_OBJECT_ENSURE_REGISTERED(ControllerAttackerApplication);

namespace
{

/*
 * Make a true byte-for-byte copy of the application data.
 *
 * If packet contains:
 *
 *     [ SeqTsSizeHeader ][ payload ]
 *
 * this preserves those exact serialized bytes.  No header is removed or
 * recreated at the controller.
 */
Ptr<Packet>
DeepCopyPacket(const Ptr<const Packet>& packet)
{
    const uint32_t size = packet->GetSize();

    if (size == 0)
    {
        return Create<Packet>(0);
    }

    std::vector<uint8_t> bytes(size);
    packet->CopyData(bytes.data(), size);

    return Create<Packet>(bytes.data(), size);
}

} // anonymous namespace


TypeId
ControllerAttackerApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::ControllerAttackerApplication")
            .SetParent<MitmReplayApplication>()
            .SetGroupName("Applications")
            .AddConstructor<ControllerAttackerApplication>()
            .AddAttribute(
                "SecondDest",
                "Remote address for the second MitM.",
                AddressValue(),
                MakeAddressAccessor(&ControllerAttackerApplication::m_SecAddress),
                MakeAddressChecker())
            .AddAttribute(
                "SwitchTimer",
                "Time in seconds between switching destinations.",
                UintegerValue(0),
                MakeUintegerAccessor(&ControllerAttackerApplication::m_switchTimer),
                MakeUintegerChecker<uint32_t>());

    return tid;
}


ControllerAttackerApplication::ControllerAttackerApplication()
{
    NS_LOG_FUNCTION(this);
}


ControllerAttackerApplication::~ControllerAttackerApplication()
{
    NS_LOG_FUNCTION(this);
}


// -----------------------------------------------------------------------------
// Application lifecycle
// -----------------------------------------------------------------------------

void
ControllerAttackerApplication::DoStartApplication()
{
    NS_LOG_FUNCTION(this);

    /*
     * IMPORTANT:
     *
     * m_socket is inherited from SourceApplication.
     *
     * SourceApplication::StartApplication() creates/binds/connects m_socket
     * before calling this virtual DoStartApplication().
     *
     * Do NOT call MitmReplayApplication::DoStartApplication() here, because
     * that parent implementation creates another listening socket.  This
     * controller creates its own listener below.
     */

    // -------------------------------------------------------------------------
    // Incoming/listening TCP socket
    // -------------------------------------------------------------------------

    auto local = m_local;

    NS_LOG_INFO(this << " Curr m_port: " << m_port);

    if (local.IsInvalid())
    {
        local = InetSocketAddress(Ipv4Address::GetAny(), m_port);

        NS_LOG_INFO(
            this << " Binding listener on port "
                 << m_port << " / " << local << ".");
    }
    else if (InetSocketAddress::IsMatchingType(local))
    {
        m_port = InetSocketAddress::ConvertFrom(local).GetPort();

        const auto ipv4 =
            InetSocketAddress::ConvertFrom(local).GetIpv4();

        NS_LOG_INFO(
            this << " Binding listener on "
                 << ipv4 << " port "
                 << m_port << " / "
                 << local << ".");
    }
    else if (Inet6SocketAddress::IsMatchingType(local))
    {
        m_port = Inet6SocketAddress::ConvertFrom(local).GetPort();

        const auto ipv6 =
            Inet6SocketAddress::ConvertFrom(local).GetIpv6();

        NS_LOG_INFO(
            this << " Binding listener on "
                 << ipv6 << " port "
                 << m_port << " / "
                 << local << ".");
    }

    m_listenSocket =
        Socket::CreateSocket(
            GetNode(),
            TcpSocketFactory::GetTypeId());

    if (m_listenSocket->Bind(local) == -1)
    {
        NS_FATAL_ERROR(
            "ControllerAttackerApplication failed to bind listening socket");
    }

    if (m_listenSocket->Listen() == -1)
    {
        NS_FATAL_ERROR(
            "ControllerAttackerApplication failed to listen");
    }

    m_listenSocket->SetAcceptCallback(
        MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
        MakeCallback(
            &ControllerAttackerApplication::HandleAccept,
            this));

    // -------------------------------------------------------------------------
    // Second outgoing TCP socket
    //
    // The first outgoing socket is inherited m_socket -> m_peer.
    // The second outgoing socket goes to m_SecAddress.
    // -------------------------------------------------------------------------

    m_SecondSenderSocket =
        Socket::CreateSocket(
            GetNode(),
            TcpSocketFactory::GetTypeId());

    if (m_SecondSenderSocket->Bind() == -1)
    {
        NS_FATAL_ERROR(
            "ControllerAttackerApplication could not bind second sender socket");
    }

    if (m_SecondSenderSocket->Connect(m_SecAddress) == -1)
    {
        NS_FATAL_ERROR(
            "ControllerAttackerApplication failed to initiate connection "
            "to second destination");
    }

    NS_LOG_INFO(
        "Controller started. Primary destination = "
        << m_peer
        << ", second destination = "
        << m_SecAddress
        << ", SwitchTimer = "
        << m_switchTimer
        << " seconds");

    /*
     * KEEP THIS TIMER.
     *
     * This is what makes the controller switch which destination receives
     * newly-arriving packets every X seconds.
     */
    if (m_switchTimer > 0)
    {
        m_switchEvent =
            Simulator::Schedule(
                Seconds(m_switchTimer),
                &ControllerAttackerApplication::SwitchDestination,
                this);
    }
}


void
ControllerAttackerApplication::DoStopApplication()
{
    NS_LOG_FUNCTION(this);

    CancelEvents();

    while (!m_socketList.empty())
    {
        auto acceptedSocket = m_socketList.front();
        m_socketList.pop_front();

        if (acceptedSocket)
        {
            acceptedSocket->Close();
        }
    }

    if (m_listenSocket)
    {
        m_listenSocket->Close();
    }

    if (m_SecondSenderSocket)
    {
        m_SecondSenderSocket->Close();
    }

    /*
     * m_socket is inherited/managed by SourceApplication.
     * Do not duplicate its lifecycle handling here.
     */
}


void
ControllerAttackerApplication::CancelEvents()
{
    NS_LOG_FUNCTION(this);

    Simulator::Cancel(m_switchEvent);

    /*
     * There is deliberately NO recurring SendPacket event here.
     *
     * Destination switching remains recurring.
     * Packet retransmission every 250 ms does not.
     */
}


// -----------------------------------------------------------------------------
// Destination switching
// -----------------------------------------------------------------------------

void
ControllerAttackerApplication::SwitchDestination()
{
    NS_LOG_FUNCTION(this);

    m_useSecondDestination =
        !m_useSecondDestination;

    NS_LOG_INFO(
        "Controller switched destination at "
        << Simulator::Now().As(Time::S)
        << "; now using "
        << (m_useSecondDestination ? "SECOND destination" : "PRIMARY destination"));

    /*
     * Reschedule the destination switch, not the packet itself.
     *
     * Example with SwitchTimer=5:
     *
     *   0-5 s   -> primary
     *   5-10 s  -> second
     *   10-15 s -> primary
     *   ...
     */
    if (m_switchTimer > 0)
    {
        m_switchEvent =
            Simulator::Schedule(
                Seconds(m_switchTimer),
                &ControllerAttackerApplication::SwitchDestination,
                this);
    }
}


// -----------------------------------------------------------------------------
// Receiver / relay portion
// -----------------------------------------------------------------------------

void
ControllerAttackerApplication::HandleRead(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);

    Address from;

    while (auto packet = socket->RecvFrom(from))
    {
        if (packet->GetSize() == 0)
        {
            NS_LOG_INFO(
                "Controller received EOF / connection close");
            break;
        }

        m_totalRx += packet->GetSize();

        if (InetSocketAddress::IsMatchingType(from))
        {
            NS_LOG_INFO(
                "At time "
                << Simulator::Now().As(Time::S)
                << " controller received "
                << packet->GetSize()
                << " bytes from "
                << InetSocketAddress::ConvertFrom(from).GetIpv4()
                << " port "
                << InetSocketAddress::ConvertFrom(from).GetPort()
                << " total Rx "
                << m_totalRx
                << " bytes");
        }
        else if (Inet6SocketAddress::IsMatchingType(from))
        {
            NS_LOG_INFO(
                "At time "
                << Simulator::Now().As(Time::S)
                << " controller received "
                << packet->GetSize()
                << " bytes from "
                << Inet6SocketAddress::ConvertFrom(from).GetIpv6()
                << " port "
                << Inet6SocketAddress::ConvertFrom(from).GetPort()
                << " total Rx "
                << m_totalRx
                << " bytes");
        }

        /*
         * Keep the normal receive traces.
         *
         * IMPORTANT:
         * Do NOT call PacketReceived() here for the intermediate controller.
         * The controller is forwarding the raw TCP application bytes, including
         * the original serialized SeqTsSizeHeader.
         */
        if (!m_rxTrace.IsEmpty() ||
            !m_rxTraceWithoutAddress.IsEmpty() ||
            !m_rxTraceWithAddresses.IsEmpty())
        {
            Address localAddress;
            socket->GetSockName(localAddress);

            m_rxTraceWithoutAddress(packet);
            m_rxTrace(packet, from);
            m_rxTraceWithAddresses(
                packet,
                from,
                localAddress);
        }

        NS_LOG_INFO(
            "Controller forwarding "
            << packet->GetSize()
            << " received bytes; currently selected destination = "
            << (m_useSecondDestination ? "SECOND" : "PRIMARY"));

        SendPacket(packet);
    }
}


void
ControllerAttackerApplication::HandleAccept(
    Ptr<Socket> socket,
    const Address& from)
{
    NS_LOG_FUNCTION(this << socket << from);

    socket->SetRecvCallback(
        MakeCallback(
            &ControllerAttackerApplication::HandleRead,
            this));

    m_socketList.push_back(socket);

    NS_LOG_INFO(
        "Controller accepted incoming TCP connection from "
        << from);
}


// -----------------------------------------------------------------------------
// Sender / forwarding portion
// -----------------------------------------------------------------------------

void
ControllerAttackerApplication::SendPacket(
    const Ptr<Packet>& packet)
{
    NS_LOG_FUNCTION(this << packet);

    if (!packet || packet->GetSize() == 0)
    {
        NS_LOG_WARN(
            "SendPacket called with an empty packet");
        return;
    }

    m_pktSize = packet->GetSize();
    m_totBytes += m_pktSize;

    m_txTrace(packet);

    NS_LOG_INFO(
        "Controller processing "
        << packet->GetSize()
        << " bytes. Total processed = "
        << m_totBytes
        << ", MaxBytes = "
        << m_maxBytes
        << ", selected destination = "
        << (m_useSecondDestination ? "SECOND" : "PRIMARY"));

    /*
     * Preserve your previous MaxBytes behavior:
     *
     *   while below MaxBytes -> use the currently selected destination
     *   once MaxBytes reached -> send to both destinations
     *
     * MaxBytes == 0 means "no limit", so destination switching remains active
     * indefinitely.
     */
    const bool useSelectedDestination =
        (m_maxBytes == 0 || m_totBytes < m_maxBytes);

    if (useSelectedDestination)
    {
        SendPacketSubTotal(packet);
        return;
    }

    // -------------------------------------------------------------------------
    // MaxBytes threshold reached: send to both destinations.
    // Each socket gets a true byte-for-byte independent packet.
    // -------------------------------------------------------------------------

    if (!m_socket)
    {
        NS_LOG_ERROR(
            "Primary m_socket is null");
    }
    else
    {
        Ptr<Packet> primaryPacket =
            DeepCopyPacket(packet);

        int sentPrimary =
            m_socket->Send(primaryPacket);

        if (sentPrimary < 0)
        {
            NS_LOG_ERROR(
                "PRIMARY Send() failed. errno="
                << static_cast<int>(m_socket->GetErrno()));
        }
        else
        {
            NS_LOG_INFO(
                "PRIMARY TCP accepted "
                << sentPrimary
                << " / "
                << primaryPacket->GetSize()
                << " bytes");
        }
    }

    if (!m_SecondSenderSocket)
    {
        NS_LOG_ERROR(
            "Second sender socket is null");
    }
    else
    {
        Ptr<Packet> secondPacket =
            DeepCopyPacket(packet);

        int sentSecond =
            m_SecondSenderSocket->Send(secondPacket);

        if (sentSecond < 0)
        {
            NS_LOG_ERROR(
                "SECOND Send() failed. errno="
                << static_cast<int>(
                       m_SecondSenderSocket->GetErrno()));
        }
        else
        {
            NS_LOG_INFO(
                "SECOND TCP accepted "
                << sentSecond
                << " / "
                << secondPacket->GetSize()
                << " bytes");
        }
    }

    /*
     * IMPORTANT:
     *
     * The old code scheduled this same packet again after 250 ms.
     * That has intentionally been removed.
     *
     * SwitchDestination() still schedules itself every m_switchTimer seconds.
     */
}


void
ControllerAttackerApplication::SendPacketSubTotal(
    const Ptr<Packet>& packet)
{
    NS_LOG_FUNCTION(this << packet);

    /*
     * THIS is where destination switching takes effect.
     *
     * m_useSecondDestination is toggled by SwitchDestination() every
     * m_switchTimer seconds.
     */
    Ptr<Socket> destinationSocket =
        m_useSecondDestination
            ? m_SecondSenderSocket
            : m_socket;

    const Address& destinationAddress =
        m_useSecondDestination
            ? m_SecAddress
            : m_peer;

    const char* destinationName =
        m_useSecondDestination
            ? "SECOND"
            : "PRIMARY";

    if (!destinationSocket)
    {
        NS_LOG_ERROR(
            destinationName
            << " destination socket is null");
        return;
    }

    /*
     * Deep-copy the serialized bytes.
     *
     * This preserves:
     *
     *     [ original SeqTsSizeHeader ][ original payload ]
     *
     * but avoids forwarding a Packet object that shares the same internal
     * Buffer storage as the received packet.
     */
    Ptr<Packet> outgoing =
        DeepCopyPacket(packet);

    int sent =
        destinationSocket->Send(outgoing);

    if (sent < 0)
    {
        NS_LOG_ERROR(
            destinationName
            << " Send() FAILED for "
            << outgoing->GetSize()
            << " bytes. errno="
            << static_cast<int>(
                   destinationSocket->GetErrno()));

        return;
    }

    NS_LOG_INFO(
        "At time "
        << Simulator::Now().As(Time::S)
        << " controller sent "
        << sent
        << " / "
        << outgoing->GetSize()
        << " bytes to "
        << destinationName
        << " destination "
        << destinationAddress);

    if (static_cast<uint32_t>(sent) != outgoing->GetSize())
    {
        NS_LOG_WARN(
            destinationName
            << " accepted only part of the TCP chunk: "
            << sent
            << " / "
            << outgoing->GetSize()
            << ". If this occurs, add a per-socket pending-byte queue "
               "and SendCallback.");
    }

    Address localAddress;

    if (destinationSocket->GetSockName(localAddress) == 0)
    {
        m_txTraceWithAddresses(
            outgoing,
            localAddress,
            destinationAddress);
    }
}

} // namespace ns3
