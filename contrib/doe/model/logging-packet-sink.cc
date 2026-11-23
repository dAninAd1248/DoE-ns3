#include "logging-packet-sink.h"

#include "ns3/log.h"
#include "ns3/packet.h"
#include "ns3/simulator.h"
#include "ns3/seq-ts-size-header.h"
#include <iomanip>
#include <sstream>
#include <iostream>
#include <fstream>
#include <vector>
#include "ns3/string.h"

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
            .AddAttribute("FilePath", "Name of path used to store the info received",
            StringValue(""),
            MakeStringAccessor(&LoggingPacketSink::m_filePath),
            MakeStringChecker());
    return tid;
}

LoggingPacketSink::LoggingPacketSink()
{
    TraceConnectWithoutContext(
            "RxWithSeqTsSize",
            MakeCallback(
                &LoggingPacketSink::LogPayloadWithHeader,
                this
            )
        );
}

LoggingPacketSink::~LoggingPacketSink() = default;

void
LoggingPacketSink::LogPayload(Ptr<const Packet> packet, const Address& from)
{
    (void)from;
    SeqTsSizeHeader header;
    Ptr<Packet> packetCopy = packet->Copy();
    packetCopy->RemoveHeader(header);
    Time sentTime = header.GetTs();
    // uint32_t sequence = header.GetSeq();
    // uint64_t originalSize = header.GetSize();

    Time receivedTime = Simulator::Now();

    Time delay = receivedTime - sentTime;

    // NS_LOG_INFO(
    //     "Sent: " << sentTime.GetSeconds() << " s"
    //     << " Received: " << receivedTime.GetSeconds() << " s"
    //     << " Delay: " << delay.GetMilliSeconds() << " ms"
    // );


    std::ofstream latencyFile("latency-log.txt", std::ios::app);



    std::vector<uint8_t> bytes(packetCopy->GetSize());


    packetCopy->CopyData(bytes.data(), bytes.size());

    std::ostringstream payload;
    payload << std::hex << std::setfill('0');
    for (uint8_t byte : bytes)
    {
        payload << std::setw(2) << static_cast<unsigned>(byte) << ' ';
    }
    // std::string text(bytes.begin(), bytes.end());
    // NS_LOG_INFO("PacketSink payload (" << bytes.size() << " bytes): " << payload.str());
    
    // NS_LOG_INFO(
    // "PacketSink payload (" 
    // << bytes.size() 
    // << " bytes): " 
    // << payload.str()
    // );



    // NS_LOG_INFO("Opening file: " << m_filePath);
    if(m_flag){
        std::ofstream file(m_filePath);
        file
            << "Sent: " << sentTime.GetSeconds() << " s"
            << " Received: " << receivedTime.GetSeconds() << " s"
            << " Delay: " << delay.GetMilliSeconds() << " ms"
            << '\n';

        file.close();
        m_flag = false;}
    }


void
LoggingPacketSink::LogPayloadWithHeader(
    Ptr<const Packet> packet,
    const Address& from,
    const Address& local,
    const SeqTsSizeHeader& header)
{
    Time sentTime = header.GetTs();
    Time receivedTime = Simulator::Now();
    Time delay = receivedTime - sentTime;

    std::vector<uint8_t> bytes(packet->GetSize());

    if (!bytes.empty())
    {
        packet->CopyData(bytes.data(), bytes.size());
    }

    std::string text(bytes.begin(), bytes.end());

    NS_LOG_INFO(
        "Seq: " << header.GetSeq()
        << " | Sent: " << sentTime.GetSeconds() << " s"
        << " | Received: " << receivedTime.GetSeconds() << " s"
        << " | Age: " << delay.GetMilliSeconds() << " ms"
        << " | Message: " << text
    );
}

} // namespace ns3
