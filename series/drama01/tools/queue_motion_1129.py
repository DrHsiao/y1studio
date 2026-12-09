"""11-29 john「說話有點死氣沉沉，而且都還是分鏡靜態影片，沒有動態影片」→ 43 鏡裡還沒有 AI 動態的 38 鏡全部做 Wan 2.2 i2v（720p、81 格≈5 秒）。
- 起始圖＝定稿 picks/mtNN/sNN.png（11-29 已換 FLUX.3 a 組店長）→ input/drama_pick_<鏡>_1129.png
- 提示詞照劇本「畫面」＋定稿實際內容寫；全部加：沒有別人入鏡、招牌字不動、皮膚平滑；許安加「左耳膚色耳內式不動」。
- 之前 AI 失敗改慢推鏡的 4 鏡（mt01 s07 冒人、s09 咬頂針、mt02 s06 店長透明／探頭／抬頭、mt04 s10 招牌亂碼）換種子＋加限制。
- 長鏡頭（配音後 > 8 秒）的延長段等重配音、秒數確定後另排（image_from 接第一段最後一格）。
工作 id：<鏡>_mo1129；用法：/home/john/studio/venv/bin/python queue_motion_1129.py [--dry]"""
import shutil
import sys

sys.path.insert(0, "/home/john/studio/knowledge")
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402

D = "/mnt/hdd/studio/series/drama01"
INP = "/mnt/hdd/studio/input"
PRE = "Cinematic live-action film shot, photorealistic. "
END = (" Nobody else appears in the scene. All signs, logos and text stay exactly as they are. "
       "Realistic, natural, subtle motion, smooth soft skin, soft warm light.")
ITE = " The small skin-colored hearing aid in the young woman's left ear stays in place."
NIGHT = " Quiet night atmosphere, soft lamp light."

P = {
    "mt01_s01": "Early morning on a quiet city street in Taiwan: soft sunlight slowly spreads across the sidewalk, tree leaves sway gently in the breeze, "
                "a pedestrian passes far in the background. Very slow, steady camera push-in toward the hearing aid shop.",
    "mt01_s02": "The elderly woman in a beige cardigan walks slowly away from the camera along the brick sidewalk, her arm raised, pointing ahead at "
                "the shop's glass door. The camera follows behind her at walking pace. The parked scooters stay still.",
    "mt01_s03": "Inside the shop, the elderly woman in a beige cardigan takes two small steps toward the counter and stops, setting her clear plastic bag "
                "down beside her. Behind the counter, the woman in the white lab coat looks up and smiles warmly. Static camera.",
    "mt01_s04": "The woman in the white lab coat stands behind the white counter in profile, lifts her head and her eyes crinkle into a warm, quiet "
                "smile; she breathes naturally and tilts her head slightly. Very slow push-in.",
    "mt01_s05": "The elderly woman stands sideways to the counter with her hands clasped behind her back, chin lifted a little as if being stubborn, "
                "glancing around the shop; behind the counter the woman in the white lab coat waits patiently with a gentle smile and nods once. "
                "Static camera with a slight natural sway.",
    "mt01_s06": "Across the counter, the woman in the white lab coat slides a cup of warm water toward the elderly woman, who reaches out and takes the "
                "cup with both hands without a word. Both stay in place. Static camera.",
    "mt01_s07": "Close-up of an old wooden sewing box with colorful threads and a brass thimble on the counter, and a faded sepia photograph framed on "
                "the red wall. Very slow camera push toward the framed photograph. The shop is empty: no person appears anywhere in the frame, "
                "nothing moves except soft light.",
    "mt01_s08": "The elderly woman points at a spot in the framed old photograph on the wall and talks about it with lively gestures; the woman in the "
                "white lab coat beside her leans in, looks at the photo and laughs softly, nodding. Both stay in place. Static camera.",
    "mt01_s09": "Close-up of the elderly woman in profile: the corner of her mouth lifts into a small, reminiscing smile while her fingers slowly turn "
                "the brass thimble at chest level. She keeps her hands low and never raises them to her face. The paper cup stays on the counter. "
                "Very slow camera pan to the right.",
    "mt01_s10": "The elderly woman stands at the door on the left with her hand on the door handle, pauses, then turns her head slightly back toward the "
                "counter; behind the counter the woman in the white lab coat nods gently and smiles. Static camera.",
    "mt01_s11": "The woman in the white lab coat, seen in profile, slowly pushes a drawer closed under the counter, glances toward the closed door and "
                "murmurs to herself with an amused smile. Very slow push-in.",
    "mt01_s12": "Wide shot of the quiet street in front of the hearing aid shop in morning light: leaves sway, a pedestrian walks by in the distance, "
                "sunlight shifts slowly on the sidewalk. Static camera.",
    "mt02_s02": "Inside the shop, the young man in a dark hoodie stands with his back to the camera just inside the glass door, sets his black tote bag "
                "down and slowly looks around the shop from left to right. Static camera.",
    "mt02_s03": "The young man in the dark hoodie sits on the black leather sofa leaning slightly to his left, waiting quietly; behind the counter the "
                "woman in the white lab coat works with a small tool on a hearing aid, head down. Very slow horizontal camera move to the right.",
    "mt02_s04": "Close-up of the back of the young man's head and his right ear; as he talks he slowly turns his head toward his right, his jaw moving "
                "slightly. His mouth stays out of frame. Static camera, shallow depth of field.",
    "mt02_s05": "Seen from behind, the woman in the white lab coat stands behind the counter; her hands stop working, she stays still for a moment, then "
                "her shoulders slowly lower. Daylight from the glass door falls into the shop. Very slow push-in.",
    "mt02_s06": "The woman in the white lab coat sits beside the young man on the black leather sofa and turns toward him with a soft smile; he keeps "
                "his head bowed and his eyes on the floor the whole time and never looks up, and his shoulders slowly relax. Both stay seated in "
                "the same place, fully visible and solid. Static camera.",
    "mt02_s07": "The young man in the dark hoodie and the woman in the white lab coat sit facing each other on the sofa and talk quietly; she speaks "
                "with a gentle smile and small nods, he listens and his fingers tap a slow rhythm on his knee. Both stay seated. Static camera.",
    "mt02_s08": "The woman in the white lab coat talks to the young man in a calm, warm way, gesturing gently with one hand to mark a steady rhythm; "
                "he listens closely and nods slightly. Both stay seated in place. Static camera with a slight natural sway.",
    "mt02_s09": "Seen from behind, the young man in the dark hoodie sits still on the sofa; after a moment his shoulders sink and relax as he lets out "
                "a long breath. Static camera.",
    "mt02_s10": "Wide shot inside the shop: the woman in the white lab coat sits on the sofa and picks up a small screwdriver; at the open glass door "
                "the young man walks out to the street and pauses for a moment without turning around. Static camera.",
    "mt03_s01": "On a narrow morning street in Taiwan, the young woman in a navy apron walks toward the camera holding two brown paper bags, smiling "
                "brightly, her ponytail swinging lightly. The camera slowly moves back with her." + ITE,
    "mt03_s02": "Across the counter, the young woman in the navy apron hands a small tray to the woman in the white lab coat, who takes it with both "
                "hands and smiles; the young woman nods. Both stay in place. Static camera." + ITE,
    "mt03_s04": "The young woman in the navy apron pushes a brown paper bag across the counter; the woman in the white lab coat leans over to look, "
                "her eyes widen with delight and she laughs, wiping her hands before taking it. Static camera." + ITE,
    "mt03_s05": "The woman in the white lab coat and the young woman in the navy apron sit side by side on the sofa holding white paper bags; the "
                "woman in the lab coat chews happily while the young woman turns to her and laughs. Static camera." + ITE,
    "mt03_s07": "The woman in the white lab coat stands and slowly makes big, exaggerated hand signs with both hands, her shoulders swaying; the young "
                "woman in the navy apron sits on the sofa holding back laughter and gives a small thumbs-up. Static camera." + ITE,
    "mt03_s08": "The woman in the white lab coat stands behind the counter tidying up and murmuring to herself; the young woman in the navy apron sits "
                "on the sofa and quietly watches her lips. Static camera." + ITE,
    "mt03_s09": "Close-up of the young woman in profile: she blinks, the corner of her mouth curves into a small smile and she nods once. Very slow "
                "push-in." + ITE,
    "mt04_s01": "At night inside the shop with only one light on, the woman in the white lab coat stands behind the counter, puts a small box in "
                "place and slowly wipes the counter top. Static camera." + NIGHT,
    "mt04_s02": "Close-up at night: a hand slowly wipes along the counter edge with a small cloth, past receipts, a pen and a glass of cold tea. "
                "Static camera." + NIGHT,
    "mt04_s03": "At night, the woman in the white lab coat sits on a tall stool at the counter, turns the pages of a stack of forms one by one and "
                "circles something with a pen, her lips moving slightly. Static camera." + NIGHT,
    "mt04_s04": "The elderly woman sits on the black leather sofa with her arms folded and her chin raised, glances toward the glass door and back, "
                "pretending not to care. Outside the glass door the street lights glow. Static camera, warm tone.",
    "mt04_s05": "At the counter, the woman in the white lab coat hands a small slip of paper to the young man in a dark hoodie, who leans his right "
                "ear toward her as she talks; she smiles and keeps talking. Both stay in place. Static camera.",
    "mt04_s06": "Close-up: a young woman's slender hand gently sets a brown paper bag on the edge of the white counter, then slowly withdraws. Static "
                "camera, shallow depth of field.",
    "mt04_s07": "At night, the woman in the white lab coat crouches beside the counter and slowly searches through an open drawer of keys, hair clips "
                "and receipts. Static camera, desk lamp light." + NIGHT,
    "mt04_s09": "At night, the woman in the white lab coat stands at the counter looking down at a small photo lying face-down, frowning slightly in "
                "thought, and taps her fingers twice on the counter edge. Static camera." + NIGHT,
    "mt04_s10": "At night, the woman in the white lab coat walks out of the shop door carrying two garbage bags and hurries along the sidewalk toward "
                "the camera. Locked-off static camera with no zoom and no camera movement; every shop sign stays sharp and unchanged.",
    "mt04_s11": "Wide night shot of the empty street: far away, the woman in the white lab coat walks away carrying garbage bags toward a garbage "
                "truck with its tail lights on. Static camera; the shuttered shops stay unchanged.",
}
RETRY = {"mt01_s07", "mt01_s09", "mt02_s06", "mt04_s10"}       # 之前 AI 失敗過 → 換種子

if __name__ == "__main__":
    dry = "--dry" in sys.argv
    n = 0
    for i, (key, txt) in enumerate(P.items()):
        jid = f"{key}_mo1129"
        if exists(jid):
            continue
        m, s = key.split("_")
        img = f"drama_pick_{key}_1129.png"
        if not dry:
            shutil.copy2(f"{D}/picks/{m}/{s}.png", f"{INP}/{img}")
        put(f"{Q}/9991{i:02d}v_{jid}.json", {"id": jid, "kind": "i2v", "card": "5717", "image": img, "seed": (7101 if key in RETRY else 2911) + i,
            "prompt": PRE + txt + END, "width": 1280, "height": 720, "length": 81,
            "note": "11-29 john「都還是分鏡靜態影片，沒有動態影片」：全部鏡頭 AI 動態第一輪"}, dry)
        n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")
