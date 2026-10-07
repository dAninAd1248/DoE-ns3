#include "Attacker-Controller-helper.h"

#include "ns3/string.h"
#include "ns3/uinteger.h"

namespace ns3
{

AttackControllerHelper::AttackControllerHelper(const std::string& protocol,
                                               const Address& localAddress,
                                               const Address& remoteAddress1,
                                               const Address& remoteAddress2,
                                               uint32_t switchTimer)
    : ApplicationHelper("ns3::ControllerAttackerApplication")
{
    m_factory.Set("Protocol", StringValue(protocol));
    m_factory.Set("Local", AddressValue(localAddress));
    m_factory.Set("Remote",AddressValue(remoteAddress1));
    m_factory.Set("SecondDest", AddressValue(remoteAddress2));
    m_factory.Set("SwitchTimer", UintegerValue(switchTimer));

}

}


