// Isolated native OBS/Core fixture. No credentials, connection or habitual scenes.
#include <windows.h>
#include <obs.h>
#include <QApplication>
#include <QTemporaryDir>
#include <QThread>
#include <QImage>
#include <QDir>
#include <QFileInfo>
#include <fstream>
#include <util/base.h>
#include <iostream>
#include "twitch/shared-runtime.hpp"
#include "twitch/service.hpp"
#include "twitch-core-runtime.h"
using namespace oto;
struct Config:IConfigStore {ConfigLoadResult load()override{return {ConfigStatus::Loaded,{false}};}bool save(Settings)override{return true;}};
struct Log:ILogger {void write(LogLevel,std::string_view)const noexcept override{}};
int checks=0,failures=0;
std::ofstream report;
void logger(int level,const char *format,va_list args,void*){char line[8192];vsnprintf(line,sizeof(line),format,args);report<<line<<std::endl;if(level<=LOG_WARNING)std::cerr<<line<<std::endl;}
void check(bool value,const char *label){++checks;failures+=!value;report<<(value?"PASS ":"FAIL ")<<label<<std::endl;std::cout<<(value?"PASS ":"FAIL ")<<label<<std::endl;}
void settle(int ms=250){for(int i=0;i<ms/10;i++){QCoreApplication::processEvents();QThread::msleep(10);}}
bool load(const QString &dll,const QString &data){obs_module_t*m=nullptr;return obs_open_module(&m,dll.toUtf8().constData(),data.toUtf8().constData())==MODULE_SUCCESS&&obs_init_module(m);}
QImage capture(obs_source_t *source){
 obs_enter_graphics();const int w=obs_source_get_width(source),h=obs_source_get_height(source);auto target=gs_texrender_create(GS_RGBA,GS_ZS_NONE);QImage output(w,h,QImage::Format_RGBA8888);
 if(gs_texrender_begin(target,w,h)){struct vec4 clear{};gs_clear(GS_CLEAR_COLOR,&clear,0,0);gs_ortho(0,float(w),0,float(h),-100,100);gs_matrix_push();gs_matrix_identity();obs_source_video_render(source);gs_matrix_pop();gs_texrender_end(target);
  auto stage=gs_stagesurface_create(w,h,GS_RGBA);gs_stage_texture(stage,gs_texrender_get_texture(target));uint8_t *bytes=nullptr;uint32_t stride=0;if(gs_stagesurface_map(stage,&bytes,&stride)){for(int y=0;y<h;y++)memcpy(output.scanLine(y),bytes+y*stride,w*4);gs_stagesurface_unmap(stage);}else output.fill(Qt::transparent);gs_stagesurface_destroy(stage);
 }gs_texrender_destroy(target);obs_leave_graphics();return output;
}
bool preservesOpaque(const QImage &base,const QImage &result){
 if(result.width()!=base.width()||result.height()<base.height())return false;
 for(int y=0;y<base.height();y++)for(int x=0;x<base.width();x++)if(base.pixelColor(x,y).alpha()==255&&base.pixel(x,y)!=result.pixel(x,y))return false;
 return true;
}
int main(int argc,char **argv){
 QApplication app(argc,argv);if(argc!=5)return 2;QString root=QString::fromUtf8(argv[1]),dll=QString::fromUtf8(argv[2]),data=QString::fromUtf8(argv[3]),out=QString::fromUtf8(argv[4]);QDir().mkpath(out);QTemporaryDir isolated;report.open((out+"/probe.log").toStdString());base_set_log_handler(logger,nullptr);
 auto owner=std::make_shared<PluginCore>(std::make_unique<Config>(),std::make_unique<Log>());owner->start();auto service=twitch::retainRuntime(owner,isolated.filePath("session.bin"));
 NexusTwitchCoreInfo identity{};check(nexus_twitch_core_info(&identity,sizeof(identity))&&identity.abi==6&&(std::string(identity.version)=="1.3.2"||std::string(identity.version)=="1.4.0"),"actual shared Core identity verified");report<<"CORE_VERSION "<<identity.version<<" CORE_PATH "<<QString::fromUtf16(identity.module_path).toStdString()<<std::endl;
 check(bool(service),"existing shared Core service retained");if(!service)return 3;
 check(obs_startup("en-US",isolated.filePath("config").toUtf8().constData(),nullptr),"isolated OBS starts");obs_add_data_path((root+"/data/libobs/").toUtf8().constData());
 auto graphics=(root+"/bin/64bit/libobs-d3d11.dll").toUtf8();obs_video_info v{};v.graphics_module=graphics.constData();v.fps_num=60;v.fps_den=1;v.base_width=v.output_width=1920;v.base_height=v.output_height=1080;v.output_format=VIDEO_FORMAT_RGBA;v.colorspace=VIDEO_CS_709;v.range=VIDEO_RANGE_FULL;
 check(obs_reset_video(&v)==OBS_VIDEO_SUCCESS,"D3D11 initializes");QString textDll=root+"/obs-plugins/64bit/obs-text.dll",textData=root+"/data/obs-plugins/obs-text";if(!QFileInfo::exists(textDll)){textDll=root+"/core/obs-text/obs-text.dll";textData=root+"/core/obs-text/data";}check(load(textDll,textData),"OBS text loads");check(load(dll,data),"ticker with chat module loads");
 auto module=GetModuleHandleW(L"obs-news-ticker-nexus.dll");auto post=reinterpret_cast<void(*)()>(GetProcAddress(module,"obs_module_post_load"));if(post)post();
 for(int style=17;style<=(qEnvironmentVariableIsSet("NEXUS_CHAT_QA_LAST_STYLE")?qEnvironmentVariableIntValue("NEXUS_CHAT_QA_LAST_STYLE"):27);style++){
  owner->endPanelTest();auto settings=obs_data_create();obs_data_set_int(settings,"style",style);obs_data_set_int(settings,"motion",0);obs_data_set_int(settings,"upper_mode",0);obs_data_set_int(settings,"weather_mode",0);obs_data_set_bool(settings,"clock_enabled",false);obs_data_set_bool(settings,"signature_animated",false);obs_data_set_bool(settings,"chat_enabled",false);
  auto source=obs_source_create_private("obs_news_ticker_nexus","Signature chat isolated QA",settings);check(source!=nullptr,"Signature source creates");if(!source){obs_data_release(settings);continue;}obs_set_output_source(0,source);obs_source_inc_showing(source);settle();for(int warm=0;warm<8;warm++){capture(source);settle(100);}auto base=capture(source);base.save(out+QString("/signature-%1-base.png").arg(style));
  obs_data_set_bool(settings,"chat_enabled",true);obs_data_set_int(settings,"chat_entry_ms",350);obs_source_update(source,settings);capture(source);settle();check(obs_source_get_height(source)==140,"chat appends 40 px below original base");auto empty=capture(source);empty.save(out+QString("/signature-%1-empty.png").arg(style));int artworkPixels=0;for(int y=100;y<empty.height();y++)for(int x=128;x<std::min(1760,empty.width());x++)artworkPixels+=empty.pixelColor(x,y).alpha()>0;check(artworkPixels>100,"chat frame is visible before any message arrives");auto attachedBase=empty.copy(0,0,1920,100);check(preservesOpaque(base,empty),"enabling chat preserves original ticker pixels");
  check(bool(owner->simulatePanelEvent(events::EventType::Chat)),"existing Core panel chat simulation accepted");owner->processPendingEvents(32);settle(1100);auto populated=capture(source);check(empty.copy(264,100,1496,40)!=populated.copy(264,100,1496,40),"Core message reaches native horizontal chat");populated.save(out+QString("/signature-%1-chat.png").arg(style));
  settle(600);auto idle=capture(source);check(idle.copy(264,100,1496,40)==populated.copy(264,100,1496,40),"messages remain still without another arrival");
  obs_data_set_bool(settings,"chat_name_shadow",false);obs_source_update(source,settings);capture(source);settle();auto noShadow=capture(source);check(noShadow.copy(264,100,1496,40)!=idle.copy(264,100,1496,40)&&noShadow.copy(128,100,112,40)==idle.copy(128,100,112,40),"username shadow toggle leaves the header unchanged");obs_data_set_bool(settings,"chat_name_shadow",true);obs_source_update(source,settings);capture(source);settle();check(capture(source).copy(264,100,1496,40)==idle.copy(264,100,1496,40),"restoring username protection does not shift messages");
  auto chatFont=obs_data_create();obs_data_set_string(chatFont,"face","Times New Roman");obs_data_set_int(chatFont,"size",24);obs_data_set_int(chatFont,"flags",OBS_FONT_ITALIC);obs_data_set_obj(settings,"chat_label_font",chatFont);obs_data_release(chatFont);obs_source_update(source,settings);capture(source);settle();auto styledHeader=capture(source);check(styledHeader.copy(128,100,112,40)!=idle.copy(128,100,112,40)&&styledHeader.copy(264,100,1496,40)==idle.copy(264,100,1496,40),"chat header font changes independently of message text");
  check(bool(owner->simulatePanelEvent(events::EventType::Chat)),"second Core message accepted");owner->processPendingEvents(32);settle(600);auto twoMessages=capture(source);check(twoMessages.copy(264,100,1496,40)!=styledHeader.copy(264,100,1496,40),"new arrival moves the previous message left");settle(600);check(capture(source).copy(264,100,1496,40)==twoMessages.copy(264,100,1496,40),"both messages stop after the entrance finishes");twoMessages.save(out+QString("/signature-%1-arrivals.png").arg(style));

  const auto longChannel=*service->tickerPanelTest();events::ChatEvent oversized;oversized.author={"42","ExampleUser"};oversized.color="#44eeff";oversized.message=std::string(400,'W')+" END";oversized.messageId="long-"+std::to_string(style);auto longEvent=owner->processEvent({oversized.messageId,longChannel.channelId,std::chrono::system_clock::now(),events::EventOrigin::Preview,oversized});owner->processPendingEvents(32);settle(600);auto fullMessage=capture(source);check(bool(longEvent)&&fullMessage.copy(264,100,1496,40)!=twoMessages.copy(264,100,1496,40),"oversized message is rendered at natural width with left overflow");check(fullMessage.copy(128,100,112,40)==styledHeader.copy(128,100,112,40),"long message cannot paint over the chat header");settle(600);check(fullMessage.copy(264,100,1496,40)==capture(source).copy(264,100,1496,40),"oversized message also stays still");fullMessage.save(out+QString("/signature-%1-long.png").arg(style));
  const auto panel=*service->tickerPanelTest();auto moderation=owner->processEvent({"moderate-"+std::to_string(style),panel.channelId,std::chrono::system_clock::now(),events::EventOrigin::Preview,events::ChatModerationEvent{events::ChatModerationAction::ClearAll,{},{}}});owner->processPendingEvents(32);settle();auto removed=capture(source);check(bool(moderation)&&removed.copy(264,100,1496,40)==empty.copy(264,100,1496,40),"Core moderation removes queued and visible chat");
  owner->simulatePanelEvent(events::EventType::Chat);owner->processPendingEvents(32);settle(300);
  auto props=obs_source_properties(source);check(obs_property_int_min(obs_properties_get(props,"chat_height"))==36&&obs_property_int_max(obs_properties_get(props,"chat_height"))==55,"height control has exact approved range");check(obs_property_int_min(obs_properties_get(props,"chat_offset_y"))==-10&&obs_property_int_max(obs_properties_get(props,"chat_offset_y"))==10,"offset control has exact approved range");check(obs_property_get_type(obs_properties_get(props,"chat_label_font"))==OBS_PROPERTY_FONT,"header has its own font selector");check(obs_property_int_min(obs_properties_get(props,"chat_entry_ms"))==0&&obs_property_int_max(obs_properties_get(props,"chat_entry_ms"))==1500,"entrance duration replaces continuous scroll speed");obs_properties_destroy(props);
  for(int h:{36,55})for(int offset:{-10,0,10}){obs_data_set_int(settings,"chat_height",h);obs_data_set_int(settings,"chat_offset_y",offset);obs_source_update(source,settings);capture(source);settle(80);check(obs_source_get_height(source)==uint32_t(100+h),"height/offset extremes keep original base position");auto frame=capture(source);check(attachedBase==frame.copy(0,0,1920,100),"extreme chat settings cannot paint into original ticker");}
  auto saved=obs_source_get_settings(source);auto beforeColor=capture(source);for(const char *key:{"chat_bg","chat_label_bg","chat_accent","chat_color","chat_label_color"})obs_data_set_int(settings,key,0xff00ff00);obs_source_update(source,settings);capture(source);settle();auto recolored=capture(source);check(preservesOpaque(base,recolored)&&recolored!=beforeColor,"independent chat colors change chat only");for(const char *key:{"chat_bg","chat_label_bg","chat_accent","chat_color","chat_label_color"})obs_data_set_int(settings,key,obs_data_get_int(saved,key));obs_data_release(saved);obs_source_update(source,settings);capture(source);settle();
  owner->endPanelTest();settle();auto cleared=capture(source);check(cleared.copy(264,100,1496,36)!=populated.copy(264,100,1496,36),"ending panel test clears its chat presentation");
  obs_data_set_int(settings,"chat_height",40);obs_data_set_int(settings,"chat_offset_y",0);obs_data_set_bool(settings,"hype_enabled",true);obs_data_set_bool(settings,"chat_enabled",false);obs_source_update(source,settings);capture(source);settle();auto hypeBase=capture(source);obs_data_set_bool(settings,"chat_enabled",true);obs_source_update(source,settings);capture(source);settle();auto hypeChat=capture(source);check(hypeChat.height()==hypeBase.height()+40&&preservesOpaque(hypeBase,hypeChat),"chat does not shift ticker or reserved Breaking News band");
  obs_data_set_bool(settings,"hype_enabled",false);
  obs_data_set_int(settings,"style",1);obs_source_update(source,settings);capture(source);settle(80);check(obs_source_get_height(source)==100,"non-Signature style has no chat extension");obs_set_output_source(0,nullptr);obs_source_dec_showing(source);obs_source_release(source);obs_data_release(settings);settle(50);
 }
 obs_shutdown();check(nexus_twitch_runtime_active(),"unloading ticker preserves other Core owner");check(!service->authorized()&&!service->active(),"fixture never authorizes or connects to Twitch");service.reset();nexus_twitch_runtime_release();owner->stop();owner.reset();check(!nexus_twitch_runtime_active(),"all runtime retains released cleanly");
 std::cout<<"RESULT checks="<<checks<<" failures="<<failures<<std::endl;return failures?1:0;
}
