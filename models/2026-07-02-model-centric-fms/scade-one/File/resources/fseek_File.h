#ifndef FSEEK_FILE_H
#define FSEEK_FILE_H

#include "swan_types.h"

extern void fseek_File(
  const t_File *f_in,
  const whence_FileIf *to,
  seek_result_File *r);

#endif /* FSEEK_FILE_H */
