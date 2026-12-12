// Isolated compatibility probe, not the ticker chat implementation.
// Uses the existing Core DLL and its matching prebuilt client library unchanged.
#include <windows.h>
#include <obs.h>
#include <QApplication>
#include <QTemporaryDir>
#include <QThread>
#include <QFileInfo>
#include <iostream>
#include <cstring>
#include "twitch/shared-runtime.hpp"
#include "twitch-ticker-api.h"
#include "twitch-hype-api.h"
#include "twitch-core-runtime.h"
using namespace oto;
struct Config:IConfigStore {ConfigLoadResult load()override{return {ConfigStatus::Loaded,{false}};}bool save(Settings)override{return true;}};
struct Log:ILogger {void write(LogLevel,std::string_view)const noexcept override{}};
static int checks=0,failures=0;
static void check(bool ok,const char *label){++checks;failures+=!ok;std::cout<<(ok?"PASS ":"FAIL ")<<label<<std::endl;}
static void settle(){for(int i=0;i<30;i++){QCoreApplication::processEvents();QThread::msleep(20);}}
static bool load(const QString &dll,const QString &data){obs_module_t *m=nullptr;return obs_open_module(&m,dll.toUtf8().constData(),data.toUtf8().constData())==MODULE_SUCCESS&&obs_init_module(m);}
struct Texts {int index=0;std::string value[14];};
static void textChild(obs_source_t *,obs_source_t *child,void *opaque){auto &t=*static_cast<Texts*>(opaque);int i=t.index++;if(i>=14)return;auto s=obs_source_get_settings(child);t.value[i]=obs_data_get_string(s,"text");obs_data_release(s);}
int main(int argc,char **argv){
 QApplication app(argc,argv);if(argc!=4)return 2;
 const QString obs=QString::fromUtf8(argv[1]),plugin=QString::fromUtf8(argv[2]),data=QString::fromUtf8(argv[3]);
 QTemporaryDir isolated;if(!isolated.isValid())return 3;
 NexusTwitchCoreInfo identity{};
 check(nexus_twitch_core_info(&identity,sizeof(identity))&&identity.abi==6&&!std::strcmp(identity.version,"1.3.2"),"real Core identity 1.3.2 ABI 6");
 std::cout<<"CORE_PATH "<<QString::fromUtf16(identity.module_path).toStdString()<<"\nQT_RUNTIME "<<qVersion()<<std::endl;
 HMODULE dll=GetModuleHandleW(L"nexus-twitch-core.dll");
 using Base=const NexusTwitchApi *(*)(uint32_t,uint32_t);using Feed=const NexusTickerApi *(*)(uint32_t,uint32_t);using Hype=const NexusHypeApi *(*)(uint32_t,uint32_t);
 auto base=reinterpret_cast<Base>(GetProcAddress(dll,"nexus_twitch_core_get_api"));
 auto feed=reinterpret_cast<Feed>(GetProcAddress(dll,"nexus_twitch_core_get_ticker_api"));
 auto hype=reinterpret_cast<Hype>(GetProcAddress(dll,"nexus_twitch_core_get_hype_api"));
 auto preview=reinterpret_cast<Hype>(GetProcAddress(dll,"nexus_twitch_core_get_hype_preview_api"));
 check(base&&base(6,sizeof(NexusTwitchApi)),"existing base C API accepted");
 check(feed&&feed(1,sizeof(NexusTickerApi)),"existing ticker C API accepted");
 check(hype&&hype(1,sizeof(NexusHypeApi)),"existing Hype C API accepted");
 check(preview&&preview(1,sizeof(NexusHypeApi)),"existing preview C API accepted");
 check(base&&!base(99,sizeof(NexusTwitchApi))&&!base(6,sizeof(NexusTwitchApi)-1),"wrong ABI and structure size refused");
 // Mirror the current C ticker being the first owner, then a C++ consumer.
 check(nexus_twitch_runtime_retain(isolated.filePath("first-owner/session.bin").toUtf8().constData())!=0,"C client can start an isolated standalone owner first");
 auto standalone=twitch::retainRuntime({},isolated.filePath("ignored/session.bin"));
 check(bool(standalone)&&bool(standalone->tickerSnapshot()),"C++ snapshot remains available when the C owner starts first");
 auto lateOwner=std::make_shared<PluginCore>(std::make_unique<Config>(),std::make_unique<Log>());lateOwner->start();
 auto lateService=twitch::retainRuntime(lateOwner,isolated.filePath("late-owner/session.bin"));
 check(lateService==standalone,"later Overlay-style owner reuses the service instead of opening another");
 check(!standalone->authorized()&&!standalone->active(),"reverse startup order does not authorize or connect");
 lateService.reset();nexus_twitch_runtime_release();standalone.reset();nexus_twitch_runtime_release();
 check(nexus_twitch_runtime_active(),"C owner survives releasing both later consumers");
 nexus_twitch_runtime_release();lateOwner->stop();lateOwner.reset();
 check(!nexus_twitch_runtime_active(),"standalone-first lifecycle releases cleanly");
 auto owner=std::make_shared<PluginCore>(std::make_unique<Config>(),std::make_unique<Log>());owner->start();
 auto service=twitch::retainRuntime(owner,isolated.filePath("session.bin"));
 check(bool(service)&&nexus_twitch_runtime_active(),"exported C++ retainRuntime works with matching client library");
 if(!service)return 4;
 check(!service->authorized()&&!service->active(),"isolated runtime has no authorization or active connection");
 auto again=twitch::retainRuntime({},isolated.filePath("second-session.bin"));
 check(again==service,"second consumer reuses the same service");
 nexus_twitch_runtime_release();again.reset();
 check(nexus_twitch_runtime_active(),"releasing a consumer preserves the owner");
 auto push=[&](std::string id,events::EventPayload payload){auto result=owner->processEvent({id,"123",std::chrono::system_clock::now(),events::EventOrigin::Twitch,std::move(payload)});owner->processPendingEvents(32);return bool(result);};
 events::ChatEvent chat;chat.author={"42","ExampleUser"};chat.message="Hello Kappa Cheer100";chat.messageId="message-compat";chat.color="#00CCFF";chat.role=events::ChatRole::Moderator;chat.badges.push_back({"moderator","1",{}});
 chat.fragments={{"Hello ",{},false},{"Kappa","25",true},{" ",{},false},{"Cheer100",{},false,"cheer",100,100}};
 check(push("chat-compat",chat),"synthetic chat accepted without a network connection");
 auto snapshot=service->tickerSnapshot();const state::ChannelKey channel{events::EventOrigin::Twitch,"123"};auto found=snapshot->channels.find(channel);
 check(found!=snapshot->channels.end()&&!found->second->chat.empty(),"chat is readable through existing service snapshot");
 if(found!=snapshot->channels.end()&&!found->second->chat.empty()){
  const auto &c=std::get<events::ChatEvent>(found->second->chat.back().event->data().payload);
  check(c.author.displayName=="ExampleUser"&&c.message==chat.message&&c.messageId==chat.messageId,"message identity author and text cross the existing boundary");
  check(c.fragments.size()==4&&c.fragments[1].emoteId=="25"&&c.fragments[1].animated,"native animated-emote metadata preserved");
  check(c.fragments.size()==4&&c.fragments[3].cheerBits==100&&c.fragments[3].cheerTier==100,"cheermote metadata preserved");
  check(c.badges.size()==1&&c.badges[0].setId=="moderator"&&c.color=="#00CCFF"&&c.role==events::ChatRole::Moderator,"badges role and username color preserved");
 }
 check(push("delete-compat",events::ChatModerationEvent{events::ChatModerationAction::DeleteMessage,"message-compat",{}}),"synthetic moderation accepted");
 snapshot=service->tickerSnapshot();found=snapshot->channels.find(channel);
 check(found!=snapshot->channels.end()&&found->second->chat.empty()&&found->second->chatModeration,"deleted message removed from shared view");snapshot.reset();
 const auto config=isolated.filePath("module-config");
 if(!obs_startup("en-US",config.toUtf8().constData(),nullptr))return 5;
 const auto obsData=obs+"/data/libobs/";obs_add_data_path(obsData.toUtf8().constData());
 const auto graphics=obs+"/bin/64bit/libobs-d3d11.dll";
 obs_video_info video{};video.graphics_module=graphics.toUtf8().constData();
 // Keep the UTF-8 module path alive across obs_reset_video.
 const auto graphicsUtf8=graphics.toUtf8();video.graphics_module=graphicsUtf8.constData();video.fps_num=30;video.fps_den=1;video.base_width=video.output_width=1920;video.base_height=video.output_height=1080;video.output_format=VIDEO_FORMAT_RGBA;video.colorspace=VIDEO_CS_709;video.range=VIDEO_RANGE_FULL;video.scale_type=OBS_SCALE_BILINEAR;
 check(obs_reset_video(&video)==OBS_VIDEO_SUCCESS,"isolated OBS D3D11 initializes");
 QString textDll=obs+"/obs-plugins/64bit/obs-text.dll",textData=obs+"/data/obs-plugins/obs-text";
 if(!QFileInfo::exists(textDll)){textDll=obs+"/core/obs-text/obs-text.dll";textData=obs+"/core/obs-text/data";}
 check(load(textDll,textData),"actual OBS text module loads");check(load(plugin,data),"unchanged ticker 1.1.4 DLL loads with Core 1.3.2");
 HMODULE ticker=GetModuleHandleW(L"obs-news-ticker-nexus.dll");auto post=ticker?reinterpret_cast<void(*)()>(GetProcAddress(ticker,"obs_module_post_load")):nullptr;
 check(post!=nullptr,"ticker post-load entry exists");if(post)post();
 obs_data_t *settings=obs_data_create();obs_data_set_int(settings,"style",1);obs_data_set_int(settings,"width",1920);obs_data_set_int(settings,"upper_height",50);obs_data_set_int(settings,"lower_height",50);obs_data_set_bool(settings,"hype_enabled",true);obs_data_set_bool(settings,"hype_preview",false);obs_data_set_int(settings,"weather_mode",0);
 obs_source_t *source=obs_source_create_private("obs_news_ticker_nexus","Core 1.3.2 compatibility",settings);obs_data_release(settings);
 check(source&&obs_source_get_width(source)==1920,"native ticker source creates at its saved width");
 if(source){obs_source_inc_showing(source);settle();auto properties=obs_source_properties(source);check(properties&&obs_property_enabled(obs_properties_get(properties,"twitch_connect")),"ticker attaches to the real Core feed");obs_properties_destroy(properties);
  check(bool(owner->simulatePanelEvent(events::EventType::HypeTrain)),"shared Core panel Hype preview accepted");owner->processPendingEvents(32);settle();
  Texts texts;obs_source_enum_full_tree(source,textChild,&texts);check(texts.value[10].find("TEST")!=std::string::npos&&texts.value[10].find("HYPE TRAIN")!=std::string::npos,"Core panel Hype preview reaches the unchanged ticker");
  owner->endPanelTest();settle();obs_source_dec_showing(source);obs_source_release(source);
 }
 obs_shutdown();check(nexus_twitch_runtime_active(),"ticker shutdown does not stop the other runtime owner");
 check(!service->authorized()&&!service->active(),"no authorization or connection started during the probe");
 service.reset();nexus_twitch_runtime_release();check(!nexus_twitch_runtime_active(),"last release stops the isolated runtime cleanly");owner.reset();
 std::cout<<"RESULT checks="<<checks<<" failures="<<failures<<std::endl;return failures?1:0;
}
