/* SPDX-License-Identifier: GPL-2.0-or-later */
struct font_snapshot {int index;char face[8][128];long long size[8],flags[8];uint32_t height[8];};
static void read_slot_fonts(obs_source_t *parent,obs_source_t *child,void *data)
{
    UNUSED_PARAMETER(parent);struct font_snapshot *r=data;int i=r->index++;if(i>=8)return;
    obs_data_t *s=obs_source_get_settings(child),*font=obs_data_get_obj(s,"font");
    snprintf(r->face[i],128,"%s",obs_data_get_string(font,"face"));r->size[i]=obs_data_get_int(font,"size");r->flags[i]=obs_data_get_int(font,"flags");r->height[i]=obs_source_get_height(child);
    obs_data_release(font);obs_data_release(s);
}
static struct font_snapshot slot_fonts(obs_source_t *s)
{struct font_snapshot r={0};obs_source_enum_active_sources(s,read_slot_fonts,&r);return r;}
static void choose_font(obs_data_t *s,const char *key,const char *face,int size,int flags)
{
    obs_data_t *font=obs_data_create();obs_data_set_string(font,"face",face);obs_data_set_int(font,"size",size);obs_data_set_int(font,"flags",flags);obs_data_set_obj(s,key,font);obs_data_release(font);
}
static void info_font_checks(void)
{
    obs_data_t *settings=obs_data_create();obs_data_set_int(settings,"width",1280);obs_data_set_int(settings,"upper_height",60);obs_data_set_int(settings,"lower_height",60);
    obs_data_set_bool(settings,"clock_enabled",true);obs_data_set_int(settings,"weather_mode",0);obs_data_set_string(settings,"weather_text","Madrid 23 C");
    obs_data_set_string(settings,"upper_text","Song example");obs_data_set_string(settings,"lower_text","News example");
    obs_data_set_bool(settings,"map_animated",false);choose_font(settings,"font","Arial",18,0);
    obs_source_t *source=obs_source_create_private("obs_news_ticker_nexus","Independent fonts",settings);obs_source_inc_showing(source);settle();
    struct font_snapshot before=slot_fonts(source);check("legacy scenes inherit the general font for clock and weather",before.size[6]==18&&before.size[7]==18&&!strcmp(before.face[6],"Arial")&&!strcmp(before.face[7],"Arial"));
    obs_properties_t *props=obs_source_properties(source),*clock=obs_property_group_content(obs_properties_get(props,"section_clock")),*weather=obs_property_group_content(obs_properties_get(props,"section_weather"));
    check("clock and weather font selectors live in their own sections",obs_property_get_type(obs_properties_get(clock,"clock_font"))==OBS_PROPERTY_FONT&&obs_property_get_type(obs_properties_get(weather,"weather_font"))==OBS_PROPERTY_FONT);
    obs_properties_t *design=obs_property_group_content(obs_properties_get(props,"section_design"));obs_property_t *category=obs_properties_get(design,"style_group");obs_property_next(&category);
    check("style selector immediately follows its category",category&&!strcmp(obs_property_name(category),"style"));
    obs_properties_t *now=obs_property_group_content(obs_properties_get(props,"section_now")),*news=obs_property_group_content(obs_properties_get(props,"section_news"));
    check("content colors and offsets are grouped with their content",obs_properties_get(now,"upper_text_offset_y")&&obs_properties_get(now,"text_color")&&obs_properties_get(news,"lower_text_offset_y")&&obs_properties_get(news,"lower_text_color"));
    choose_font(settings,"clock_font","Georgia",30,OBS_FONT_ITALIC);apply(source,settings);struct font_snapshot a=slot_fonts(source);
    check("clock font family size and style are independent",a.size[6]==30&&!strcmp(a.face[6],"Georgia")&&a.flags[6]==OBS_FONT_ITALIC&&a.height[6]>before.height[6]);
    check("clock font does not change weather or ticker content",a.size[7]==18&&a.size[1]==18&&a.size[2]==18&&!strcmp(a.face[7],before.face[7]));
    choose_font(settings,"weather_font","Courier New",14,OBS_FONT_BOLD);apply(source,settings);a=slot_fonts(source);
    check("weather font family size and style are independent",a.size[7]==14&&!strcmp(a.face[7],"Courier New")&&a.flags[7]==OBS_FONT_BOLD&&a.size[6]==30);
    choose_font(settings,"font","Tahoma",20,0);apply(source,settings);a=slot_fonts(source);
    check("general font changes preserve both explicit overrides",a.size[1]==20&&a.size[6]==30&&a.size[7]==14&&!strcmp(a.face[6],"Georgia")&&!strcmp(a.face[7],"Courier New"));
    obs_data_set_int(settings,"style",STYLE_SIGNATURE_FIRST);apply(source,settings);a=slot_fonts(source);
    check("switching to Signature preserves independent clock and weather fonts",a.size[6]==30&&a.size[7]==14&&a.flags[6]==OBS_FONT_ITALIC);
    obs_data_set_int(settings,"style",STYLE_NEWS);apply(source,settings);a=slot_fonts(source);
    check("Normal style cannot force bold onto a custom clock font",a.flags[6]==OBS_FONT_ITALIC&&a.size[7]==14);
    obs_data_set_int(settings,"style",STYLE_BASIC);apply(source,settings);
    obs_data_t *saved=obs_source_get_settings(source);char *json=bstrdup(obs_data_get_json(saved));obs_data_release(saved);obs_data_t *reload=obs_data_create_from_json(json);bfree(json);
    obs_source_t *other=obs_source_create_private("obs_news_ticker_nexus","Reloaded fonts",reload);obs_source_inc_showing(other);settle();struct font_snapshot b=slot_fonts(other);
    check("saved scene roundtrip retains both independent fonts",b.size[6]==30&&b.size[7]==14&&!strcmp(b.face[6],"Georgia")&&!strcmp(b.face[7],"Courier New"));
    uint8_t *pixels=capture(other);check("independent fonts render with the same canvas dimensions",pixels&&obs_source_get_width(other)==1280&&obs_source_get_height(other)==120);free(pixels);
    obs_property_button_clicked(obs_properties_get(clock,"reset_clock_font"),NULL);settle();a=slot_fonts(source);
    check("clock reset resumes inheritance without resetting weather",a.size[6]==20&&!strcmp(a.face[6],"Tahoma")&&a.size[7]==14);
    b=slot_fonts(other);check("font reset is scoped to its own OBS source",b.size[6]==30&&b.size[7]==14);
    obs_property_button_clicked(obs_properties_get(weather,"reset_weather_font"),NULL);settle();a=slot_fonts(source);
    check("weather reset resumes inheritance",a.size[7]==20&&!strcmp(a.face[7],"Tahoma"));
    obs_data_t *live=obs_source_get_settings(source);check("font reset removes saved overrides",!obs_data_has_user_value(live,"clock_font")&&!obs_data_has_user_value(live,"weather_font"));obs_data_release(live);
    for(int repeat=0;repeat<6;repeat++){
        obs_properties_t *rebuilt=obs_source_properties(source);obs_properties_destroy(rebuilt);
    }
    a=slot_fonts(source);check("rebuilding properties repeatedly preserves inherited fonts",a.size[6]==20&&a.size[7]==20&&!strcmp(a.face[6],"Tahoma"));
    obs_source_dec_showing(other);obs_source_release(other);obs_data_release(reload);
    obs_properties_destroy(props);obs_source_dec_showing(source);obs_source_release(source);obs_data_release(settings);
}
