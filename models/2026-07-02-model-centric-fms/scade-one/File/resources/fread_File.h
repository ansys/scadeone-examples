#ifndef FREAD_FILE_H
#define FREAD_FILE_H

#include "swan_types.h"

extern void fread_File(
  const t_File *f_in,
  t_File *f_out,
  buffer_FileIf * restrict buffer,
  swan_uint32 * restrict sz,
  swan_uint32 * restrict pos);

#endif /* FREAD_FILE_H */
