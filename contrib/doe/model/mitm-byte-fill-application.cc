#include "mitm-byte-fill-application.h"

#include "ns3/log.h"
#include "ns3/packet.h"

#include <vector>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("MitmByteFillApplication");
NS_OBJECT_ENSURE_REGISTERED(MitmByteFillApplication);

TypeId
MitmByteFillApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::MitmByteFillApplication")
            .SetParent<MitmTcpRelayApplication>()
            .SetGroupName("Applications")
            .AddConstructor<MitmByteFillApplication>();
    return tid;
}

MitmByteFillApplication::MitmByteFillApplication() = default;

MitmByteFillApplication::~MitmByteFillApplication() = default;

Ptr<Packet>
MitmByteFillApplication::ModifyPacket(Ptr<const Packet> packet)
{
    NS_LOG_FUNCTION(this);
    std::vector<uint8_t> bytes(packet->GetSize(), 0xff);
    return Create<Packet>(bytes.data(), bytes.size());
}

} // namespace ns3
