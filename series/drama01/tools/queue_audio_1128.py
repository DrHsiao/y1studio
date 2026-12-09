"""11-28 john「配樂和環境音今晚先開始找」→ 小劇場 mt01～mt04 的配樂與環境音候選（正式版要等台語用字、旁白、片長、店長同意；
配樂和環境音不受影響，先做）。各 2 個種子，我先聽過挑，再做試聽頁給 john。
- 配樂 music＝ACE-Step 1.5 turbo（MIT，生成的音樂可商用）：純音樂、120 秒（片長定了再剪）。
- 環境音／音效 sfx＝Stable Audio 3 Medium（stable-audio-community：年營收 < 100 萬美元才可商用；要不要公開用等 john 確認，不行改 CC0 實地錄音）。
- 依據：episodes/mini/mtNN.md 的分鏡與聲音描寫（菜車、鍋鏟、縫紉機咔咔咔、垃圾車音樂……）；規則：門市外面是大馬路不是巷子。
- 台灣垃圾車放《給愛麗絲》（公版曲子）：AI 不一定做得出可辨認的旋律 → 做不像就另外用程式自己演奏。
用法：/home/john/studio/venv/bin/python queue_audio_1128.py [--dry]"""
import json
import os
import sys

sys.path.insert(0, "/home/john/studio/knowledge")
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402

V = "/mnt/hdd/models/video"
REQ_MUSIC = [f"{V}/diffusion_models/acestep_v1.5_turbo.safetensors", f"{V}/text_encoders/qwen_0.6b_ace15.safetensors",
             f"{V}/text_encoders/qwen_4b_ace15.safetensors", f"{V}/vae/ace_1.5_vae.safetensors"]
REQ_SFX = [f"{V}/checkpoints/stable_audio_3_medium.safetensors", f"{V}/text_encoders/t5gemma_b_b_ul2.safetensors"]
NOTE = "11-28 john「配樂和環境音今晚先開始找」：連續劇小劇場候選"
INSTR = "instrumental, no vocals, no singing, "
# (id, 說明, tags, bpm, keyscale)
MUSIC = [
    ("bgm_theme", "全劇主題（溫暖、日常、台灣小巷）",
     "warm acoustic slice-of-life film score, gentle fingerpicked nylon-string guitar, soft felt piano, light strings, "
     "simple hopeful melody, intimate and tender, Taiwanese indie film, morning light", 80, "D major"),
    ("bgm_mt01", "mt01 嘴硬的客人（清晨、阿嬤嘴硬、溫暖好笑）",
     "light playful film score, soft piano and pizzicato strings, gentle hand percussion, a little bit humorous, "
     "warm morning sunshine, cozy neighborhood shop", 96, "G major"),
    ("bgm_mt02", "mt02 左邊說話的人（安靜、內斂、最後鬆一口氣）",
     "quiet introspective film score, sparse soft piano, warm ambient pads, slow solo cello, calm and comforting, "
     "gently hopeful ending, minimal", 70, "A minor"),
    ("bgm_mt03", "mt03 蛋餅與濾網（早餐、學手語、明亮輕快）",
     "bright cheerful acoustic film score, ukulele and glockenspiel, light claps, soft acoustic guitar, "
     "sunny breakfast morning, friendly and sweet", 108, "C major"),
    ("bgm_mt04", "mt04 打烊後（夜晚、回想、懷舊溫柔）",
     "nostalgic night film score, solo felt piano with soft room reverb, warm and tender, slow and reflective, "
     "gentle strings entering later, quiet city night", 66, "F major"),
]
NO_SPEECH = " No music, no speech, no talking."
# (id, 說明, prompt, 秒)
SFX = [
    ("amb_alley_morning", "巷口清晨（mt01 鏡 1、12；mt03 鏡 1）",
     "Early morning in a narrow residential alley in Taipei: birds chirping, distant scooters passing, a vegetable cart's small "
     "wheels rolling by on concrete, a metal shutter being pulled up in the distance, faint sizzling from a breakfast shop down the alley."
     + NO_SPEECH, 40),
    ("amb_main_road", "門外大馬路（mt01 鏡 2：大馬路人行道、公車站牌）",
     "Sidewalk beside a busy main road in Taipei in the morning: steady traffic, scooters and cars passing by, a city bus stopping "
     "with a hiss of air brakes and pulling away, footsteps on the sidewalk." + NO_SPEECH, 40),
    ("amb_shop_interior", "門市室內（所有店內鏡）",
     "A quiet small shop interior during the day: soft air conditioner hum, a wall clock ticking, muffled traffic outside through "
     "a glass door, very calm room tone." + NO_SPEECH, 40),
    ("amb_breakfast", "早餐店（安心早餐，鐵板、鍋鏟）",
     "A Taiwanese breakfast shop in the morning: a metal spatula scraping on a hot iron griddle, eggs sizzling, plates and cups "
     "clinking, a soft murmur of customers in the background with no clear words." + NO_SPEECH, 30),
    ("amb_night_shop", "打烊後的門市（mt04）",
     "Night inside an empty small shop after closing: a single fluorescent light buzzing softly, distant traffic outside, very quiet, "
     "an occasional rustle of paper." + NO_SPEECH, 40),
    ("sfx_garbage_truck", "垃圾車由遠而近（mt04 鏡 10）",
     "A Taiwanese garbage truck slowly approaching on a city street at night, playing a tinny electronic melody of Fur Elise through "
     "a loudspeaker, getting louder as it comes closer, diesel engine rumble." + " No speech, no talking.", 30),
    ("sfx_glass_door", "玻璃門開關（推門進門市）",
     "A glass shop door being pushed open and swinging closed, with a small soft door chime." + NO_SPEECH, 6),
    ("sfx_water_pour", "倒溫水（mt01 鏡 6）",
     "Warm water being poured from a thermos into a paper cup on a counter, close up." + NO_SPEECH, 5),
    ("sfx_shutter_down", "鐵捲門拉下（mt04 鏡 10）",
     "A metal rolling shutter being pulled down to close a small shop at night, rattling, ending with a firm clank." + NO_SPEECH, 7),
    ("sfx_sewing", "老式縫紉機咔咔咔（mt01 鏡 9 回憶）",
     "An old treadle sewing machine stitching rhythmically, clicking ka-ka-ka, close up, in a quiet room." + NO_SPEECH, 10),
]
SEEDS = {"a": 1128, "b": 2828}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for i, (k, what, tags, bpm, key) in enumerate(MUSIC):
        for ab, seed in SEEDS.items():
            jid = f"{k}_{ab}"
            if exists(jid):
                continue
            put(f"{Q}/9970{i:02d}{ab}m_{jid}.json",
                {"id": jid, "kind": "music", "card": "5717", "seed": seed, "weight": 60, "prompt": INSTR + tags,
                 "lyrics": "[Instrumental]", "bpm": bpm, "keyscale": key, "seconds": 120, "requires": REQ_MUSIC,
                 "note": f"{NOTE}：{what}"}, dry)
            n += 1
    for i, (k, what, prompt, sec) in enumerate(SFX):
        for ab, seed in SEEDS.items():
            jid = f"{k}_{ab}"
            if exists(jid):
                continue
            put(f"{Q}/9971{i:02d}{ab}a_{jid}.json",
                {"id": jid, "kind": "sfx", "card": "5717", "seed": seed, "weight": 55, "prompt": prompt, "seconds": sec,
                 "requires": REQ_SFX, "note": f"{NOTE}：{what}"}, dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
