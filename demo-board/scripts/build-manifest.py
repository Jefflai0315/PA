import json
import os
from datetime import datetime


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "data.json")


def rel(p: str) -> str:
    return "./" + os.path.relpath(p, ROOT).replace("\\", "/")


def list_files(folder: str, exts: set[str]) -> list[str]:
    if not os.path.isdir(folder):
        return []
    out: list[str] = []
    for name in os.listdir(folder):
        p = os.path.join(folder, name)
        if not os.path.isfile(p):
            continue
        _, ext = os.path.splitext(name.lower())
        if ext in exts:
            out.append(p)
    out.sort()
    return out


def name_no_ext(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def build():
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    sections = []

    # A: image enhancement pairs
    a_before = os.path.join(ASSETS, "A", "before")
    a_after = os.path.join(ASSETS, "A", "after")
    img_exts = {".png", ".jpg", ".jpeg", ".webp"}

    before_files = {name_no_ext(p): p for p in list_files(a_before, img_exts)}
    after_files = {name_no_ext(p): p for p in list_files(a_after, img_exts)}
    keys = sorted(set(before_files.keys()) | set(after_files.keys()))

    a_cards = []
    for k in keys:
        media = []
        if k in before_files:
            media.append({"type": "image", "src": rel(before_files[k]), "caption": "Before"})
        if k in after_files:
            media.append({"type": "image", "src": rel(after_files[k]), "caption": "After"})
        a_cards.append(
            {
                "title": f"{k}",
                "tags": ["before/after", "context"],
                "status": "done" if len(media) >= 2 else "pending",
                "prompt": "",
                "notes": "",
                "media": media,
            }
        )

    sections.append(
        {
            "key": "A",
            "title": "Image → Image (enhance with full context)",
            "description": "Enhanced avatars with background/mood/style. Pairs images from assets/A/before and assets/A/after by filename.",
            "cards": a_cards,
        }
    )

    # B: simple image->video clips (any mp4/webm in assets/B)
    vid_exts = {".mp4", ".webm"}
    b_folder = os.path.join(ASSETS, "B")
    b_cards = []
    for p in list_files(b_folder, vid_exts):
        b_cards.append(
            {
                "title": name_no_ext(p),
                "tags": ["5s", "simple action"],
                "status": "done",
                "prompt": "",
                "notes": "",
                "media": [{"type": "video", "src": rel(p), "caption": os.path.basename(p)}],
            }
        )
    sections.append(
        {
            "key": "B",
            "title": "Image → Video (simple 5s action)",
            "description": "Clips discovered in assets/B.",
            "cards": b_cards,
        }
    )

    # C: reference dance vs result
    c_ref = os.path.join(ASSETS, "C", "reference")
    c_out = os.path.join(ASSETS, "C", "result")
    ref_files = {name_no_ext(p): p for p in list_files(c_ref, vid_exts)}
    out_files = {name_no_ext(p): p for p in list_files(c_out, vid_exts)}
    c_keys = sorted(set(ref_files.keys()) | set(out_files.keys()))
    c_cards = []
    for k in c_keys:
        media = []
        if k in ref_files:
            media.append({"type": "video", "src": rel(ref_files[k]), "caption": "Reference"})
        if k in out_files:
            media.append({"type": "video", "src": rel(out_files[k]), "caption": "Result"})
        c_cards.append(
            {
                "title": k,
                "tags": ["reference", "dance"],
                "status": "done" if len(media) >= 2 else "pending",
                "prompt": "",
                "notes": "",
                "media": media,
            }
        )
    sections.append(
        {
            "key": "C",
            "title": "Funny mode (Image → Video + reference dance)",
            "description": "Pairs videos from assets/C/reference and assets/C/result by filename.",
            "cards": c_cards,
        }
    )

    # D: story final
    d_folder = os.path.join(ASSETS, "D")
    d_cards = []
    for p in list_files(d_folder, vid_exts):
        d_cards.append(
            {
                "title": name_no_ext(p),
                "tags": ["story", "continuity"],
                "status": "done",
                "prompt": "",
                "notes": "",
                "media": [{"type": "video", "src": rel(p), "caption": os.path.basename(p)}],
            }
        )
    sections.append(
        {
            "key": "D",
            "title": "30s story (stitching clips + context engineering)",
            "description": "Final story videos discovered in assets/D.",
            "cards": d_cards,
        }
    )

    # E: mining highlights
    e_folder = os.path.join(ASSETS, "E")
    e_cards = []
    for p in list_files(e_folder, vid_exts | img_exts):
        mtype = "video" if os.path.splitext(p)[1].lower() in vid_exts else "image"
        e_cards.append(
            {
                "title": name_no_ext(p),
                "tags": ["crop", "reuse", "mining"],
                "status": "done",
                "prompt": "",
                "notes": "",
                "media": [{"type": mtype, "src": rel(p), "caption": os.path.basename(p)}],
            }
        )
    sections.append(
        {
            "key": "E",
            "title": "Mining (take the best moments)",
            "description": "Highlights discovered in assets/E.",
            "cards": e_cards,
        }
    )

    # F/G are text-heavy; keep template cards so the board always has these sections.
    sections.append(
        {
            "key": "F",
            "title": "Bonus info (tools + prompting learning path)",
            "description": "Keep these as a few clean, readable cards.",
            "cards": [
                {
                    "title": "Good vs bad prompt",
                    "tags": ["education"],
                    "status": "pending",
                    "prompt": "Bad: make it nice\nGood: subject + scene + mood + style + camera + do/don't",
                    "notes": "Add your preferred resources + your own tool stack notes.",
                    "media": [],
                }
            ],
        }
    )
    sections.append(
        {
            "key": "G",
            "title": "Takeaway (what they should do next)",
            "description": "End with a short checklist people can reuse.",
            "cards": [
                {
                    "title": "5-step checklist",
                    "tags": ["takeaway"],
                    "status": "pending",
                    "prompt": "1) Identity\n2) Scene + mood\n3) Style + camera\n4) Do/don't\n5) Iterate one variable at a time",
                    "notes": "",
                    "media": [],
                }
            ],
        }
    )

    data = {
        "meta": {
            "title": "PAHQ networking session",
            "updated": now,
        },
        "sections": sections,
    }

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()

