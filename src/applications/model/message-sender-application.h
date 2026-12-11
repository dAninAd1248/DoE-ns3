#ifndef STRING_SENDER_APPLICATION_H
#define STRING_SENDER_APPLICATION_H

#include "ns3/address.h"
#include "ns3/application.h"
#include "ns3/ptr.h"
#include "ns3/socket.h"
#include "ns3/type-id.h"
#include "ns3/event-id.h"
#include "ns3/nstime.h"

#include <cstddef>
#include <string>
#include <vector>
namespace ns3
{

class StringSenderApplication : public Application
{
public:
    static TypeId GetTypeId();

    StringSenderApplication();
    ~StringSenderApplication() override;

protected:
    void DoDispose() override;

private:
    void StartApplication() override;
    void StopApplication() override;

    void ConnectionSucceeded(Ptr<Socket> socket);
    void ConnectionFailed(Ptr<Socket> socket);

    void HandleSend(Ptr<Socket> socket, uint32_t txSpace);

    void SendRemainingData();
    void PrepareMessage();

    uint32_t m_messageCount{1};
    
    uint32_t m_messagesSent{0};

    Time m_messageInterval{Seconds(1.0)};

    EventId m_nextMessageEvent;

    bool m_messageInProgress{false};

    void SendNextMessage();

    Ptr<Socket> m_socket;

    Address m_peer;
    uint32_t m_seq{0};
    std::string m_message;


    std::vector<uint8_t> m_frameBytes;
    // Number of application bytes already handed to TCP
    std::size_t m_offset{0};

    bool m_connected{false};
};

} // namespace ns3

#endif