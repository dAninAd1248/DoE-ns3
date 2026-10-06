#ifndef MITM_INTERPOLATION_APPLICATION_H
#define MITM_INTERPOLATION_APPLICATION_H

#include "ns3/address.h"
#include "ns3/application.h"
#include "ns3/event-id.h"
#include "ns3/nstime.h"
#include "ns3/ptr.h"
#include "ns3/type-id.h"

#include <list>

namespace ns3
{

class Socket;
class Packet;

/**
 * @ingroup applications
 * @brief Relays a single inbound TCP connection to one of two downstream
 * nodes (RemoteA / RemoteB), switching the active destination every
 * SwitchInterval seconds.
 *
 * Both downstream sockets stay connected for the whole lifetime of the
 * application; toggling only changes which one newly-arrived bytes are
 * written to.
 */
class MitmInterpolationApplication : public Application
{
  public:
    static TypeId GetTypeId();

    MitmInterpolationApplication();
    ~MitmInterpolationApplication() override;

  protected:
    void DoDispose() override;

  private:
    void StartApplication() override;
    void StopApplication() override;

    void ConnectToRemotes();    //!< Open the persistent sockets to RemoteA and RemoteB
    void ToggleActiveRemote();  //!< Flip the active downstream target and reschedule the next toggle

    void HandleAccept(Ptr<Socket> socket, const Address& from); //!< New connection from the Source
    void HandleRead(Ptr<Socket> socket);      //!< Forward Source data to the active downstream socket
    void HandlePeerClose(Ptr<Socket> socket); //!< Source connection closed by peer
    void HandlePeerError(Ptr<Socket> socket); //!< Error on a Source connection

    // Configuration (set via attributes)
    TypeId m_protocolTid;   //!< Socket factory type (e.g. ns3::TcpSocketFactory)
    Address m_local;        //!< Address/port to accept the Source's connection on
    Address m_remoteA;      //!< Address/port of downstream target #0
    Address m_remoteB;      //!< Address/port of downstream target #1
    Time m_switchInterval;  //!< How often the active downstream target toggles

    // Runtime state
    EventId m_switchEvent;      //!< Pending toggle event
    uint32_t m_activeRemote{0}; //!< 0 = RemoteA active, 1 = RemoteB active

    // Sockets
    Ptr<Socket> m_listenSocket;             //!< Accepts the Source's connection
    std::list<Ptr<Socket>> m_sourceSockets; //!< Accepted connections from the Source
    Ptr<Socket> m_remoteASocket;            //!< Persistent outbound socket to RemoteA
    Ptr<Socket> m_remoteBSocket;            //!< Persistent outbound socket to RemoteB
};

} // namespace ns3

#endif // MITM_INTERPOLATION_APPLICATION_H