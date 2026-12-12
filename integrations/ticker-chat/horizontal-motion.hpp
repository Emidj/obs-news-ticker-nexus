// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "visual/motion.hpp"
// Horizontal entrance and smooth interpolation adapted from Twitch Overlays
// src/sources/chat-model.cpp::sampleChatRow. Fixed geometry belongs to the
// ticker; no frame/preset or vertical chat layout is introduced here.
namespace ticker_chat {
using Clock=std::chrono::steady_clock;
struct Motion {float from=0,target=0;Clock::time_point moved{},entered{};};
struct Pose {float x=0,opacity=1,entryOffset=0;bool finished=true;};
inline Pose sample(const Motion &motion,int duration,Clock::time_point now){
 if(duration<=0)return {motion.target,1,0,true};
 const auto progress=[&](auto start){return start==Clock::time_point{}?1.f:std::clamp(float(std::chrono::duration<double,std::milli>(now-start).count()/duration),0.f,1.f);};
 const auto move=progress(motion.moved),entry=progress(motion.entered);
 const auto eased=oto::visual::smooth(entry);const float offset=32*(1-eased);
 const float base=move>=1?motion.target:motion.from+(motion.target-motion.from)*oto::visual::smooth(move);
 return {base+offset,eased,offset,move>=1&&entry>=1};
}
inline void retarget(Motion &motion,float target,int duration,Clock::time_point now){
 if(motion.target==target)return;
 const auto current=sample(motion,duration,now);
 motion.from=current.x-current.entryOffset;motion.target=target;motion.moved=now;
}
}
