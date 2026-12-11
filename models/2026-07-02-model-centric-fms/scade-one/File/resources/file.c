#include <stdio.h>
#include <stdlib.h>
#include "null_file_File.h"
#include "fopen_File.h"
#include "fclose_File.h"
#include "fread_File.h"
#include "fseek_File.h"

/* Data files are named "f-<id>" and are looked up in the directory given by the
 * FMS_DATA_DIR environment variable. The variable must hold an absolute path:
 * the simulator runs from a job-specific (possibly temporary) directory, so
 * relative paths are not reliable.
 *
 * fopen_File reports its outcome to the model through an open_result_File
 * variant: Ok { handle } on success, Failed { error } otherwise. The model
 * (File::reader) turns Failed into a FileIf::Failed status so the application
 * can display a specific message instead of a silently empty database. No
 * message is printed here: the simulator's stderr is not visible, so errors
 * are reported through the model only.
 *
 * error_FileIf variants:
 *   NoDataDir : FMS_DATA_DIR is not set.
 *   NotFound  : the file could not be opened.
 *   ReadError : (reserved) a read failed after opening. */

/* Build a Failed { error } open_result with the given error tag. */
static void fail_open(open_result_File *r, kind_error_FileIf kind) {
    (*r).Failed.swan_tag = Failed;
    switch (kind) {
        case NoDataDir: (*r).Failed.swan_value.NoDataDir.swan_tag = NoDataDir; break;
        case NotFound:  (*r).Failed.swan_value.NotFound.swan_tag  = NotFound;  break;
        case ReadError: (*r).Failed.swan_value.ReadError.swan_tag = ReadError; break;
        default:        (*r).Failed.swan_value.NotFound.swan_tag  = NotFound;  break;
    }
}

/* A closed/invalid file handle (NULL). Seeds the reader's `last` value. */
extern void null_file_File(t_File *f) {
    *f = NULL;
}

extern void fopen_File(swan_uint16 fname, access_File mode, open_result_File *r) {
    char m[2];
    switch (mode) {
        case Read:   m[0] = 'r'; break;
        case Write:  m[0] = 'w'; break;
        case Append: m[0] = 'a'; break;
        default:     m[0] = 'r'; break;
    }
    m[1] = '\0';

    const char *dir = getenv("FMS_DATA_DIR");
    if (dir == NULL || dir[0] == '\0') {
        fail_open(r, NoDataDir);
        return;
    }

    char path[1024];
    snprintf(path, sizeof(path), "%s/f-%u", dir, fname);
    FILE *fp = fopen(path, m);
    if (fp == NULL) {
        fail_open(r, NotFound);
        return;
    }

    (*r).Ok.swan_tag = Ok;
    (*r).Ok.swan_value = fp;
}

extern void fclose_File(const t_File *f){
    if (*f != NULL) {
        fclose(*f);
    }
}

void swan_cp_t_File(t_File *dest, const t_File *src){
    *dest = *src;
}

extern void t_init_File(t_File *f){
    *f = NULL;
}

extern swan_bool swan_eq_t_File(const t_File *f1, const t_File *f2){
    return *f1 == *f2;
}

extern void fread_File(
  const t_File *f_in,
  t_File *f_out,
  buffer_FileIf * restrict buffer,
  swan_uint32 * restrict sz,
  swan_uint32 * restrict pos
  ){
    *f_out = *f_in;
    if (*f_in == NULL) {
        *sz = 0;
        *pos = 0;
        return;
    }
    /* 32768 = File::BUFFER_SZ. Verified via codegen probe: this constant is inlined as a literal. */
    *sz = (swan_uint32)fread(buffer, sizeof(swan_uint8), 32768, *f_in);
    /* Absolute cursor position after the read = bytes read from the start. */
    long p = ftell(*f_in);
    *pos = (p < 0) ? 0 : (swan_uint32)p;
}

/* Map a whence variant to a C fseek origin, then report the resulting position.
 * On success -> Moved { handle, pos }; on failure the file is left open and the
 * cursor unchanged -> SeekFailed { SeekError }. */
extern void fseek_File(
  const t_File *f_in,
  const whence_FileIf *to,
  seek_result_File *r
  ){
    if (*f_in == NULL) {
        (*r).SeekFailed.swan_tag = SeekFailed;
        (*r).SeekFailed.swan_value.NotOpen.swan_tag = NotOpen;
        return;
    }

    long offset;
    int origin;
    /* All whence members share the tag in the same position. */
    switch ((*to).FromStart.swan_tag) {
        case FromStart:
            offset = (long)(*to).FromStart.swan_value.pos;    origin = SEEK_SET; break;
        case FromCurrent:
            offset = (long)(*to).FromCurrent.swan_value.offset; origin = SEEK_CUR; break;
        case FromEnd:
            offset = (long)(*to).FromEnd.swan_value.offset;   origin = SEEK_END; break;
        default:
            offset = 0; origin = SEEK_SET; break;
    }

    if (fseek(*f_in, offset, origin) != 0) {
        (*r).SeekFailed.swan_tag = SeekFailed;
        (*r).SeekFailed.swan_value.SeekError.swan_tag = SeekError;
        return;
    }

    long p = ftell(*f_in);
    if (p < 0) {
        (*r).SeekFailed.swan_tag = SeekFailed;
        (*r).SeekFailed.swan_value.SeekError.swan_tag = SeekError;
        return;
    }

    (*r).Moved.swan_tag = Moved;
    (*r).Moved.swan_value.handle = *f_in;
    (*r).Moved.swan_value.pos = (swan_uint32)p;
}
