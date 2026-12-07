/* Dummy interface generated for imported operator Transport::send_to. */
#ifndef SWAN_DUMMY_SEND_TO_TRANSPORT_H_
#define SWAN_DUMMY_SEND_TO_TRANSPORT_H_

#include "swan_types.h"
#include "transport.h"

extern void send_to_Transport(const socket_Transport * restrict s_in, const address_IP * restrict dest, const buffer_Channel * restrict buffer, swan_uint32 sz, socket_Transport * restrict s_out, swan_uint32 * restrict sz_sent);

#endif /* SWAN_DUMMY_SEND_TO_TRANSPORT_H_ */
