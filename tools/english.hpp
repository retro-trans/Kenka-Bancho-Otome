// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
struct KboGuest {
    void *mem;
    bool (*read)(void *, void *, uint32_t, uint32_t);
    bool (*write)(void *, uint32_t, const void *, uint32_t);
    uint32_t (*reserve)(void *, uint32_t);
    uint64_t frame;
    uint32_t translation;
    uint32_t last_match;
};
#ifdef KBO_LANGUAGE
extern "C" __declspec(dllexport) void kbo_english(KboGuest *);
#else
#include <io/state.h>
#include <mem/functions.h>
extern "C" __declspec(dllimport) void kbo_english(KboGuest *);
struct KboEnglish {
    KboGuest guest{
        nullptr,
        [](void *m, void *p, uint32_t a, uint32_t n){ return read_guest(*static_cast<MemState *>(m),p,a,n); },
        [](void *m, uint32_t a, const void *p, uint32_t n){ return write_guest(*static_cast<MemState *>(m),a,p,n); },
        [](void *m, uint32_t n){ return uint32_t(alloc(*static_cast<MemState *>(m),n,"PCSG00829 English")); }
    };
    void tick(EmuEnvState &env) {
        if (env.io.title_id != "PCSG00829") return;
        guest.mem = &env.mem;
        ++guest.frame;
        kbo_english(&guest);
    }
};
#endif
