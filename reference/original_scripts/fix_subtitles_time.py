import os
import subprocess
import sys
from pathlib import Path


def find_mp4():
    mp4_files = list(Path(".").glob("*.mp4"))

    if not mp4_files:
        print("❌ Aucun fichier MP4 trouvé.")
        sys.exit(1)

    if len(mp4_files) > 1:
        print("❌ Plusieurs MP4 trouvés :")
        for f in mp4_files:
            print(f" - {f.name}")
        sys.exit(1)

    return mp4_files[0]


def main():
    mp4_file = find_mp4()

    print(f"🎬 Fichier trouvé : {mp4_file.name}")
    print("")

    offset = input(
        "⏱️ Décalage sous-titres (ex: -1.5 = avance, 1.5 = retard) : "
    ).strip()

    try:
        float(offset)
    except ValueError:
        print("❌ Valeur invalide.")
        sys.exit(1)

    temp_file = mp4_file.with_name(
        mp4_file.stem + "_shifted.mp4"
    )

    cmd = [
        "ffmpeg",
        "-i",
        str(mp4_file),
        "-itsoffset",
        offset,
        "-i",
        str(mp4_file),
        "-map",
        "0:v",
        "-map",
        "0:a?",
        "-map",
        "1:s",
        "-c:v",
        "copy",
        "-c:a",
        "copy",
        "-c:s",
        "mov_text",
        "-y",
        str(temp_file),
    ]

    print("")
    print("🚀 Traitement en cours...")
    print("")

    result = subprocess.run(cmd)

    if result.returncode != 0:
        print("❌ Erreur FFmpeg.")
        sys.exit(1)

    # remplace le fichier original
    os.replace(temp_file, mp4_file)

    print("")
    print("✅ Sous-titres décalés avec succès.")
    print(f"📁 Fichier remplacé : {mp4_file.name}")


if __name__ == "__main__":
    main()