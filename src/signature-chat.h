/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "../integrations/ticker-chat/ticker-chat.h"
static HMODULE chat_library;
static ticker_chat_initialize_fn chat_initialize;
static ticker_chat_create_fn chat_create;
static ticker_chat_configure_fn chat_configure;
static ticker_chat_visible_fn chat_visible;
static ticker_chat_draw_fn chat_draw;
static ticker_chat_destroy_fn chat_destroy;
static ticker_chat_shutdown_fn chat_shutdown;
static bool chat_attempted;
static void load_chat_bridge(void)
{
 if(chat_attempted)return;chat_attempted=true;
 const char *binary=obs_get_module_binary_path(obs_current_module());if(!binary)return;
 char path[32768];snprintf(path,sizeof(path),"%s",binary);char *slash=strrchr(path,'/'),*back=strrchr(path,'\\');if(back&&(!slash||back>slash))slash=back;if(!slash)return;
 snprintf(slash+1,sizeof(path)-(size_t)(slash+1-path),"nexus-ticker-chat.dll");wchar_t *wide=NULL;os_utf8_to_wcs_ptr(path,0,&wide);
 /* OBS may preserve ../../obs-plugins/... here. DLL_LOAD_DIR requires an
  * absolute filename, unlike OBS's own ordinary module loader. */
 wchar_t absolute[32768];DWORD length=wide?GetFullPathNameW(wide,32768,absolute,NULL):0;
 DWORD error=wide?GetLastError():ERROR_INVALID_NAME;
 if(length&&length<32768){chat_library=LoadLibraryExW(absolute,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);error=GetLastError();}
 else if(length>=32768)error=ERROR_FILENAME_EXCED_RANGE;
 bfree(wide);
 if(!chat_library){blog(LOG_WARNING,"[news-ticker-nexus] Chat bridge unavailable (%lu): %s",error,path);return;}
 blog(LOG_DEBUG,"[news-ticker-nexus] Chat bridge path normalized and loaded");
 chat_initialize=(void *)GetProcAddress(chat_library,"ticker_chat_initialize");
 chat_create=(void *)GetProcAddress(chat_library,"ticker_chat_create");chat_configure=(void *)GetProcAddress(chat_library,"ticker_chat_configure");chat_visible=(void *)GetProcAddress(chat_library,"ticker_chat_visible");chat_draw=(void *)GetProcAddress(chat_library,"ticker_chat_draw");chat_destroy=(void *)GetProcAddress(chat_library,"ticker_chat_destroy");chat_shutdown=(void *)GetProcAddress(chat_library,"ticker_chat_shutdown");
 if(!chat_initialize||!chat_create||!chat_configure||!chat_visible||!chat_draw||!chat_destroy||!chat_shutdown){blog(LOG_ERROR,"[news-ticker-nexus] Incomplete chat bridge");chat_create=NULL;}
 else if(!chat_initialize()){blog(LOG_WARNING,"[news-ticker-nexus] Chat requires the Qt GUI thread during module initialization");chat_create=NULL;}
}
static void configure_chat(struct ticker *t,obs_data_t *s)
{
 t->chat_enabled=obs_data_get_bool(s,"chat_enabled")&&signature_style(t->style);
 t->chat_bg=(uint32_t)obs_data_get_int(s,"chat_bg");t->chat_label_bg=(uint32_t)obs_data_get_int(s,"chat_label_bg");t->chat_accent=(uint32_t)obs_data_get_int(s,"chat_accent");
 t->chat_height=bounded(obs_data_get_int(s,"chat_height"),36,55);
 if(!t->chat_handle&&t->chat_enabled&&chat_create)t->chat_handle=chat_create();
 if(!t->chat_handle)return;
 struct ticker_chat_settings cfg={0};cfg.size=sizeof(cfg);cfg.enabled=t->chat_enabled;cfg.height=t->chat_height;
 snprintf(cfg.label,sizeof(cfg.label),"%s",obs_data_get_string(s,"chat_label"));
 cfg.offset=(int32_t)obs_data_get_int(s,"chat_offset_y");cfg.entry_ms=bounded(obs_data_get_int(s,"chat_entry_ms"),0,1500);cfg.font_size=bounded(obs_data_get_int(s,"chat_font_size"),12,40);
 uint32_t color=(uint32_t)obs_data_get_int(s,"chat_color");cfg.color=(color&0xff00ff00)|((color&255)<<16)|((color>>16)&255);
 color=(uint32_t)obs_data_get_int(s,"chat_label_color");cfg.label_color=(color&0xff00ff00)|((color&255)<<16)|((color>>16)&255);
 if(!obs_data_has_user_value(s,"chat_name_shadow")&&obs_data_has_user_value(s,"chat_name_outline"))obs_data_set_bool(s,"chat_name_shadow",obs_data_get_bool(s,"chat_name_outline"));
 cfg.name_shadow=obs_data_get_bool(s,"chat_name_shadow");
 cfg.third_party=obs_data_get_bool(s,"chat_third_party");cfg.animated=obs_data_get_bool(s,"chat_animated");cfg.badges=obs_data_get_bool(s,"chat_badges");cfg.hide_commands=obs_data_get_bool(s,"chat_hide_commands");
 if(!obs_data_has_user_value(s,"chat_label_font")){obs_data_t *body_font=obs_data_get_obj(s,"font"),*migrated=obs_data_get_obj(s,"chat_label_font");const char *family=obs_data_get_string(body_font,"face");if(*family)obs_data_set_string(migrated,"face",family);obs_data_set_obj(s,"chat_label_font",migrated);obs_data_release(migrated);obs_data_release(body_font);}
 obs_data_t *header_font=obs_data_get_obj(s,"chat_label_font");cfg.label_font_size=bounded(obs_data_get_int(header_font,"size"),8,96);cfg.label_font_flags=(uint32_t)obs_data_get_int(header_font,"flags");snprintf(cfg.label_font,sizeof(cfg.label_font),"%s",obs_data_get_string(header_font,"face"));obs_data_release(header_font);
 obs_data_t *font=obs_data_get_obj(s,"font");snprintf(cfg.font,sizeof(cfg.font),"%s",obs_data_get_string(font,"face"));obs_data_release(font);chat_configure(t->chat_handle,&cfg);chat_visible(t->chat_handle,t->chat_enabled&&obs_source_showing(t->self));
}
static void render_signature_chat(struct ticker *t)
{
 if(!t->chat_enabled||!t->chat_handle)return;
 int index=t->style-STYLE_SIGNATURE_FIRST;
 if(t->chat_art_style!=t->style||t->chat_art_height!=t->chat_height||!t->chat_art){
  gs_texture_destroy(t->chat_art);gs_texture_destroy(t->chat_masks);t->chat_art=NULL;t->chat_masks=NULL;
  char rel[256];snprintf(rel,sizeof(rel),"graphics/signature-chat/%s/chat-%u.png",signature_layouts[index].id,t->chat_height);char *path=obs_module_file(rel);if(path)t->chat_art=gs_texture_create_from_file(path);bfree(path);
  snprintf(rel,sizeof(rel),"graphics/signature-chat/%s/masks-%u.png",signature_layouts[index].id,t->chat_height);path=obs_module_file(rel);if(path)t->chat_masks=gs_texture_create_from_file(path);bfree(path);t->chat_art_style=t->style;t->chat_art_height=t->chat_height;
 }
 if(!t->chat_effect){char *path=obs_module_file("effects/signature-chat.effect"),*error=NULL;if(path)t->chat_effect=gs_effect_create_from_file(path,&error);if(error)blog(LOG_ERROR,"[news-ticker-nexus] Chat shader: %s",error);bfree(path);bfree(error);}
 if(!t->chat_art||!t->chat_masks||!t->chat_effect)return;
 gs_effect_t *fx=t->chat_effect;
 for(int pass=0;pass<2;pass++){
 gs_effect_set_texture(gs_effect_get_param_by_name(fx,"masks"),t->chat_masks);
 gs_effect_set_float(gs_effect_get_param_by_name(fx,"chat_height"),(float)t->chat_height);
 struct vec4 tint=signature_color(t->chat_bg),original=signature_color(chat_material_colors[index][0]);
 gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"tint"),&tint);gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"original"),&original);
 struct vec4 accent=signature_color(t->chat_accent),original_accent=signature_color(chat_material_colors[index][1]),label=signature_color(t->chat_label_bg);
 gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"accent"),&accent);gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"original_accent"),&original_accent);gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"label_tint"),&label);
 gs_effect_set_float(gs_effect_get_param_by_name(fx,"band_split"),t->upper_height/(float)(t->upper_height+t->lower_height));
 gs_effect_set_texture(gs_effect_get_param_by_name(fx,"image"),t->chat_art);
 gs_matrix_push();if(pass)gs_matrix_translate3f(0,(float)(t->upper_height+t->lower_height),0);
 while(gs_effect_loop(fx,pass?"Art":"Join"))gs_draw_sprite(NULL,0,t->width,pass?t->chat_height:t->upper_height+t->lower_height);gs_matrix_pop();
 }
 gs_matrix_push();gs_matrix_translate3f(0,(float)(t->upper_height+t->lower_height),0);
 if(!t->chat_capture)t->chat_capture=gs_texrender_create(GS_RGBA,GS_ZS_NONE);gs_texrender_reset(t->chat_capture);
 if(gs_texrender_begin(t->chat_capture,t->width,t->chat_height)){
  struct vec4 clear;vec4_zero(&clear);gs_clear(GS_CLEAR_COLOR,&clear,0,0);gs_ortho(0,(float)t->width,0,(float)t->chat_height,-100,100);
  gs_matrix_push();gs_matrix_identity();static const int margins[]={8,2,5,2,2,7,2,2,3,2,2};chat_draw(t->chat_handle,0,(2-margins[index])/2.f,(float)t->width,(float)t->chat_height);gs_matrix_pop();gs_texrender_end(t->chat_capture);
 }
 gs_effect_set_texture(gs_effect_get_param_by_name(fx,"masks"),t->chat_masks);
 gs_effect_set_float(gs_effect_get_param_by_name(fx,"chat_height"),(float)t->chat_height);
 gs_effect_set_texture(gs_effect_get_param_by_name(fx,"image"),gs_texrender_get_texture(t->chat_capture));while(gs_effect_loop(fx,"Content"))gs_draw_sprite(NULL,0,t->width,t->chat_height);
 gs_matrix_pop();
}

static void release_chat(struct ticker *t)
{
 if(t->chat_handle&&chat_destroy)chat_destroy(t->chat_handle);t->chat_handle=NULL;
 gs_texture_destroy(t->chat_art);gs_texture_destroy(t->chat_masks);gs_effect_destroy(t->chat_effect);gs_texrender_destroy(t->chat_capture);
}
static void set_chat_visible(struct ticker *t)
{AcquireSRWLockShared(&t->lock);if(t->chat_handle&&chat_visible)chat_visible(t->chat_handle,t->chat_enabled&&obs_source_showing(t->self));ReleaseSRWLockShared(&t->lock);}
