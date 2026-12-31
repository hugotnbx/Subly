import os
import re
import sys


def extract_info(filename):
    name = os.path.splitext(filename)[0]

    # support S1E1, S1 E1, etc.
    match = re.search(r"[Ss](\d+)\s*[Ee](\d+)", name)

    # fallback 1x01
    if not match:
        match = re.search(r"(\d+)[xX](\d+)", name)

    if not match:
        return None

    season = int(match.group(1))
    episode = int(match.group(2))

    return season, episode


def detect_language(filename):
    name = filename.lower()

    if re.search(r"\b(fr|fre|french)\b", name):
        return "fr"

    if re.search(r"\b(en|eng|english)\b", name):
        return "en"

    return None


def rename_files(folder, series_name):
    files = os.listdir(folder)

    # grouper les SRT par épisode
    srt_groups = {}

    for file in files:
        if not file.endswith(".srt"):
            continue

        info = extract_info(file)

        if not info:
            continue

        season, episode = info
        key = f"{season}_{episode}"

        srt_groups.setdefault(key, []).append(file)

    # traitement des SRT
    for key, srt_list in srt_groups.items():

        lang_map = {"en": None, "fr": None}

        for file in srt_list:
            lang = detect_language(file)

            if lang:
                lang_map[lang] = file

        # CAS 1 : langues détectées
        if lang_map["en"] or lang_map["fr"]:
            mapping = []

            if lang_map["en"]:
                mapping.append((lang_map["en"], "en"))

            if lang_map["fr"]:
                mapping.append((lang_map["fr"], "fr"))

        # CAS 2 : fallback basé sur (1)
        else:
            mapping = []

            for file in srt_list:
                if "(1)" in file:
                    mapping.append((file, "fr"))
                else:
                    mapping.append((file, "en"))

        # rename
        for file, lang in mapping:
            path = os.path.join(folder, file)

            season, episode = extract_info(file)

            base_name = (
                f"{series_name} - S{season:02d}E{episode:02d}"
            )

            new_name = f"{base_name} {lang}.srt"
            new_path = os.path.join(folder, new_name)

            print(f"🔄 {file} → {new_name}")
            os.rename(path, new_path)

    # traitement vidéos (MP4 + MKV)
    for file in files:
        if not (file.endswith(".mp4") or file.endswith(".mkv")):
            continue

        path = os.path.join(folder, file)

        info = extract_info(file)

        if not info:
            print(f"⏭️ Skip: {file}")
            continue

        season, episode = info

        base_name = (
            f"{series_name} - S{season:02d}E{episode:02d}"
        )

        ext = os.path.splitext(file)[1].lower()

        # mkv → mp4
        if ext == ".mkv":
            new_name = base_name + ".mp4"
        else:
            new_name = base_name + ext

        new_path = os.path.join(folder, new_name)

        print(f"🔄 {file} → {new_name}")
        os.rename(path, new_path)


if __name__ == "__main__":

    if len(sys.argv) > 1:
        SERIES_NAME = " ".join(sys.argv[1:])
    else:
        SERIES_NAME = input(
            "📺 Enter series name + year: "
        ).strip()

    rename_files(os.getcwd(), SERIES_NAME)