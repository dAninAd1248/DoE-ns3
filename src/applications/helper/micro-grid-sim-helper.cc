#include "micro-grid-sim-helper.h"

#include "ns3/string.h"

namespace ns3
{

ControllerApplicationHelper::ControllerApplicationHelper(const std::string& protocol, const Address& localAddressPhys,const Address& localAddressDigi, const Address& remoteDigiAddress, const Address& remotePhysAddress)
    : ApplicationHelper("ns3::ControllerApplication")
{
    m_factory.Set("Protocol", StringValue(protocol));
    m_factory.Set("LocalPhys", AddressValue(localAddressPhys));
    m_factory.Set("LocalDigi", AddressValue(localAddressDigi));
    m_factory.Set("RemoteDigi",AddressValue(remoteDigiAddress));
    m_factory.Set("RemotePhys",AddressValue(remotePhysAddress));
    m_factory.Set("Remote", AddressValue(remoteDigiAddress));


}

}


