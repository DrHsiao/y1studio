"""12-09 john「剛發現的問題一併修正」→ 今晚夜班重做。hq＝前半不加速、負面提示生效（studio_night.py）。
hq 的負面提示不用通用 NEG：裡面的「靜態／靜止」會讓鏡頭飄、「字幕／text／logo」會弄掉招牌。"""
import json
import os
import shutil

STILL = "/mnt/hdd/studio/scratch_backup/hqrev_20261209/stills"      # fix_storefront_1209.py 的輸出
INP, Q = "/mnt/hdd/studio/input", "/mnt/hdd/studio/queue"
PRE = "Cinematic live-action film shot, photorealistic. "
END = " All signs, logos and text stay exactly as they are. Realistic, natural, subtle motion, smooth soft skin, soft warm light."
LOCK = " The camera is locked off on a tripod: no zoom, no pan, no drift; the framing never changes."
NEG = ("陌生人走進畫面，門口有人進出，多出來的人物，新的人物出現，extra people, stranger entering the frame, person walking through the doorway, "
       "鏡頭移動，鏡頭晃動，camera movement, zoom, pan, camera shake, 招牌變形，文字扭曲，distorted sign, garbled letters, "
       "過曝，細節模糊不清，最差質量，低質量，JPEG壓縮殘留，殘缺的，多餘的手指，畫得不好的手部，畫得不好的臉部，畸形的，毀容的，手指融合，"
       "三條腿，倒著走，cartoon, anime, illustration, 3d render, plastic skin, watermark")
MT03 = ("The woman in the white lab coat stands at the white counter with a gentle, warm smile, both hands resting on the counter next to the small card "
        "stand; her hands move only slightly and her lips move softly as she murmurs to herself. The young woman in the navy apron sits on the sofa, "
        "watching her lips with a soft, happy smile that stays on her face the whole time. The small skin-colored hearing aid in the young woman's left "
        "ear stays in place. The card stand and everything else on the counter stay exactly where they are; nothing is picked up. The doorway stays "
        "empty. Nobody else appears in the scene.")
NEG3 = ("拿起物品，手上多出物品，突然出現的板子，holding a board, holding a tablet, picking up objects, new objects appearing, "
        "表情嚴肅，皺眉，serious expression, frown, sad face, ")
J = [  # 檔序, id, 起始圖, 種子, hq, 權重, 提示, 額外負面
    (1, "mt01_s01_fix1209", "mt01_s01", 8101, True, 120, "Early morning on a quiet city street in Taiwan, just after the hearing aid shop opens: soft sunlight "
     "slowly spreads across the sidewalk and the tree leaves sway gently in the breeze. The brightly lit shop is empty, with nobody inside, and its glass "
     "door stays closed. At the far right edge an elderly man slowly pushes his vegetable cart out of the frame. The parked scooters and bicycles stay "
     "still." + LOCK, "店裡有人，people inside the shop, "),
    (2, "mt03_s08_fix1209", "mt03_s08", 2937, True, 119, MT03 + LOCK, NEG3),
    (3, "mt02_s09_fix1209", "mt02_s09", 8309, True, 118, "Seen from behind, the young man in the dark long-sleeved hoodie sits still with both arms resting "
     "along the wooden back of the bench; after a moment his shoulders sink and relax as he lets out a long breath. His arms stay where they are and his "
     "long sleeves cover them completely down to the wrists. The doorway stays empty. Nobody else appears in the scene." + LOCK,
     "短袖，露出手肘，露出手臂，short sleeves, bare elbows, bare arms, rolled-up sleeves, "),
    (4, "mt01_s02_fix1209", "mt01_s02", 2912, False, 117, "The elderly woman in a beige cardigan walks slowly away from the camera along the brick sidewalk, "
     "her arm raised, pointing ahead at the shop's glass door. The camera follows behind her at walking pace. The parked scooters stay still. The shop is "
     "empty, with nobody inside. Nobody else appears in the scene.", ""),
    (5, "mt01_s12_fix1209", "mt01_s12", 2922, False, 116, "Wide shot of the quiet street in front of the hearing aid shop in morning light: leaves sway, the "
     "pedestrians in the distance walk on, sunlight shifts slowly on the sidewalk. Static camera. The hearing aid shop is empty, with nobody inside, and "
     "its glass door stays closed: nobody comes in or out.", ""),
    (6, "mt02_s01_fix1209", "mt02_s01", 2202, False, 115, "Slow, smooth camera push-in along the sidewalk toward the hearing aid shop's glass door, the young "
     "man walking toward the shop from the right edge of the frame. Morning light. The shop is empty, with nobody inside. Steady camera.", ""),
    (7, "mt03_s08_fix1209b", "mt03_s08", 4417, True, 114, MT03 + LOCK, NEG3),
]
for n, jid, key, seed, hq, w, p, neg in J:
    img = f"drama_pick_{key}_1129.png"
    if os.path.exists(f"{STILL}/{key}.png"):
        img = f"drama_pick_{key}_1209.png"
        shutil.copy(f"{STILL}/{key}.png", f"{INP}/{img}")
    assert os.path.exists(f"{INP}/{img}"), img
    j = {"id": jid, "kind": "i2v", "card": "5717", "image": img, "seed": seed, "prompt": PRE + p + END, "width": 1280, "height": 720, "length": 81,
         "weight": w, "note": "12-09 修正：門面劇照／手肘／板子與表情"}
    if hq:
        j.update(hq=True, negative=neg + NEG)
    f = f"{Q}/fix1209_{n}_{jid}.json"
    assert not os.path.exists(f) and not os.path.exists(f"{Q}/done/{os.path.basename(f)}"), f
    json.dump(j, open(f, "w"), ensure_ascii=False, indent=1)
    print(os.path.basename(f), img, "hq" if hq else "4步", seed)
