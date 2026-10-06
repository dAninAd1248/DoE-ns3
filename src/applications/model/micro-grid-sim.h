//
// Copyright (c) 2006 Georgia Tech Research Corporation
//
// SPDX-License-Identifier: GPL-2.0-only
//
// Author: George F. Riley<riley@ece.gatech.edu>
//

// ns3 - On/Off Data Source Application class
// George F. Riley, Georgia Tech, Spring 2007
// Adapted from ApplicationOnOff in GTNetS.

#ifndef controller_APPLICATION_H
#define controller_APPLICATION_H

#include "seq-ts-size-header.h"
#include "source-application.h"

#include "ns3/data-rate.h"
#include "ns3/event-id.h"
#include "ns3/ptr.h"
#include "ns3/traced-callback.h"
#include "ns3/traced-value.h"


#include "sink-application.h"
#include "ns3/inet-socket-address.h"
#include "ns3/inet6-socket-address.h"
#include <unordered_map>

namespace ns3
{

class RandomVariableStream;
class Packet;

/**
 * @ingroup applications
 * @defgroup replay ReplayApplication
 *
 * 
 * ****CHANGE THE COMMENTS BELOW***
 * This traffic generator follows an On/Off pattern: after
 * Application::StartApplication
 * is called, "On" and "Off" states alternate. The duration of each of
 * these states is determined with the onTime and the offTime random
 * variables. During the "Off" state, no traffic is generated.
 * During the "On" state, cbr traffic is generated. This cbr traffic is
 * characterized by the specified "data rate" and "packet size".
 */
/**
 * @ingroup onoff
 *
 * @brief Generate traffic to a single destination according to an
 *        OnOff pattern.
 *
 * This traffic generator follows an On/Off pattern: after
 * Application::StartApplication
 * is called, "On" and "Off" states alternate. The duration of each of
 * these states is determined with the onTime and the offTime random
 * variables. During the "Off" state, no traffic is generated.
 * During the "On" state, cbr traffic is generated. This cbr traffic is
 * characterized by the specified "data rate" and "packet size".
 *
 * Note:  When an application is started, the first packet transmission
 * occurs _after_ a delay equal to (packet size/bit rate).  Note also,
 * when an application transitions into an off state in between packet
 * transmissions, the remaining time until when the next transmission
 * would have occurred is cached and is used when the application starts
 * up again.  
      * Example:  packet size = 1000 bits, bit rate = 500 bits/sec.
      * If the application is started at time 3 seconds, the first packet
      * transmission will be scheduled for time 5 seconds (3 + 1000/500)
      * and subsequent transmissions at 2 second intervals.  If the above
      * application were instead stopped at time 4 seconds, and restarted at
      * time 5.5 seconds, then the first packet would be sent at time 6.5 seconds,
      * because when it was stopped at 4 seconds, there was only 1 second remaining
      * until the originally scheduled transmission, and this time remaining
      * information is cached and used to schedule the next transmission
      * upon restarting.
 *
 * ^^^This means that, if the off state is reached while a packet is in the process of being
 * sent, the bits that remain to be sent get cached and placed on stand-by. Once the on state
 * is reached again, this cached is popped, and sending resumes. 
 * 
 * If the underlying socket type supports broadcast, this application
 ******>>> will automatically enable the SetAllowBroadcast(true) socket option.
 *
 * If the attribute "EnableSeqTsSizeHeader" is enabled, the application will
 * use some bytes of the payload to store an header with a sequence number,
 * a timestamp, and the size of the packet sent.
 * 
 *  Support for extracting
 * statistics from this header have been added to \c ns3::PacketSink
 * (enable its "EnableSeqTsSizeHeader" attribute), or users may extract
 * the header via trace sources.  Note that the continuity of the sequence
 * number may be disrupted across On/Off cycles.
 */
// public SourceApplication

class ControllerApplication :  public SourceApplication
{
  public:
    /**
     * @brief Get the type ID.
     * @return the object TypeId
     */
    static TypeId GetTypeId();

    ControllerApplication();
    ~ControllerApplication() override;

    uint64_t GetTotalRx() const;

    /**
     * @return pointer to listening socket
     */
    Ptr<Socket> GetListeningSocket() const;

    /**
     * @return list of pointers to accepted sockets
     */
    std::list<Ptr<Socket>> GetAcceptedSockets() const;

    /**
     * TracedCallback signature for a reception with addresses and SeqTsSizeHeader
     *
     * @param p The packet received (without the SeqTsSize header)
     * @param from From address
     * @param to Local address
     * @param header The SeqTsSize header
     */
    typedef void (*SeqTsSizeCallback)(Ptr<const Packet> p,
                                      const Address& from,
                                      const Address& to,
                                      const SeqTsSizeHeader& header);

    /**
     * @brief Set the total number of bytes to send.
     *
     * Once these bytes are sent, no packet is sent again, even in on state.
     * The value zero means that there is no limit.
     *
     * @param maxBytes the total number of bytes to send
     */
    void SetMaxBytes(uint64_t maxBytes);

    int64_t AssignStreams(int64_t stream) override;

  protected:
    void DoDispose() override;

    virtual void HandlePhysRead(Ptr<Socket> socket);
    /**
     * @brief Handle an incoming connection
     * @param socket the incoming connection socket
     * @param from the address the connection is from
     */

    virtual void HandleDigiRead(Ptr<Socket> socket);
    /**
     * @brief Handle an incoming connection
     * @param socket the incoming connection socket
     * @param from the address the connection is from
     */
    void HandlePhysAccept(Ptr<Socket> socket, const Address& from);
    /**
     * @brief Handle an connection close
     * @param socket the connected socket
     */

    void HandleDigiAccept(Ptr<Socket> socket, const Address& from);

    void HandlePeerClose(Ptr<Socket> socket);
    /**
     * @brief Handle an connection error
     * @param socket the connected socket
     */
    void HandlePeerError(Ptr<Socket> socket);
    uint64_t m_totBytes{0};              //!< Total bytes sent so far
    Address m_localDigi;
    Address m_localPhys;
    Address m_remoteDigi;
    Address m_remotePhys;
    Ptr<Socket> m_listenSocket_digi;
    Ptr<Socket> m_listenSocket_phys;
    Ptr<Socket> m_sendSocket_digi;
    Ptr<Socket> m_sendSocket_phys;
    uint32_t m_physPort;
    uint32_t m_digiPort;  
    Ptr<Packet> m_unsentPacket;          //!< Unsent packet cached for future attempt
    Ptr<Packet> packet;

  private:
    void DoConnectionSucceeded(Ptr<Socket> socket) override;
    void CancelEvents() override;
    void DoStopApplication() override;
    void DoStartApplication() override;


    /**
     * @brief Send a packet to physical twin
     */
    void PhysSendPacket(const Ptr<Packet>& p);


        /**
     * @brief Send a packet to digital twin
     */
    void DigiSendPacket(const Ptr<Packet>& p);
    /**
     * @brief Schedule the next packet transmission
     */
    void ScheduleNextTx();
    /**
     * @brief Schedule the next On period start
     */
    void ScheduleStartEvent();
    /**
     * @brief Schedule the next Off period start
     */
    void ScheduleStopEvent();

    /** reciever part--------------------
     * @brief Handle a packet received by the application
     * @param socket the receiving socket
     */
    
 /**
     * @brief Packet received: assemble byte stream to extract SeqTsSizeHeader
     * @param p received packet
     * @param from from address
     * @param localAddress local address
     *
     * The method assembles a received byte stream and extracts SeqTsSizeHeader
     * instances from the stream to export in a trace source.
     */
    void PacketReceived(const Ptr<Packet>& p, const Address& from, const Address& localAddress);

    /**
     * @brief Hashing for the Address class
     */
    struct AddressHash
    {
        /**
         * @brief operator ()
         * @param x the address of which calculate the hash
         * @return the hash of x
         *
         * Should this method go in address.h?
         *
         * It calculates the hash taking the uint32_t hash value of the IPv4 or IPv6 address.
         * It works only for InetSocketAddresses (IPv4 version) or Inet6SocketAddresses (IPv6
         * version)
         */
        size_t operator()(const Address& x) const
        {
            if (InetSocketAddress::IsMatchingType(x))
            {
                InetSocketAddress a = InetSocketAddress::ConvertFrom(x);
                return std::hash<Ipv4Address>{}(a.GetIpv4());
            }
            else if (Inet6SocketAddress::IsMatchingType(x))
            {
                Inet6SocketAddress a = Inet6SocketAddress::ConvertFrom(x);
                return std::hash<Ipv6Address>{}(a.GetIpv6());
            }

            NS_ABORT_MSG("PacketSink: unexpected address type, neither IPv4 nor IPv6");
            return 0; // silence the warnings.
        }
    };

    std::unordered_map<Address, Ptr<Packet>, AddressHash> m_buffer; //!< Buffer for received packets

    // In the case of TCP, each socket accept returns a new socket, so the
    // listening socket is stored separately from the accepted sockets
    std::list<Ptr<Socket>> m_socketList; //!< the accepted sockets

    uint64_t m_totalRx{0}; //!< Total bytes received

    //-------------------
    Ptr<Socket> m_socket6; //!< IPv6 Socket (used if only port is specified) 
    uint32_t m_pktSize;                  //!< Size of packets
    uint32_t m_residualBits{0};          //!< Number of generated, but not sent, bits
    Time m_lastStartTime;                //!< Time last packet sent
    uint64_t m_maxBytes;                 //!< Limit total number of bytes sent
    EventId m_startStopEvent;            //!< Event id for next start or stop event
    EventId m_sendEvent;                 //!< Event id of pending "send packet" event
    uint32_t m_seq{0};                   //!< Sequence
    bool m_enableSeqTsSizeHeader{false}; //!< Enable or disable the use of SeqTsSizeHeader

    /// Callbacks for tracing the packet Tx events, includes source and destination addresses
    TracedCallback<Ptr<const Packet>, const Address&, const Address&> m_txTraceWithAddresses;

    /// Callback for tracing the packet Tx events, includes source, destination, the packet sent,
    /// and header
    TracedCallback<Ptr<const Packet>, const Address&, const Address&, const SeqTsSizeHeader&>
        m_txTraceWithSeqTsSize;

    TracedValue<bool> m_state; //!< State of application (0-OFF, 1-ON)

    /// Callback for tracing the packet Rx events, includes source and destination addresses
    TracedCallback<Ptr<const Packet>, const Address&, const Address&> m_rxTraceWithAddresses;
    /// Callbacks for tracing the packet Rx events, includes source, destination addresses, and
    /// headers
    TracedCallback<Ptr<const Packet>, const Address&, const Address&, const SeqTsSizeHeader&>
        m_rxTraceWithSeqTsSize;
    
    ns3::TracedCallback<Ptr<const Packet>> m_rxTraceWithoutAddress;

    /// Traced Callback: received packets, source address.
    TracedCallback<Ptr<const Packet>, const Address&> m_rxTrace;
};

} // namespace ns3

#endif /*  controller_APPLICATION_H */
