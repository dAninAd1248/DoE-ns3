#ifndef STRING_SENDER_HELPER_H
#define STRING_SENDER_HELPER_H

#include "ns3/address.h"
#include "ns3/application-helper.h"
#include "ns3/string.h"

namespace ns3
{

class StringSenderHelper : public ApplicationHelper
{
public:
    explicit StringSenderHelper(const Address& remote)
        : ApplicationHelper("ns3::StringSenderApplication")
    {
        m_factory.Set(
            "Remote",
            AddressValue(remote));
    }
};

} // namespace ns3

#endif