/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "../src/signature-layouts.h"
static int signature_ink_height(const uint8_t *frame,const uint8_t *background,const float *box)
{
 int first=100,last=-1;
 for(int y=(int)box[1];y<(int)box[3];y++)for(int x=(int)box[0];x<(int)box[2];x++){
  size_t at=((size_t)y*1920+x)*4;bool ink=false;
  for(int c=0;c<3;c++)if(abs((int)frame[at+c]-background[at+c])>20)ink=true;
  if(ink){if(y<first)first=y;if(y>last)last=y;}
 }
 return last>=first?last-first+1:0;
}
static void signature_checks(void)
{
 for(int i=0;i<11;i++){
  const char *only=getenv("NEXUS_TICKER_SIGNATURE_STYLE");
  if(only){char choices[256],wanted[20];snprintf(choices,sizeof(choices),",%s,",only);snprintf(wanted,sizeof(wanted),",%d,",STYLE_SIGNATURE_FIRST+i);if(!strstr(choices,wanted))continue;}
  obs_data_t *s=obs_data_create();obs_data_set_int(s,"style",STYLE_SIGNATURE_FIRST+i);
  obs_data_set_bool(s,"signature_animated",false);obs_data_set_int(s,"motion",0);obs_data_set_int(s,"weather_mode",0);
  const char *empty[]={"header_text","header_subtitle","upper_text","lower_text","upper_label","lower_label","weather_text"};
  for(int j=0;j<7;j++)obs_data_set_string(s,empty[j],"");
  obs_source_t *source=obs_source_create_private("obs_news_ticker_nexus","Signature QA",s);obs_source_inc_showing(source);settle();
  uint8_t *base=capture(source);uint32_t w=obs_source_get_width(source),h=obs_source_get_height(source);
  check("Signature source accepts its stable ID and exact base dimensions",w==1920&&h==100);
  char path[256];snprintf(path,sizeof(path),"validation/signature-native-%s.rgba",signature_layouts[i].id);
  FILE *fp=fopen(path,"wb");if(fp){fwrite(base,1,(size_t)w*h*4,fp);fclose(fp);}
  snprintf(path,sizeof(path),"validation/signature-golden-%s.rgba",signature_layouts[i].id);fp=fopen(path,"rb");
  uint8_t *expected=malloc(1920*100*4);bool matches=false;
  if(fp){size_t n=fread(expected,1,1920*100*4,fp);fclose(fp);int max_error=0;
   if(n==1920*100*4&&w==1920&&h==100){for(size_t k=0;k<n;k++){int e=abs((int)base[k]-expected[k]);if(e>max_error)max_error=e;}matches=max_error<=2;}
   if(!matches)printf("Signature %s maximum reference error %d\n",signature_layouts[i].id,max_error);
  }
  check("Signature GPU skin matches the approved premultiplied resource",matches);free(expected);
  obs_properties_t *properties=obs_source_properties(source);obs_data_t *live=obs_source_get_settings(source);
  check("Signature group exposes eleven designs and editable subtitles",obs_property_list_item_count(obs_properties_get(properties,"style"))==11&&obs_property_visible(obs_properties_get(properties,"header_subtitle"))&&obs_data_get_int(live,"style_group")==2);
  obs_data_release(live);obs_properties_destroy(properties);
  if(i==1){
   obs_data_set_string(s,"header_text","LIVE");obs_data_set_string(s,"header_subtitle","ON AIR");apply(source,s);settle();uint8_t *letters=capture(source);
   for(int label=0;label<2;label++){
    const float *box=signature_layouts[i].rects[label];int left=1920,right=-1;
    for(int y=(int)box[1]-2;y<(int)box[3]+2;y++)for(int x=60;x<245;x++){
     size_t at=((size_t)y*1920+x)*4;bool ink=false;
     for(int c=0;c<3;c++)if(abs((int)letters[at+c]-base[at+c])>20)ink=true;
     if(ink){if(x<left)left=x;if(x>right)right=x;}
    }
    check("Las Vegas LIVE and ON AIR visible ink is centered on the same plaque axis",right>=left&&fabsf((left+right+1)/2.f-(box[0]+box[2])/2.f)<=1.5f);
   }
   FILE *detail=fopen("validation/las-vegas-live-centering.rgba","wb");if(detail){fwrite(letters,1,1920*100*4,detail);fclose(detail);}free(letters);
   obs_data_set_string(s,"header_text","");obs_data_set_string(s,"header_subtitle","");
  }
  if(i==2){
   obs_data_set_string(s,"header_subtitle","ON AIR");apply(source,s);settle();uint8_t *letters=capture(source);
   int left=1920,right=-1;for(int y=50;y<83;y++)for(int x=85;x<185;x++){
    size_t at=((size_t)y*1920+x)*4;bool ink=false;for(int c=0;c<3;c++)if(abs((int)letters[at+c]-base[at+c])>20)ink=true;
    if(ink){if(x<left)left=x;if(x>right)right=x;}
   }
   const float *box=signature_layouts[i].rects[1];
   check("Toxic ON AIR ink is centered on the actual torn sticker",right>=left&&fabsf((left+right+1)/2.f-(box[0]+box[2])/2.f)<=1.5f&&signature_layouts[i].rotation[1]==4);
   free(letters);obs_data_set_string(s,"header_subtitle","");
  }
  obs_data_t *font_state=obs_source_get_settings(source),*font_value=obs_data_get_obj(font_state,"font");
  obs_data_t *original_font=obs_data_create_from_json(obs_data_get_json_with_defaults(font_value));obs_data_release(font_value);obs_data_release(font_state);
  obs_data_t *font=obs_data_create_from_json(obs_data_get_json(original_font));
  obs_data_set_string(font,"face","Arial");obs_data_set_int(font,"size",12);obs_data_set_obj(s,"font",font);
  obs_data_set_string(s,"lower_text","NEWS TEST");apply(source,s);settle();uint8_t *small=capture(source);
  int small_height=signature_ink_height(small,base,signature_layouts[i].rects[3]);free(small);
  obs_data_set_int(font,"size",24);obs_data_set_obj(s,"font",font);apply(source,s);settle();uint8_t *large=capture(source);
  int large_height=signature_ink_height(large,base,signature_layouts[i].rects[3]);free(large);
  check("Signature font-size selection changes the actual visible text height",small_height>0&&large_height>=small_height+3);
  char long_news[1000]="";for(int n=0;n<40;n++)strcat(long_news,"NEWS TEST ");obs_data_set_string(s,"lower_text",long_news);apply(source,s);settle();large=capture(source);
  int long_height=signature_ink_height(large,base,signature_layouts[i].rects[3]);
  check("Long Signature news retains font size instead of shrinking the whole line",abs(long_height-large_height)<=1);
  const float *news_box=signature_layouts[i].rects[3];int edge=(int)news_box[2]+2;
  check("Oversized static Signature news remains clipped to its painted lane",region_equal(base,large,1920,edge,(int)news_box[1],1920-edge,(int)(news_box[3]-news_box[1])));free(large);
  obs_data_set_string(s,"lower_text","");obs_data_set_obj(s,"font",original_font);obs_data_release(font);obs_data_release(original_font);
  obs_data_set_int(s,"signature_hue",360);apply(source,s);settle();uint8_t *next=capture(source);
  check("Signature hue 360 preserves the original resource exactly",region_equal(base,next,w,0,0,w,h));free(next);
  obs_data_set_int(s,"signature_hue",90);apply(source,s);settle();next=capture(source);
  check("Signature hue control changes the ornament colors",!region_equal(base,next,w,0,0,w,h));free(next);
  obs_data_set_int(s,"signature_hue",0);obs_data_set_int(s,"upper_bg",0xff30b030);apply(source,s);settle();next=capture(source);
  const float *upper=signature_layouts[i].rects[2];int cy=(int)((upper[1]+upper[3])/2);
  check("Signature upper material can be recolored independently",!region_equal(base,next,w,1100,cy-2,100,4));free(next);
  obs_data_set_int(s,"upper_bg",signature_layouts[i].bg[1]);
  obs_data_set_int(s,"signature_hue",0);obs_data_set_string(s,"header_text","YOUR CHANNEL");obs_data_set_string(s,"header_subtitle","ON AIR");
  obs_data_set_string(s,"upper_label","NOW PLAYING");obs_data_set_string(s,"upper_text","Artist — Track title");obs_data_set_string(s,"lower_text","LATEST SUB — Alex | DAILY SUBS — 9 | DAILY BITS — 1200");
  obs_data_set_string(s,"weather_text","☁ 8°C Brussels (BE)");obs_data_set_bool(s,"clock_enabled",true);apply(source,s);settle();next=capture(source);
  snprintf(path,sizeof(path),"validation/signature-text-%s.rgba",signature_layouts[i].id);fp=fopen(path,"wb");if(fp){fwrite(next,1,(size_t)w*h*4,fp);fclose(fp);}
  check("Signature labels and live content are native editable text",!region_equal(base,next,w,0,0,w,h)&&strstr(capture_lower,"Alex")&&strstr(capture_upper,"Track title"));free(next);
  obs_data_set_bool(s,"hype_enabled",true);obs_data_set_bool(s,"hype_preview",true);apply(source,s);os_sleep_ms(550);settle();next=capture(source);
  uint32_t hh=obs_source_get_height(source);
  snprintf(path,sizeof(path),"validation/signature-hype-%s.rgba",signature_layouts[i].id);fp=fopen(path,"wb");if(fp){fwrite(next,1,(size_t)w*hh*4,fp);fclose(fp);}
  check("Signature Hype adds the existing short upper canvas",hh>100&&hh<=128);free(next);
  obs_data_set_bool(s,"hype_enabled",false);obs_data_set_bool(s,"clock_enabled",false);obs_data_set_bool(s,"signature_animated",false);apply(source,s);settle();next=capture(source);os_sleep_ms(150);uint8_t *moving=capture(source);
  check("Signature animation switch restores a stable static design",region_equal(next,moving,w,0,0,w,h));free(next);free(moving);
  obs_data_set_bool(s,"signature_animated",true);apply(source,s);settle();next=capture(source);bool changed=false;
  for(int n=0;n<6;n++){os_sleep_ms(100);moving=capture(source);changed|=!region_equal(next,moving,w,0,0,w,h);free(moving);}
  check("Signature ornament animation produces actual changing pixels",changed);free(next);
  obs_data_set_int(s,"upper_height",70);obs_data_set_int(s,"lower_height",30);obs_data_set_int(s,"width",1280);obs_data_set_int(s,"signature_hue",135);apply(source,s);settle();
  check("Signature preserves independent band heights and custom width",obs_source_get_width(source)==1280&&obs_source_get_height(source)==100);
  obs_data_t *saved=obs_source_get_settings(source),*disk=obs_data_create_from_json(obs_data_get_json(saved));
  obs_source_t *copy=obs_source_create_private("obs_news_ticker_nexus","Signature reload",disk);settle();obs_data_t *restored=obs_source_get_settings(copy);
  check("Signature settings survive JSON save and reload",obs_data_get_int(restored,"style")==STYLE_SIGNATURE_FIRST+i&&obs_data_get_int(restored,"signature_hue")==135&&obs_data_get_int(restored,"upper_height")==70&&obs_data_get_int(restored,"lower_height")==30);
  obs_data_release(restored);obs_source_release(copy);obs_data_release(disk);obs_data_release(saved);
  obs_data_set_int(s,"width",1920);obs_data_set_int(s,"upper_height",50);obs_data_set_int(s,"lower_height",50);obs_data_set_int(s,"signature_hue",0);obs_data_set_bool(s,"signature_animated",false);
  for(int j=0;j<7;j++)obs_data_set_string(s,empty[j],"");
  obs_data_set_string(s,"lower_text","A long animated news message used to exercise the shared motion engine and preserve the original material behind it");
  obs_data_set_int(s,"lower_text_color",0);
  for(int mode=1;mode<=3;mode++){
   obs_data_set_int(s,"motion",mode);apply(source,s);settle();next=capture(source);
   check("Signature motion modes never paint a rectangular card over the artwork",region_equal(base,next,w,0,0,w,h));free(next);
  }
  free(base);obs_source_dec_showing(source);obs_source_release(source);obs_data_release(s);
 }
}
