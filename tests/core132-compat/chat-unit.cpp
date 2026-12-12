// Exercise the exact preparation code with offline emote bytes, not a network.
#include "../../integrations/ticker-chat/ticker-chat.cpp"
#include "events/event-engine.hpp"
#include <QApplication>
#include <QBuffer>
#include <iostream>
int main(int argc,char **argv){
 QApplication app(argc,argv);int checks=0,failed=0;auto check=[&](bool ok,const char *label){++checks;failed+=!ok;std::cout<<(ok?"PASS ":"FAIL ")<<label<<std::endl;};
 Manager fixture;fixture.timer.stop();int requests=0;fixture.cache=std::make_unique<chat::EmoteCache>(fixture.visual,[&](QString,auto done){++requests;done(twitch::HttpReply{404,{},false});});
 const QString url="https://static-cdn.jtvnw.net/emoticons/v2/fixture/animated/dark/2.0";
 const auto gif=QByteArray::fromHex("47494638396101000100f00000ff00000000ff21ff0b4e45545343415045322e30030100000021f904000a0000002c000000000100010000020244010021f904000a0000002c00000000010001000002024c01003b");
 check(fixture.cache->ingest(url,gif),"unchanged Overlays decoder accepts offline animated GIF");auto media=fixture.cache->get(url);check(media&&media->ends.size()==2&&media->frame(0)!=media->frame(100),"both animation frames and timing retained");
 const auto webp=chat::decodeEmote(*fixture.visual,QByteArray::fromHex("524946468400000057454250565038580a00000002000000070000070000414e494d06000000000000000000414e4d4628000000000000000000070000070000640000025650384c0f0000002f07c001000710fd8ffe0722a2ff0100414e4d4628000000000000000000070000070000640000005650384c0f0000002f07c001000710d1fffe0722a2ff0100"));check(webp&&webp->ends.size()==2&&webp->frame(0)!=webp->frame(100),"OBS WebP codec decodes animated 7TV-style media offline");
 check(!fixture.cache->ingest("file:///private",gif),"emote cache rejects local paths");
 events::ChatEvent chatEvent;chatEvent.author={"42","ExampleUser"};chatEvent.color="#44eeff";chatEvent.message="Hello Dance";chatEvent.messageId="qa-message";chatEvent.fragments={{"Hello ",{},false},{"Dance","fixture",true}};
 events::EventEngine engine;engine.start();auto event=engine.process({"qa-event","123",std::chrono::system_clock::now(),events::EventOrigin::Twitch,chatEvent});check(bool(event),"Core event normalization preserves fixture chat");
 ticker_chat_settings cfg{};cfg.size=sizeof(cfg);cfg.enabled=1;cfg.height=40;cfg.font_size=23;cfg.color=0xfffff8ed;cfg.third_party=1;cfg.animated=1;std::strcpy(cfg.font,"Arial");
 auto row=fixture.prepare(event.event,1,cfg);check(row.pieces.size()>=3&&row.pieces.back().emote==media,"ticker line reuses decoded emote atlas inline with text");check(row.width>80,"message span includes complete inline text");
 chatEvent.message="VeryLongUnloadedEmote";chatEvent.fragments={{"VeryLongUnloadedEmote","missingfixture",false}};event=engine.process({"qa-pending","123",std::chrono::system_clock::now(),events::EventOrigin::Twitch,chatEvent});check(bool(event),"pending native-emote fixture normalizes");auto pending=event?fixture.prepare(event.event,2,cfg):Row{};check(!pending.pieces.empty()&&pending.pieces.back().text&&pending.pieces.back().text->image.width()<=40,"pending emote placeholder cannot overlap the next token");
 chatEvent.message="Hello Dance";chatEvent.fragments={{"Hello ",{},false},{"Dance","fixture",true}};
 const auto badge=QByteArray(R"({"data":[{"set_id":"moderator","versions":[{"id":"1","image_url_2x":"https://static-cdn.jtvnw.net/badges/v1/fixture/2"}]}]})");check(fixture.cache->ingestBadges({},badge),"Twitch badge catalog reused");
 QImage icon(8,8,QImage::Format_RGBA8888);icon.fill(Qt::green);QByteArray png;QBuffer buffer(&png);buffer.open(QIODevice::WriteOnly);icon.save(&buffer,"PNG");
 check(fixture.cache->ingest("https://static-cdn.jtvnw.net/badges/v1/fixture/2",png),"offline badge image accepted");chatEvent.badges={{"moderator","1",{}}};event=engine.process({"qa-badged","123",std::chrono::system_clock::now(),events::EventOrigin::Twitch,chatEvent});cfg.badges=1;row=fixture.prepare(event.event,2,cfg);check(row.pieces.front().emote!=nullptr,"badge is kept before username");
 chatEvent.message=std::string(500,'W');chatEvent.fragments.clear();event=engine.process({"qa-long","123",std::chrono::system_clock::now(),events::EventOrigin::Twitch,chatEvent});row=fixture.prepare(event.event,3,cfg);bool bounded=true;for(const auto &piece:row.pieces)if(piece.text)bounded&=piece.text->image.width()<=2048&&piece.text->image.format()==QImage::Format_RGBA8888_Premultiplied;check(bounded&&row.width>2048,"long messages use bounded GPU pages without shortening the message");
 check(chat::parseCatalog(1,R"({"channelEmotes":[{"id":"abc123","code":"Dance","animated":true}],"sharedEmotes":[]})",true).size()==1,"BetterTTV catalog parser reused");
 check(chat::parseCatalog(0,R"({"emote_set":{"emotes":[{"name":"Dance","data":{"host":{"url":"//cdn.7tv.app/emote/abc","files":[{"name":"2x.webp"}]}}}]}})",true).size()==1,"7TV catalog parser reused");
 auto effect=chat::sampleEmote(chat::Spin|chat::Wide,true,375);check(effect.angle==90&&effect.extentX>1,"Overlays modifier animation sampler retained");
 // The arrival timeline is finite. Sampling time alone must never scroll.
 std::deque<Row> arrivals;const auto start=Clock::time_point{}+std::chrono::seconds(10);Row first;first.width=320;first.delivery=1;appendArrival(arrivals,first,350,start);
 const auto atRest=ticker_chat::sample(arrivals.back().motion,350,start+std::chrono::milliseconds(350));
 check(atRest.finished&&atRest.x==chatRight-320,"new message settles against the right edge");
 check(ticker_chat::sample(arrivals.back().motion,350,start+std::chrono::hours(1)).x==atRest.x,"message never drifts while idle");
 Row second;second.width=480;second.delivery=2;const auto next=start+std::chrono::seconds(1);appendArrival(arrivals,second,350,next);bool separate=true;
 for(int ms=0;ms<=350;ms+=5){const auto a=ticker_chat::sample(arrivals[0].motion,350,next+std::chrono::milliseconds(ms));const auto b=ticker_chat::sample(arrivals[1].motion,350,next+std::chrono::milliseconds(ms));separate&=a.x+arrivals[0].width+chatGap<=b.x+.01f;}
 check(separate,"incoming message pushes older text without overlap");
 check(ticker_chat::sample(arrivals.front().motion,350,next+std::chrono::seconds(1)).x<atRest.x,"previous message moves left only after an arrival");
 Row longMessage;longMessage.width=4000;longMessage.delivery=3;appendArrival(arrivals,longMessage,350,next+std::chrono::milliseconds(100));
 const auto longPose=ticker_chat::sample(arrivals.back().motion,350,next+std::chrono::seconds(2));
 check(longPose.x<chatLeft&&longPose.x+arrivals.back().width==chatRight,"oversized message retains its width and overflows to the left");
 for(uint64_t id=4;id<=100;id++){Row item;item.width=240+float(id%7)*150;item.delivery=id;appendArrival(arrivals,item,350,next+std::chrono::milliseconds(int(id)*5));}
 check(arrivals.size()<=64&&arrivals.back().delivery==100,"bursts remain bounded and retain the newest message");
 bool burstSeparate=true;for(int ms=0;ms<=350;ms+=5){const auto time=next+std::chrono::milliseconds(500+ms);float previousEnd=-1e9f;
  for(const auto &item:arrivals){if(item.retiring)continue;const auto pose=ticker_chat::sample(item.motion,350,time);if(pose.x+item.width>chatLeft&&pose.x<chatRight){burstSeparate&=pose.x>=previousEnd-.01f;previousEnd=pose.x+item.width;}}
 }
 check(burstSeparate,"rapid arrivals do not overlap inside the visible lane");
 prune(arrivals,350,next+std::chrono::seconds(10));check(!arrivals.empty()&&arrivals.back().delivery==100,"offscreen history retires without removing the newest message");
 QFont headerFont("Times New Roman");headerFont.setPixelSize(36);headerFont.setBold(true);headerFont.setItalic(true);auto header=fixture.text("CHAT",QColor("#ff0000"),headerFont,0);check(header.text&&header.text->image.height()>=64,"header font raster supports an independent family size and style");
 check(nameShadowColor(Qt::black)==QColor(Qt::white)&&nameShadowColor(Qt::white)==QColor(Qt::black),"adaptive shadows contrast with dark and light username colors");
 QFont nameFont("Arial");nameFont.setPixelSize(23);const auto protectedName=fixture.text("DarkName",Qt::black,nameFont,0,true);const auto plainName=fixture.text("DarkName",Qt::black,nameFont,0,false);
 bool whiteEdge=false,blackFill=false;for(int y=0;y<protectedName.text->image.height();y++)for(int x=0;x<protectedName.text->image.width();x++){const auto color=protectedName.text->image.pixelColor(x,y);if(color.alpha()>32){whiteEdge|=color.red()>240&&color.green()>240&&color.blue()>240;blackFill|=color.red()<10&&color.green()<10&&color.blue()<10;}}
 check(whiteEdge&&blackFill,"dark username retains its fill and gains a soft light shadow");check(protectedName.w==plainName.w&&protectedName.text->image!=plainName.text->image,"shadow toggle changes raster without shifting username layout");
 int largestShadow=0,softPixels=0;for(int y=0;y<protectedName.text->image.height();y++)for(int x=0;x<protectedName.text->image.width();x++){if(plainName.text->image.pixelColor(x,y).alpha())continue;const int alpha=protectedName.text->image.pixelColor(x,y).alpha();largestShadow=std::max(largestShadow,alpha);softPixels+=alpha>0;}
 check(softPixels>10&&largestShadow>0&&largestShadow<190,"shadow outside the text is blurred and translucent rather than an opaque outline");
 fixture.cache->stop();std::cout<<"RESULT checks="<<checks<<" failures="<<failed<<" requests="<<requests<<" (offline responses only)"<<std::endl;return failed?1:0;
}
