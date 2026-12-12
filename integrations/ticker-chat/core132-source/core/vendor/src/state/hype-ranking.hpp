// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "shared-state.hpp"
#include <algorithm>
#include <limits>
#include <map>

namespace oto::state::detail {
inline constexpr auto hypeApiBits=std::numeric_limits<std::uint64_t>::max();
inline constexpr auto hypeApiSubs=hypeApiBits-1;
inline constexpr auto hypeStartMarker=hypeApiBits-2;
inline std::uint64_t hypeSum(std::uint64_t a,std::uint64_t b) noexcept {
    return b>std::numeric_limits<std::uint64_t>::max()-a?std::numeric_limits<std::uint64_t>::max():a+b;
}
inline bool hypeRank(const events::HypeContribution &a,const events::HypeContribution &b) noexcept {
    return a.points!=b.points?a.points>b.points:a.user.id<b.user.id;
}
inline std::chrono::system_clock::time_point hypeLedgerStart(const ChannelState &channel) {
    if(!channel.hypeTrain)return {};
    if(channel.hypeSubscriptions)for(const auto &s:*channel.hypeSubscriptions)
        if(s.count==hypeStartMarker && s.userId==channel.hypeTrain->trainId)return s.occurredAt;
    return channel.hypeTrain->startedAt;
}
inline void mergeHypeContribution(events::HypeContribution &target,const events::HypeContribution &source) {
    const auto other=[](const auto &c){const auto known=hypeSum(c.bits,c.subscriptionPoints);return c.points>known?c.points-known:0;};
    const auto extra=std::max(other(target),other(source));
    if(target.user.id.empty())target.user=source.user;
    target.methods|=source.methods;
    target.bits=std::max(target.bits,source.bits);
    target.subscriptionPoints=std::max(target.subscriptionPoints,source.subscriptionPoints);
    target.points=hypeSum(hypeSum(target.bits,target.subscriptionPoints),extra);
}
// Twitch summaries are cumulative leaders, not a complete participant list.
// Preserve former leaders without adding repeated snapshot totals a second time.
inline void rememberHypeLeaders(events::HypeTrainEvent &next,const std::vector<events::HypeContribution> &before) {
    std::map<std::string,events::HypeContribution> rows;
    for(const auto &c:next.contributors)mergeHypeContribution(rows[c.user.id],c);
    for(const auto &c:before)mergeHypeContribution(rows[c.user.id],c);
    next.contributors.clear();for(auto &[id,c]:rows)next.contributors.push_back(std::move(c));
}
// Checkpoints retain the API baseline for a participant who was already a leader
// when OBS joined. Later observed events add to that baseline; late deliveries
// whose occurrence is covered by it are not counted a second time. Reserved
// count values keep every public ABI-6 structure and field offset unchanged.
inline void rememberHypeSnapshot(ChannelState &channel,const events::HypeTrainEvent &incoming,std::chrono::system_clock::time_point at) {
    auto ledger=channel.hypeSubscriptions?std::make_shared<std::vector<ChannelState::HypeSubscription>>(*channel.hypeSubscriptions):std::make_shared<std::vector<ChannelState::HypeSubscription>>();
    ledger->erase(std::remove_if(ledger->begin(),ledger->end(),[&](const auto &s){return s.count==hypeStartMarker?s.userId!=incoming.trainId:s.occurredAt<incoming.startedAt && s.count>=hypeApiSubs;}),ledger->end());
    // Kickoff contributions may predate started_at. Admit a lookback only when
    // a complete timestamp-grouped suffix exactly matches the authoritative
    // train total and every reported leader's subtotal. Never divide points
    // into a guessed subscription count or import arbitrary prior activity.
    if(incoming.total && std::none_of(ledger->begin(),ledger->end(),[&](const auto &s){return s.count==hypeStartMarker && s.userId==incoming.trainId;})) {
        std::vector<const ChannelState::HypeSubscription *> candidates;
        for(const auto &s:*ledger)if(s.count<hypeStartMarker && s.occurredAt>=incoming.startedAt-std::chrono::minutes(5) && s.occurredAt<=at)candidates.push_back(&s);
        std::sort(candidates.begin(),candidates.end(),[](const auto *a,const auto *b){return a->occurredAt>b->occurredAt;});
        std::map<std::string,std::pair<std::uint64_t,std::uint64_t>> subtotals;
        std::uint64_t total=0;
        for(std::size_t i=0;i<candidates.size();) {
            const auto when=candidates[i]->occurredAt;
            do {const auto &s=*candidates[i++];total=hypeSum(total,s.points);auto &amount=subtotals[s.userId];if(s.count)amount.second=hypeSum(amount.second,s.points);else amount.first=hypeSum(amount.first,s.points);}while(i<candidates.size() && candidates[i]->occurredAt==when);
            if(total>incoming.total)break;
            if(total!=incoming.total)continue;
            const bool matches=std::all_of(incoming.contributors.begin(),incoming.contributors.end(),[&](const auto &c){const auto found=subtotals.find(c.user.id);return found!=subtotals.end() && (!(c.methods&1)||found->second.first==c.bits) && (!(c.methods&2)||found->second.second==c.subscriptionPoints) && !(c.methods&4);});
            if(matches && when<incoming.startedAt)ledger->push_back({incoming.trainId,hypeStartMarker,0,when});
            break;
        }
    }
    for(const auto &row:incoming.contributors)for(const auto method:{1,2}) {
        if(!(row.methods&method))continue;
        const auto kind=method==1?hypeApiBits:hypeApiSubs;
        const auto points=method==1?row.bits:row.subscriptionPoints;
        if(channel.hypeTrain && channel.hypeTrain->trainId==incoming.trainId) {
            const auto old=std::find_if(channel.hypeTrain->contributors.begin(),channel.hypeTrain->contributors.end(),[&](const auto &c){return c.user.id==row.user.id;});
            if(old!=channel.hypeTrain->contributors.end() && points<(method==1?old->bits:old->subscriptionPoints))continue;
        }
        const auto found=std::find_if(ledger->begin(),ledger->end(),[&](const auto &s){return s.userId==row.user.id && s.count==kind;});
        if(found==ledger->end())ledger->push_back({row.user.id,kind,points,at});
        else if(at>=found->occurredAt){found->points=points;found->occurredAt=at;}
    }
    if(ledger->size()>ChannelState::hypeSubscriptionCapacity)ledger->erase(ledger->begin(),ledger->begin()+(ledger->size()-ChannelState::hypeSubscriptionCapacity));
    channel.hypeSubscriptions=std::move(ledger);
}
inline void rankHypeContributors(ChannelState &channel,const std::vector<events::EventPtr> &batch,const ChannelKey &key) {
    if(!channel.hypeTrain)return;
    auto &hype=*channel.hypeTrain;
    const auto started=hypeLedgerStart(channel);
    struct Observed {std::uint64_t bits=0,points=0,count=0,bitsBase=0,subsBase=0,bitsAfter=0,subsAfter=0;std::chrono::system_clock::time_point bitsAt{},subsAt{};};
    std::map<std::string,Observed> observed;
    if(channel.hypeSubscriptions)for(const auto &event:*channel.hypeSubscriptions) {
        if(event.occurredAt<hype.startedAt || event.count<hypeApiSubs)continue;
        auto &row=observed[event.userId];
        if(event.count==hypeApiBits){row.bitsBase=event.points;row.bitsAt=event.occurredAt;}
        else {row.subsBase=event.points;row.subsAt=event.occurredAt;}
    }
    if(channel.hypeSubscriptions)for(const auto &event:*channel.hypeSubscriptions) {
        if(event.count>=hypeStartMarker || event.occurredAt<started || (hype.stage==events::HypeTrainStage::End && event.occurredAt>channel.hypeUpdatedAt))continue;
        auto &row=observed[event.userId];
        // Retain the ABI-6 ledger layout: count==0 denotes an observed Cheer.
        if(event.count) {row.points=hypeSum(row.points,event.points);row.count=hypeSum(row.count,event.count);if(event.occurredAt>row.subsAt)row.subsAfter=hypeSum(row.subsAfter,event.points);}
        else {row.bits=hypeSum(row.bits,event.points);if(event.occurredAt>row.bitsAt)row.bitsAfter=hypeSum(row.bitsAfter,event.points);}
    }
    std::map<std::string,events::User> names;
    const auto remember=[&](const events::EventPtr &event) {
        if(!event)return;
        if(event->data().occurredAt<started || (hype.stage==events::HypeTrainStage::End && event->data().occurredAt>channel.hypeUpdatedAt))return;
        if(const auto *c=std::get_if<events::CheerEvent>(&event->data().payload);c && c->user)names[c->user->id]=*c->user;
        if(const auto *s=std::get_if<events::SubEvent>(&event->data().payload);s && s->countsTowardTotals)names[s->subscriber.id]=s->subscriber;
        if(const auto *g=std::get_if<events::GiftEvent>(&event->data().payload);g && g->gifter)names[g->gifter->id]=*g->gifter;
    };
    for(auto i=channel.activity.rbegin();i!=channel.activity.rend();++i)remember(i->event);
    for(const auto &event:batch)if(event->data().channelId==key.channelId && event->data().origin==key.origin)remember(event);
    std::map<std::string,events::HypeContribution> rows;
    for(const auto &c:hype.contributors)mergeHypeContribution(rows[c.user.id],c);
    for(const auto &[id,value]:observed) {
        auto &row=rows[id];
        if(row.user.id.empty())row.user=names.count(id)?names.at(id):events::User{id,id};
        else if(names.count(id))row.user.displayName=names.at(id).displayName;
        events::HypeContribution actual{row.user,0,0};
        actual.bits=std::max(value.bits,hypeSum(value.bitsBase,value.bitsAfter));
        actual.subscriptionPoints=std::max(value.points,hypeSum(value.subsBase,value.subsAfter));
        actual.methods=(actual.bits?1:0)|(actual.subscriptionPoints?2:0);
        actual.points=hypeSum(actual.bits,actual.subscriptionPoints);
        mergeHypeContribution(row,actual);
    }
    hype.contributors.clear();
    for(auto &[id,row]:rows) {
        if(!row.points)continue;
        row.subscriptions.reset();
        const auto found=observed.find(id);
        if((row.methods&2) && found!=observed.end() && found->second.count && found->second.points==row.subscriptionPoints)
            row.subscriptions=found->second.count;
        hype.contributors.push_back(std::move(row));
    }
    std::sort(hype.contributors.begin(),hype.contributors.end(),hypeRank);
    if(hype.contributors.size()>ChannelState::hypeSubscriptionCapacity)hype.contributors.resize(ChannelState::hypeSubscriptionCapacity);
}
}
