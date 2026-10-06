#include "MitM.h"

#include "ns3/log.h"
#include "ns3/packet.h"
#include "ns3/socket.h"
#include "ns3/tcp-socket-factory.h"

#include <iomanip>
#include <sstream>
#include <vector>

namespace ns3
{

NS_LOG_COMPONENT_DEFINE("MitmTcpRelayApplication");
NS_OBJECT_ENSURE_REGISTERED(MitmTcpRelayApplication);

TypeId
MitmTcpRelayApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::MitmTcpRelayApplication")
            .SetParent<Application>()
            .SetGroupName("Applications")
            .AddConstructor<MitmTcpRelayApplication>()
            .AddAttribute("Protocol",
                          "Socket factory used for source and remote connections.",
                          TypeIdValue(TcpSocketFactory::GetTypeId()),
                          MakeTypeIdAccessor(&MitmTcpRelayApplication::m_protocolTid),
                          MakeTypeIdChecker())
            .AddAttribute("Local",
                          "Local address on which source connections are accepted.",
                          AddressValue(),
                          MakeAddressAccessor(&MitmTcpRelayApplication::m_local),
                          MakeAddressChecker())
            .AddAttribute("Remote",
                          "Remote address to which accepted connections are relayed.",
                          AddressValue(),
                          MakeAddressAccessor(&MitmTcpRelayApplication::m_remoteAddress),
                          MakeAddressChecker());
    return tid;
}

MitmTcpRelayApplication::MitmTcpRelayApplication() = default;

MitmTcpRelayApplication::~MitmTcpRelayApplication() = default;

void
MitmTcpRelayApplication::StartApplication()
{
    NS_LOG_FUNCTION(this);

    m_listenSocket = Socket::CreateSocket(GetNode(), m_protocolTid);
    if (m_listenSocket->Bind(m_local) == -1)
    {
        NS_FATAL_ERROR("MitmTcpRelayApplication failed to bind Local");
    }
    if (m_listenSocket->Listen() == -1)
    {
        NS_FATAL_ERROR("MitmTcpRelayApplication failed to listen");
    }

    m_listenSocket->SetAcceptCallback(
        MakeNullCallback<bool, Ptr<Socket>, const Address&>(),
        MakeCallback(&MitmTcpRelayApplication::HandleAccept, this));
}

void
MitmTcpRelayApplication::StopApplication()
{
    NS_LOG_FUNCTION(this);

    for (auto& connection : m_connections)
    {
        CloseConnection(connection);
    }
    m_connections.clear();

    if (m_listenSocket)
    {
        m_listenSocket->Close();
        m_listenSocket = nullptr;
    }
}

void
MitmTcpRelayApplication::DoDispose()
{
    StopApplication();
    Application::DoDispose();
}

Ptr<Packet>
MitmTcpRelayApplication::ModifyPacket(Ptr<const Packet> packet)
{
    return packet->Copy();
}

void
MitmTcpRelayApplication::HandleAccept(Ptr<Socket> source, const Address& from)
{
    NS_LOG_FUNCTION(this << source << from);

    Connection connection;
    connection.source = source;
    connection.remote = Socket::CreateSocket(GetNode(), m_protocolTid);

    source->SetRecvCallback(MakeCallback(&MitmTcpRelayApplication::HandleSourceRead, this));
    source->SetCloseCallbacks(MakeCallback(&MitmTcpRelayApplication::HandlePeerClose, this),
                               MakeCallback(&MitmTcpRelayApplication::HandlePeerError, this));
    connection.remote->SetRecvCallback(
        MakeCallback(&MitmTcpRelayApplication::HandleRemoteRead, this));
    connection.remote->SetConnectCallback(
        MakeCallback(&MitmTcpRelayApplication::HandleRemoteConnect, this),
        MakeCallback(&MitmTcpRelayApplication::HandleRemoteConnectFailed, this));
    connection.remote->SetCloseCallbacks(
        MakeCallback(&MitmTcpRelayApplication::HandlePeerClose, this),
        MakeCallback(&MitmTcpRelayApplication::HandlePeerError, this));

    m_connections.push_back(connection);
    Connection& stored = m_connections.back();
    if (stored.remote->Connect(m_remoteAddress) == -1)
    {
        NS_LOG_WARN("Remote connection could not be started");
    }
}

void
MitmTcpRelayApplication::HandleSourceRead(Ptr<Socket> source)
{
    Connection* connection = FindBySource(source);
    if (!connection)
    {
        return;
    }

    Address from;
    while (Ptr<Packet> packet = source->RecvFrom(from))
    {
        if (packet->GetSize() == 0)
        {
            break;
        }
        ++m_receivedPackets;
        LogPacket("received from source", packet);
        Ptr<Packet> modified = ModifyPacket(packet);
        if (modified)
        {
            Forward(*connection, connection->remote, modified);
        }
    }
}

void
MitmTcpRelayApplication::HandleRemoteRead(Ptr<Socket> remote)
{
    Connection* connection = FindByRemote(remote);
    if (!connection)
    {
        return;
    }

    Address from;
    while (Ptr<Packet> packet = remote->RecvFrom(from))
    {
        if (packet->GetSize() == 0)
        {
            break;
        }
        LogPacket("received from remote", packet);
        Ptr<Packet> modified = ModifyPacket(packet);
        if (modified)
        {
            Forward(*connection, connection->source, modified);
        }
    }
}

void
MitmTcpRelayApplication::HandleRemoteConnect(Ptr<Socket> remote)
{
    Connection* connection = FindByRemote(remote);
    if (!connection)
    {
        return;
    }

    connection->remoteConnected = true;
    while (!connection->pending.empty())
    {
        Ptr<Packet> packet = connection->pending.front();
        connection->pending.pop_front();
        Forward(*connection, connection->remote, packet);
    }
}

void
MitmTcpRelayApplication::HandleRemoteConnectFailed(Ptr<Socket> remote)
{
    NS_LOG_WARN("Remote connection failed");
    RemoveConnection(remote);
}

void
MitmTcpRelayApplication::Forward(Connection& connection,
                                  Ptr<Socket> destination,
                                  Ptr<Packet> packet)
{
    if (destination == connection.remote && !connection.remoteConnected)
    {
        connection.pending.push_back(packet);
        return;
    }

    if (destination->Send(packet) >= 0)
    {
        ++m_forwardedPackets;
        LogPacket("sent", packet);
    }
}

void
MitmTcpRelayApplication::LogPacket(const char* direction, Ptr<const Packet> packet)
{
    std::vector<uint8_t> bytes(packet->GetSize());
    packet->CopyData(bytes.data(), bytes.size());

    std::ostringstream payload;
    payload << std::hex << std::setfill('0');
    for (uint8_t byte : bytes)
    {
        payload << std::setw(2) << static_cast<unsigned>(byte) << ' ';
    }

    NS_LOG_INFO("MitM " << direction << " (" << bytes.size() << " bytes): "
                         << payload.str());
}

MitmTcpRelayApplication::Connection*
MitmTcpRelayApplication::FindBySource(Ptr<Socket> socket)
{
    for (auto& connection : m_connections)
    {
        if (connection.source == socket)
        {
            return &connection;
        }
    }
    return nullptr;
}

MitmTcpRelayApplication::Connection*
MitmTcpRelayApplication::FindByRemote(Ptr<Socket> socket)
{
    for (auto& connection : m_connections)
    {
        if (connection.remote == socket)
        {
            return &connection;
        }
    }
    return nullptr;
}

void
MitmTcpRelayApplication::HandlePeerClose(Ptr<Socket> socket)
{
    RemoveConnection(socket);
}

void
MitmTcpRelayApplication::HandlePeerError(Ptr<Socket> socket)
{
    RemoveConnection(socket);
}

void
MitmTcpRelayApplication::CloseConnection(Connection& connection)
{
    if (connection.source)
    {
        connection.source->SetRecvCallback(MakeNullCallback<void, Ptr<Socket>>());
        connection.source->SetCloseCallbacks(MakeNullCallback<void, Ptr<Socket>>(),
                                              MakeNullCallback<void, Ptr<Socket>>());
        connection.source->Close();
    }
    if (connection.remote)
    {
        connection.remote->SetRecvCallback(MakeNullCallback<void, Ptr<Socket>>());
        connection.remote->SetConnectCallback(MakeNullCallback<void, Ptr<Socket>>(),
                                               MakeNullCallback<void, Ptr<Socket>>());
        connection.remote->SetCloseCallbacks(MakeNullCallback<void, Ptr<Socket>>(),
                                              MakeNullCallback<void, Ptr<Socket>>());
        connection.remote->Close();
    }
    connection.pending.clear();
}

void
MitmTcpRelayApplication::RemoveConnection(Ptr<Socket> socket)
{
    for (auto it = m_connections.begin(); it != m_connections.end(); ++it)
    {
        if (it->source == socket || it->remote == socket)
        {
            CloseConnection(*it);
            m_connections.erase(it);
            return;
        }
    }
}

uint32_t
MitmTcpRelayApplication::GetReceivedPackets() const
{
    return m_receivedPackets;
}

uint32_t
MitmTcpRelayApplication::GetForwardedPackets() const
{
    return m_forwardedPackets;
}

} // namespace ns3
