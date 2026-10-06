#ifndef MITM_TCP_RELAY_APPLICATION_H
#define MITM_TCP_RELAY_APPLICATION_H

#include "ns3/address.h"
#include "ns3/application.h"
#include "ns3/ptr.h"
#include "ns3/traced-callback.h"
#include "ns3/type-id.h"

#include <list>

namespace ns3
{

class Packet;
class Socket;

/**
 * A bidirectional TCP application-layer relay.
 *
 * The relay accepts source connections on Local, creates one downstream
 * connection to Remote for each source connection, and forwards bytes in both
 * directions. Subclasses can override ModifyPacket() to transform forwarded
 * packets.
 */
class MitmTcpRelayApplication : public Application
{
  public:
    static TypeId GetTypeId();

    MitmTcpRelayApplication();
    ~MitmTcpRelayApplication() override;

    uint32_t GetReceivedPackets() const;
    uint32_t GetForwardedPackets() const;

  protected:
    void DoDispose() override;

    /** Transform one forwarded packet. Returning nullptr drops the packet. */
    virtual Ptr<Packet> ModifyPacket(Ptr<const Packet> packet);

  private:
    struct Connection
    {
        Ptr<Socket> source;
        Ptr<Socket> remote;
        std::list<Ptr<Packet>> pending;
        bool remoteConnected{false};
    };

    void StartApplication() override;
    void StopApplication() override;

    void HandleAccept(Ptr<Socket> socket, const Address& from);
    void HandleSourceRead(Ptr<Socket> socket);
    void HandleRemoteRead(Ptr<Socket> socket);
    void HandleRemoteConnect(Ptr<Socket> socket);
    void HandleRemoteConnectFailed(Ptr<Socket> socket);
    void HandlePeerClose(Ptr<Socket> socket);
    void HandlePeerError(Ptr<Socket> socket);

    Connection* FindBySource(Ptr<Socket> socket);
    Connection* FindByRemote(Ptr<Socket> socket);
    void Forward(Connection& connection, Ptr<Socket> destination, Ptr<Packet> packet);
    void LogPacket(const char* direction, Ptr<const Packet> packet);
    void CloseConnection(Connection& connection);
    void RemoveConnection(Ptr<Socket> socket);

    TypeId m_protocolTid;
    Address m_local;
    Address m_remoteAddress;
    Ptr<Socket> m_listenSocket;
    std::list<Connection> m_connections;
    uint32_t m_receivedPackets{0};
    uint32_t m_forwardedPackets{0};

    TracedCallback<Ptr<const Packet>> m_rxTrace;
    TracedCallback<Ptr<const Packet>> m_txTrace;
};

} // namespace ns3

#endif
