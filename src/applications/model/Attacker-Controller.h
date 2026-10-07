#ifndef controller_APPLICATION_H
#define controller_APPLICATION_H

#include "seq-ts-size-header.h"
#include "source-application.h"

#include "ns3/data-rate.h"
#include "ns3/event-id.h"
#include "ns3/ptr.h"
#include "ns3/traced-callback.h"
#include "ns3/traced-value.h"


#include "replay-attack-MitM.h"
#include "ns3/inet-socket-address.h"
#include "ns3/inet6-socket-address.h"
#include <unordered_map>

namespace ns3
{

class RandomVariableStream;
class Packet;
class ControllerAttackerApplication : public MitmReplayApplication{
    public:
    static TypeId GetTypeId();

    ControllerAttackerApplication();
    ~ControllerAttackerApplication() override;

    protected:
    
    void DoStartApplication() override;
    void DoStopApplication() override;
    void CancelEvents() override;
    void HandleRead(Ptr<Socket> socket) override;
    void HandleAccept(Ptr<Socket> socket, const Address& from) override;
    void SendPacket(const Ptr<Packet>& p) override;
    void SendPacketSubTotal(const Ptr<Packet>& packet);
    void SwitchDestination();
    // we already have a listen and sender socket from the parent, so we just need one more
    Ptr<Socket> m_SecondSenderSocket;
    uint32_t m_SecSockport;
    Address m_SecAddress;
    uint32_t m_switchTimer;
    bool m_useSecondDestination = false;
    EventId m_switchEvent;

#endif

};
}