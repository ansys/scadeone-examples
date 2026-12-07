/* Dummy interface generated for imported operator Transport::recv_from. */
#ifndef SWAN_DUMMY_RECV_FROM_TRANSPORT_H_
#define SWAN_DUMMY_RECV_FROM_TRANSPORT_H_

#include "swan_types.h"
#include "transport.h"

extern void recv_from_Transport(const socket_Transport * restrict s_in, socket_Transport * restrict s_out, buffer_Channel * restrict buffer, swan_uint32 * restrict sz, address_IP * restrict from);

#endif /* SWAN_DUMMY_RECV_FROM_TRANSPORT_H_ */
