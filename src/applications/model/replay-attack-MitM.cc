//
// Copyright (c) 2006 Georgia Tech Research Corporation
//
// SPDX-License-Identifier: GPL-2.0-only
//
// Author: George F. Riley<riley@ece.gatech.edu>
//

// ns3 - On/Off Data Source Application class
// George F. Riley, Georgia Tech, Spring 2007
// Adapted from ApplicationOnOff in GTNetS.

#include "replay-attack-MitM.h"

#include "ns3/boolean.h"
#include "ns3/data-rate.h"
#include "ns3/inet-socket-address.h"
#include "ns3/inet6-socket-address.h"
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
#include "ns3/trace-source-accessor.h"
#include "ns3/udp-socket-factory.h"
#include "ns3/uinteger.h"

///sender includes
#include "packet-sink.h"
#include "ns3/address-utils.h"
#include "ns3/ipv4-packet-info-tag.h" 
#include "ns3/ipv6-packet-info-tag.h"
#include "ns3/socket.h"
#include "ns3/trace-source-accessor.h"
#include "ns3/tcp-socket-factory.h"
#include "ns3/tcp-socket.h"
#include "ns3/type-id.h"
#include <iostream>

#include <unistd.h>
namespace ns3
{

NS_LOG_COMPONENT_DEFINE("ReplayMitMApplication");

NS_OBJECT_ENSURE_REGISTERED(MitmReplayApplication);

TypeId
MitmReplayApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::MitmReplayApplication")
            .SetParent<SourceApplication>()
            .SetGroupName("Applications")
            .AddConstructor<MitmReplayApplication>()
            .AddAttribute("DataRate",
                          "The data rate in on state.",
                          DataRateValue(DataRate("500kb/s")),
                          MakeDataRateAccessor(&MitmReplayApplication::m_cbrRate),
                          MakeDataRateChecker())
            .AddAttribute("PacketSize",
                          "The size of packets sent in on state",
                          UintegerValue(512),
                          MakeUintegerAccessor(&MitmReplayApplication::m_pktSize),
                          MakeUintegerChecker<uint32_t>(1))
            // .AddAttribute("OnTime",
            //               "A RandomVariableStream used to pick the duration of the 'On' state.",
            //               StringValue("ns3::ConstantRandomVariable[Constant=1.0]"),
            //               MakePointerAccessor(&OnOffApplication::m_onTime),
            //               MakePointerChecker<RandomVariableStream>())
            // .AddAttribute("OffTime",
            //               "A RandomVariableStream used to pick the duration of the 'Off' state.",
            //               StringValue("ns3::ConstantRandomVariable[Constant=1.0]"),
            //               MakePointerAccessor(&OnOffApplication::m_offTime),
            //               MakePointerChecker<RandomVariableStream>())
            .AddAttribute("MaxBytes",
                          "The total number of bytes to send. Once these bytes are sent, "
                          "no packet is sent again, even in on state. The value zero means "
                          "that there is no limit.",
                          UintegerValue(0),
                          MakeUintegerAccessor(&MitmReplayApplication::m_maxBytes),
                          MakeUintegerChecker<uint64_t>())
            .AddAttribute("Protocol",
                          "The type of protocol to use. This should be "
                          "a subclass of ns3::SocketFactory",
                          TypeIdValue(TcpSocketFactory::GetTypeId()),
                          MakeTypeIdAccessor(&MitmReplayApplication::m_protocolTid),
                          // This should check for SocketFactory as a parent
                          MakeTypeIdChecker())
            .AddAttribute("EnableSeqTsSizeHeader",
                          "Enable use of SeqTsSizeHeader for sequence number and timestamp",
                          BooleanValue(false),
                          MakeBooleanAccessor(&MitmReplayApplication::m_enableSeqTsSizeHeader),
                          MakeBooleanChecker())
            .AddTraceSource("TxWithAddresses",
                            "A new packet is created and is sent",
                            MakeTraceSourceAccessor(&MitmReplayApplication::m_txTraceWithAddresses),
                            "ns3::Packet::TwoAddressTracedCallback")
            .AddTraceSource("TxWithSeqTsSize",
                            "A new packet is created with SeqTsSizeHeader",
                            MakeTraceSourceAccessor(&MitmReplayApplication::m_txTraceWithSeqTsSize),
                            "ns3::MitmReplayApplication::SeqTsSizeCallback")            
            .AddTraceSource("RxWithAddresses",
                            "A packet has been received",
                            MakeTraceSourceAccessor(&MitmReplayApplication::m_rxTraceWithAddresses),
                            "ns3::Packet::TwoAddressTracedCallback")
            .AddTraceSource("RxWithSeqTsSize",
                            "A packet with SeqTsSize header has been received",
                            MakeTraceSourceAccessor(&MitmReplayApplication::m_rxTraceWithSeqTsSize),
                            "ns3::PacketSink::SeqTsSizeCallback");
            // .AddTraceSource("OnOffState",
            //                 "Application state (0-OFF, 1-ON)",
            //                 MakeTraceSourceAccessor(&OnOffApplication::m_state),
            //                 "ns3::TracedValueCallback::Bool");
    return tid;
}

MitmReplayApplication::MitmReplayApplication()
{
    NS_LOG_FUNCTION(this);
}

MitmReplayApplication::~MitmReplayApplication()
{
    NS_LOG_FUNCTION(this);
}

void
MitmReplayApplication::SetMaxBytes(uint64_t maxBytes)
{
    NS_LOG_FUNCTION(this << maxBytes);
    m_maxBytes = maxBytes;
}

uint64_t
MitmReplayApplication::GetTotalRx() const
{
    NS_LOG_FUNCTION(this);
    return m_totalRx;
}

Ptr<Socket>
MitmReplayApplication::GetListeningSocket() const
{
    NS_LOG_FUNCTION(this);
    return m_socket;
}

std::list<Ptr<Socket>>
MitmReplayApplication::GetAcceptedSockets() const
{
    NS_LOG_FUNCTION(this);
    return m_socketList;
}

void
MitmReplayApplication::DoDispose()
{
    NS_LOG_FUNCTION(this);
    m_socketList.clear();

    // chain up
    // SinkApplication::DoDispose();
}

int64_t
MitmReplayApplication::AssignStreams(int64_t stream)
{
    NS_LOG_FUNCTION(this);
    // auto currentStream = stream;
    // m_onTime->SetStream(currentStream++);
    // m_offTime->SetStream(currentStream++);
    // currentStream += SourceApplication::AssignStreams(currentStream);
    // return (currentStream - stream);
    return 0;
}

// Application Methods
void
MitmReplayApplication::DoStartApplication() // Called at time specified by Start
{
    // Sender part
    NS_LOG_FUNCTION(this);

    // m_socket->SetAllowBroadcast(false); //og val was true, but i don't think broadcasting from an MitM's perspective can be a good idea. 
    // // m_socket->ShutdownRecv(); // This method disables the ability to recieve packets, we dont want that

    // m_cbrRateFailSafe = m_cbrRate;

    // // If we are not yet connected, there is nothing to do here,
    // // the ConnectionComplete upcall will start timers at that time.
    // // If we are already connected, CancelEvents did remove the events,
    // // so we have to start them again.
    // if (m_connected)
    // {
    //     ScheduleStartEvent();
    // }

    
    //-------------------------------------------- Sink part ------------------------------------
    auto local = m_local;
    NS_LOG_INFO(this << "Curr m_port: %u" << m_port);
    if (local.IsInvalid()) // if local address is invalid, configure one yourself
    {
        local = InetSocketAddress(Ipv4Address::GetAny(), m_port);
        NS_LOG_INFO(this << " Binding on port " << m_port << " / " << local << ".");
    }
    else if (InetSocketAddress::IsMatchingType(local)) // if local address is a valid IPv4 address, configure one yourself
    {
        m_port = InetSocketAddress::ConvertFrom(local).GetPort();
        const auto ipv4 = InetSocketAddress::ConvertFrom(local).GetIpv4();
        NS_LOG_INFO(this << " Binding on " << ipv4 << " port " << m_port << " / " << local << ".");
    }
    else if (Inet6SocketAddress::IsMatchingType(local))
    {
        m_port = Inet6SocketAddress::ConvertFrom(local).GetPort();
        const auto ipv6 = Inet6SocketAddress::ConvertFrom(local).GetIpv6();
        NS_LOG_INFO(this << " Binding on " << ipv6 << " port " << m_port << " / " << local << ".");
    }

    m_listenSocket =
    Socket::CreateSocket(
        GetNode(),
        TcpSocketFactory::GetTypeId()
    );
    // if (m_socket->Bind(local) == -1)
    // {
    //     NS_FATAL_ERROR("Failed to bind socket");
    // }

    if (m_listenSocket->Bind(local) == -1)
    {
        NS_FATAL_ERROR("Failed to bind listening socket");
    }

    if (m_listenSocket->Listen() == -1)
    {
        NS_FATAL_ERROR("Failed to listen on socket");
    }

    m_listenSocket->SetAcceptCallback(
        MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
        MakeCallback(&MitmReplayApplication::HandleAccept, this)
    );
    // m_socket->Listen();
    // // m_socket->ShutdownSend(); // we need to be able to send
    // m_socket->SetRecvCallback(MakeCallback(&MitmReplayApplication::HandleRead, this));
    // // m_socket->SetRecvPktInfo(false); // IF using TCP, this should be set to false

    // m_socket->SetAcceptCallback(MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
    //                             MakeCallback(&MitmReplayApplication::HandleAccept, this)); // this is the call back used for when we gat a packet

    // m_socket->SetCloseCallbacks(MakeCallback(&MitmReplayApplication::HandlePeerClose, this),
    //                             MakeCallback(&MitmReplayApplication::HandlePeerError, this));

    // if (m_local.IsInvalid())
    // {
    //     auto local = Inet6SocketAddress(Ipv6Address::GetAny(), m_port);
    //     if (m_socket6->Bind(local) == -1)
    //     {
    //         NS_FATAL_ERROR("Failed to bind socket");
    //     }
    //     m_socket6->Listen();
    //     // m_socket6->ShutdownSend(); // we need send
    //     m_socket6->SetRecvCallback(MakeCallback(&MitmReplayApplication::HandleRead, this));
    //     m_socket6->SetRecvPktInfo(false);
    //     m_socket6->SetAcceptCallback(MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
    //                                  MakeCallback(&MitmReplayApplication::HandleAccept, this));
    //     m_socket6->SetCloseCallbacks(MakeCallback(&MitmReplayApplication::HandlePeerClose, this),
    //                                  MakeCallback(&MitmReplayApplication::HandlePeerError, this));
    // }
}

void
MitmReplayApplication::DoStopApplication() // Called at time specified by Stop
{
    NS_LOG_FUNCTION(this);
    while (!m_socketList.empty()) // these are accepted sockets, close them
    {
        auto acceptedSocket = m_socketList.front();
        m_socketList.pop_front();
        acceptedSocket->Close();
    }
}

void
MitmReplayApplication::CancelEvents()
{
    NS_LOG_FUNCTION(this);

//     if (m_sendEvent.IsPending() && m_cbrRateFailSafe == m_cbrRate)
//     { // Cancel the pending send packet event
//         // Calculate residual bits since last packet sent
//         Time delta(Simulator::Now() - m_lastStartTime);
//         int64x64_t bits = delta.To(Time::S) * m_cbrRate.GetBitRate();
//         m_residualBits += bits.GetHigh();
//     }
//     m_cbrRateFailSafe = m_cbrRate;
//     Simulator::Cancel(m_sendEvent);
//     Simulator::Cancel(m_startStopEvent);
//     // Canceling events may cause discontinuity in sequence number if the
//     // SeqTsSizeHeader is header, and m_unsentPacket is true
//     if (m_unsentPacket)
//     {
//         NS_LOG_DEBUG("Discarding cached packet upon CancelEvents ()");
//     }
//     m_unsentPacket = nullptr;
// }
}

// --------receiver portion (Sink half) --------: 

void
MitmReplayApplication::HandleRead(Ptr<Socket> socket) // can send upon read
{
    NS_LOG_FUNCTION(this << socket);
    Address from;
    while (auto packet = socket->RecvFrom(from))
    {
        if (packet->GetSize() == 0)
        { // EOF
            break;
        }
        m_totalRx += packet->GetSize();
        if (InetSocketAddress::IsMatchingType(from))
        {
            NS_LOG_INFO("At time " << Simulator::Now().As(Time::S) << " packet sink received "
                                   << packet->GetSize() << " bytes from "
                                   << InetSocketAddress::ConvertFrom(from).GetIpv4() << " port "
                                   << InetSocketAddress::ConvertFrom(from).GetPort() << " total Rx "
                                   << m_totalRx << " bytes");
        }
        else if (Inet6SocketAddress::IsMatchingType(from))
        {
            NS_LOG_INFO("At time " << Simulator::Now().As(Time::S) << " packet sink received "
                                   << packet->GetSize() << " bytes from "
                                   << Inet6SocketAddress::ConvertFrom(from).GetIpv6() << " port "
                                   << Inet6SocketAddress::ConvertFrom(from).GetPort()
                                   << " total Rx " << m_totalRx << " bytes");
        }

        if (!m_rxTrace.IsEmpty() || !m_rxTraceWithoutAddress.IsEmpty() ||
            !m_rxTraceWithAddresses.IsEmpty() ||
            (!m_rxTraceWithSeqTsSize.IsEmpty() && m_enableSeqTsSizeHeader))
        {
            Address localAddress;
            Ipv4PacketInfoTag interfaceInfo;
            Ipv6PacketInfoTag interface6Info;
            if (packet->RemovePacketTag(interfaceInfo))
            {
                localAddress = InetSocketAddress(interfaceInfo.GetAddress(), m_port);
            }
            else if (packet->RemovePacketTag(interface6Info))
            {
                localAddress = Inet6SocketAddress(interface6Info.GetAddress(), m_port);
            }
            else
            {
                socket->GetSockName(localAddress);
            }
            m_rxTraceWithoutAddress(packet);
            m_rxTrace(packet, from);
            m_rxTraceWithAddresses(packet, from, localAddress);

            if (!m_rxTraceWithSeqTsSize.IsEmpty() && m_enableSeqTsSizeHeader)
            {
                PacketReceived(packet, from, localAddress);
            }
        }
        this->m_listenSocket->ShutdownRecv();
        SendPacket(packet);
    }

}

void
MitmReplayApplication::PacketReceived(const Ptr<Packet>& p, const Address& from, const Address& localAddress)
{
    auto itBuffer = m_buffer.find(from);
    if (itBuffer == m_buffer.end())
    {
        itBuffer = m_buffer.emplace(from, Create<Packet>(0)).first;
    }

    auto buffer = itBuffer->second;
    buffer->AddAtEnd(p);

    SeqTsSizeHeader header;
    buffer->PeekHeader(header);

    NS_ABORT_IF(header.GetSize() == 0);

    while (buffer->GetSize() >= header.GetSize())
    {
        NS_LOG_DEBUG("Removing packet of size " << header.GetSize() << " from buffer of size "
                                                << buffer->GetSize());
        auto complete = buffer->CreateFragment(0, static_cast<uint32_t>(header.GetSize()));
        buffer->RemoveAtStart(static_cast<uint32_t>(header.GetSize()));

        complete->RemoveHeader(header);

        m_rxTraceWithSeqTsSize(complete, from, localAddress, header);

        if (buffer->GetSize() > header.GetSerializedSize())
        {
            buffer->PeekHeader(header);
        }
        else
        {
            break;
        }
    }
}

void
MitmReplayApplication::HandlePeerClose(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);
}

void
MitmReplayApplication::HandlePeerError(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);
}

void
MitmReplayApplication::HandleAccept(Ptr<Socket> s, const Address& from)
{
    NS_LOG_FUNCTION(this << s << from);
    s->SetRecvCallback(MakeCallback(&MitmReplayApplication::HandleRead, this)); // HandleRead gets called whenever a packet arrives at the socket
                                                              
    m_socketList.push_back(s);
}




// Event handlers
void
MitmReplayApplication::StartSending()
{
    NS_LOG_FUNCTION(this);
    // m_lastStartTime = Simulator::Now();
    // ScheduleNextTx(); // Schedule the send packet event
    // ScheduleStopEvent();
    // m_state = true;     //Comented for implementation purposes
}


// void
// MitmReplayApplication::StopSending()
// {
//     NS_LOG_FUNCTION(this);
//     CancelEvents();
//     ScheduleStartEvent();
//     m_state = false;
// }

// Private helpers
void
MitmReplayApplication::ScheduleNextTx() // this will be my main func, I'll schedule a packet to be sent once something is recieved
{
    NS_LOG_FUNCTION(this);

    // if (m_maxBytes == 0 || m_totBytes < m_maxBytes)
    // {
    //     NS_ABORT_MSG_IF(m_residualBits > m_pktSize * 8,
    //                     "Calculation to compute next send time will overflow");
    //     uint32_t bits = m_pktSize * 8 - m_residualBits;
    //     NS_LOG_LOGIC("bits = " << bits);
    //     Time nextTime(
    //         Seconds(bits / static_cast<double>(m_cbrRate.GetBitRate()))); // Time till next packet
    //     NS_LOG_LOGIC("nextTime = " << nextTime.As(Time::S));
    //     m_sendEvent = Simulator::Schedule(nextTime, &MitmReplayApplication::SendPacket, this);
    // }
    // else
    // {
    //     // All done, cancel any pending events and close connection
    //     CancelEvents();
    //     CloseSocket();
    // }

    //Comented for implementation purposes
}

// void
// MitmReplayApplication::ScheduleStartEvent()
// { // Schedules the event to start sending data (switch to the "On" state)
//     NS_LOG_FUNCTION(this);

//     Time offInterval = Seconds(m_offTime->GetValue());
//     NS_LOG_LOGIC("start at " << offInterval.As(Time::S));
//     m_startStopEvent = Simulator::Schedule(offInterval, &MitmReplayApplication::StartSending, this);
// }

// void
// MitmReplayApplication::ScheduleStopEvent()
// { // Schedules the event to stop sending data (switch to "Off" state)
//     NS_LOG_FUNCTION(this);

//     Time onInterval = Seconds(m_onTime->GetValue());
//     NS_LOG_LOGIC("stop at " << onInterval.As(Time::S));
//     m_startStopEvent = Simulator::Schedule(onInterval, &MitmReplayApplication::StopSending, this);
// }

void
MitmReplayApplication::SendPacket(const Ptr<Packet>& packet)
{
    NS_LOG_FUNCTION(this);

    m_pktSize = packet->GetSize();
    m_socket->Send(packet);

    m_txTrace(packet);
    m_totBytes += m_pktSize;    
    Address localAddress;
    m_socket->GetSockName(localAddress);
    if (InetSocketAddress::IsMatchingType(m_peer))
    {   
        NS_LOG_INFO("\nAt time " << Simulator::Now().As(Time::S) << " MitM-Replay application sent "
                                << packet->GetSize() << " bytes to "
                                << InetSocketAddress::ConvertFrom(m_peer).GetIpv4() << " port "
                                << InetSocketAddress::ConvertFrom(m_peer).GetPort()
                                << " total Tx " << m_totBytes << " bytes");
        m_txTraceWithAddresses(packet, localAddress, InetSocketAddress::ConvertFrom(m_peer));
        
    }
    m_sendEvent =
        Simulator::Schedule(
            MilliSeconds(250),
            &MitmReplayApplication::SendPacket,
            this,
            packet);


    // m_pktSize = packet->GetSize();
    // actual = m_socket->Send(packet);

    // if ((unsigned)actual == m_pktSize)
    // {
    //     m_txTrace(packet);
    //     m_totBytes += m_pktSize;
    //     m_unsentPacket = nullptr;
    //         /* code */
        
    //     Address localAddress;
    //     m_socket->GetSockName(localAddress);
    //     if (InetSocketAddress::IsMatchingType(m_peer))
    //     {   
    //         NS_LOG_INFO("\nAt time " << Simulator::Now().As(Time::S) << " MitM-Replay application sent "
    //                                << packet->GetSize() << " bytes to "
    //                                << InetSocketAddress::ConvertFrom(m_peer).GetIpv4() << " port "
    //                                << InetSocketAddress::ConvertFrom(m_peer).GetPort()
    //                                << " total Tx " << m_totBytes << " bytes");
    //         m_txTraceWithAddresses(packet, localAddress, InetSocketAddress::ConvertFrom(m_peer));
    // }
    // else
    // {
    //     NS_LOG_DEBUG("Unable to send packet; actual " << actual << " size " << m_pktSize
    //                                                   << "; caching for later attempt");
    //     m_unsentPacket = packet;
    // }
    // m_residualBits = 0;
    // m_lastStartTime = Simulator::Now();
    // // ScheduleNextTx(); //Comented for implementation purposes
}

void
MitmReplayApplication::DoConnectionSucceeded(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);
    // ScheduleStartEvent();
}

} // Namespace ns3
