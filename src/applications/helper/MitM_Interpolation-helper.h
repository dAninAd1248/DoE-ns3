#ifndef MITM_INTERPOLATION_HELPER_H
#define MITM_INTERPOLATION_HELPER_H

#include "ns3/application-helper.h"

namespace ns3 {

// Installs a MitmInterpolationApplication configured to relay Source traffic to RemoteA/RemoteB
class MitmInterpolationHelper : public ApplicationHelper
{
public:
    MitmInterpolationHelper(const std::string& protocol,
                             const Address& localAddress,
                             const Address& remoteA,
                             const Address& remoteB);
};

} // namespace ns3

#endif // MITM_INTERPOLATION_HELPER_H
