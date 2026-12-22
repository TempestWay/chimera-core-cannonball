#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <emulibc.h>
#include <waterbox_slots.h>
#include <waterbox_settings.h>
#include <libretro.h>
#include <romloader.h>
#include "miniz.h"

#include "main.h"
#include "engine/outrun.h"
#include "frontend/menu.h"
#include "frontend/ttrial.h"

static uint64_t timing[3]; /* refresh rate, elapsed frames, stereo pairs */
static int fps=60, phase, trial, japan_ready;
static char mode[32]="play";
static const struct option {
    const char *variable,*key,*choice,*value,*fallback;
} options[]={
#include "options.inc"
};

static const char *lookup(const char *variable)
{
    char choice[64];
    const char *selected=NULL;
    unsigned i;
    int enhanced=!strcmp(mode,"enhanced");
    if(enhanced || !strcmp(mode,"original")){
        if(!strcmp(variable,"cannonball_video_fps"))
            return enhanced?"Smooth (60)":"Original (60/30)";
        if(!strcmp(variable,"cannonball_video_widescreen") ||
           !strcmp(variable,"cannonball_video_hires") ||
           !strcmp(variable,"cannonball_sound_fix_samples") ||
           !strcmp(variable,"cannonball_sound_preview") ||
           !strcmp(variable,"cannonball_level_objects") ||
           !strcmp(variable,"cannonball_new_attract") ||
           !strcmp(variable,"cannonball_fix_bugs")) return enhanced?"ON":"OFF";
    }
    for(i=0;i<sizeof options/sizeof *options;i++){
        const struct option *o=&options[i];
        if(strcmp(variable,o->variable)) continue;
        if(!selected) selected=wbx_setting_str(o->key,choice,sizeof choice)>0?choice:o->fallback;
        if(!strcmp(selected,o->choice)) return o->value;
    }
    return NULL;
}

/* The engine asks for Japanese ROMs again when leaving the course map.
   Load them once while the project ZIP is still mounted in memory. */
bool __real_Roms_load_japanese_roms(Roms *);
bool __wrap_Roms_load_japanese_roms(Roms *r){return japan_ready && r==&roms;}

static mz_zip_archive archive;
static char failure[192];
static uint32_t screen[1024*512];
static int width, height, count;
static int16_t sound[2048*2];
static int16_t buttons[16];

/* The engine requests ROMs at load time, including optional PCM replacements. */
int RomLoader_load_auto(RomLoader *dst,const char *name,int offset,int length,
                        uint32_t crc,uint8_t stride,bool verbose)
{
    mz_zip_archive_file_stat info;
    unsigned i;
    int j;
    uint8_t *data;
    dst->loaded=false;
    if (!dst->rom || offset<0 || length<=0 || !stride ||
        offset+(uint64_t)(length-1)*stride>=dst->length) return 1;
    for(i=0;i<mz_zip_reader_get_num_files(&archive);i++){
        if(!mz_zip_reader_file_stat(&archive,i,&info) ||
           info.m_crc32!=crc || info.m_uncomp_size!=(unsigned)length) continue;
        data=malloc(length);
        if(!data) break;
        if(mz_zip_reader_extract_to_mem(&archive,i,data,length,0)){
            for(j=0;j<length;j++) dst->rom[offset+j*stride]=data[j];
            free(data);
            dst->loaded=true;
            return 0;
        }
        free(data);
    }
    if(!failure[0]) snprintf(failure,sizeof failure,"OutRun %s: missing or damaged %s (CRC %08x)",config.engine.jap?"Japan":"Rev B",name,crc);
    return 1;
}

static void log_message(enum retro_log_level level,const char *format,...){}

static bool environment(unsigned cmd, void *p)
{
    struct retro_variable *v=p;
    if(cmd==RETRO_ENVIRONMENT_GET_LOG_INTERFACE){
        ((struct retro_log_callback*)p)->log=log_message;
        return true;
    }
    if(cmd==RETRO_ENVIRONMENT_SET_PIXEL_FORMAT)
        return *(enum retro_pixel_format*)p==RETRO_PIXEL_FORMAT_RGB565;
    if(cmd!=RETRO_ENVIRONMENT_GET_VARIABLE) return false;
    if(!strcmp(v->key,"cannonball_analog") || !strcmp(v->key,"cannonball_menu_enabled"))
        v->value="OFF";
    else if(!strcmp(v->key,"cannonball_gear")) v->value="Manual 2 Buttons";
    else v->value=lookup(v->key);
    return v->value!=NULL;
}
static void video_frame(const void *data,unsigned w,unsigned h,size_t pitch)
{
    unsigned x,y;
    if(!data || w>1024 || h>512) return;
    width=w; height=h;
    for(y=0;y<h;y++){
        const uint16_t *row=(const uint16_t*)((const char*)data+y*pitch);
        for(x=0;x<w;x++){
            unsigned c=row[x],r=c>>11,g=(c>>5)&63,b=c&31;
            screen[y*w+x]=0xff000000u|((r*255/31)<<16)|((g*255/63)<<8)|(b*255/31);
        }
    }
}
static size_t audio_frame(const int16_t *data,size_t frames)
{
    if(frames>2048-count) frames=2048-count;
    memcpy(sound+2*count,data,frames*4);
    count+=frames;
    return frames;
}
static void poll_pad(void){}
static int16_t read_pad(unsigned port,unsigned dev,unsigned idx,unsigned id)
{
    return !port && dev==RETRO_DEVICE_JOYPAD && id<16 ? buttons[id] : 0;
}
ECL_EXPORT void SetButton(int32_t i,int32_t down)
{
    static const unsigned char ids[]={4,5,6,7,0,1,9,8,2,3,10};

    if((unsigned)i<sizeof ids) buttons[ids[i]]=!!down;
}
ECL_EXPORT const char *GetLoadError(void){return failure;}
ECL_EXPORT int Init(void)
{
    char path[1024]="rom";
    struct retro_game_info game={ "CannonBall.game",NULL,0,NULL };
    struct retro_system_av_info av;
    FILE *fp;
    long size;
    void *bytes;
    int ok;
    strcpy(failure,"Select one OutRun Rev B ZIP (maximum 64 MiB)");
    if(wbx_slot_count("roms") && !wbx_slot_name("roms",0,path,sizeof path)) return 0;
    fp=fopen(path,"rb");
    if(!fp) return 0;
    if(fseek(fp,0,SEEK_END) || (size=ftell(fp))<=0 || size>64*1024*1024){
        fclose(fp); return 0;
    }
    rewind(fp);
    bytes=malloc(size);
    ok=bytes && fread(bytes,1,size,fp)==(size_t)size;
    fclose(fp);
    if(!ok || !mz_zip_reader_init_mem(&archive,bytes,size,0)){free(bytes);return 0;}
    failure[0]=0;
    wbx_setting_str("mode",mode,sizeof mode);
    trial=!strcmp(mode,"trial");
    retro_set_environment(environment);
    retro_set_video_refresh(video_frame);
    retro_set_audio_sample_batch(audio_frame);
    retro_set_input_poll(poll_pad);
    retro_set_input_state(read_pad);
    retro_init();
    ok=retro_load_game(&game);
    if(ok && config.engine.jap){
        failure[0]=0;
        japan_ready=__real_Roms_load_japanese_roms(&roms);
        ok=japan_ready;
    }
    mz_zip_reader_end(&archive);
    free(bytes);
    if(!ok) return 0;
    /* Infinite time is a flag, not a fifth index into the arcade time table. */
    if(config.engine.freeze_timer) config.engine.dip_time=0;
    if(!strcmp(mode,"continuous")){
        outrun.cannonball_mode=MODE_CONT;
        outrun.custom_traffic=config.cont_traffic;
    }
    if(trial || outrun.cannonball_mode==MODE_CONT)
        config.engine.disable_traffic=(trial?config.ttrial.traffic:config.cont_traffic)==0;
    if(trial) cannonball_state=STATE_INIT_MENU;
    retro_get_system_av_info(&av);
    width=av.geometry.base_width; height=av.geometry.base_height;
    fps=(int)av.timing.fps;
    if(fps<30 || fps>440 || av.timing.sample_rate!=(44100/fps)*fps){
        snprintf(failure,sizeof failure,"Unexpected timing %d/%d",(int)av.timing.fps,(int)av.timing.sample_rate);
        return 0;
    }
    failure[0]=0;
    return 1;
}
ECL_EXPORT int GetVsyncNumerator(void){return fps;}
ECL_EXPORT int GetVsyncDenominator(void){return 1;}
ECL_EXPORT void FrameAdvance(uint64_t flags)
{
    int i,ch,needed;
    count=0;
    retro_run();
    if(trial && cannonball_state==STATE_MENU && menu->state!=MENU_STATE_TTRIAL){
        menu->state=MENU_STATE_TTRIAL;
        TTrial_init(menu->ttrial);
    }
    /* Carry fractional samples across frames. Expand backwards in place
       only when the fixed-rate frontend needs one extra stereo pair. */
    phase+=44100;
    needed=phase/fps;
    phase%=fps;
    if(!count){
        memset(sound,0,needed*2*sizeof *sound);
        count=needed;
    }else if(count>1 && needed==count+1){
        for(i=needed-1;i>0;i--){
            int pos=i*(count-1),j=pos/(needed-1),rem=pos%(needed-1);
            for(ch=0;ch<2;ch++){
                int a=sound[2*j+ch],b=rem?sound[2*j+2+ch]:a;
                sound[2*i+ch]=a+(b-a)*rem/(needed-1);
            }
        }
        count=needed;
    }
    timing[0]=fps;
    timing[1]++;
    timing[2]+=count;
}
ECL_EXPORT uint32_t *GetVideoBgra(void){return screen;}
ECL_EXPORT int GetVideoWidth(void){return width;}
ECL_EXPORT int GetVideoHeight(void){return height;}
ECL_EXPORT int16_t *GetAudio(void){return sound;}
ECL_EXPORT int GetAudioSampleCount(void){return count;}
uint32_t encoding_crc32(uint32_t crc,const uint8_t *buf,size_t len){return mz_crc32(crc,buf,len);}

ECL_EXPORT int GetMemoryDomainCount(void){return 3;}
ECL_EXPORT const char *GetMemoryDomainName(int i){return i==2?"Timing":i==1?"Audio":i?NULL:"Video";}
ECL_EXPORT uint8_t *GetMemoryDomainPtr(int i){return i==2?(uint8_t*)timing:i==1?(uint8_t*)sound:i?NULL:(uint8_t*)screen;}
ECL_EXPORT int64_t GetMemoryDomainSize(int i){return i==2?sizeof timing:i==1?sizeof sound:i?0:sizeof screen;}
ECL_EXPORT int GetMemoryDomainWritable(int i){return 0;}


