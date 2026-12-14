#include "logging-packet-sink.h"

#include "ns3/log.h"
#include "ns3/packet.h"
#include "ns3/seq-ts-size-header.h"
#include "ns3/simulator.h"
#include "ns3/string.h"
#include "ns3/inet-socket-address.h"

#include <sstream>
#include <fstream>
#include <string>
#include <vector>
#include <iomanip>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("LoggingPacketSink");

NS_OBJECT_ENSURE_REGISTERED(LoggingPacketSink);


TypeId
LoggingPacketSink::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::LoggingPacketSink")
            .SetParent<PacketSink>()
            .SetGroupName("Applications")
            .AddConstructor<LoggingPacketSink>()
            .AddAttribute(
                "FilePath",
                "Path used to store the received packet information.",
                StringValue(""),
                MakeStringAccessor(
                    &LoggingPacketSink::m_filePath),
                MakeStringChecker());

    return tid;
}


LoggingPacketSink::LoggingPacketSink()
{
    NS_LOG_FUNCTION(this);
}

LoggingPacketSink::~LoggingPacketSink()
{
    NS_LOG_FUNCTION(this);
}

void
LoggingPacketSink::NotifyConstructionCompleted()
{
    PacketSink::NotifyConstructionCompleted();

    NS_LOG_FUNCTION(this);

    bool rawConnected =
        TraceConnectWithoutContext(
            "Rx",
            MakeCallback(
                &LoggingPacketSink::LogPayload,
                this));

    bool headerConnected =
        TraceConnectWithoutContext(
            "RxWithSeqTsSize",
            MakeCallback(
                &LoggingPacketSink::LogPayloadWithHeader,
                this));

    NS_LOG_INFO(
        "LoggingPacketSink traces connected after construction. "
        << "Rx = " << rawConnected
        << ", RxWithSeqTsSize = "
        << headerConnected);
}


/*
 * Raw receive callback.
 *
 * IMPORTANT:
 *
 * Do NOT call RemoveHeader() here.
 *
 * TCP is a byte stream. A raw Rx callback is not guaranteed
 * to contain exactly one complete SeqTsSizeHeader frame.
 *
 * This function is only being used to verify that data actually
 * arrived at the final sink.
 */
void
LoggingPacketSink::LogPayload(
    Ptr<const Packet> packet,
    const Address& from)
{
    NS_LOG_FUNCTION(this << packet << from);

    NS_LOG_INFO(
        "RAW LoggingPacketSink Rx: received "
        << packet->GetSize()
        << " bytes from "
        << from);
}


/*
 * Called after PacketSink has reconstructed a complete
 * SeqTsSizeHeader application frame.
 *
 * At this point:
 *
 *     packet = payload only
 *     header = original SeqTsSizeHeader
 *
 * Therefore we do NOT remove a header from packet here.
 */
void
LoggingPacketSink::LogPayloadWithHeader(
    Ptr<const Packet> packet,
    const Address& from,
    const Address& local,
    const SeqTsSizeHeader& header)
{
    NS_LOG_FUNCTION(
        this
        << packet
        << from
        << local);

    const Time sentTime =
        header.GetTs();

    const Time receivedTime =
        Simulator::Now();

    const Time delay =
        receivedTime - sentTime;

    /*
     * The packet passed by RxWithSeqTsSize should contain
     * only the application payload.
     */
    std::vector<uint8_t> bytes(
        packet->GetSize());

    if (!bytes.empty())
    {
        packet->CopyData(
            bytes.data(),
            static_cast<uint32_t>(
                bytes.size()));
    }

    std::ostringstream messageStream;

    for (uint8_t byte : bytes)
    {
        if ((byte >= 32 && byte <= 126) ||
            byte == '\n' ||
            byte == '\t' ||
            byte == '\r')
        {
            messageStream << static_cast<char>(byte);
        }
        else
        {
            messageStream
                << "\\x"
                << std::hex
                << std::setw(2)
                << std::setfill('0')
                << static_cast<unsigned>(byte);
        }
    }

    std::string text = messageStream.str();

    NS_LOG_INFO(
        "HEADER-AWARE RECEIVE"
        << " | Seq=" << header.GetSeq()
        << " | FramedSize=" << header.GetSize()
        << " | PayloadSize=" << packet->GetSize()
        << " | Sent=" << sentTime.GetSeconds()
        << " s"
        << " | Received=" << receivedTime.GetSeconds()
        << " s"
        << " | Age=" << delay.GetMilliSeconds()
        << " ms"
        << " | From=" << from
        << " | Local=" << local
        << " | Message=\"" << text << "\"");

    /*
     * Don't try to create a file if FilePath wasn't configured.
     */
    if (m_filePath.empty())
    {
        NS_LOG_WARN(
            "FilePath is empty; skipping file output.");

        return;
    }

    /*
     * Append rather than overwrite so multiple messages
     * remain in the latency log.
     */

    std::string mitmSource = "Unknown";
    std::string sourceIp = "Unknown";

    if (InetSocketAddress::IsMatchingType(from))
    {
        Ipv4Address ip =
            InetSocketAddress::ConvertFrom(from).GetIpv4();

        std::ostringstream ipStream;
        ipStream << ip;
        sourceIp = ipStream.str();

        if (ip == Ipv4Address("10.1.4.1"))
        {
            mitmSource = "MITM 1";
        }
        else if (ip == Ipv4Address("10.1.5.1"))
        {
            mitmSource = "MITM 2";
        }
    }
    std::ofstream file(
        m_filePath,
        std::ios::out | std::ios::app);

    if (!file.is_open())
    {
        NS_LOG_ERROR(
            "Failed to open log file: "
            << m_filePath);

        return;
    }

    file
        << "Source: " << mitmSource
        << " | IP: " << sourceIp
        << " | Seq: " << header.GetSeq()
        << " | FrameSize: " << header.GetSize()
        << " | PayloadSize: " << packet->GetSize()
        << " | Sent: " << sentTime.GetSeconds() << " s"
        << " | Received: " << receivedTime.GetSeconds() << " s"
        << " | Age: " << delay.GetMilliSeconds() << " ms"
        << " | Message: " << text
        << "\n\n";

        file.close();
    }

} // namespace ns3