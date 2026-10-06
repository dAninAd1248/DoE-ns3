#include "Mitm_Interpolation-application.h"

#include "ns3/fatal-error.h"
#include "ns3/log.h"
#include "ns3/node.h"
#include "ns3/packet.h"
#include "ns3/simulator.h"
#include "ns3/socket.h"
#include "ns3/tcp-socket-factory.h"

#include <iostream>

namespace ns3 {

NS_LOG_COMPONENT_DEFINE("MitmInterpolationApplication");

NS_OBJECT_ENSURE_REGISTERED(MitmInterpolationApplication);

// Declares this class and its settable options to ns-3
TypeId
MitmInterpolationApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::MitmInterpolationApplication")
            .SetParent<Application>()
            .SetGroupName("Applications")
            .AddConstructor<MitmInterpolationApplication>()
            .AddAttribute("Local",
                          "Address/port to accept the Source's connection on.",
                          AddressValue(),
                          MakeAddressAccessor(&MitmInterpolationApplication::m_local),
                          MakeAddressChecker())
            .AddAttribute("RemoteA",
                          "Address/port of downstream target #0.",
                          AddressValue(),
                          MakeAddressAccessor(&MitmInterpolationApplication::m_remoteA),
                          MakeAddressChecker())
            .AddAttribute("RemoteB",
                          "Address/port of downstream target #1.",
                          AddressValue(),
                          MakeAddressAccessor(&MitmInterpolationApplication::m_remoteB),
                          MakeAddressChecker())
            .AddAttribute("Protocol",
                          "The type of protocol to use (a subclass of ns3::SocketFactory).",
                          TypeIdValue(TcpSocketFactory::GetTypeId()),
                          MakeTypeIdAccessor(&MitmInterpolationApplication::m_protocolTid),
                          MakeTypeIdChecker())
            .AddAttribute("SwitchInterval",
                          "How often the active downstream target toggles.",
                          TimeValue(Seconds(5)),
                          MakeTimeAccessor(&MitmInterpolationApplication::m_switchInterval),
                          MakeTimeChecker());
    return tid;
}

MitmInterpolationApplication::MitmInterpolationApplication()
{
    NS_LOG_FUNCTION(this);
}

MitmInterpolationApplication::~MitmInterpolationApplication()
{
    NS_LOG_FUNCTION(this);
}

// Lets go of all sockets before this object is destroyed
void
MitmInterpolationApplication::DoDispose()
{
    NS_LOG_FUNCTION(this);
    m_listenSocket = nullptr;
    m_sourceSockets.clear();
    m_remoteASocket = nullptr;
    m_remoteBSocket = nullptr;
    Application::DoDispose();
}

// Runs once at start: listen for the Source, connect to both remotes, start toggling
void
MitmInterpolationApplication::StartApplication()
{
    NS_LOG_FUNCTION(this);

    m_listenSocket = Socket::CreateSocket(GetNode(), m_protocolTid);
    if (m_listenSocket->Bind(m_local) == -1)
    {
        NS_FATAL_ERROR("Failed to bind listening socket");
    }
    if (m_listenSocket->Listen() == -1)
    {
        NS_FATAL_ERROR("Failed to listen on socket");
    }
    m_listenSocket->SetAcceptCallback(
        MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
        MakeCallback(&MitmInterpolationApplication::HandleAccept, this));

    ConnectToRemotes();

    m_switchEvent = Simulator::Schedule(m_switchInterval,
                                         &MitmInterpolationApplication::ToggleActiveRemote,
                                         this);
}

// Runs once at stop: stop toggling and close every socket
void
MitmInterpolationApplication::StopApplication()
{
    NS_LOG_FUNCTION(this);

    Simulator::Cancel(m_switchEvent);

    while (!m_sourceSockets.empty())
    {
        auto socket = m_sourceSockets.front();
        m_sourceSockets.pop_front();
        socket->Close();
    }

    if (m_listenSocket)
    {
        m_listenSocket->Close();
    }
    if (m_remoteASocket)
    {
        m_remoteASocket->Close();
    }
    if (m_remoteBSocket)
    {
        m_remoteBSocket->Close();
    }
}

// Connects to RemoteA and RemoteB and keeps both sockets open
void
MitmInterpolationApplication::ConnectToRemotes()
{
    NS_LOG_FUNCTION(this);

    m_remoteASocket = Socket::CreateSocket(GetNode(), m_protocolTid);
    m_remoteASocket->Connect(m_remoteA);

    m_remoteBSocket = Socket::CreateSocket(GetNode(), m_protocolTid);
    m_remoteBSocket->Connect(m_remoteB);
}

// Switches between RemoteA and RemoteB, then schedules the next switch
void
MitmInterpolationApplication::ToggleActiveRemote()
{
    NS_LOG_FUNCTION(this);

    m_activeRemote = 1 - m_activeRemote;
    NS_LOG_INFO(this << " active downstream target is now "
                      << (m_activeRemote == 0 ? "RemoteA" : "RemoteB"));

    // Printed unconditionally (not gated by NS_LOG) so switches are visible by default
    std::cout << "[t=" << Simulator::Now().GetSeconds() << "s] MITM switched to "
              << (m_activeRemote == 0 ? "RemoteA" : "RemoteB") << std::endl;

    m_switchEvent = Simulator::Schedule(m_switchInterval,
                                         &MitmInterpolationApplication::ToggleActiveRemote,
                                         this);
}

// Called when the Source connects; sets up its callbacks and remembers it
void
MitmInterpolationApplication::HandleAccept(Ptr<Socket> socket, const Address& from)
{
    NS_LOG_FUNCTION(this << socket << from);

    socket->SetRecvCallback(MakeCallback(&MitmInterpolationApplication::HandleRead, this));
    socket->SetCloseCallbacks(MakeCallback(&MitmInterpolationApplication::HandlePeerClose, this),
                               MakeCallback(&MitmInterpolationApplication::HandlePeerError, this));
    m_sourceSockets.push_back(socket);
}

// Called when the Source sends data; forwards it to whichever remote is active
void
MitmInterpolationApplication::HandleRead(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);

    Ptr<Socket> activeSocket = (m_activeRemote == 0) ? m_remoteASocket : m_remoteBSocket;

    Address from;
    Ptr<Packet> packet;
    while ((packet = socket->RecvFrom(from)))
    {
        if (packet->GetSize() == 0)
        {
            break;
        }
        activeSocket->Send(packet);
    }
}

// Called when the Source disconnects; forgets its socket
void
MitmInterpolationApplication::HandlePeerClose(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);
    m_sourceSockets.remove(socket);
}

// Called when the Source's socket errors out; forgets its socket
void
MitmInterpolationApplication::HandlePeerError(Ptr<Socket> socket)
{
    NS_LOG_FUNCTION(this << socket);
    m_sourceSockets.remove(socket);
}

} // namespace ns3

