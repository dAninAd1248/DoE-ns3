#include "API-logging-packet-sink.h"

#include "ns3/log.h"
#include "ns3/packet.h"

#include <iomanip>
#include <sstream>
#include <iostream>
#include <fstream>
#include <vector>
#include "ns3/string.h"

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("APILoggingPacketSink");
NS_OBJECT_ENSURE_REGISTERED(APILoggingPacketSink);

TypeId
APILoggingPacketSink::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::APILoggingPacketSink")
            .SetParent<PacketSink>()
            .SetGroupName("Applications")
            .AddConstructor<APILoggingPacketSink>()
            .AddAttribute("FilePath", "Name of path used to store the info received",
            StringValue(""),
            MakeStringAccessor(&APILoggingPacketSink::m_filePath),
            MakeStringChecker());
    return tid;
}

APILoggingPacketSink::APILoggingPacketSink()
{
    m_rxTrace.ConnectWithoutContext(
        MakeCallback(&APILoggingPacketSink::LogPayload, this));
}

APILoggingPacketSink::~APILoggingPacketSink() = default;

void
APILoggingPacketSink::LogPayload(Ptr<const Packet> packet, const Address& from)
{
    (void)from;
    std::vector<uint8_t> bytes(packet->GetSize());
    packet->CopyData(bytes.data(), bytes.size());

    std::ostringstream payload;
    payload << std::hex << std::setfill('0');
    for (uint8_t byte : bytes)
    {
        payload << std::setw(2) << static_cast<unsigned>(byte) << ' ';
    }
    std::string text(bytes.begin(), bytes.end());
    // NS_LOG_INFO("PacketSink payload (" << bytes.size() << " bytes): " << payload.str());
    
    NS_LOG_INFO(
    "PacketSink payload (" 
    << bytes.size() 
    << " bytes): " 
    // << payload.str()
    <<". Recovered text: "
    << text
    );

    NS_LOG_INFO("Opening file: " << m_filePath);
    std::ofstream file(m_filePath);
    file << text;
    file.close();
}

} // namespace ns3
