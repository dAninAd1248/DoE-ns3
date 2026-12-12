#include "mitm-byte-fill-application.h"

#include "ns3/log.h"
#include "ns3/packet.h"

#include <vector>
#include "ns3/seq-ts-size-header.h"
#include "ns3/abort.h"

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

// Ptr<Packet>
// MitmByteFillApplication::ModifyPacket(Ptr<const Packet> packet)
// {
//     NS_LOG_FUNCTION(this);
//     std::vector<uint8_t> bytes(packet->GetSize(), 0xff);
//     return Create<Packet>(bytes.data(), bytes.size());
// }

Ptr<Packet>
MitmByteFillApplication::ModifyPacket(Ptr<const Packet> packet)
{
    NS_LOG_FUNCTION(this);

    Ptr<Packet> original = packet->Copy();

    SeqTsSizeHeader header;

    NS_ABORT_MSG_IF(
        original->GetSize() < header.GetSerializedSize(),
        "Incomplete application header");

    original->RemoveHeader(header);

    NS_ABORT_MSG_IF(
        header.GetSize() != packet->GetSize(),
        "Packet does not contain exactly one complete application message");

    std::vector<uint8_t> bytes(original->GetSize(), 0xff);

    Ptr<Packet> modified =
        Create<Packet>(bytes.data(), bytes.size());

    modified->AddHeader(header);

    return modified;
}

} // namespace ns3
