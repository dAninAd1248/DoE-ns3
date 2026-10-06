#ifndef LOGGING_BULK_SEND_APPLICATION_H
#define LOGGING_BULK_SEND_APPLICATION_H

#include "ns3/bulk-send-application.h"

namespace ns3
{

class Packet;

class LoggingBulkSendApplication : public BulkSendApplication
{
  public:
    static TypeId GetTypeId();

    LoggingBulkSendApplication();
    ~LoggingBulkSendApplication() override;

  private:
    void LogPayload(Ptr<const Packet> packet);
};

} // namespace ns3

#endif
