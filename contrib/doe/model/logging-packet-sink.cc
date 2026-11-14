#include "logging-packet-sink.h"

#include "ns3/log.h"
#include "ns3/packet.h"

#include <iomanip>
#include <sstream>
#include <iostream>
#include <fstream>
#include <vector>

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
            .AddConstructor<LoggingPacketSink>();
    return tid;
}

LoggingPacketSink::LoggingPacketSink()
{
    m_rxTrace.ConnectWithoutContext(
        MakeCallback(&LoggingPacketSink::LogPayload, this));
}

LoggingPacketSink::~LoggingPacketSink() = default;

void
LoggingPacketSink::LogPayload(Ptr<const Packet> packet, const Address& from)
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

    std::ofstream file("DoEProj/appFileExecutionTestLogs/logTest.txt");
    file << text;
    file.close();
}

} // namespace ns3
