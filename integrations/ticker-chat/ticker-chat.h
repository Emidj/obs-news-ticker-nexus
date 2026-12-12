/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Narrow C boundary: no Qt/STL ownership crosses the Zig/MSVC boundary. */
struct ticker_chat_settings {
 uint32_t size,enabled,height; int32_t offset;
 uint32_t entry_ms,font_size,color,label_color,third_party,animated,badges,hide_commands;
 uint32_t label_font_size,label_font_flags,name_shadow;
 char font[128],label[128],label_font[128];
};
typedef int (*ticker_chat_initialize_fn)(void);
typedef void *(*ticker_chat_create_fn)(void);
typedef void (*ticker_chat_configure_fn)(void *,const struct ticker_chat_settings *);
typedef void (*ticker_chat_visible_fn)(void *,int);
typedef void (*ticker_chat_draw_fn)(void *,float,float,float,float);
typedef void (*ticker_chat_destroy_fn)(void *);
typedef void (*ticker_chat_shutdown_fn)(void);
#ifdef __cplusplus
}
#endif
