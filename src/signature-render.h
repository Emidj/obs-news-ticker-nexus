/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Separate Signature renderer: never index legacy profile tables here. */
struct signature_gpu {gs_texture_t *main,*hype,*a,*b,*ha,*hb,*stationary,*steel,*gears[6];bool attempted;};
static struct signature_gpu signature_gpu[11];
static gs_effect_t *signature_effect;
static gs_texture_t *signature_texture(const char *id,const char *name)
{
 char rel[256];snprintf(rel,sizeof(rel),"graphics/signature/%s/%s",id,name);
 char *path=obs_module_file(rel);gs_texture_t *result=path?gs_texture_create_from_file(path):NULL;bfree(path);return result;
}
static struct signature_gpu *signature_load(int index)
{
 struct signature_gpu *p=&signature_gpu[index];if(p->attempted)return p;p->attempted=true;
 if(!signature_effect){char *path=obs_module_file("effects/signature.effect"),*error=NULL;
  if(path)signature_effect=gs_effect_create_from_file(path,&error);
  if(!signature_effect)blog(LOG_ERROR,"[news-ticker-nexus] Signature shader: %s",error?error:"missing resource");bfree(path);bfree(error);}
 const char *id=signature_layouts[index].id;
 p->main=signature_texture(id,"main.png");p->hype=signature_texture(id,"hype.png");
 p->a=signature_texture(id,"masks-a.png");p->b=signature_texture(id,"masks-b.png");
 p->ha=signature_texture(id,"hype-a.png");p->hb=signature_texture(id,"hype-b.png");
 if(index==6){p->stationary=signature_texture(id,"animation-stationary.png");p->steel=signature_texture(id,"animation-foreground-full.png");
  for(int i=0;i<6;i++){char name[48];snprintf(name,sizeof(name),"animation-gear-%d.png",i+1);p->gears[i]=signature_texture(id,name);}}
 return p;
}
static void signature_release_all(void)
{
 for(int i=0;i<11;i++){struct signature_gpu *p=&signature_gpu[i];
  gs_texture_destroy(p->main);gs_texture_destroy(p->hype);gs_texture_destroy(p->a);gs_texture_destroy(p->b);gs_texture_destroy(p->ha);gs_texture_destroy(p->hb);
  gs_texture_destroy(p->stationary);gs_texture_destroy(p->steel);for(int g=0;g<6;g++)gs_texture_destroy(p->gears[g]);memset(p,0,sizeof(*p));}
 gs_effect_destroy(signature_effect);signature_effect=NULL;
}
static struct vec4 signature_color(uint32_t color)
{struct vec4 c;vec4_set(&c,(color&255)/255.f,((color>>8)&255)/255.f,((color>>16)&255)/255.f,(color>>24)/255.f);return c;}
static void signature_skin(struct ticker *t,struct signature_gpu *p,bool hype,float width,float height,gs_texture_t *override)
{
 if(!signature_effect||!p->main)return;
 int index=t->style-STYLE_SIGNATURE_FIRST;const struct signature_layout *d=&signature_layouts[index];
 uint32_t colors[]={t->header_bg,t->upper_bg,t->lower_bg,t->signature_subtitle_bg,t->signature_music_bg};
 gs_effect_set_texture(gs_effect_get_param_by_name(signature_effect,"image"),override?override:hype?p->hype:index==6&&t->signature_animated?p->stationary:p->main);
 gs_effect_set_texture(gs_effect_get_param_by_name(signature_effect,"masks_a"),hype?p->ha:p->a);
 gs_effect_set_texture(gs_effect_get_param_by_name(signature_effect,"masks_b"),hype?p->hb:p->b);
 for(int i=0;i<5;i++){
  uint32_t base=hype?0xff000000:d->bg[i],target=colors[i];
  // Original Hype materials are preserved unless the existing custom color
  // switch is enabled. No flat rectangle is drawn over the shaped plate.
  if(hype){base=0xff000000;target=t->hype_custom?(i==0?t->hype_accent:t->hype_bg):base;}
  struct vec4 original=signature_color(base),color=signature_color(target);char key[32];
  snprintf(key,sizeof(key),"original%d",i);gs_effect_set_vec4(gs_effect_get_param_by_name(signature_effect,key),&original);
  snprintf(key,sizeof(key),"target%d",i);gs_effect_set_vec4(gs_effect_get_param_by_name(signature_effect,key),&color);
 }
 struct vec4 geometry,controls;vec4_set(&geometry,width,height,hype?1248:1920,hype?28:100);
 float hue=t->signature_hue%360*0.01745329252f;
 vec4_set(&controls,hue,(float)t->signature_time,t->signature_animated?t->signature_intensity/100.f:0,(float)index);
 gs_effect_set_vec4(gs_effect_get_param_by_name(signature_effect,"geometry"),&geometry);
 gs_effect_set_float(gs_effect_get_param_by_name(signature_effect,"band_split"),hype?.5f:t->upper_height/(float)(t->upper_height+t->lower_height));
 gs_effect_set_vec4(gs_effect_get_param_by_name(signature_effect,"controls"),&controls);
 while(gs_effect_loop(signature_effect,"Skin"))gs_draw_sprite(NULL,0,(uint32_t)width,(uint32_t)height);
}
static float signature_x(struct ticker *t,float x)
{
 float scale=(t->upper_height+t->lower_height)/100.f,natural=1920*scale;
 float left=fminf(natural*.38f,t->width*.42f),right=fminf(natural*.09f,t->width*.20f);
 float value=x*scale;
 if(fabsf(natural-t->width)<.1f)return value;
 if(value<=left)return value;
 if(value>=natural-right)return t->width-(natural-value);
 return left+(value-left)*(t->width-left-right)/fmaxf(1,natural-left-right);
}
static float signature_y(struct ticker *t,float y)
{return y<50?y*t->upper_height/50.f:t->upper_height+(y-50)*t->lower_height/50.f;}
static void signature_box(struct ticker *t,const float *box,float *x,float *y,float *w,float *h)
{*x=signature_x(t,box[0]);*y=signature_y(t,box[1]);*w=signature_x(t,box[2])-*x;*h=signature_y(t,box[3])-*y;}
static void signature_caption(struct ticker *t,int text,float x,float y,float width,float height,float angle)
{
 if(!t->has_text[text]||width<1||height<1)return;
 if(!angle){centered_text(t,text,x,y,width,height);return;}
 // Rotation is about the final slot center; reserve the rotated ink extent
 // so custom long labels cannot cross the angled plaque's limits.
 float a=fabsf(angle)*.01745329252f,sn=sinf(a),cs=cosf(a);
 prepare_text(t,text);float ink=fmaxf(1,t->caption_height[text]);
 float initial=fminf(1,fmaxf(0,height-2)/ink);
 float native_w=t->caption_width[text]*initial,native_h=ink*initial;
 float gain=fminf(1,fminf(width/fmaxf(1,native_w*cs+native_h*sn),height/fmaxf(1,native_h*cs+native_w*sn)));
 gs_matrix_push();gs_matrix_translate3f(x+width/2,y+height/2,0);gs_matrix_rotaa4f(0,0,1,-angle*.01745329252f);gs_matrix_scale3f(gain,gain,1);
 centered_text(t,text,-width/(2*gain),-height/2,width/gain,height);gs_matrix_pop();
}
static void render_signature(struct ticker *t)
{
 int index=t->style-STYLE_SIGNATURE_FIRST;const struct signature_layout *d=&signature_layouts[index];
 struct signature_gpu *p=signature_load(index);if(!p->main||!signature_effect)return;
 float total=t->upper_height+t->lower_height;signature_skin(t,p,false,(float)t->width,total,NULL);
 if(index==6&&t->signature_animated){
  float scale=total/100.f;
  gs_effect_set_float(gs_effect_get_param_by_name(signature_effect,"layer_hue"),t->signature_hue%360*.01745329252f);
  for(int i=0;i<6;i++)if(p->gears[i]){
   const float *g=signature_gears[i];float cx=signature_x(t,g[0]+g[2]/2),cy=signature_y(t,g[1]+g[3]/2);
   float gh=signature_y(t,g[1]+g[3])-signature_y(t,g[1]);
   gs_effect_set_texture(gs_effect_get_param_by_name(signature_effect,"image"),p->gears[i]);
   gs_matrix_push();gs_matrix_translate3f(cx,cy,0);gs_matrix_rotaa4f(0,0,1,(float)t->signature_time*g[4]*t->signature_intensity/100.f*.01745329252f);
   gs_matrix_translate3f(-g[2]*scale/2,-gh/2,0);
   while(gs_effect_loop(signature_effect,"Layer"))gs_draw_sprite(NULL,0,(uint32_t)(g[2]*scale),(uint32_t)gh);gs_matrix_pop();
  }
  signature_skin(t,p,false,(float)t->width,total,p->steel);
 }
 const int labels[]={HEADER,SUBTITLE};
 for(int i=0;i<2;i++){float x,y,w,h;signature_box(t,d->rects[i],&x,&y,&w,&h);signature_caption(t,labels[i],x,y,w,h,d->rotation[i]);}
 float x,y,w,h;signature_box(t,d->rects[2],&x,&y,&w,&h);
 if(d->rects[4][2]>d->rects[4][0]){float lx,ly,lw,lh;signature_box(t,d->rects[4],&lx,&ly,&lw,&lh);signature_caption(t,UPPER_LABEL,lx,ly,lw,lh,0);}
 else if(t->has_text[UPPER_LABEL]){float label=fminf(145*total/100,w*.25f);draw_text(t,UPPER_LABEL,x,y,label,h);x+=label+10;w-=label+10;}
 float right=x+w;
 if(t->clock_enabled&&t->has_text[CLOCK]){
  prepare_text(t,CLOCK);float ink=fmaxf(1,t->caption_height[CLOCK]);
  float clock_scale=fminf(1,fmaxf(0,h-2)/ink);
  float slot=fminf(w*.22f,t->clock_layout_width*clock_scale+16);
  signature_caption(t,CLOCK,right-slot,y,slot,h,0);right-=slot+10;
 }
 if(t->has_text[WEATHER]){float slot=fminf(fmaxf(0,right-x)*.5f,(float)t->weather_width);signature_caption(t,WEATHER,right-slot,y,slot,h,0);right-=slot+10;}
 if(t->has_text[UPPER])draw_content(t,0,x,y,fmaxf(0,right-x),h);
 signature_box(t,d->rects[3],&x,&y,&w,&h);if(t->has_text[LOWER])draw_content(t,1,x,y,w,h);
}
static void signature_hype(struct ticker *t)
{
 int index=t->style-STYLE_SIGNATURE_FIRST;const struct signature_layout *d=&signature_layouts[index];struct signature_gpu *p=signature_load(index);
 if(!signature_effect||!p->hype)return;
 float w=t->hype_width?fminf(t->width,t->hype_width):t->width*.65f,h=t->hype_height;
 if(!t->hype_render)t->hype_render=gs_texrender_create(GS_RGBA,GS_ZS_NONE);gs_texrender_reset(t->hype_render);
 if(!gs_texrender_begin(t->hype_render,(uint32_t)w,(uint32_t)h))return;
 struct vec4 clear;vec4_zero(&clear);gs_clear(GS_CLEAR_COLOR,&clear,0,0);gs_ortho(0,w,0,h,-100,100);
 signature_skin(t,p,true,w,h,NULL);
 for(int i=0;i<5;i++){const float *b=d->hype[i];centered_text(t,HYPE_BADGE+i,b[0]*w/1248,b[1]*h/28,(b[2]-b[0])*w/1248,(b[3]-b[1])*h/28);}
 gs_texrender_end(t->hype_render);gs_effect_set_texture(gs_effect_get_param_by_name(t->fade_effect,"image"),gs_texrender_get_texture(t->hype_render));
 gs_effect_set_float(gs_effect_get_param_by_name(t->fade_effect,"opacity"),t->hype_alpha);
 while(gs_effect_loop(t->fade_effect,"Draw"))gs_draw_sprite(NULL,0,(uint32_t)w,(uint32_t)h);
}
