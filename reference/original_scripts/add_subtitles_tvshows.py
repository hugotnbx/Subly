import os
import re
import subprocess


def extract_episode_id(name):
    match = re.search(r"S(\d+)\s*E(\d+)", name, re.IGNORECASE)
    if not match:
        return None
    return f"S{int(match.group(1)):02d}E{int(match.group(2)):02d}"


def normalize_name(name):
    episode_id = extract_episode_id(name)
    if not episode_id:
        return name

    title = re.split(r"S\d+\s*E\d+", name, flags=re.IGNORECASE)[0]
    title = re.sub(r"[\s\-_.]+$", "", title.strip())

    return f"{title} - {episode_id}"


def detect_language(filename):
    name = filename.lower()

    if re.search(r"\b(fr|fre|french)\b", name):
        return "fr"
    if re.search(r"\b(en|eng|english)\b", name):
        return "en"

    return None


def process_videos(folder):
    files = os.listdir(folder)

    srt_map = {}

    # 🔎 index sous-titres
    for f in files:
        if f.endswith(".srt"):
            ep_id = extract_episode_id(f)
            if not ep_id:
                continue

            lang = detect_language(f)
            if not lang:
                continue

            if ep_id not in srt_map:
                srt_map[ep_id] = {}

            srt_map[ep_id][lang] = f

    # 🎬 traitement
    for file in files:
        if not file.endswith(".mp4"):
            continue

        ep_id = extract_episode_id(file)
        if not ep_id:
            continue

        subs = srt_map.get(ep_id, {})
        srt_en = subs.get("en")
        srt_fr = subs.get("fr")

        if not srt_en and not srt_fr:
            print(f"⏭️ No subs: {file}")
            continue

        video_path = os.path.join(folder, file)
        normalized_base = normalize_name(os.path.splitext(file)[0])
        temp_output = os.path.join(folder, normalized_base + ".temp.mp4")

        cmd = ["ffmpeg", "-y"]

        # 🎥 input vidéo
        cmd += ["-i", video_path]

        # 📄 inputs sous-titres (IMPORTANT)
        if srt_en:
            cmd += ["-f", "srt", "-i", os.path.join(folder, srt_en)]
        if srt_fr:
            cmd += ["-f", "srt", "-i", os.path.join(folder, srt_fr)]

        # 🔥 mapping explicite
        cmd += [
            "-map", "0:v",
            "-map", "0:a?",
            "-map", "-0:a:m:language:hin"
        ]

        input_index = 1

        if srt_en:
            cmd += ["-map", f"{input_index}:0"]
            input_index += 1

        if srt_fr:
            cmd += ["-map", f"{input_index}:0"]

        # 🎯 codecs
        cmd += [
            "-c:v", "copy",
            "-c:a", "copy",
            "-c:s", "mov_text"
        ]

        # 🌍 metadata
        sub_index = 0

        if srt_en:
            cmd += [
                f"-metadata:s:s:{sub_index}", "language=eng",
                f"-metadata:s:s:{sub_index}", "title=English"
            ]
            sub_index += 1

        if srt_fr:
            cmd += [
                f"-metadata:s:s:{sub_index}", "language=fre",
                f"-metadata:s:s:{sub_index}", "title=Français"
            ]

        cmd.append(temp_output)

        print("\n🧪 CMD:", " ".join(cmd))  # 🔥 DEBUG
        print(f"🎬 Processing: {file}")

        result = subprocess.run(cmd)

        if result.returncode == 0 and os.path.exists(temp_output):
            new_video_path = os.path.join(folder, normalized_base + ".mp4")

            os.remove(video_path)
            os.rename(temp_output, new_video_path)

            print("🗑️ Cleaning subs")

            if srt_en:
                os.remove(os.path.join(folder, srt_en))
            if srt_fr:
                os.remove(os.path.join(folder, srt_fr))

            print(f"✅ Done: {new_video_path}")
        else:
            print(f"❌ Error: {file}")


if __name__ == "__main__":
    process_videos(os.getcwd())