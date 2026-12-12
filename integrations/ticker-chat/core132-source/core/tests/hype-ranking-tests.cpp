// SPDX-License-Identifier: GPL-2.0-or-later
#include "core/plugin-core.hpp"
#include <QCoreApplication>
#include <algorithm>
#include <iostream>
#include <limits>
#include <stdexcept>
using namespace oto;
namespace {
int checks;
void require(bool ok,const char *why){++checks;if(!ok)throw std::runtime_error(why);}
struct Config:IConfigStore {ConfigLoadResult load()override{return {ConfigStatus::Loaded,{false}};}bool save(Settings)override{return true;}};
struct Log:ILogger {void write(LogLevel,std::string_view)const noexcept override{}};
struct Fixture {
 std::shared_ptr<PluginCore> core=std::make_shared<PluginCore>(std::make_unique<Config>(),std::make_unique<Log>());
 const std::chrono::system_clock::time_point start=std::chrono::system_clock::now();
 const state::ChannelKey key{events::EventOrigin::Twitch,"123"};
 Fixture(){core->start();}
 ~Fixture(){core->stop();}
 bool push(std::string id,events::EventPayload payload,int second=1,bool flush=true,std::string channel="123"){
  const auto result=core->processEvent({std::move(id),std::move(channel),start+std::chrono::seconds(second),key.origin,std::move(payload)});
  if(flush)core->processPendingEvents(32);return bool(result);
 }
 events::HypeTrainEvent train(std::string id="train")const {
  events::HypeTrainEvent h{events::HypeTrainStage::Begin,1,0,5000};h.progress=0;h.trainId=id;h.startedAt=start;h.expiresAt=start+std::chrono::minutes(5);return h;
 }
 std::vector<events::HypeContribution> rows()const{return core->sharedSnapshot()->channels.at(key)->hypeTrain->contributors;}
};
events::HypeContribution bits(std::string id,std::uint64_t count){return {{id,id},count,1,count,0,{}};}
events::HypeContribution subs(std::string id,std::uint64_t points){return {{id,id},points,2,0,points,{}};}
}
int main(int argc,char **argv){QCoreApplication app(argc,argv);try {
 const events::User a{"a","Alice"},b{"b","Bob"},c{"c","Carol"},d{"d","Dora"};
 {
  Fixture f;
  require(f.push("kickoff-a",events::SubEvent{a},-4),"Kickoff Alice");
  require(f.push("kickoff-b",events::SubEvent{b},-3),"Kickoff Bob");
  require(f.push("kickoff-c",events::CheerEvent{c,500},-1),"Kickoff Carol");
  auto h=f.train();h.total=1500;h.progress=1500;h.contributors={bits("c",500),subs("a",500)};
  require(f.push("kickoff-begin",h,0),"Kickoff Begin");
  const auto rows=f.rows();require(rows.size()==3 && rows[0].user.id=="a" && rows[1].user.id=="b" && rows[2].user.id=="c","Third kickoff participant lost before started_at");
  require(rows[0].subscriptions==1 && rows[1].subscriptions==1,"Matching kickoff counts left unknown");
  require(f.push("kickoff-more",events::CheerEvent{c,100},2),"Kickoff additional Cheer");
  require(f.rows()[0].bits==600 && f.rows()[0].user.id=="c","Kickoff baseline discarded on later activity");
 }
 {
  Fixture f;auto h=f.train();h.contributors={bits("a",500),subs("b",500)};
  require(f.push("begin",h),"Begin rejected");
  require(f.push("b-sub",events::SubEvent{b}),"Subscription rejected");
  require(f.push("c-gift",events::GiftEvent{c,2}),"Gift rejected");
  auto rows=f.rows();require(rows.size()==3,"Third contributor missing with two API leaders");
  require(rows[0].user.id=="c" && rows[1].user.id=="a" && rows[2].user.id=="b","Ranking follows arrival instead of totals");
  require(rows[0].subscriptions==2 && rows[2].subscriptions==1,"Observed subs are not accumulated");
  h.stage=events::HypeTrainStage::Progress;h.total=2000;h.progress=2000;h.contributors={subs("c",1000),bits("a",500)};
  require(f.push("progress",h,2),"Progress rejected");
  rows=f.rows();require(rows.size()==3 && rows[2].user.id=="b","Former leader disappears when omitted by Twitch");
  require(rows[0].points==1000,"Repeated API cumulative total counted twice");
  require(f.push("d-cheer",events::CheerEvent{d,750},3),"Cheer rejected");
  rows=f.rows();require(rows.size()==4 && rows[0].user.id=="c" && rows[1].user.id=="d" && rows[2].user.id=="a","Top three do not promote higher total");
  require(f.push("a-cheer",events::CheerEvent{a,1300},4),"Cheer rejected");
  rows=f.rows();require(rows[0].user.id=="a" && rows[0].bits==1800,"New Cheer is not added to the known API baseline");
  require(!f.push("a-cheer",events::CheerEvent{a,1300},4),"Duplicate Cheer accepted");
  require(f.rows()[0].bits==1800,"Duplicate Cheer changes ranking");
  require(f.push("a-cheer-2",events::CheerEvent{a,200},5),"Second Cheer rejected");
  require(f.rows()[0].bits==2000,"Same user's Bits not added");
  require(f.push("a-sub",events::SubEvent{a},6),"Mixed donation rejected");
  rows=f.rows();require(rows[0].methods==3 && rows[0].bits==2000 && rows[0].subscriptions==1 && rows[0].points==2500,"Bits/subs are not combined once per user");
  require(f.push("recipient",events::SubEvent{a,events::SubscriptionTier::Tier1,1,false},6),"Recipient rejected");
  require(f.rows()[0].subscriptions==1,"Gift recipient or resub chat double counts");
  require(f.push("other-channel",events::GiftEvent{d,100},6,true,"456"),"Other channel rejected");
  require(f.rows()[0].points==2500,"Other channel pollutes ranking");
  h.contributors={bits("a",2000),subs("c",1000)};
  require(f.push("api-caught-up",h,6),"API baseline update rejected");
  require(f.push("late-baseline-cheer",events::CheerEvent{a,500},0),"Late prior Cheer rejected");
  require(f.rows()[0].bits==2000,"Late covered event duplicates API baseline");
  require(f.push("after-baseline-cheer",events::CheerEvent{a,250},7),"New post-baseline Cheer rejected");
  require(f.rows()[0].bits==2250,"New event does not add after refreshed API baseline");
  h.stage=events::HypeTrainStage::End;h.contributors.clear();require(f.push("end",h,8),"End rejected");
  const auto ended=f.rows();require(f.push("after",events::GiftEvent{d,100},9),"Post-End gift rejected");
  require(f.rows()==ended,"Post-End event changes finished leaderboard");
  h.stage=events::HypeTrainStage::Progress;h.contributors={subs("d",90000)};
  require(f.push("late-progress",h,10),"Delayed progress rejected before state check");
  require(f.rows()==ended,"Delayed Hype snapshot reopens finished ranking");
  auto next=f.train("new-train");next.startedAt=f.start+std::chrono::seconds(12);
  require(f.push("next",next,12),"New train rejected");require(f.rows().empty(),"Previous train's donors leak into new train");
 }
 // Identical totals must have identical order for every delivery permutation.
 std::vector<int> order{0,1,2};do {
  Fixture f;auto h=f.train();require(f.push("begin",h),"Permutation Begin");
  const events::User users[]{c,a,b};for(int i:order)require(f.push("sub-"+std::to_string(i),events::SubEvent{users[i]},2),"Permutation Sub");
  const auto rows=f.rows();require(rows.size()==3 && rows[0].user.id=="a" && rows[1].user.id=="b" && rows[2].user.id=="c","Ties are arrival ordered");
 }while(std::next_permutation(order.begin(),order.end()));
 {
  Fixture f;auto h=f.train();require(f.push("begin",h),"Burst Begin");
  for(int n=0;n<100;++n)require(f.push("burst-"+std::to_string(n),events::SubEvent{a},2),"Burst Sub");
  require(f.push("bob",events::GiftEvent{b,3},3),"Bob gift");require(f.push("carol",events::CheerEvent{c,2000},3),"Carol Cheer");
  const auto rows=f.rows();require(rows.size()==3 && rows[0].subscriptions==100 && rows[1].user.id=="c" && rows[2].subscriptions==3,"Event List retention removes contribution totals");
  const auto daily=f.core->sharedSnapshot()->channels.at(f.key)->daily;
  require(daily.subs==103 && daily.bits==2000,"Ranking changes recorded daily totals");
 }
 {
  Fixture f;auto h=f.train();h.contributors={subs("a",1000)};require(f.push("bootstrap",h),"Bootstrap Begin");
  require(!f.rows()[0].subscriptions,"Bootstrap infers count by dividing points");
  require(f.push("tier2",events::SubEvent{a,events::SubscriptionTier::Tier2},0),"Late Tier 2");
  require(f.rows()[0].subscriptions==1,"Late matching Tier 2 not reconciled");
  require(f.push("tier3",events::GiftEvent{b,1,events::SubscriptionTier::Tier3},2),"Tier 3 gift");
  require(f.rows()[0].user.id=="b" && f.rows()[0].subscriptions==1 && f.rows()[0].points==2500,"Tier weight or quantity wrong");
 }
 std::cout<<"PASS "<<checks<<" Hype ranking checks: accumulation, top three, snapshots, dedup, ties, tiers, history, isolation and lifecycle\n";return 0;
}catch(const std::exception &e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}
