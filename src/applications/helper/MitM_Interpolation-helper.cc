#include "MitM_Interpolation-helper.h"

#include "ns3/string.h"

namespace ns3 {

// Points the factory at MitmInterpolationApplication and preloads its attributes
MitmInterpolationHelper::MitmInterpolationHelper(const std::string& protocol,
                                                  const Address& localAddress,
                                                  const Address& remoteA,
                                                  const Address& remoteB)
    : ApplicationHelper("ns3::MitmInterpolationApplication")
{
    SetAttribute("Protocol", StringValue(protocol));
    SetAttribute("Local", AddressValue(localAddress));
    SetAttribute("RemoteA", AddressValue(remoteA));
    SetAttribute("RemoteB", AddressValue(remoteB));
}

} // namespace ns3
