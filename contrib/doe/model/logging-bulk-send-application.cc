#include "logging-bulk-send-application.h"

#include "ns3/log.h"
#include "ns3/packet.h"

#include <iomanip>
#include <sstream>
#include <vector>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("LoggingBulkSendApplication");
NS_OBJECT_ENSURE_REGISTERED(LoggingBulkSendApplication);

TypeId
LoggingBulkSendApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::LoggingBulkSendApplication")
            .SetParent<BulkSendApplication>()
            .SetGroupName("Applications")
            .AddConstructor<LoggingBulkSendApplication>();
    return tid;
}

LoggingBulkSendApplication::LoggingBulkSendApplication()
{
    m_txTrace.ConnectWithoutContext(
        MakeCallback(&LoggingBulkSendApplication::LogPayload, this));
}

LoggingBulkSendApplication::~LoggingBulkSendApplication() = default;

void
LoggingBulkSendApplication::LogPayload(Ptr<const Packet> packet)
{
    std::vector<uint8_t> bytes(packet->GetSize());
    packet->CopyData(bytes.data(), bytes.size());

    std::ostringstream payload;
    payload << std::hex << std::setfill('0');
    for (uint8_t byte : bytes)
    {
        payload << std::setw(2) << static_cast<unsigned>(byte) << ' ';
    }

    NS_LOG_INFO("BulkSend payload (" << bytes.size() << " bytes): " << payload.str());
}

} // namespace ns3
