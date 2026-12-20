import subprocess
from pathlib import Path

from app.config import get_ffmpeg_path, get_ffprobe_path


# длительность через ffprobe; если недоступен - пробуем opencv
def get_video_duration(video_path: Path) -> float:
    ffprobe = get_ffprobe_path()
    if ffprobe:
        try:
            proc = subprocess.run(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(video_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                value = float(proc.stdout.strip())
                if value > 0:
                    return round(value, 2)
        except Exception:
            pass

    try:
        import cv2

        cap = cv2.VideoCapture(str(video_path))
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
            frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
            cap.release()
            if fps > 0 and frames > 0:
                return round(frames / fps, 2)
    except Exception:
        pass

    return 0.0


# JPEG-превью через ffmpeg (с несколькими попытками seek), резерв - opencv
def generate_thumbnail(video_path: Path, thumb_path: Path, seek_seconds: float = 1.2) -> bool:
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_path()
    if ffmpeg:
        for ss in (seek_seconds, 0.2, 0.0):
            try:
                proc = subprocess.run(
                    [
                        ffmpeg,
                        "-y",
                        "-ss",
                        f"{ss:.2f}",
                        "-i",
                        str(video_path),
                        "-frames:v",
                        "1",
                        "-vf",
                        "scale=640:360:force_original_aspect_ratio=increase,crop=640:360",
                        "-q:v",
                        "3",
                        str(thumb_path),
                    ],
                    capture_output=True,
                    timeout=20,
                )
                if proc.returncode == 0 and thumb_path.exists() and thumb_path.stat().st_size > 0:
                    return True
            except Exception:
                continue

    try:
        import cv2

        cap = cv2.VideoCapture(str(video_path))
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_POS_MSEC, seek_seconds * 1000)
            ok, frame = cap.read()
            if not ok:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                resized = cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA)
                cv2.imwrite(str(thumb_path), resized, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
                return thumb_path.exists() and thumb_path.stat().st_size > 0
    except Exception:
        pass

    return False


# общий вызов ffmpeg с проверкой кода возврата
def _run_ffmpeg(args: list[str], timeout: int = 60) -> None:
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg не найден в системе.")
    proc = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Ошибка ffmpeg: {proc.stderr.strip() or proc.stdout.strip()}")


# генерация короткого демо MP4 (H.264 + AAC) для первого запуска
def generate_sample_video(output_path: Path, style: str, duration: int = 6) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    common_out = [
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "96k",
        "-ar", "44100",
        "-shortest",
        str(output_path),
    ]

    if style == "neon_city":
        _run_ffmpeg([
            "-f", "lavfi",
            "-i", f"gradients=s=960x540:r=24:d={duration}:c0=#312E81:c1=#6366F1:c2=#FF4757:c3=#06B6D4:speed=0.09:type=linear",
            "-f", "lavfi",
            "-i", f"aevalsrc=0.045*sin(2*PI*220*t)+0.03*sin(2*PI*330*t):s=44100:d={duration}",
            "-filter_complex",
            "[0:v]drawgrid=w=80:h=80:t=2:c=white@0.14,hue=h=20*sin(t*0.8),eq=saturation=1.25:contrast=1.08[bg];"
            "[1:a]volume=9,showwaves=s=960x180:mode=line:rate=24:colors=white@0.65,format=rgba[w];"
            "[bg][w]overlay=0:H-h-40,vignette=PI/6[v]",
            "-map", "[v]",
            "-map", "1:a",
            "-af", f"afade=t=in:ss=0:d=0.6,afade=t=out:st={duration - 0.8}:d=0.8",
            *common_out,
        ])
    elif style == "sound_waves":
        _run_ffmpeg([
            "-f", "lavfi",
            "-i", f"gradients=s=960x540:r=24:d={duration}:c0=#082F49:c1=#0E7490:c2=#065F46:c3=#1E1B4B:speed=0.06:type=radial",
            "-f", "lavfi",
            "-i", f"aevalsrc=0.08*sin(2*PI*(196+42*sin(2*PI*0.7*t))*t)+0.06*sin(2*PI*392*t)+0.04*sin(2*PI*588*t):s=44100:d={duration}",
            "-filter_complex",
            "[0:v]drawgrid=w=60:h=60:t=1:c=#67E8F9@0.16[bg];"
            "[1:a]volume=7,showwaves=s=960x380:mode=cline:rate=24:colors=#22D3EE|#34D399,format=rgba[sw];"
            "[bg][sw]overlay=0:(H-h)/2,eq=saturation=1.2[v]",
            "-map", "[v]",
            "-map", "1:a",
            "-af", f"afade=t=in:ss=0:d=0.5,afade=t=out:st={duration - 0.8}:d=0.8",
            *common_out,
        ])
    elif style == "shadow_thriller":
        _run_ffmpeg([
            "-f", "lavfi",
            "-i", f"gradients=s=960x540:r=24:d={duration}:c0=#1F0A14:c1=#9F1239:c2=#DC2626:c3=#F59E0B:speed=0.08:type=circular",
            "-f", "lavfi",
            "-i", f"aevalsrc=0.06*sin(2*PI*73.4*t)+0.05*sin(2*PI*146.8*t)*(0.6+0.4*sin(2*PI*0.8*t)):s=44100:d={duration}",
            "-filter_complex",
            "[0:v]eq=contrast=1.18:brightness=0.04:saturation=1.2,vignette=PI/5[bg];"
            "[1:a]volume=8,showwaves=s=960x220:mode=p2p:rate=24:colors=#FCA5A5|#FBBF24,format=rgba[sw];"
            "[bg][sw]overlay=0:(H-h)/2[v]",
            "-map", "[v]",
            "-map", "1:a",
            "-af", f"afade=t=in:ss=0:d=0.7,afade=t=out:st={duration - 0.9}:d=0.9",
            *common_out,
        ])
    elif style == "concert_archive":
        _run_ffmpeg([
            "-f", "lavfi",
            "-i", f"gradients=s=960x540:r=24:d={duration}:c0=#4C1D95:c1=#C026D3:c2=#F59E0B:c3=#1E1B4B:speed=0.10:type=spiral",
            "-f", "lavfi",
            "-i", f"aevalsrc=0.07*sin(2*PI*261.6*t)+0.06*sin(2*PI*329.6*t)*(0.5+0.5*sin(2*PI*2*t))+0.05*sin(2*PI*392*t):s=44100:d={duration}",
            "-filter_complex",
            "[0:v]eq=saturation=1.25:contrast=1.08[bg];"
            "[1:a]volume=7,showwaves=s=960x320:mode=cline:rate=24:colors=#FDE047|#F472B6,format=rgba[sw];"
            "[bg][sw]overlay=0:H-h-30,vignette=PI/6[v]",
            "-map", "[v]",
            "-map", "1:a",
            "-af", f"afade=t=in:ss=0:d=0.4,afade=t=out:st={duration - 0.8}:d=0.8",
            *common_out,
        ])
    else:
        _run_ffmpeg([
            "-f", "lavfi",
            "-i", f"testsrc2=size=960x540:rate=24:duration={duration}",
            "-f", "lavfi",
            "-i", f"aevalsrc=0.04*sin(2*PI*440*t):s=44100:d={duration}",
            *common_out,
        ])
