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

#include "Attacker-Controller.h"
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

NS_LOG_COMPONENT_DEFINE("ControllerAttackerApplication");

NS_OBJECT_ENSURE_REGISTERED(ControllerAttackerApplication);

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
                MakeAddressChecker()
            )
            .AddAttribute(
                "SwitchTimer",
                "Time in seconds between switching destinations.",
                UintegerValue(0),
                MakeUintegerAccessor(&ControllerAttackerApplication::m_switchTimer),
                MakeUintegerChecker<uint32_t>()
            );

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

// void
// ControllerAttackerApplication::SetMaxBytes(uint64_t maxBytes)
// {
//     NS_LOG_FUNCTION(this << maxBytes);
//     m_maxBytes = maxBytes;
// }







// Application Methods
void
ControllerAttackerApplication::DoStartApplication() // Called at time specified by Start
{
    // Sender part
    NS_LOG_FUNCTION(this);
    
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
        MakeCallback(&ControllerAttackerApplication::HandleAccept, this)
    );

    m_SecondSenderSocket =
    Socket::CreateSocket(
        GetNode(),
        TcpSocketFactory::GetTypeId()
    );

    if (m_SecondSenderSocket->Connect(m_SecAddress) == -1)
    {
        NS_FATAL_ERROR("Failed to connect to second socket");
    }

    if (m_switchTimer > 0)
    {
        m_switchEvent = Simulator::Schedule(
            Seconds(m_switchTimer),
            &ControllerAttackerApplication::SwitchDestination,
            this);
    }

    //m_socket shall lead to injection, while secSocket shall lead to replay
}

void
ControllerAttackerApplication::DoStopApplication() // Called at time specified by Stop
{
    NS_LOG_FUNCTION(this);
    CancelEvents();
    while (!m_socketList.empty()) // these are accepted sockets, close them
    {
        auto acceptedSocket = m_socketList.front();
        m_socketList.pop_front();
        acceptedSocket->Close();
    }
}

void
ControllerAttackerApplication::CancelEvents()
{
    NS_LOG_FUNCTION(this);
    Simulator::Cancel(m_switchEvent);
}

void
ControllerAttackerApplication::SwitchDestination()
{
    NS_LOG_FUNCTION(this);

    m_useSecondDestination = !m_useSecondDestination;
    NS_LOG_INFO("Switched destination; using second destination: "
                << m_useSecondDestination);

    if (m_switchTimer > 0)
    {
        m_switchEvent = Simulator::Schedule(
            Seconds(m_switchTimer),
            &ControllerAttackerApplication::SwitchDestination,
            this);
    }
}

// --------receiver portion (Sink half) --------: 

void
ControllerAttackerApplication::HandleRead(Ptr<Socket> socket) // can send upon read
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

        SendPacket(packet);
    }

}

void
ControllerAttackerApplication::HandleAccept(Ptr<Socket> s, const Address& from)
{
    NS_LOG_FUNCTION(this << s << from);
    s->SetRecvCallback(MakeCallback(&ControllerAttackerApplication::HandleRead, this));
    // HandleRead gets called whenever a packet arrives at the socket
                                                              
    m_socketList.push_back(s);
}



void
ControllerAttackerApplication::SendPacket(const Ptr<Packet>& packet)
{
    //this is where the controller magic happens

    NS_LOG_FUNCTION(this << "Sending muh packets");

    m_pktSize = packet->GetSize();
    m_txTrace(packet);
    m_totBytes += m_pktSize; 
    Address localAddress;

    m_socket->GetSockName(localAddress);

    if(m_totBytes < m_maxBytes){
        this->SendPacketSubTotal(packet);
    }
    else{
        m_socket->Send(packet);
        m_SecondSenderSocket->Send(packet);

        if (InetSocketAddress::IsMatchingType(m_peer))
        {   
            NS_LOG_INFO("\nAt time " << Simulator::Now().As(Time::S) << " Attacker controller application sent "
                                    << packet->GetSize() << " bytes to "
                                    << InetSocketAddress::ConvertFrom(m_peer).GetIpv4() << " port "
                                    << InetSocketAddress::ConvertFrom(m_peer).GetPort()
                                    << " total Tx " << m_totBytes << " bytes");
            m_txTraceWithAddresses(packet, localAddress, InetSocketAddress::ConvertFrom(m_peer));
        }
        if (InetSocketAddress::IsMatchingType(m_SecAddress))
        {   

            NS_LOG_INFO("\nAt time " << Simulator::Now().As(Time::S) << " Attacker controller application sent "
                                    << packet->GetSize() << " bytes to "
                                    << InetSocketAddress::ConvertFrom(m_SecAddress).GetIpv4() << " port "
                                    << InetSocketAddress::ConvertFrom(m_SecAddress).GetPort()
                                    << " total Tx " << m_totBytes << " bytes");
            m_txTraceWithAddresses(packet, localAddress, InetSocketAddress::ConvertFrom(m_SecAddress));

        
        }
        
    }
    //mpeer is the address associated witht he first socket


    m_sendEvent =
        Simulator::Schedule(
            MilliSeconds(250),
            &ControllerAttackerApplication::SendPacket,
            this,
            packet);
}

void
ControllerAttackerApplication::SendPacketSubTotal(const Ptr<Packet>& packet)
{
    NS_LOG_FUNCTION(this << packet);

    Ptr<Socket> destinationSocket =
        m_useSecondDestination ? m_SecondSenderSocket : m_socket;
    const Address& destinationAddress = m_useSecondDestination ? m_SecAddress : m_peer;

    destinationSocket->Send(packet);

    Address localAddress;
    m_socket->GetSockName(localAddress);
    m_txTraceWithAddresses(packet, localAddress, destinationAddress);

    NS_LOG_INFO("\nAt time " << Simulator::Now().As(Time::S)
                             << " Attacker controller application SendPacketSubTotal sent "
                             << packet->GetSize() << " bytes to " << destinationAddress
                             << "; using second destination: "
                             << m_useSecondDestination);
}

} // Namespace ns3
