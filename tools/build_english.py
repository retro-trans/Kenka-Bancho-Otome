"""Relink a local headless-emu build with a PCSG00829 localization pass.
Run under VS 2022 x64 dev shell. Only generated files in this project are changed.
"""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/emulator/english-build"

def renderer_unit(build,src):
    original=src/'renderer/src/texture/cache.cpp'
    unit=next(c for c in json.loads((build/'compile_commands.json').read_text())
              if Path(c['file'])==original)
    local=OUT/'lettering.cpp'
    obj=local.with_suffix('.obj')
    data=original.read_text('utf8')
    namespace='namespace renderer {'
    call='        upload_texture_impl(upload_format, width, height, mip_index, upload_pixels, upload_type, pixels_per_stride);'
    if data.count(call)!=1 or data.count(namespace)!=1:
        raise ValueError('Expected the original Vita3K cache source')
    data=data.replace(namespace,'''extern "C" __declspec(dllimport) const void* kbo_letters(
    const unsigned char*, const void*, const void*, uint32_t, uint32_t, uint32_t, uint64_t);
''' + namespace)
    data=data.replace(call,'''        if (is_swizzled && !mip_index && face_total_count == 1 &&
            upload_format == SCE_GXM_TEXTURE_BASE_FORMAT_U8U8U8U8 &&
            (base_format == SCE_GXM_TEXTURE_BASE_FORMAT_P8 ||
             base_format == SCE_GXM_TEXTURE_BASE_FORMAT_U8U8U8U8)) {
            const auto pal = base_format == SCE_GXM_TEXTURE_BASE_FORMAT_P8
                ? get_texture_palette(gxm_texture, mem) : nullptr;
            if (pal || base_format != SCE_GXM_TEXTURE_BASE_FORMAT_P8)
                upload_pixels = kbo_letters(texture_data, pal, upload_pixels, width, height, pixels_per_stride,
                    width == 64 && height == 64 ? hash_texture_nostride(gxm_texture, mem) : 0);
        }
''' + call)
    local.write_text(data,'utf8')
    command=unit['command'].split(' /Fo')[0]+f' /Fo"{obj}" /c "{local}"'
    subprocess.run(command,cwd=build,check=True)
    return obj

def word_units(build,src):
    commands=json.loads((build/'compile_commands.json').read_text())
    for name in ('texture','scene'):
        original=src/f'renderer/src/vulkan/{name}.cpp'
        unit=next(c for c in commands if Path(c['file'])==original)
        local=OUT/f'word_{name}.cpp'
        obj=local.with_suffix('.obj')
        data=original.read_text('utf8')
        def replace(key,value):
            nonlocal data
            if data.count(key)!=1:
                raise ValueError(('Unexpected Vulkan source',key))
            data=data.replace(key,value)
        ns='namespace renderer::vulkan {'
        if name=='texture':
            replace(ns,'''extern "C" __declspec(dllimport) const void* kbo_font(
    uintptr_t, const void*, uint32_t, uint32_t, uint32_t, bool);
'''+ns)
            key='    const void *text_data = pixels;'
            replace(key,'''    if (!mip_index)
        pixels = kbo_font(reinterpret_cast<uintptr_t>(static_cast<VkImageView>(image.view)),
            pixels, width, height, pixels_per_stride, base_format == SCE_GXM_TEXTURE_BASE_FORMAT_U8);
'''+key)
        else:
            replace(ns,'''extern "C" __declspec(dllimport) const uint8_t* kbo_batch(
    uintptr_t, const uint8_t*, uint32_t, uint32_t, uint32_t, uint32_t);
'''+ns)
            key='            if (context.state.features.enable_memory_mapping && !(repacked_streams & (1u << i))) {'
            replace(key,'''            const uint8_t *localized = nullptr;
            const auto view = context.fragment_textures[0].imageView;
            if (view && (is_double_buffer || !context.state.features.enable_memory_mapping) &&
                vertex_program.streams[i].stride >= 16 && state.vertex_streams[i].size <= 0x200000) {
                for (const auto &xy : vertex_program.attributes) {
                    if (xy.streamIndex != i || xy.format != SCE_GXM_ATTRIBUTE_FORMAT_F32 ||
                        xy.componentCount < 2 || localized) continue;
                    for (const auto &uv : vertex_program.attributes) {
                        if (uv.streamIndex != i || uv.format != SCE_GXM_ATTRIBUTE_FORMAT_F32 ||
                            uv.componentCount < 2 || xy.offset == uv.offset) continue;
                        localized = kbo_batch(reinterpret_cast<uintptr_t>(static_cast<VkImageView>(view)),
                            state.vertex_streams[i].data.get(mem), uint32_t(state.vertex_streams[i].size),
                            vertex_program.streams[i].stride, xy.offset, uv.offset);
                        if (localized) break;
                    }
                }
            }
            if (!localized && context.state.features.enable_memory_mapping && !(repacked_streams & (1u << i))) {''')
            replace('                const uint8_t *stream = state.vertex_streams[i].data.get(mem);',
                    '                const uint8_t *stream = localized ? localized : state.vertex_streams[i].data.get(mem);')
        local.write_text(data,'utf8')
        command=unit['command'].split(' /Fo')[0]+f' /Fo"{obj}" /c "{local}"'
        subprocess.run(command,cwd=build,check=True)
        yield obj

def trophy_unit(build,src):
    # Leave the TRP, unlock state, hidden flags and original icon lookups alone.
    original=src/'np/src/trophy/context.cpp'
    unit=next(c for c in json.loads((build/'compile_commands.json').read_text())
              if Path(c['file'])==original)
    local=OUT/'trophy_labels.cpp'
    obj=local.with_suffix('.obj')
    data=original.read_text('utf8')
    doc=json.loads((ROOT/'work/translation/en/trophies.en.json').read_text('utf8'))
    def literal(s,size):
        raw=s.encode('utf8')
        if len(raw)>=size or not raw or 0 in raw:raise ValueError('Bad trophy text')
        return '"'+''.join('\\%03o'%v for v in raw)+'"'
    def label(name,detail):
        return f'name = {literal(name,128)}; detail = {literal(detail,1024)};'
    cases=[]
    for index,row in enumerate(doc['rows']):
        if int(row['id'])!=index:raise ValueError('Unexpected trophy order')
        cases.append(f"case {index}: {label(row['title'],row['detail'])} break;")
    guard='comm_id.num == 0 && !strncmp(comm_id.data, "NPWR10515", 9) && !name.empty() && !detail.empty()'
    end='    return !name.empty() && !detail.empty();'
    first,second,tail=data.split(end)
    data=(first+'    if ('+guard+') { switch(id) {\n'+'\n'.join(cases)+'\n    } }\n'+end+
          second+'    if ('+guard+') { '+label(doc['title'],doc['description'])+' }\n'+end+tail)
    local.write_text(data,'utf8')
    command=unit['command'].split(' /Fo')[0]+f' /Fo"{obj}" /c "{local}"'
    subprocess.run(command,cwd=build,check=True)
    return obj

def credit_unit(build,src):
    original=src/'modules/SceAvPlayer/SceAvPlayer.cpp'
    unit=next(c for c in json.loads((build/'compile_commands.json').read_text())
              if Path(c['file'])==original)
    local=OUT/'credits.cpp'
    obj=local.with_suffix('.obj')
    data=original.read_text('utf8')
    call='            std::vector<uint8_t> data = player_info->player.receive_video();'
    if data.count(call)!=1:
        raise ValueError('Unexpected Vita3K movie player')
    decl='''#include <cstddef>
#include <cstdint>
extern "C" __declspec(dllimport) void kbo_credits(const char*, uint64_t, unsigned char*, size_t);
'''
    data=decl+data.replace(call,call+'''
            if (emuenv.io.title_id == "PCSG00829" && size.width == 960 && size.height == 544)
                kbo_credits(player_info->player.video_playing.c_str(), player_info->player.last_timestamp,
                    data.data(), data.size());''')
    local.write_text(data,'utf8')
    command=unit['command'].split(' /Fo')[0]+f' /Fo"{obj}" /c "{local}"'
    subprocess.run(command,cwd=build,check=True)
    return obj

def film_units(build,src):
    """Handle the firmware AvPlayer route as well as HLE AvPlayer."""
    commands=json.loads((build/'compile_commands.json').read_text())
    for path,key,decl,call in (
        ('SceIofilemgr/SceIofilemgr','    return open_file(emuenv.io, file ? host_file.c_str() : nullptr, flags, mode, emuenv.vita_fs_path, export_name);',
         'void kbo_movie(const char*);',
         '    if (file && emuenv.io.title_id == "PCSG00829") kbo_movie(host_file.c_str());'),
        ('SceVideodec/SceVideodecUser','    frame.horizontalSize = picture.width;',
         'void kbo_picture(unsigned char*, int, int, bool);',
         '''    if (picture.width == 960 && picture.height == 544)
        kbo_picture(output.data, output.pitch, output.height, output.planar);''')):
        original=src/f'modules/{path}.cpp'
        unit=next(c for c in commands if Path(c['file'])==original)
        local=OUT/('film_'+original.name)
        obj=local.with_suffix('.obj')
        data=original.read_text('utf8')
        if data.count(key)!=1:raise ValueError(path)
        local.write_text('extern "C" __declspec(dllimport) '+decl+'\n'+data.replace(key,call+'\n'+key),'utf8')
        subprocess.run(unit['command'].split(' /Fo')[0]+f' /I"{original.parent}" /Fo"{obj}" /c "{local}"',cwd=build,check=True)
        yield obj

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tree", type=Path, help="Folder containing src and build for baf876a")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--language-only", action="store_true")
    ap.add_argument("--full", action="store_true", help="Use the full-game sources instead of the 0.1.6 prologue")
    args = ap.parse_args()
    build = args.tree.resolve() / 'build'
    src = args.tree.resolve() / 'src/vita3k'
    original = src / 'display/src/display.cpp'
    unit = next(c for c in json.loads((build/'compile_commands.json').read_text())
                if Path(c['file']) == original)
    command = unit['command'].split(' /Fo')[0]
    local = OUT / 'display.cpp'
    obj = local.with_suffix('.obj')
    command += f' /Fo"{obj}" /c "{local}"'
    unit_text = original.read_text(encoding='utf-8')
    def insert(key, prefix):
        nonlocal unit_text
        if unit_text.count(key) != 1:
            raise RuntimeError('Unexpected fork revision')
        unit_text = unit_text.replace(key, prefix + '\n' + key)
    header = ROOT / 'tools/english.hpp'
    insert('static void vblank_sync_thread(', f'#include "{header.as_posix()}"')
    insert('    DisplayState &display = emuenv.display;\n    // what the game sees', '    KboEnglish english;')
    insert('                cheat::apply(', '                english.tick(emuenv);')
    ninja = (build/'build.ninja').read_text(encoding='utf-8')
    line = ninja.split('build bin\\Vita3K.exe: ',1)[1].splitlines()
    objs = line[0].split(' | ')[0].split(' ',1)[1]
    libs = next(s for s in line[:20] if 'LINK_LIBRARIES =' in s).split(' = ',1)[1]
    link = (f'/NOLOGO /LTCG /INCREMENTAL:NO /SUBSYSTEM:WINDOWS /MACHINE:X64 '
            f'/MANIFEST:EMBED /MANIFESTINPUT:"{src / "Windows.manifest"}" '
            f'/OUT:"{OUT / "KboEnglish.exe"}" /IMPLIB:"{OUT / "KboEnglish.lib"}" '
            f'"{obj}" "{OUT / "KboText.lib"}" {objs} {libs}')
    module = header.with_name('english_full.cpp') if args.full else header.with_suffix('.cpp')
    print('Compile', original, 'with', header, 'to', obj)
    print('Language module',module)
    print('Link',len(objs.split()),'objects and',len(libs.split('  ')),'libraries in',OUT)
    if args.build:
        OUT.mkdir(parents=True,exist_ok=True)
        modules=[str(module)]
        if args.full:
            from english_link import prepare
            from texture_slots import stage
            from film_cues import stage as captions
            from display_words import stage as words
            from name_script import stage as names
            prepare(OUT/'KboEnglish.dat')
            stage(OUT/'KboLettering.dat')
            captions(OUT/'KboCredits.dat')
            words(OUT/'KboWords.dat')
            names(OUT/'KboNames.dat')
            modules.append(str(header.with_name('english_labels.cpp')))
        subprocess.run(['cl.exe','/nologo','/utf-8','/EHsc','/MD','/O2','/std:c++20','/LD',
                        *modules,'/FeKboText.dll'],cwd=OUT,check=True)
        if args.language_only:
            return
        local.write_text(unit_text,encoding='utf-8')
        if args.full:
            link=f'"{trophy_unit(build,src)}" "{renderer_unit(build,src)}" "{credit_unit(build,src)}" '+link
            for unit_obj in (*word_units(build,src),*film_units(build,src)):
                link=f'"{unit_obj}" '+link
        rsp = OUT/'local.rsp'
        rsp.write_text(link,encoding='utf-8')
        subprocess.run(command,cwd=build,check=True)
        subprocess.run(['link.exe','@'+str(rsp)],cwd=build,check=True)

if __name__ == '__main__':
    main()
