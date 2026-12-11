
#include <winsock2.h>
#include <stdio.h>
#include <string.h>
#include "transport.h"

/* Per-operator interfaces generated from the codegen mapping: they are the
   contract with the generated code, so including them lets the C compiler
   catch any discrepancy between the Swan signatures and this implementation. */
#include "startup_Transport.h"
#include "cleanup_Transport.h"
#include "mk_socket_Transport.h"
#include "bind_Transport.h"
#include "send_to_Transport.h"
#include "recv_from_Transport.h"
#include "close_Transport.h"


#pragma comment(lib, "ws2_32.lib")

void socket_init_Transport(socket_Transport * restrict swan_c1){}


void session_init_Transport(session_Transport * restrict swan_c1){}



/* UDP::startup */
void startup_Transport(/* wsa */session_Transport * restrict wsa){
    WSAStartup(MAKEWORD(2, 2), wsa);
}

/* UDP::cleanup */
void cleanup_Transport(/* sess */ const session_Transport *sess){
    WSACleanup();
}




/* UDP::mk_socket */
void mk_socket_Transport( const session_Transport *sess, socket_Transport * restrict s){


    *s = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    /* Make it non blocking: reading to the socket returns nothing if there is no data */
    u_long mode = 1; /* 1 = non-blocking, 0 = blocking */
    ioctlsocket(*s, FIONBIO, &mode);

  }


/* UDP::bind
 * Binds the local address and reports the outcome to the model through a
 * bind_result_Transport variant: Bound { socket } on success, BindFailed { error }
 * otherwise. Previously bind()'s return value was ignored, so a failure (e.g. the
 * UDP port already in use) was silent: the socket stayed unbound, no datagram was
 * ever received, and the model could not tell a dead channel from an idle one. */
void bind_Transport(
  /* s_in */
  const socket_Transport *s_in,
  /* local_address */
  const address_IP *local_address,
  /* r */bind_result_Transport * restrict r){
    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(local_address->port);
    addr.sin_addr.S_un.S_un_b.s_b1 = local_address->address[0];
    addr.sin_addr.S_un.S_un_b.s_b2 = local_address->address[1];
    addr.sin_addr.S_un.S_un_b.s_b3 = local_address->address[2];
    addr.sin_addr.S_un.S_un_b.s_b4 = local_address->address[3];

    if (bind(*s_in, (struct sockaddr *)&addr, sizeof(addr)) == SOCKET_ERROR) {
        (*r).BindFailed.swan_tag = BindFailed;
        (*r).BindFailed.swan_value.BindError.swan_tag = BindError;
        return;
    }

    (*r).Bound.swan_tag = Bound;
    (*r).Bound.swan_value = *s_in;
  }

/* UDP::send_to */
void send_to_Transport(
  /* s_in */
  const socket_Transport *s_in,
  /* at */
  const address_IP *at,
  /* buffer */
  const buffer_Channel *buffer,
  /* sz */swan_uint32 sz,
  /* s_out */socket_Transport * restrict s_out,
  /* sz_sent */swan_uint32 * restrict sz_sent){

    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(at->port);
    addr.sin_addr.S_un.S_un_b.s_b1 = at->address[0];
    addr.sin_addr.S_un.S_un_b.s_b2 = at->address[1];
    addr.sin_addr.S_un.S_un_b.s_b3 = at->address[2];
    addr.sin_addr.S_un.S_un_b.s_b4 = at->address[3];

    *sz_sent = sendto(*s_in, (const char *)(&buffer[0]), sz, 0, (struct sockaddr *)&addr, sizeof(addr));
    *s_out = *s_in;
  }

void recv_from_Transport(
  /* s_in */
  const socket_Transport *s_in,
  /* s_out */socket_Transport * restrict s_out,
  /* buffer */buffer_Channel * restrict buffer,
  /* sz */swan_uint32 * restrict sz,
  /* from */address_IP * restrict from){

    struct sockaddr_in addr;
    int addr_len = sizeof(addr);
    int recv_sz;

    recv_sz = recvfrom(*s_in, (char *)(*buffer), sizeof(*buffer), 0, (struct sockaddr *)&addr, &addr_len);
    if (recv_sz < 0) {     
      *sz = 0;
    } else {
      *sz = recv_sz;
    }

    from->port = ntohs(addr.sin_port);
    from->address[0] = addr.sin_addr.S_un.S_un_b.s_b1;
    from->address[1] = addr.sin_addr.S_un.S_un_b.s_b2;
    from->address[2] = addr.sin_addr.S_un.S_un_b.s_b3;
    from->address[3] = addr.sin_addr.S_un.S_un_b.s_b4;
    *s_out = *s_in;
}


/* UDP::close */
void close_Transport(/* s */ const socket_Transport *s){
    closesocket(*s);    
}


