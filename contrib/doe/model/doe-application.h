// ai generated test application

#ifndef DOE_APPLICATION_H
#define DOE_APPLICATION_H

#include "ns3/application.h"
#include "ns3/data-rate.h"
#include "ns3/ptr.h"
#include "ns3/socket.h"

namespace ns3
{

class DoeApplication : public Application
{
  public:
    static TypeId GetTypeId();

    DoeApplication();
    ~DoeApplication() override;

    void Setup(Ptr<Socket> socket,
               Address peer,
               uint32_t packetSize,
               uint32_t packetCount,
               DataRate dataRate);

  private:
    void StartApplication() override;
    void StopApplication() override;

    Ptr<Socket> m_socket;
    Address m_peer;
    uint32_t m_packetSize;
    uint32_t m_packetCount;
    DataRate m_dataRate;
};

} // namespace ns3

#endif