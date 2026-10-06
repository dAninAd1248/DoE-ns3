
#include "ns3/customPacketSenderHelper.h"
#include "ns3/string.h"

namespace ns3
{

BulkSendHelper::CustomPacketSenderHelper(const std::string& protocol, const Address& address, const std::string& destination)
    : ApplicationHelper("ns3::CustomPacketSenderCustomPacketSender")
{
    m_factory.Set("Protocol", StringValue(protocol));
    m_factory.Set("Remote", AddressValue(address));
    m_factory.set("Destination", StringValue(destination));

}

} // namespace ns3
