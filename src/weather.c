/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "weather.h"
#include "ticker-version.h"
#define NEXUS_WIDE_IMPL(x) L##x
#define NEXUS_WIDE(x) NEXUS_WIDE_IMPL(x)
#include "now-playing.h"
#include "weather-capitals.h"
#include <obs.h>
#include <util/bmem.h>
#include <sys/stat.h>
#include <util/platform.h>
#include <time.h>
#include <stdlib.h>
#include "weather-cities.h"
#include <windows.h>
#include <winhttp.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <ctype.h>

#define WEATHER_BYTES 262144
#define WEATHER_SESSIONS WEATHER_CITIES
struct weather_session {
    struct weather_session *next;
    SRWLOCK lock;
    LONG refs;unsigned users;
    char query[129];double next_poll;
    struct weather_sample sample;
    char *forecast; double download_after; wchar_t modified[128]; bool cache_loaded;
};
static SRWLOCK sessions_lock=SRWLOCK_INIT;
static struct weather_session *sessions;
static HANDLE stop_event,wake_event,worker;
unsigned weather_rotate(struct weather_rotation *r,const bool ready[WEATHER_CITIES],unsigned count,double seconds,bool showing,unsigned interval)
{
    if(count>WEATHER_CITIES)count=WEATHER_CITIES;
    if(!count){r->index=0;r->elapsed=0;return 0;}
    if(r->index>=count){r->index=0;r->elapsed=0;}
    unsigned available[WEATHER_CITIES],n=0,position=0;
    for(unsigned i=0;i<count;i++)if(ready[i]){if(i==r->index)position=n;available[n++]=i;}
    if(!n){r->elapsed=0;return r->index;}
    if(!ready[r->index]){r->index=available[0];r->elapsed=0;return r->index;}
    if(showing&&isfinite(seconds)&&seconds>0)r->elapsed+=seconds;
    if(!interval)interval=15;
    if(r->elapsed>=interval){
        unsigned steps=(unsigned)fmod(floor(r->elapsed/interval),(double)n);
        r->index=available[(position+steps)%n];r->elapsed=fmod(r->elapsed,(double)interval);
    }
    return r->index;
}
unsigned weather_capital_count(void){return (unsigned)(sizeof(weather_capitals)/sizeof(weather_capitals[0]));}
const char *weather_capital_selection(unsigned index){return index<weather_capital_count()?weather_capitals[index].selection:"";}
static const struct weather_capital *find_capital(const char *query)
{
    for(unsigned i=0;i<weather_capital_count();i++){
        const struct weather_capital *c=&weather_capitals[i];
        if(!_stricmp(query,c->selection)||!_stricmp(query,c->query)||!_stricmp(query,c->name))return c;
    }
    return NULL;
}
bool weather_capital_location(const char *query,double *latitude,double *longitude,char *city,size_t capacity)
{
    const struct weather_capital *c=find_capital(query);if(!c)return false;
    *latitude=c->latitude;*longitude=c->longitude;
    int n=snprintf(city,capacity,"%s",c->selection);return n>0&&(size_t)n<capacity;
}

static bool valid_text(const char *s,size_t max)
{
    size_t n=strlen(s);bool content=false;
    if(!n||n>max)return false;
    for(size_t i=0;i<n;i++){unsigned char c=(unsigned char)s[i];if(c<32||c==127)return false;if(!isspace(c))content=true;}
    wchar_t wide[256];return content&&MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,wide,256)>0;
}
static obs_data_t *parse(const char *json,size_t length)
{
    if(!json||!length||length>WEATHER_BYTES||memchr(json,0,length))return NULL;
    char *copy=bmalloc(length+1);memcpy(copy,json,length);copy[length]=0;
    obs_data_t *data=obs_data_create_from_json(copy);bfree(copy);return data;
}
static bool number(obs_data_t *data,const char *key,double *value)
{
    obs_data_item_t *item=obs_data_item_byname(data,key);
    bool ok=item&&obs_data_item_gettype(item)==OBS_DATA_NUMBER;
    obs_data_item_release(&item);*value=obs_data_get_double(data,key);return ok&&isfinite(*value);
}
static bool same_name(const char *a,const char *b)
{
    wchar_t wa[256],wb[256];
    return MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,a,-1,wa,256)>0&&MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,b,-1,wb,256)>0&&CompareStringEx(LOCALE_NAME_INVARIANT,NORM_IGNORECASE|NORM_IGNORENONSPACE,wa,-1,wb,-1,NULL,NULL,0)==CSTR_EQUAL;
}
bool weather_resolve_location(const char *query,double *latitude,double *longitude,char *city,size_t capacity)
{
    if(capacity)city[0]=0;if(!query||!valid_text(query,128))return false;
    if(weather_capital_location(query,latitude,longitude,city,capacity))return true;
    char name[129];snprintf(name,sizeof(name),"%s",query);char *country=strrchr(name,',');
    if(!country)country=strrchr(name,'(');
    if(country){*country++=0;while(*country==' ')country++;char *end=strchr(country,')');if(end)*end=0;}
    size_t n=strlen(name);while(n&&name[n-1]==' ')name[--n]=0;
    for(size_t i=0;i<sizeof(weather_places)/sizeof(weather_places[0]);i++){
        const struct weather_place *p=&weather_places[i];
        if(country&&!same_name(country,p->country)&&!same_name(country,p->country_name))continue;
        bool match=same_name(name,p->name);const char *a=p->aliases;
        while(!match&&*a){size_t len=strcspn(a,",");char alias[256];if(len<sizeof(alias)){memcpy(alias,a,len);alias[len]=0;match=same_name(name,alias);}a+=len;if(*a)a++;}
        if(match){*latitude=p->lat;*longitude=p->lon;int out=snprintf(city,capacity,"%s (%s)",p->name,p->country);return out>0&&(size_t)out<capacity;}
    }
    return false;
}
static double utc_time(const char *value)
{
    int y,m,d,h,mi,se;char tail;
    if(strlen(value)!=20||sscanf(value,"%4d-%2d-%2dT%2d:%2d:%2d%c",&y,&m,&d,&h,&mi,&se,&tail)!=7||tail!='Z'||y<2020||y>2100||m<1||m>12||d<1||d>31||h>23||mi>59||se>59)return 0;
    SYSTEMTIME st={0};st.wYear=(WORD)y;st.wMonth=(WORD)m;st.wDay=(WORD)d;st.wHour=(WORD)h;st.wMinute=(WORD)mi;st.wSecond=(WORD)se;FILETIME ft;if(!SystemTimeToFileTime(&st,&ft))return 0;
    ULARGE_INTEGER u;u.LowPart=ft.dwLowDateTime;u.HighPart=ft.dwHighDateTime;return (double)(u.QuadPart/10000000ULL)-11644473600.0;
}
bool weather_parse_current(const char *json,size_t length,double now,struct weather_sample *sample)
{
    memset(sample,0,sizeof(*sample));sample->status=WEATHER_INVALID;
    obs_data_t *data=parse(json,length);if(!data)return false;
    obs_data_t *props=obs_data_get_obj(data,"properties"),*meta=obs_data_get_obj(props,"meta"),*units=obs_data_get_obj(meta,"units");
    double updated=utc_time(obs_data_get_string(meta,"updated_at"));
    bool valid=updated>0&&updated<=now+300&&updated>=now-172800&&!strcmp(obs_data_get_string(units,"air_temperature"),"celsius");
    obs_data_array_t *series=obs_data_get_array(props,"timeseries");double best=0;
    for(size_t i=0;valid&&i<obs_data_array_count(series);i++){
        obs_data_t *point=obs_data_array_item(series,i);double when=utc_time(obs_data_get_string(point,"time"));
        if(when>best&&when<=now&&when>=now-5400){
            obs_data_t *values=obs_data_get_obj(point,"data"),*instant=obs_data_get_obj(values,"instant"),*details=obs_data_get_obj(instant,"details");
            obs_data_t *hour=obs_data_get_obj(values,"next_1_hours"),*summary=obs_data_get_obj(hour,"summary");
            const char *symbol=obs_data_get_string(summary,"symbol_code");int code=-1;
            if(strstr(symbol,"thunder"))code=95;
            else if(strstr(symbol,"snow")||strstr(symbol,"sleet"))code=73;
            else if(strstr(symbol,"rain"))code=61;
            else if(!strcmp(symbol,"fog"))code=45;
            else if(!strncmp(symbol,"clearsky_",9))code=0;
            else if(!strncmp(symbol,"fair_",5))code=1;
            else if(!strncmp(symbol,"partlycloudy_",13))code=2;
            else if(!strcmp(symbol,"cloudy"))code=3;
            double temperature;
            if(code>=0&&number(details,"air_temperature",&temperature)&&temperature>=-100&&temperature<=70){
                best=when;sample->temperature=temperature;sample->time=when;sample->code=code;sample->day=strstr(symbol,"_night")==NULL;
            }
            obs_data_release(summary);obs_data_release(hour);obs_data_release(details);obs_data_release(instant);obs_data_release(values);
        }
        obs_data_release(point);
    }
    bool ok=valid&&best>0;if(ok)sample->status=WEATHER_READY;else if(updated>0&&(!valid||!best))sample->status=WEATHER_STALE;
    obs_data_array_release(series);obs_data_release(units);obs_data_release(meta);obs_data_release(props);obs_data_release(data);return ok;
}
void weather_format(const struct weather_sample *s,double now,char *text,size_t capacity)
{
    if(!capacity)return;text[0]=0;
    if(s->status!=WEATHER_READY||s->time>now||s->time<now-5400)return;
    const char *symbol=s->code==0?(s->day?"☀":"☾"):s->code<=3?"☁":s->code>=95?"ϟ":s->code>=71&&s->code<=77?"❄":s->code==85||s->code==86?"❄":s->code==45||s->code==48?"≋":"☂";
    char english[160];const char *city=s->city;
    const struct weather_capital *capital=find_capital(city);
    if(capital){
        size_t length=strcspn(capital->query,",");
        const char *country=strrchr(capital->selection,'(');
        snprintf(english,sizeof(english),"%.*s%s%s",(int)length,capital->query,country?" ":"",country?country:"");city=english;
    }
    snprintf(text,capacity,"%s %.0f°C %s",symbol,s->temperature,city);
}
/* Only the worker owns HTTP handles. No network, JSON or locks spanning I/O on the OBS threads. */
static DWORD request(const wchar_t *path,char *body,size_t *length,struct weather_session *s)
{
    DWORD result=0;*length=0;
    HINTERNET session=WinHttpOpen(L"OBS-News-Ticker-NEXUS/" NEXUS_WIDE(NEXUS_TICKER_RELEASE) L" (DjEmiMas; https://discord.gg/dhcqZPDYh)",WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,WINHTTP_NO_PROXY_NAME,WINHTTP_NO_PROXY_BYPASS,0);
    if(!session)return false;
    WinHttpSetTimeouts(session,2000,2000,2000,2000);
    HINTERNET connection=WinHttpConnect(session,L"api.met.no",INTERNET_DEFAULT_HTTPS_PORT,0);
    HINTERNET req=connection?WinHttpOpenRequest(connection,L"GET",path,NULL,WINHTTP_NO_REFERER,WINHTTP_DEFAULT_ACCEPT_TYPES,WINHTTP_FLAG_SECURE):NULL;
    if(req){
        DWORD redirects=WINHTTP_OPTION_REDIRECT_POLICY_DISALLOW_HTTPS_TO_HTTP;WinHttpSetOption(req,WINHTTP_OPTION_REDIRECT_POLICY,&redirects,sizeof(redirects));
        DWORD decompress=WINHTTP_DECOMPRESSION_FLAG_GZIP|WINHTTP_DECOMPRESSION_FLAG_DEFLATE;WinHttpSetOption(req,WINHTTP_OPTION_DECOMPRESSION,&decompress,sizeof(decompress));
        if(s->forecast&&*s->modified){wchar_t header[160];swprintf(header,160,L"If-Modified-Since: %ls\r\n",s->modified);WinHttpAddRequestHeaders(req,header,(DWORD)-1,WINHTTP_ADDREQ_FLAG_ADD);}
        if(WinHttpSendRequest(req,WINHTTP_NO_ADDITIONAL_HEADERS,0,WINHTTP_NO_REQUEST_DATA,0,0,0)&&WinHttpReceiveResponse(req,NULL)){
            DWORD status=0,bytes=sizeof(status);WinHttpQueryHeaders(req,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,WINHTTP_HEADER_NAME_BY_INDEX,&status,&bytes,WINHTTP_NO_HEADER_INDEX);
            double now=np_now();s->download_after=now+10800+(GetTickCount64()%300);
            SYSTEMTIME expiry;bytes=sizeof(expiry);
            if(WinHttpQueryHeaders(req,WINHTTP_QUERY_EXPIRES|WINHTTP_QUERY_FLAG_SYSTEMTIME,WINHTTP_HEADER_NAME_BY_INDEX,&expiry,&bytes,WINHTTP_NO_HEADER_INDEX)){
                FILETIME ft;if(SystemTimeToFileTime(&expiry,&ft)){ULARGE_INTEGER u;u.LowPart=ft.dwLowDateTime;u.HighPart=ft.dwHighDateTime;s->download_after=fmax(s->download_after,(double)(u.QuadPart/10000000ULL)-11644473600.0);}
            }
            if(status==200){bytes=sizeof(s->modified);if(!WinHttpQueryHeaders(req,WINHTTP_QUERY_LAST_MODIFIED,WINHTTP_HEADER_NAME_BY_INDEX,s->modified,&bytes,WINHTTP_NO_HEADER_INDEX))*s->modified=0;}
            if(status==304&&s->forecast)result=304;
            if(status==429||status==503){wchar_t retry[128];bytes=sizeof(retry);if(WinHttpQueryHeaders(req,WINHTTP_QUERY_RETRY_AFTER,WINHTTP_HEADER_NAME_BY_INDEX,retry,&bytes,WINHTTP_NO_HEADER_INDEX)){wchar_t *end;double delay=wcstod(retry,&end);if(*retry&&!*end&&isfinite(delay)&&delay>0)s->download_after=fmax(s->download_after,now+delay);}}
            ULONGLONG deadline=GetTickCount64()+8000;
            if(status==200)while(*length<WEATHER_BYTES&&GetTickCount64()<deadline&&WaitForSingleObject(stop_event,0)!=WAIT_OBJECT_0){
                DWORD read=0;if(!WinHttpReadData(req,body+*length,(DWORD)(WEATHER_BYTES-*length),&read))break;
                if(!read){result=200;break;}*length+=read;
            }
        }
        WinHttpCloseHandle(req);
    }
    if(connection)WinHttpCloseHandle(connection);WinHttpCloseHandle(session);body[*length]=0;return result;
}
static void unref(struct weather_session *s){if(!InterlockedDecrement(&s->refs)){bfree(s->forecast);bfree(s);}}
static char *cache_path(double lat,double lon)
{
    const char *test=getenv("NEXUS_TICKER_WEATHER_CACHE_DIR");char *dir=test?bstrdup(test):os_get_config_path_ptr("obs-studio/plugin_config/obs-news-ticker-nexus/weather");if(!dir)return NULL;
    os_mkdirs(dir);size_t n=strlen(dir)+96;char *path=bmalloc(n);snprintf(path,n,"%s/met-%.4f-%.4f.json",dir,lat,lon);bfree(dir);return path;
}
static void cache_load(struct weather_session *s,const char *path)
{
    if(!path)return;obs_data_t *cache=obs_data_create_from_json_file(path);if(!cache)return;
    const char *body=obs_data_get_string(cache,"body");double until=obs_data_get_double(cache,"until");
    if(*body&&strlen(body)<=WEATHER_BYTES&&until>np_now()-172800&&until<np_now()+604800){
        s->forecast=bstrdup(body);s->download_after=until;MultiByteToWideChar(CP_UTF8,0,obs_data_get_string(cache,"modified"),-1,s->modified,128);
    }
    obs_data_release(cache);
}
static void cache_save(struct weather_session *s,const char *path)
{
    if(!path||!s->forecast)return;obs_data_t *cache=obs_data_create();char modified[512]={0};WideCharToMultiByte(CP_UTF8,0,s->modified,-1,modified,sizeof(modified),NULL,NULL);
    obs_data_set_string(cache,"body",s->forecast);obs_data_set_double(cache,"until",s->download_after);obs_data_set_string(cache,"modified",modified);obs_data_save_json_safe(cache,path,"tmp","bak");obs_data_release(cache);
}
static void fetch(struct weather_session *s)
{
    double lat=0,lon=0;char city[192];struct weather_sample sample={.status=WEATHER_LOCATION};
    if(weather_resolve_location(s->query,&lat,&lon,city,sizeof(city))){
        lat=trunc(lat*10000)/10000;lon=trunc(lon*10000)/10000;char *file=cache_path(lat,lon);
        if(!s->cache_loaded){cache_load(s,file);s->cache_loaded=true;}
        if(np_now()>=s->download_after&&WaitForSingleObject(stop_event,0)!=WAIT_OBJECT_0){
            wchar_t path[256];swprintf(path,256,L"/weatherapi/locationforecast/2.0/compact?lat=%.4f&lon=%.4f",lat,lon);
            char *body=bmalloc(WEATHER_BYTES+1);size_t length;
            s->download_after=np_now()+1800+(GetTickCount64()%300);
            DWORD status=request(path,body,&length,s);
            struct weather_sample candidate;
            if(status==200&&weather_parse_current(body,length,np_now(),&candidate)){bfree(s->forecast);s->forecast=bstrdup(body);cache_save(s,file);}
            else if(status==304)cache_save(s,file);
            bfree(body);WaitForSingleObject(stop_event,1000);
        }
        sample.status=WEATHER_NETWORK;
        if(s->forecast)weather_parse_current(s->forecast,strlen(s->forecast),np_now(),&sample);
        snprintf(sample.city,sizeof(sample.city),"%s",city);bfree(file);
    }
    AcquireSRWLockExclusive(&s->lock);s->sample=sample;ReleaseSRWLockExclusive(&s->lock);
    s->next_poll=GetTickCount64()/1000.0+60;
}
static DWORD WINAPI run(void *unused)
{
    (void)unused;
    while(WaitForSingleObject(stop_event,0)!=WAIT_OBJECT_0){
        struct weather_session *snapshot[WEATHER_SESSIONS];unsigned count=0;
        AcquireSRWLockShared(&sessions_lock);
        for(struct weather_session *s=sessions;s&&count<WEATHER_SESSIONS;s=s->next){InterlockedIncrement(&s->refs);snapshot[count++]=s;}
        ReleaseSRWLockShared(&sessions_lock);
        for(unsigned i=0;i<count;i++){
            AcquireSRWLockShared(&sessions_lock);bool active=snapshot[i]->users>0;ReleaseSRWLockShared(&sessions_lock);
            if(active&&WaitForSingleObject(stop_event,0)!=WAIT_OBJECT_0&&GetTickCount64()/1000.0>=snapshot[i]->next_poll)fetch(snapshot[i]);
            unref(snapshot[i]);
        }
        HANDLE events[]={stop_event,wake_event};if(WaitForMultipleObjects(2,events,FALSE,count?1000:INFINITE)==WAIT_OBJECT_0)break;
    }
    return 0;
}
bool weather_start(void)
{
    stop_event=CreateEventW(NULL,TRUE,FALSE,NULL);wake_event=CreateEventW(NULL,FALSE,FALSE,NULL);
    if(stop_event&&wake_event)worker=CreateThread(NULL,0,run,NULL,0,NULL);
    if(worker)return true;
    if(stop_event)CloseHandle(stop_event);if(wake_event)CloseHandle(wake_event);stop_event=wake_event=NULL;return false;
}
void weather_stop(void)
{
    if(!worker)return;SetEvent(stop_event);WaitForSingleObject(worker,INFINITE);
    CloseHandle(worker);CloseHandle(stop_event);CloseHandle(wake_event);worker=stop_event=wake_event=NULL;
}
struct weather_session *weather_acquire(const char *city)
{
    if(!worker||!city||!valid_text(city,128))return NULL;
    const struct weather_capital *capital=find_capital(city);if(capital)city=capital->selection;
    AcquireSRWLockExclusive(&sessions_lock);unsigned count=0;
    for(struct weather_session *s=sessions;s;s=s->next){count++;if(!_stricmp(s->query,city)){s->users++;InterlockedIncrement(&s->refs);ReleaseSRWLockExclusive(&sessions_lock);return s;}}
    if(count>=WEATHER_SESSIONS){ReleaseSRWLockExclusive(&sessions_lock);return NULL;}
    struct weather_session *s=bzalloc(sizeof(*s));InitializeSRWLock(&s->lock);s->users=1;s->refs=1;snprintf(s->query,sizeof(s->query),"%s",city);s->sample.status=WEATHER_WAITING;s->next_poll=GetTickCount64()/1000.0+1.5;struct weather_session **tail=&sessions;while(*tail)tail=&(*tail)->next;*tail=s;
    ReleaseSRWLockExclusive(&sessions_lock);SetEvent(wake_event);return s;
}
void weather_release(struct weather_session *s)
{
    if(!s)return;AcquireSRWLockExclusive(&sessions_lock);
    if(!--s->users){struct weather_session **link=&sessions;while(*link&&*link!=s)link=&(*link)->next;if(*link)*link=s->next;}
    ReleaseSRWLockExclusive(&sessions_lock);unref(s);if(wake_event)SetEvent(wake_event);
}
void weather_read(struct weather_session *s,struct weather_sample *sample)
{
    memset(sample,0,sizeof(*sample));sample->status=WEATHER_WAITING;if(!s)return;
    AcquireSRWLockShared(&s->lock);*sample=s->sample;ReleaseSRWLockShared(&s->lock);
    if(sample->status==WEATHER_READY&&(sample->time<np_now()-5400||sample->time>np_now()))sample->status=WEATHER_STALE;
}
