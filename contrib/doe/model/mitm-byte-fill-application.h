#ifndef MITM_BYTE_FILL_APPLICATION_H
#define MITM_BYTE_FILL_APPLICATION_H

#include "MitM.h"

namespace ns3
{

class MitmByteFillApplication : public MitmTcpRelayApplication
{
  public:
    static TypeId GetTypeId();

    MitmByteFillApplication();
    ~MitmByteFillApplication() override;

  protected:
    Ptr<Packet> ModifyPacket(Ptr<const Packet> packet) override;
};

} // namespace ns3

#endif
