#include "message-sender-application.h"

#include "ns3/address.h"
#include "ns3/address-utils.h"
#include "ns3/log.h"
#include "ns3/node.h"
#include "ns3/packet.h"
#include "ns3/simulator.h"
#include "ns3/string.h"
#include "ns3/tcp-socket-factory.h"
#include "ns3/uinteger.h"
#include "ns3/nstime.h"

#include <algorithm>
#include <cstdint>
#include "ns3/seq-ts-size-header.h"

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
                MakeStringChecker())
            .AddAttribute(
                    "MessageCount",
                    "Total number of original messages to transmit.",
                    UintegerValue(1),
                    MakeUintegerAccessor(
                        &StringSenderApplication::m_messageCount),
                    MakeUintegerChecker<uint32_t>(1))

            .AddAttribute(
                    "MessageInterval",
                    "Time between consecutive message transmissions.",
                    TimeValue(Seconds(1.0)),
                    MakeTimeAccessor(
                        &StringSenderApplication::m_messageInterval),
                    MakeTimeChecker());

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

    m_messagesSent = 0;
    m_messageInProgress = false;
    m_frameBytes.clear();

    NS_ABORT_MSG_IF(
        m_messageInterval <= Seconds(0),
        "MessageInterval must be greater than zero");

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
StringSenderApplication::ConnectionSucceeded(
    Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);

    m_connected = true;

    NS_LOG_INFO(
        "TCP connection established at "
        << Simulator::Now()
        << ". Message size = "
        << m_message.size()
        << " bytes"
        << ". Message count = "
        << m_messageCount
        << ". Message interval = "
        << m_messageInterval.GetSeconds()
        << " s");

    SendNextMessage();
}

void
StringSenderApplication::SendNextMessage()
{
    NS_LOG_FUNCTION(this);

    if (!m_connected || !m_socket)
    {
        return;
    }

    if (m_messagesSent >= m_messageCount)
    {
        return;
    }

    if (m_messageInProgress)
    {
        return;
    }

    NS_LOG_INFO(
        "Preparing message "
        << (m_messagesSent + 1)
        << " / "
        << m_messageCount);

    PrepareMessage();

    m_messageInProgress = true;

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

    if (!m_connected ||
        !m_socket ||
        !m_messageInProgress)
    {
        return;
    }

    while (m_offset < m_frameBytes.size())
    {
        uint32_t available =
            m_socket->GetTxAvailable();

        if (available == 0)
        {
            NS_LOG_DEBUG(
                "TCP transmit buffer is full. "
                "Waiting for SendCallback.");

            return;
        }

        std::size_t remaining =
            m_frameBytes.size() - m_offset;

        uint32_t toSend =
            static_cast<uint32_t>(
                std::min<std::size_t>(
                    remaining,
                    available));

        Ptr<Packet> packet = Create<Packet>(
            m_frameBytes.data() + m_offset,
            toSend);

        int bytesAccepted =
            m_socket->Send(packet);

        if (bytesAccepted > 0)
        {
            m_offset +=
                static_cast<std::size_t>(
                    bytesAccepted);

            NS_LOG_INFO(
                "TCP accepted "
                << bytesAccepted
                << " bytes. Total framed bytes = "
                << m_offset
                << " / "
                << m_frameBytes.size());
        }
        else
        {
            NS_LOG_DEBUG(
                "TCP could not accept more data yet.");

            return;
        }
    }

    m_messageInProgress = false;

    m_messagesSent++;

    NS_LOG_INFO(
        "Message "
        << m_messagesSent
        << " / "
        << m_messageCount
        << " handed to TCP."
        << " Payload = "
        << m_message.size()
        << " bytes, frame = "
        << m_frameBytes.size()
        << " bytes");

    if (m_messagesSent < m_messageCount)
    {
        m_nextMessageEvent =
            Simulator::Schedule(
                m_messageInterval,
                &StringSenderApplication::SendNextMessage,
                this);
    }
    else
    {
        NS_LOG_INFO(
            "All "
            << m_messageCount
            << " messages handed to TCP.");
    }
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
StringSenderApplication::PrepareMessage()
{
    NS_LOG_FUNCTION(this);

    // Create packet containing only the original string.
    Ptr<Packet> packet = Create<Packet>(
        reinterpret_cast<const uint8_t*>(m_message.data()),
        static_cast<uint32_t>(m_message.size())
    );

    // Create ONE header for this entire application message.
    SeqTsSizeHeader header;

    header.SetSeq(m_seq++);

    // Total frame size:
    // [header size] + [message size]
    header.SetSize(
        header.GetSerializedSize() +
        packet->GetSize()
    );

    // Packet is now:
    //
    // [ SeqTsSizeHeader ][ original string ]
    packet->AddHeader(header);

    // Save the complete framed message as raw bytes.
    m_frameBytes.resize(packet->GetSize());

    packet->CopyData(
        m_frameBytes.data(),
        static_cast<uint32_t>(m_frameBytes.size())
    );

    // Start transmitting from byte 0.
    m_offset = 0;

    NS_LOG_INFO(
        "Prepared message frame. Payload = "
        << m_message.size()
        << " bytes, total frame = "
        << m_frameBytes.size()
        << " bytes"
    );
}

void
StringSenderApplication::StopApplication()
{
    NS_LOG_FUNCTION(this);

    m_connected = false;
    m_messageInProgress = false;

    Simulator::Cancel(m_nextMessageEvent);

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