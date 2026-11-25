#ifndef LOGGING_PACKET_SINK_H
#define LOGGING_PACKET_SINK_H

#include "ns3/packet-sink.h"
#include "ns3/seq-ts-size-header.h"
namespace ns3
{

class Packet;
class Address;

class LoggingPacketSink : public PacketSink
{
  public:
    static TypeId GetTypeId();

    LoggingPacketSink();
    ~LoggingPacketSink() override;

  private:

    void LogPayload(
        Ptr<const Packet> packet,
        const Address& from);

    void LogPayloadWithHeader(
        Ptr<const Packet> packet,
        const Address& from,
        const Address& local,
        const SeqTsSizeHeader& header);
        std::string m_filePath;

  protected:
    void NotifyConstructionCompleted() override;
};

} // namespace ns3

#endif
