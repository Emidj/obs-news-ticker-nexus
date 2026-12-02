/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Cache category boundaries using the same GDI+ font as the visible text.
 * Measurements run only when a text capture changes, never per scroll frame. */
static void prepare_news_ranges(struct ticker *t,obs_source_t *source,int slot)
{
    float *ranges=t->news_ranges[slot];for(int i=0;i<24;i++)ranges[i]=-1;
    if(t->news_measure_generation[slot]!=t->news_generation){
        for(int i=0;i<24;i++){obs_source_release(t->news_measure[slot][i]);t->news_measure[slot][i]=NULL;}
        t->news_measure_generation[slot]=t->news_generation;
    }
    if(!t->news_label_custom)return;
    if(slot&&slot-1>=t->event_count)return;
    if(!slot&&t->motion==MOTION_BLOCKS&&(!sequence_count(t)||t->message_index%sequence_count(t)>=t->event_count))return;
    obs_data_t *original=obs_source_get_settings(source),*settings=obs_data_create();
    obs_data_apply(settings,original);obs_data_release(original);
    char *text=bstrdup(obs_data_get_string(settings,"text"));size_t length=strlen(text);
    char *prefix=bmalloc(length+1);bool pending=false;
    const char *cursor=text;int count=0,limit=slot||t->motion==MOTION_BLOCKS?1:t->event_count;
    const char *labels[]={"LAST FOLLOW","LAST SUB","LAST CHEER","LAST GIFTED","LAST RAID","DAILY SUBS","DAILY BITS","FOLLOW","SUB","CHEER","GIFTED","RAID"};
    float full=(float)obs_source_get_width(source);
    while(*cursor&&count<limit&&count<12){
        size_t label=0;for(size_t i=0;i<sizeof(labels)/sizeof(labels[0]);i++){
            size_t n=strlen(labels[i]);if(!strncmp(cursor,labels[i],n)&&cursor[n]==' '){label=n;break;}
        }
        if(label){
            size_t positions[]={(size_t)(cursor-text),(size_t)(cursor-text)+label};
            for(int side=0;side<2;side++){
                float width=0;
                if(positions[side]){
                    memcpy(prefix,text,positions[side]);prefix[positions[side]]=0;obs_data_set_string(settings,"text",prefix);
                    obs_source_t **measure=&t->news_measure[slot][count*2+side];
                    bool changed=!*measure;
                    if(*measure){obs_data_t *previous=obs_source_get_settings(*measure);changed=strcmp(obs_data_get_string(previous,"text"),prefix)!=0;obs_data_release(previous);}
                    if(changed){
                        obs_data_t *item=obs_data_create();obs_data_apply(item,settings);
                        if(!*measure)*measure=obs_source_create_private("text_gdiplus","News label measurement",item);else obs_source_update(*measure,item);
                        obs_data_release(item);
                        pending=true;
                    }else width=(float)obs_source_get_width(*measure);
                    if(width<=0)pending=true;
                }
                ranges[count*2+side]=width/fmaxf(1,full);
            }
        }
        count++;
        const char *bullet=strstr(cursor,"   •   "),*pipe=strstr(cursor,"   |   ");
        const char *next=bullet&&(!pipe||bullet<pipe)?bullet:pipe;
        if(!next)break;cursor=next+(next==bullet?9:7);
    }
    if(pending){if(slot)t->compact_refresh[slot-1]=2;else t->refresh[LOWER]=2;}
    bfree(prefix);bfree(text);obs_data_release(settings);
}
static void composite_news(struct ticker *t,gs_texture_t *texture,int slot,float x,float y,uint32_t w,uint32_t h)
{
    if(!t->news_label_custom){composite_text(texture,x,y,w,h);return;}
    gs_effect_t *fx=t->fade_effect;struct vec4 base,label;
    vec4_from_rgba(&base,t->lower_color);vec4_from_rgba(&label,t->news_label_color);
    gs_effect_set_texture(gs_effect_get_param_by_name(fx,"image"),texture);
    gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"news_base"),&base);
    gs_effect_set_vec4(gs_effect_get_param_by_name(fx,"news_label"),&label);
    gs_effect_set_val(gs_effect_get_param_by_name(fx,"news_ranges"),t->news_ranges[slot],sizeof(t->news_ranges[slot]));
    gs_blend_state_push();gs_blend_function_separate(GS_BLEND_SRCALPHA,GS_BLEND_INVSRCALPHA,GS_BLEND_ONE,GS_BLEND_INVSRCALPHA);
    gs_matrix_push();gs_matrix_translate3f(x,y,0);
    while(gs_effect_loop(fx,"NewsText"))gs_draw_sprite(texture,0,w,h);
    gs_matrix_pop();gs_blend_state_pop();
}
