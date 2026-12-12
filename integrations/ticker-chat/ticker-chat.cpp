// SPDX-License-Identifier: GPL-2.0-or-later
#include "ticker-chat.h"
#include "horizontal-motion.hpp"
#include <windows.h>
#include "twitch/shared-runtime.hpp"
#include "twitch/service.hpp"
#include "chat/emote-cache.hpp"
#include "adapters/obs-visual-renderer.hpp"
#include <QCoreApplication>
#include <QFontMetricsF>
#include <QPainter>
#include <QPointer>
#include <QThread>
#include <QTimer>
#include <obs.h>
#include <mutex>
#include <deque>
#include <atomic>
#include <cstring>
using namespace oto;
namespace {
using Clock=std::chrono::steady_clock;
struct Piece {float x=0,w=0;visual::FramePtr text;chat::EmotePtr emote;unsigned effects=0;QRectF layer{0,0,1,1};};
struct Row {events::EventPtr event;uint64_t delivery=0;float width=0,naturalWidth=0,contentWidth=0;std::vector<Piece> pieces;size_t rasterBytes=0;ticker_chat::Motion motion;bool retiring=false;};
constexpr float chatLeft=264,chatRight=1760,chatGap=32;
static void arrange(std::deque<Row> &rows,int duration,Clock::time_point now){
 float right=chatRight;
 for(auto it=rows.rbegin();it!=rows.rend();++it){if(it->retiring)continue;const float target=right-it->width;ticker_chat::retarget(it->motion,target,duration,now);right=target-chatGap;}
}
static void appendArrival(std::deque<Row> &rows,Row row,int duration,Clock::time_point now){
 float from=chatRight+chatGap;
 for(auto it=rows.rbegin();it!=rows.rend();++it)if(!it->retiring){from=std::max(from,ticker_chat::sample(it->motion,duration,now).x+it->width+chatGap);break;}
 row.motion={from,from,now,now};rows.push_back(std::move(row));
 size_t active=0;for(const auto &item:rows)active+=!item.retiring;
 for(auto &item:rows)if(active>32&&!item.retiring){item.retiring=true;--active;ticker_chat::retarget(item.motion,std::min(item.motion.target,chatLeft-item.width-chatGap),duration,now);}
 arrange(rows,duration,now);size_t bytes=0;for(const auto &item:rows)bytes+=item.rasterBytes;
 while(rows.size()>1&&(rows.size()>64||bytes>64*1024*1024)){bytes-=rows.front().rasterBytes;rows.pop_front();}
}
static void prune(std::deque<Row> &rows,int duration,Clock::time_point now){
 rows.erase(std::remove_if(rows.begin(),rows.end(),[&](const Row &row){const auto pose=ticker_chat::sample(row.motion,duration,now);return pose.finished&&pose.x+row.width<=chatLeft;}),rows.end());
}
struct Frame {std::vector<Row> rows;int entryMs=350,height=40,y=0,fontSize=23;bool animated=true;visual::FramePtr label;};
struct State {
 std::mutex mutex;std::shared_ptr<const Frame> frame;std::atomic<bool> visible{false},dead{false};
 ticker_chat_settings settings{};std::deque<Row> rows;uint64_t cursor=0,generation=0,revision=0;QString channel;
 visual::FramePtr label;ObsVisualRenderer renderer;
};
static QColor nameShadowColor(QColor color){
 const auto linear=[](double value){return value<=.04045?value/12.92:std::pow((value+.055)/1.055,2.4);};
 const double light=.2126*linear(color.redF())+.7152*linear(color.greenF())+.0722*linear(color.blueF());
 return (light+.05)/.05>=1.05/(light+.05)?QColor(Qt::black):QColor(Qt::white);
}
struct Handle {std::shared_ptr<State> state=std::make_shared<State>();};
class Manager:public QObject {
public:
 QTimer timer;std::vector<std::shared_ptr<State>> clients;std::shared_ptr<twitch::Service> service;
 std::shared_ptr<visual::VisualEngine> visual=std::make_shared<visual::VisualEngine>();
 std::unique_ptr<chat::EmoteCache> cache;
 Manager(){blog(LOG_INFO,"[ticker-chat] GUI preparation started");timer.setInterval(16);connect(&timer,&QTimer::timeout,this,[this]{try{poll();}catch(const std::exception &e){blog(LOG_ERROR,"[ticker-chat] Preparation failed: %s",e.what());timer.stop();}});timer.start();}
 ~Manager(){timer.stop();if(cache)cache->stop();cache.reset();if(service){service.reset();nexus_twitch_runtime_release();}}
 void ensure(){if(service)return;NexusTwitchCoreInfo info{};if(!nexus_twitch_core_info(&info,sizeof(info))||info.abi!=6||(std::strcmp(info.version,"1.3.2")&&std::strcmp(info.version,"1.4.0")))return;
  if(!nexus_twitch_runtime_active())return;
  service=twitch::retainRuntime({},QStringLiteral("existing-ticker-shared-runtime"));if(!service)return;blog(LOG_INFO,"[ticker-chat] Core %s shared service ready",info.version);
  cache=std::make_unique<chat::EmoteCache>(visual,[this](QString url,auto done){service->fetchChatResource(url,std::move(done));});cache->enablePersonalFeed();}
 Piece text(QString value,QColor color,const QFont &font,float x,bool shadow=false){
  QFontMetricsF fm(font);value.replace('\n',' ').replace('\r',' ').replace('\t',' ');value=fm.elidedText(value,Qt::ElideRight,2040);float w=float(fm.horizontalAdvance(value));int rasterHeight=std::max(64,int(std::ceil(fm.height()))+8);QImage image(QSize(std::max(1,int(std::ceil(w))+8),rasterHeight),QImage::Format_RGBA8888_Premultiplied);image.fill(Qt::transparent);
  QPainter p(&image);p.setFont(font);const QPointF baseline(4,(rasterHeight-fm.height())/2+fm.ascent());
  if(shadow){
   // A displaced, blurred alpha mask, never a stroke around the glyph path.
   QImage mask(image.size(),QImage::Format_ARGB32_Premultiplied);mask.fill(Qt::transparent);
   {QPainter glyphs(&mask);glyphs.setFont(font);glyphs.setPen(Qt::white);const qreal offset=std::clamp(font.pixelSize()/20.,1.,2.);glyphs.drawText(baseline+QPointF(offset,offset),value);}
   const int width=mask.width(),height=mask.height();std::vector<uint16_t> horizontal(size_t(width)*height);constexpr int weights[]={1,4,6,4,1};
   for(int y=0;y<height;y++)for(int x=0;x<width;x++){int sum=0;for(int k=-2;k<=2;k++){const int xx=x+k;if(xx>=0&&xx<width)sum+=qAlpha(mask.pixel(xx,y))*weights[k+2];}horizontal[size_t(y)*width+x]=uint16_t(sum);}
   QImage blurred(image.size(),QImage::Format_RGBA8888_Premultiplied);blurred.fill(Qt::transparent);const bool light=nameShadowColor(color)==QColor(Qt::white);
   for(int y=0;y<height;y++)for(int x=0;x<width;x++){int sum=0;for(int k=-2;k<=2;k++){const int yy=y+k;if(yy>=0&&yy<height)sum+=horizontal[size_t(yy)*width+x]*weights[k+2];}const auto alpha=uchar(std::clamp(int(sum*.70/256.),0,255));auto pixel=blurred.scanLine(y)+4*x;pixel[0]=pixel[1]=pixel[2]=light?alpha:0;pixel[3]=alpha;}
   p.drawImage(0,0,blurred);
  }
  p.setPen(color);p.drawText(baseline,value);p.end();
  Piece result;result.x=x-4;result.w=w;result.text=visual->prepareRaster(std::move(image));return result;
 }
 void appendText(Row &row,QString value,QColor color,const QFont &font,float &x){
  value.replace('\n',' ').replace('\r',' ').replace('\t',' ');QFontMetricsF fm(font);
  const float width=float(fm.horizontalAdvance(value));QImage strip(std::max(1,int(std::ceil(width))+8),64,QImage::Format_RGBA8888_Premultiplied);strip.fill(Qt::transparent);
  QPainter painter(&strip);painter.setFont(font);painter.setPen(color);painter.drawText(QPointF(4,(64-fm.height())/2+fm.ascent()),value);painter.end();
  for(int start=0;start<strip.width();start+=1024){Piece piece;piece.x=x-4+start;piece.text=visual->prepareRaster(strip.copy(start,0,std::min(1024,strip.width()-start),64));row.pieces.push_back(std::move(piece));}x+=width;
 }
 Row prepare(const events::EventPtr &event,uint64_t delivery,const ticker_chat_settings &s){
  Row row;row.event=event;row.delivery=delivery;const auto &c=std::get<events::ChatEvent>(event->data().payload);
  QFont font(QString::fromUtf8(s.font));font.setPixelSize(s.font_size);float x=0;
  if(s.badges)for(const auto &url:cache->badgeUrls(c.badges)){auto media=url.isEmpty()?chat::EmotePtr{}:cache->getBadge(url);if(media)row.pieces.push_back({x,22,{},media});x+=26;}
  QColor author(QString::fromStdString(c.color));if(!author.isValid())author=QColor("#67cfff");
  row.pieces.push_back(text(QString::fromStdString(c.author.displayName)+": ",author,font,x,s.name_shadow!=0));x+=row.pieces.back().w;
  const QColor color=QColor::fromRgba(s.color);auto tokens=chat::composeTokens(cache->tokens(c,s.third_party!=0));std::vector<float> positions;
  for(const auto &token:tokens){positions.push_back(x);auto media=token.url.isEmpty()?chat::EmotePtr{}:cache->get(token.url);
   if(!token.url.isEmpty()){
    const auto extent=chat::emoteExtent(token.effects);float h=std::min(28u,s.font_size+2),w=float(h*extent[0]/extent[1]);
    float px=token.layerOf>=0&&size_t(token.layerOf)<positions.size()?positions[token.layerOf]:x;
    if(media)row.pieces.push_back({px,w,{},media,token.effects,token.layerRect});
    else if(!token.zeroWidth)row.pieces.push_back(text(QFontMetricsF(font).elidedText(token.text,Qt::ElideRight,int(w)),color,font,px));
    if(!token.zeroWidth)x+=w+3;
   }else{appendText(row,token.text,token.color.isValid()?token.color:color,font,x);}

  }row.naturalWidth=x;row.width=std::max(x,240.f);row.contentWidth=row.width;
  for(const auto &piece:row.pieces)if(piece.text)row.rasterBytes+=size_t(piece.text->image.sizeInBytes());
  return row;
 }
 void poll(){
  static bool diagnosed=false;if(!diagnosed){diagnosed=true;blog(LOG_INFO,"[ticker-chat] GUI timer running");}
  clients.erase(std::remove_if(clients.begin(),clients.end(),[](auto &s){return s->dead.load();}),clients.end());
  bool active=false;for(auto &s:clients)active|=s->settings.enabled&&s->visible.load();
  if(!active){if(cache)cache->setCatalogActive(false);return;}
  ensure();if(!service||!cache)return;cache->setCatalogActive(true);
  auto snap=service->tickerSnapshot();const auto preview=service->tickerPanelTest();const QString channel=preview?QString::fromStdString(preview->channelId):QString::fromStdString(service->previewActor().id);
  if(!preview&&!channel.isEmpty()){cache->ensureChannel(channel);cache->ensureBadges(channel);cache->ensureCheermotes(channel);}
  for(auto &s:clients){const auto &cfg=s->settings;auto now=Clock::now();
   if(!cfg.enabled||!s->visible.load())continue;
   if(channel!=s->channel||snap->generation!=s->generation){s->rows.clear();s->cursor=0;s->channel=channel;s->generation=snap->generation;}
   auto found=snap->channels.find(preview?*preview:state::ChannelKey{events::EventOrigin::Twitch,channel.toStdString()});
   if(found!=snap->channels.end()){
    const auto &cs=*found->second;if(cs.chatModeration){const auto previous=s->rows.size();s->rows.erase(std::remove_if(s->rows.begin(),s->rows.end(),[&](const Row &r){return state::chatRemoved(*cs.chatModeration,*r.event);}),s->rows.end());if(s->rows.size()!=previous)arrange(s->rows,cfg.entry_ms,now);}
    auto incoming=cs.chat;std::sort(incoming.begin(),incoming.end(),[](const auto&a,const auto&b){return a.delivery<b.delivery;});
    for(const auto &item:incoming){if(item.delivery<=s->cursor)continue;s->cursor=item.delivery;const auto &c=std::get<events::ChatEvent>(item.event->data().payload);
     if(cfg.hide_commands&&!c.message.empty()&&c.message[0]=='!')continue;
     if(!preview)cache->ensureAuthor(QString::fromStdString(c.author.id));appendArrival(s->rows,prepare(item.event,item.delivery,cfg),cfg.entry_ms,now);}
   }else{s->rows.clear();}
   if(cache->revision()!=s->revision){for(auto &r:s->rows){auto updated=prepare(r.event,r.delivery,cfg);updated.motion=r.motion;updated.retiring=r.retiring;r=std::move(updated);}arrange(s->rows,cfg.entry_ms,now);s->revision=cache->revision();}
   prune(s->rows,cfg.entry_ms,now);
   auto frame=std::make_shared<Frame>();frame->label=s->label;frame->rows.assign(s->rows.begin(),s->rows.end());frame->entryMs=cfg.entry_ms;frame->fontSize=cfg.font_size;frame->height=cfg.height;frame->y=cfg.offset;frame->animated=cfg.animated!=0;
   {std::lock_guard<std::mutex> lock(s->mutex);s->frame=std::move(frame);}
  }
 }
};
Manager *manager=nullptr;
void gui(std::function<void()> fn){auto receiver=manager;if(!receiver)return;if(QThread::currentThread()==receiver->thread())fn();else QMetaObject::invokeMethod(receiver,std::move(fn),Qt::QueuedConnection);}
}
#define API extern "C" __declspec(dllexport)
API int ticker_chat_initialize(){auto app=QCoreApplication::instance();if(!app||QThread::currentThread()!=app->thread())return 0;HMODULE module=nullptr;if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_PIN,reinterpret_cast<LPCWSTR>(&ticker_chat_initialize),&module))return 0;if(!manager)manager=new Manager;return 1;}
API void *ticker_chat_create(){if(!manager)return nullptr;auto h=new Handle;auto s=h->state;gui([s]{if(!s->dead)manager->clients.push_back(s);});return h;}
API void ticker_chat_configure(void *opaque,const ticker_chat_settings *cfg){blog(LOG_DEBUG,"[ticker-chat] Configure size %u expected %zu",cfg?cfg->size:0,sizeof(ticker_chat_settings));if(!opaque||!cfg||cfg->size!=sizeof(*cfg))return;auto s=static_cast<Handle*>(opaque)->state;auto value=*cfg;value.height=std::clamp(value.height,36u,55u);value.offset=std::clamp(value.offset,-10,10);value.entry_ms=std::min(value.entry_ms,1500u);value.label_font_size=std::clamp(value.label_font_size,8u,96u);value.label_font[127]=0;value.font_size=std::clamp(value.font_size,12u,40u);value.font[127]=0;value.label[127]=0;
 gui([s,value]{if(s->dead)return;bool changed=std::memcmp(&s->settings,&value,sizeof(value))!=0;s->settings=value;blog(LOG_DEBUG,"[ticker-chat] GUI settings enabled %u visible %d",value.enabled,int(s->visible.load()));if(changed){if(manager){QFont font(QString::fromUtf8(value.label_font));font.setPixelSize(value.label_font_size);font.setBold((value.label_font_flags&OBS_FONT_BOLD)!=0);font.setItalic((value.label_font_flags&OBS_FONT_ITALIC)!=0);font.setUnderline((value.label_font_flags&OBS_FONT_UNDERLINE)!=0);font.setStrikeOut((value.label_font_flags&OBS_FONT_STRIKEOUT)!=0);QFontMetricsF fm(font);auto label=manager->text(fm.elidedText(QString::fromUtf8(value.label),Qt::ElideRight,112),QColor::fromRgba(value.label_color),font,0);s->label=label.text;}if(!value.enabled){s->rows.clear();}s->revision=UINT64_MAX;std::lock_guard<std::mutex>lock(s->mutex);s->frame.reset();}});}
API void ticker_chat_visible(void *opaque,int visible){if(opaque){auto s=static_cast<Handle*>(opaque)->state;if(s->visible.exchange(visible!=0)!=(visible!=0))blog(LOG_DEBUG,"[ticker-chat] Visibility %d",visible);}}
static void draw_chat_impl(void *opaque,float x,float y,float width,float height){if(!opaque)return;auto s=static_cast<Handle*>(opaque)->state;std::shared_ptr<const Frame> frame;{std::lock_guard<std::mutex>lock(s->mutex);frame=s->frame;}if(!frame)return;
 const float scale=width/1920.f;const QRectF clip(x+264*scale,y,width*1496/1920.f,height);const int elapsed=int(std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now().time_since_epoch()).count()%86400000);
 if(frame->label){DrawParams label;label.x=x+(184-frame->label->image.width()/2.f)*scale;label.y=y+(height-frame->label->image.height()*scale)/2+frame->y;label.scale=scale;label.clip=QRectF(x+128*scale,y,112*scale,height);s->renderer.draw(frame->label,true,label);}
 for(const auto &row:frame->rows){const auto pose=ticker_chat::sample(row.motion,frame->entryMs,Clock::now());const QRectF slot=clip.intersected(QRectF(x+pose.x*scale,y,row.width*scale,height));if(slot.isEmpty()||pose.opacity<=0)continue;const QRectF body=slot.intersected(QRectF(x+pose.x*scale,y,row.contentWidth*scale,height));for(const auto &piece:row.pieces){DrawParams p;p.x=x+(pose.x+piece.x)*scale;p.y=y+(height-64*scale)/2+frame->y;p.clip=body;p.scale=scale;p.opacity=pose.opacity;
  if(piece.text){if(QRectF(p.x,p.y,piece.text->image.width()*scale,64).intersects(body))s->renderer.draw(piece.text,true,p);}
  else if(piece.emote&&QRectF(p.x,y,piece.w*scale,height).intersects(body)){auto e=chat::sampleEmote(piece.effects,frame->animated,elapsed);const float size=std::min(28,frame->fontSize+2)*scale;p.y=y+(height-size)/2+frame->y;p.scale=piece.w*scale/piece.emote->cell;p.sourceRect=piece.emote->frame(frame->animated?elapsed:0);p.cellFlipX=(piece.effects&chat::FlipX)!=0;p.cellFlipY=(piece.effects&chat::FlipY)!=0;p.cellAngle=e.angle;p.cellPadding=e.padding;p.cellShiftX=e.shiftX;p.cellShiftY=e.shiftY;p.cellExtentX=e.extentX;p.cellExtentY=e.extentY;p.cellAspect=e.aspect;p.cellScaleX=e.scaleX;p.cellScaleY=e.scaleY;p.cellSlide=e.slide;p.cellFilter=e.filter;p.cellLayer=piece.layer;p.cellParty=e.party;p.cellCursed=e.cursed;p.cellHue=e.hue;if(piece.effects&(chat::Wide|chat::Grow)){p.scale=size/e.extentY/piece.emote->cell;p.cellExtentX=piece.w*scale/size*e.extentY;}s->renderer.draw(piece.emote->atlas,true,p);}
 }

 }}
API void ticker_chat_draw(void *opaque,float x,float y,float width,float height){try{draw_chat_impl(opaque,x,y,width,height);}catch(const std::exception &e){blog(LOG_ERROR,"[ticker-chat] Render failed: %s",e.what());}}
API void ticker_chat_destroy(void *opaque){if(!opaque)return;auto h=static_cast<Handle*>(opaque);h->state->dead=true;h->state->renderer.clear();delete h;}
API void ticker_chat_shutdown(){auto app=QCoreApplication::instance();if(!app)return;auto stop=[] {delete manager;manager=nullptr;};if(QThread::currentThread()==app->thread())stop();else QMetaObject::invokeMethod(app,stop,Qt::BlockingQueuedConnection);}
