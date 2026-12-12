/* SPDX-License-Identifier: GPL-2.0-or-later */
static double offset_centroid(const uint8_t *pixels,int channel,int first,int last)
{
    double sum=0,count=0;
    for(int y=first;y<last;y++)for(int x=0;x<640;x++){
        const uint8_t *p=pixels+((size_t)y*640+x)*4;
        if(p[channel]>100&&p[(channel+1)%3]<40&&p[(channel+2)%3]<40){sum+=y;count++;}
    }
    return count?sum/count:-1000;
}
static void text_offset_checks(void)
{
    obs_data_t *settings=obs_data_create();
    obs_data_set_int(settings,"width",640);obs_data_set_int(settings,"upper_height",60);obs_data_set_int(settings,"lower_height",60);
    obs_data_set_bool(settings,"clock_enabled",false);obs_data_set_bool(settings,"map_animated",false);obs_data_set_bool(settings,"signature_animated",false);
    obs_data_set_int(settings,"weather_mode",0);obs_data_set_string(settings,"weather_text","");
    obs_data_set_string(settings,"upper_text","Vertical alignment");obs_data_set_string(settings,"lower_text","Lower content");
    obs_data_set_string(settings,"header_text","");obs_data_set_string(settings,"header_subtitle","");
    obs_data_set_string(settings,"upper_label","");obs_data_set_string(settings,"lower_label","");obs_data_set_string(settings,"music_icon","");
    obs_data_set_int(settings,"upper_bg",0xff000000);obs_data_set_int(settings,"lower_bg",0xff000000);
    obs_data_set_int(settings,"text_color",0xff0000ff);obs_data_set_int(settings,"lower_text_color",0xff00ff00);
    obs_data_t *font=obs_data_create();obs_data_set_string(font,"face","Arial");obs_data_set_int(font,"size",18);obs_data_set_obj(settings,"font",font);obs_data_release(font);
    obs_source_t *source=obs_source_create_private("obs_news_ticker_nexus","Offset verification",settings);
    obs_source_inc_showing(source);settle();
    obs_properties_t *props=obs_source_properties(source);
    const char *keys[]={"upper_text_offset_y","lower_text_offset_y"};
    for(int row=0;row<2;row++){
        obs_property_t *p=obs_properties_get(props,keys[row]);
        check("vertical offset exposes signed -10/+10 slider and 1px step",p&&obs_property_int_min(p)==-10&&obs_property_int_max(p)==10&&obs_property_int_step(p)==1);
    }
    settle();
    uint8_t *base=capture(source);
    const double center[]={offset_centroid(base,0,0,60),offset_centroid(base,1,60,120)};
    check("offset reference has visible upper and lower content",center[0]>0&&center[1]>60);
    for(int row=0;row<2;row++)for(int sign=-1;sign<=1;sign+=2){
        obs_data_set_int(settings,keys[row],sign*10);apply(source,settings);uint8_t *moved=capture(source);
        double y=offset_centroid(moved,row,row*60,row*60+60); printf("OFFSET row=%d sign=%d base=%.3f actual=%.3f\n",row,sign,center[row],y);
        check("vertical offset moves ink exactly ten source pixels in both directions",fabs(y-center[row]-sign*10)<.1);
        check("vertical offset cannot alter the other band",region_equal(base,moved,640,0,(1-row)*60,640,60));
        obs_data_set_int(settings,keys[row],sign*999);apply(source,settings);uint8_t *clamped=capture(source);
        check("out-of-range stored offset is clamped to ten pixels",region_equal(moved,clamped,640,0,0,640,120));free(clamped);free(moved);
        obs_data_set_int(settings,keys[row],0);apply(source,settings);
    }
    uint8_t *restored=capture(source);check("returning both offsets to zero restores exact pixels",region_equal(base,restored,640,0,0,640,120));free(restored);free(base);
    for(int motion=0;motion<4;motion++){
        obs_data_set_int(settings,"motion",motion);apply(source,settings);base=capture(source);
        obs_data_set_int(settings,"lower_text_offset_y",10);apply(source,settings);uint8_t *moved=capture(source);
        check("offset stays inside its band in static scroll block and fade modes",region_equal(base,moved,640,0,0,640,60));free(moved);free(base);
        obs_data_set_int(settings,"lower_text_offset_y",0);
    }
    obs_data_set_int(settings,"motion",0);
    font=obs_data_create();obs_data_set_string(font,"face","Arial");obs_data_set_int(font,"size",200);obs_data_set_obj(settings,"font",font);obs_data_release(font);
    apply(source,settings);base=capture(source);
    for(int row=0;row<2;row++)for(int sign=-1;sign<=1;sign+=2){
        obs_data_set_int(settings,keys[row],sign*10);apply(source,settings);uint8_t *moved=capture(source);
        check("large-font offset is clipped without leaking into the other band",region_equal(base,moved,640,0,(1-row)*60,640,60));free(moved);
        obs_data_set_int(settings,keys[row],0);apply(source,settings);
    }
    free(base);
    const int styles[]={STYLE_NEWS,STYLE_PRIME,STYLE_SIGNATURE_FIRST};
    for(int i=0;i<3;i++){
        obs_data_set_int(settings,"style",styles[i]);apply(source,settings);base=capture(source);
        for(int row=0;row<2;row++){
            obs_data_set_int(settings,keys[row],5);apply(source,settings);uint8_t *moved=capture(source);
            check("Normal Compact and Signature content accept independent offsets",!region_equal(base,moved,640,0,0,640,120));free(moved);
            obs_data_set_int(settings,keys[row],0);apply(source,settings);
        }
        restored=capture(source);check("zero offsets preserve Normal Compact and Signature artwork",region_equal(base,restored,640,0,0,640,120));free(restored);free(base);
    }
    obs_properties_destroy(props);obs_source_dec_showing(source);obs_source_release(source);obs_data_release(settings);
}
