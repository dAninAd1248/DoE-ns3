#ifndef LOGGING_PACKET_SINK_H
#define LOGGING_PACKET_SINK_H

#include "ns3/packet-sink.h"

namespace ns3
{

class Packet;
class Address;

class APILoggingPacketSink : public PacketSink
{
  public:
    static TypeId GetTypeId();

    APILoggingPacketSink();
    ~APILoggingPacketSink() override;

  private:
    void LogPayload(Ptr<const Packet> packet, const Address& from);
    std::string m_filePath;
};

} // namespace ns3

#endif
