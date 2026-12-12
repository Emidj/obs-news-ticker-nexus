// SPDX-License-Identifier: GPL-2.0-or-later
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "twitch-core-runtime.h"
#include "twitch-ticker-api.h"
#include "twitch-hype-api.h"
#include <filesystem>
#include <cstring>
#include <iostream>
#include <QCoreApplication>
int main(int argc,char **argv){
 if(argc!=3)return 2;
 QCoreApplication app(argc,argv);
 const auto obs=std::filesystem::absolute(argv[1]);const auto target=std::filesystem::absolute(argv[2]);
 if(!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_DEFAULT_DIRS))return 3;
 const auto directory=AddDllDirectory((obs/L"bin"/L"64bit").c_str());if(!directory)return 4;
 const auto module=LoadLibraryExW(target.c_str(),nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
 if(!module){std::cerr<<"Load error "<<GetLastError()<<'\n';return 5;}
 const auto identity=reinterpret_cast<int(*)(NexusTwitchCoreInfo *,uint32_t)>(GetProcAddress(module,"nexus_twitch_core_info"));
 const auto base=reinterpret_cast<const NexusTwitchApi *(*)(uint32_t,uint32_t)>(GetProcAddress(module,"nexus_twitch_core_get_api"));
 const auto ticker=reinterpret_cast<const NexusTickerApi *(*)(uint32_t,uint32_t)>(GetProcAddress(module,"nexus_twitch_core_get_ticker_api"));
 const auto hype=reinterpret_cast<const NexusHypeApi *(*)(uint32_t,uint32_t)>(GetProcAddress(module,"nexus_twitch_core_get_hype_api"));
 const auto preview=reinterpret_cast<const NexusHypeApi *(*)(uint32_t,uint32_t)>(GetProcAddress(module,"nexus_twitch_core_get_hype_preview_api"));
 NexusTwitchCoreInfo info{};
 const bool ok=identity&&base&&ticker&&hype&&preview&&identity(&info,sizeof(info))&&info.abi==6&&std::strcmp(info.version,"1.3.2")==0&&std::filesystem::equivalent(target,reinterpret_cast<const wchar_t*>(info.module_path))&&base(6,sizeof(NexusTwitchApi))&&ticker(1,sizeof(NexusTickerApi))&&hype(1,sizeof(NexusHypeApi))&&preview(1,sizeof(NexusHypeApi));
 FreeLibrary(module);RemoveDllDirectory(directory);
 if(!ok){std::cerr<<"ABI/runtime probe failed\n";return 1;}
 std::cout<<"PASS Core 1.3.2 ABI 6, actual OBS dependencies, base/ticker/hype/preview exports; no retained owner or authorization\n";
 return 0;
}
