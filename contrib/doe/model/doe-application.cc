// ai generated test application

#include "doe-application.h"

namespace ns3
{

NS_OBJECT_ENSURE_REGISTERED(DoeApplication);

TypeId
DoeApplication::GetTypeId()
{
    static TypeId tid =
        TypeId("ns3::DoeApplication")
            .SetParent<Application>()
            .SetGroupName("DoE")
            .AddConstructor<DoeApplication>();

    return tid;
}

DoeApplication::DoeApplication()
    : m_socket(nullptr),
      m_packetSize(0),
      m_packetCount(0),
      m_dataRate(0)
{
}

DoeApplication::~DoeApplication()
{
    m_socket = nullptr;
}

void
DoeApplication::Setup(Ptr<Socket> socket,
                      Address peer,
                      uint32_t packetSize,
                      uint32_t packetCount,
                      DataRate dataRate)
{
    m_socket = socket;
    m_peer = peer;
    m_packetSize = packetSize;
    m_packetCount = packetCount;
    m_dataRate = dataRate;
}

void
DoeApplication::StartApplication()
{
    m_socket->Bind();
    m_socket->Connect(m_peer);
}

void
DoeApplication::StopApplication()
{
    if (m_socket)
    {
        m_socket->Close();
    }
}

} // namespace ns3