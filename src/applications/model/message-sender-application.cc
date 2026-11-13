#include "message-sender-application.h"

#include "ns3/address.h"
#include "ns3/address-utils.h"
#include "ns3/log.h"
#include "ns3/node.h"
#include "ns3/packet.h"
#include "ns3/simulator.h"
#include "ns3/string.h"
#include "ns3/tcp-socket-factory.h"

#include <algorithm>
#include <cstdint>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("StringSenderApplication");

NS_OBJECT_ENSURE_REGISTERED(StringSenderApplication);

TypeId
StringSenderApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::StringSenderApplication")
            .SetParent<Application>()
            .SetGroupName("Applications")
            .AddConstructor<StringSenderApplication>()

            .AddAttribute(
                "Remote",
                "Remote TCP address.",
                AddressValue(),
                MakeAddressAccessor(&StringSenderApplication::m_peer),
                MakeAddressChecker())

            .AddAttribute(
                "Message",
                "String that will be transmitted over TCP.",
                StringValue(""),
                MakeStringAccessor(&StringSenderApplication::m_message),
                MakeStringChecker());

    return tid;
}

StringSenderApplication::StringSenderApplication()
{
    NS_LOG_FUNCTION(this);
}

StringSenderApplication::~StringSenderApplication()
{
    NS_LOG_FUNCTION(this);
}

void
StringSenderApplication::StartApplication()
{
    NS_LOG_FUNCTION(this);

    NS_ABORT_MSG_IF(
        m_peer.IsInvalid(),
        "StringSenderApplication: Remote address was not set");

    m_offset = 0;
    m_connected = false;

    m_socket =
        Socket::CreateSocket(
            GetNode(),
            TcpSocketFactory::GetTypeId());

    /*
     * Called when TCP has space available in its transmit buffer.
     */
    m_socket->SetSendCallback(
        MakeCallback(
            &StringSenderApplication::HandleSend,
            this));

    /*
     * TCP connection callbacks.
     */
    m_socket->SetConnectCallback(
        MakeCallback(
            &StringSenderApplication::ConnectionSucceeded,
            this),
        MakeCallback(
            &StringSenderApplication::ConnectionFailed,
            this));

    /*
     * Let ns-3 choose the local address / ephemeral TCP port.
     */
    if (m_socket->Bind() == -1)
    {
        NS_FATAL_ERROR(
            "StringSenderApplication could not bind TCP socket");
    }

    NS_LOG_INFO(
        "Connecting to remote host at "
        << Simulator::Now());

    m_socket->Connect(m_peer);
}

void
StringSenderApplication::ConnectionSucceeded(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);

    m_connected = true;

    NS_LOG_INFO(
        "TCP connection established at "
        << Simulator::Now()
        << ". Message size = "
        << m_message.size()
        << " bytes");

    SendRemainingData();
}

void
StringSenderApplication::ConnectionFailed(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);

    NS_LOG_ERROR(
        "TCP connection failed at "
        << Simulator::Now());
}

void
StringSenderApplication::SendRemainingData()
{
    NS_LOG_FUNCTION(this);

    if (!m_connected || !m_socket)
    {
        return;
    }

    /*
     * Continue until:
     *
     *   1. all application bytes have been accepted by TCP, or
     *   2. the TCP transmit buffer becomes full.
     */
    while (m_offset < m_message.size())
    {
        uint32_t available = m_socket->GetTxAvailable();

        if (available == 0)
        {
            NS_LOG_DEBUG(
                "TCP transmit buffer is full. Waiting for SendCallback.");

            return;
        }

        std::size_t remaining =
            m_message.size() - m_offset;

        /*
         * Never try to give TCP more than it can currently accept.
         */
        uint32_t toSend =
            static_cast<uint32_t>(
                std::min<std::size_t>(
                    remaining,
                    available));

        const uint8_t* data =
            reinterpret_cast<const uint8_t*>(
                m_message.data() + m_offset);

        Ptr<Packet> packet =
            Create<Packet>(
                data,
                toSend);

        int bytesAccepted =
            m_socket->Send(packet);

        if (bytesAccepted > 0)
        {
            m_offset +=
                static_cast<std::size_t>(bytesAccepted);

            NS_LOG_INFO(
                "TCP accepted "
                << bytesAccepted
                << " bytes. Total = "
                << m_offset
                << " / "
                << m_message.size());
        }
        else
        {
            /*
             * TCP cannot currently accept additional bytes.
             * HandleSend() will be called later when space becomes
             * available.
             */
            NS_LOG_DEBUG(
                "TCP could not accept more data yet.");

            return;
        }
    }

    /*
     * Every byte of the string has now been handed to TCP.
     *
     * This does NOT necessarily mean that the receiver has already
     * received all the bytes.
     */
    NS_LOG_INFO(
        "Entire message handed to TCP. Total application bytes = "
        << m_offset);
}

void
StringSenderApplication::HandleSend(
    Ptr<Socket> socket,
    uint32_t txSpace)
{
    NS_LOG_FUNCTION(
        this
        << socket
        << txSpace);

    NS_LOG_DEBUG(
        "TCP transmit space available: "
        << txSpace);

    SendRemainingData();
}

void
StringSenderApplication::StopApplication()
{
    NS_LOG_FUNCTION(this);

    m_connected = false;

    if (m_socket)
    {
        m_socket->Close();
    }
}

void
StringSenderApplication::DoDispose()
{
    NS_LOG_FUNCTION(this);

    m_socket = nullptr;

    Application::DoDispose();
}

} // namespace ns3