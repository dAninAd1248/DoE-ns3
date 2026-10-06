#include "replay-attack-MitM-helper.h"

#include "ns3/string.h"

namespace ns3
{

replayAttackHelper::replayAttackHelper(const std::string& protocol, const Address& localAddress, const Address& remoteAddress)
    : ApplicationHelper("ns3::MitmReplayApplication")
{
    m_factory.Set("Protocol", StringValue(protocol));
    m_factory.Set("Local", AddressValue(localAddress));
    m_factory.Set("Remote",AddressValue(remoteAddress));
    

}

}


