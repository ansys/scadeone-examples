/* Imported type definitions for the Transport module (WinSock sockets).
   These back the Swan `type socket;` and `type session;` imported types.

   NOTE on include order: the socket/session typedefs are defined BEFORE
   including swan_types.h. The generated swan_types.h now embeds
   socket_Transport inside the bind_result variant union, so that type must be
   visible first; otherwise swan_types.h fails with "unknown type name
   socket_Transport". */
#ifndef TRANSPORT_H_
#define TRANSPORT_H_

#include <winsock2.h>

typedef SOCKET socket_Transport;

typedef WSADATA session_Transport;

#include <swan_types.h>

extern void socket_init_Transport(socket_Transport * restrict swan_c1);

#define swan_cp_socket_Transport(swan_c1, swan_c2)                           \
  (swan_assign((swan_c1), (swan_c2), sizeof (socket_Transport)))

extern swan_bool swan_eq_socket_Transport(
  const socket_Transport *swan_c1,
  const socket_Transport *swan_c2);


extern void session_init_Transport(session_Transport * restrict swan_c1);

#define swan_cp_session_Transport(swan_c1, swan_c2)                          \
  (swan_assign((swan_c1), (swan_c2), sizeof (session_Transport)))

extern swan_bool swan_eq_session_Transport(
  const session_Transport *swan_c1,
  const session_Transport *swan_c2);
#endif /* TRANSPORT_H_ */
