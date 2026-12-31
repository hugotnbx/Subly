import os
import subprocess

def process_video(folder):
    for file in os.listdir(folder):
        if file.endswith(".mp4"):
            base_name = os.path.splitext(file)[0]

            video_path = os.path.join(folder, file)
            srt_en = os.path.join(folder, base_name + " en.srt")
            srt_fr = os.path.join(folder, base_name + " fr.srt")

            has_en = os.path.exists(srt_en)
            has_fr = os.path.exists(srt_fr)

            if not has_en and not has_fr:
                print(f"⏭️ Skipping (no subtitles): {file}")
                continue

            output_folder = os.path.join(folder, base_name)
            os.makedirs(output_folder, exist_ok=True)

            output_file = os.path.join(output_folder, file)

            cmd = ["ffmpeg", "-y"]

            # 🎬 input vidéo
            cmd += ["-i", video_path]

            # 📄 inputs sous-titres
            if has_en:
                cmd += ["-f", "srt", "-i", srt_en]
            if has_fr:
                cmd += ["-f", "srt", "-i", srt_fr]

            # 🔥 mapping propre
            cmd += [
                "-map", "0:v",
                "-map", "0:a?",
                "-map", "-0:a:m:language:hin"
            ]

            input_index = 1

            if has_en:
                cmd += ["-map", f"{input_index}:0"]
                input_index += 1

            if has_fr:
                cmd += ["-map", f"{input_index}:0"]

            # 🎥 codecs
            cmd += [
                "-c:v", "copy",
                "-c:a", "copy",
                "-c:s", "mov_text",
                "-map_chapters", "-1"
            ]

            # 🌍 metadata
            sub_index = 0
            if has_en:
                cmd += [
                    f"-metadata:s:s:{sub_index}", "language=eng",
                    f"-metadata:s:s:{sub_index}", "title=English"
                ]
                sub_index += 1

            if has_fr:
                cmd += [
                    f"-metadata:s:s:{sub_index}", "language=fre",
                    f"-metadata:s:s:{sub_index}", "title=Français"
                ]

            cmd.append(output_file)

            print("\n🧪 CMD:", " ".join(cmd))
            print(f"🎬 Processing: {file}")

            result = subprocess.run(cmd)

            if result.returncode == 0 and os.path.exists(output_file):
                print(f"🗑️ Suppression des fichiers source: {file}")

                os.remove(video_path)

                if has_en:
                    os.remove(srt_en)

                if has_fr:
                    os.remove(srt_fr)
            else:
                print(f"❌ Erreur, fichiers conservés: {file}")


if __name__ == "__main__":
    process_video(os.getcwd())