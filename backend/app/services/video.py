import os
import math
import time
import requests
from requests.exceptions import RequestException
from datetime import datetime
from .. import config
from ..models import Recipe
try:
    import imageio_ffmpeg
    os.environ.setdefault("IMAGEIO_FFMPEG_EXE", imageio_ffmpeg.get_ffmpeg_exe())
    os.environ.setdefault("FFMPEG_BINARY", os.environ["IMAGEIO_FFMPEG_EXE"])
    print("ffmpeg set", os.environ["IMAGEIO_FFMPEG_EXE"])
except Exception:
    pass

def _resize(clip, size):
    try:
        return clip.resized(size)
    except Exception:
        return clip.resize(size)

def _with_duration(clip, duration: float):
    try:
        return clip.with_duration(duration)
    except Exception:
        try:
            return clip.set_duration(duration)
        except Exception:
            return clip

def _attach_audio(clip, audio):
    if not audio:
        return clip
    try:
        return clip.with_audio(audio)
    except Exception:
        try:
            return clip.set_audio(audio)
        except Exception:
            return clip

def _fade_in_out(clip, dur: float = 0.3):
    try:
        from moviepy import vfx
        return clip.with_effects([vfx.FadeIn(dur), vfx.FadeOut(dur)])
    except Exception:
        from moviepy.editor import vfx as vfx_ed
        try:
            return clip.fx(vfx_ed.fadein, dur).fx(vfx_ed.fadeout, dur)
        except Exception:
            return clip

def _ensure_dir(path: str):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)

def _download_cover(prompt: str) -> str:
    import urllib.parse
    from PIL import Image, ImageDraw, ImageFont
    _ensure_dir(os.path.join(config.DATA_DIR, "images"))
    p = os.path.join(config.DATA_DIR, "images", f"cover_{datetime.utcnow().timestamp()}.jpg")
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt, safe="")
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            with open(p, "wb") as f:
                f.write(r.content)
            return p
    except RequestException:
        pass
    try:
        r = requests.get("https://picsum.photos/1280/720", timeout=15)
        with open(p, "wb") as f:
            f.write(r.content)
        return p
    except RequestException:
        pass
    img = Image.new("RGB", (1280, 720), (20, 20, 24))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 48)
    except Exception:
        font = ImageFont.load_default()
    d.text((40, 40), prompt, font=font, fill=(240, 240, 240))
    img.save(p, "JPEG")
    return p

def _download_step_image(step_text: str, title: str | None = None, action: str | None = None, tools: list[str] | None = None, temperature_c: int | None = None) -> str:
    import urllib.parse
    from PIL import Image, ImageDraw, ImageFont
    prompt_parts = [
        "high quality cooking photo",
        f"step: {step_text}",
    ]
    if title:
        prompt_parts.append(f"dish: {title}")
    if action:
        prompt_parts.append(f"action: {action}")
    if tools:
        prompt_parts.append("tools: " + ", ".join([str(t) for t in tools]))
    if temperature_c is not None:
        f_val = round(temperature_c * 9/5 + 32)
        prompt_parts.append(f"temperature: {temperature_c}C/{f_val}F")
    prompt_parts.append("studio lighting, realistic kitchen, shallow depth of field, detailed")
    prompt = ", ".join(prompt_parts)
    _ensure_dir(os.path.join(config.DATA_DIR, "images"))
    p = os.path.join(config.DATA_DIR, "images", f"step_{datetime.utcnow().timestamp()}.jpg")
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt, safe="")
    headers = {"User-Agent": "Mozilla/5.0"}
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=30)
            ct = r.headers.get("Content-Type", "")
            if r.status_code == 200 and ct.startswith("image"):
                with open(p, "wb") as f:
                    f.write(r.content)
                return p
        except RequestException:
            pass
        time.sleep(0.8 * (attempt + 1))
    tags = ["cooking", "kitchen"]
    if action:
        tags.append(str(action))
    if title:
        tags.append(str(title))
    if tools:
        tags.extend([str(t) for t in tools])
    tag_str = ",".join(tags)
    alt = "https://loremflickr.com/1280/720/" + urllib.parse.quote(tag_str, safe="")
    try:
        r = requests.get(alt, headers=headers, timeout=15)
        if r.status_code == 200 and r.headers.get("Content-Type", "").startswith("image"):
            with open(p, "wb") as f:
                f.write(r.content)
            return p
    except RequestException:
        pass
    # Local fallback: render the step text onto an image to ensure it matches the situation
    img = Image.new("RGB", (1280, 720), (22, 24, 28))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 38)
    except Exception:
        font = ImageFont.load_default()
    # Wrap text
    lines = []
    words = step_text.split()
    line = ""
    for w in words:
        test = (line + " " + w).strip()
        if d.textlength(test, font=font) > 1200:
            lines.append(line)
            line = w
        else:
            line = test
    if line:
        lines.append(line)
    y = 40
    for ln in lines:
        d.text((30, y), ln, font=font, fill=(240, 240, 240))
        y += font.size + 12
    img.save(p, "JPEG")
    return p

def _tts_narration(text: str) -> str | None:
    try:
        import shutil
        import subprocess
        voice = getattr(config, "EDGE_TTS_VOICE", None) or os.getenv("EDGE_TTS_VOICE") or "en-US-AriaNeural"
        _ensure_dir(os.path.join(config.DATA_DIR, "audio"))
        path = os.path.join(config.DATA_DIR, "audio", f"narr_{datetime.utcnow().timestamp()}.mp3")
        exe = shutil.which("edge-tts")
        if exe:
            subprocess.run([exe, "--voice", voice, "--text", text, "--write-media", path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.exists(path) and os.path.getsize(path) > 0:
                return path
    except Exception:
        pass
    try:
        import asyncio
        import threading
        import edge_tts
        _ensure_dir(os.path.join(config.DATA_DIR, "audio"))
        path = os.path.join(config.DATA_DIR, "audio", f"narr_{datetime.utcnow().timestamp()}.mp3")
        voice = getattr(config, "EDGE_TTS_VOICE", None) or os.getenv("EDGE_TTS_VOICE") or "en-US-AriaNeural"
        async def _run():
            communicate = edge_tts.Communicate(text, voice=voice)
            await communicate.save(path)
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                th = threading.Thread(target=lambda: asyncio.run(_run()), daemon=True)
                th.start()
                th.join()
            else:
                asyncio.run(_run())
        except Exception:
            asyncio.run(_run())
        return path
    except Exception:
        try:
            from TTS.api import TTS
            _ensure_dir(os.path.join(config.DATA_DIR, "audio"))
            path = os.path.join(config.DATA_DIR, "audio", f"narr_{datetime.utcnow().timestamp()}.wav")
            TTS(model_name=config.COQUI_TTS_MODEL).tts_to_file(text=text, file_path=path)
            return path
        except Exception:
            pass
    try:
        import shutil
        import subprocess
        _ensure_dir(os.path.join(config.DATA_DIR, "audio"))
        path = os.path.join(config.DATA_DIR, "audio", f"narr_{datetime.utcnow().timestamp()}.wav")
        ps_text = text.replace("'", "''")
        cmd = [
            shutil.which("powershell") or "powershell",
            "-NoProfile",
            "-Command",
            f"Add-Type -AssemblyName System.Speech; $s= New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile('{path}'); $s.Speak('{ps_text}'); $s.Dispose();"
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            return path
    except Exception:
        return None

def _ken_burns(clip, duration: float):
    base = _resize(clip, (config.VIDEO_WIDTH, config.VIDEO_HEIGHT))
    try:
        return base.resized(lambda t: 1.0 + 0.05 * (t / duration)).with_duration(duration)
    except Exception:
        return _with_duration(base, duration)

def _caption_clip(text: str, width: int):
    from PIL import Image, ImageDraw, ImageFont
    padding = 20
    bg = (0, 0, 0, 160)
    # Try a common font; fallback to default
    try:
        font = ImageFont.truetype("arial.ttf", 42)
    except Exception:
        font = ImageFont.load_default()
    lines = []
    words = text.split()
    draw = ImageDraw.Draw(Image.new("RGBA", (width, 10)))
    line = ""
    for w in words:
        test = (line + " " + w).strip()
        if draw.textlength(test, font=font) > width - 2 * padding:
            lines.append(line)
            line = w
        else:
            line = test
    if line:
        lines.append(line)
    line_height = (font.size + 10)
    height = padding * 2 + line_height * len(lines)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, height], fill=bg)
    y = padding
    for ln in lines:
        draw.text((padding, y), ln, font=font, fill=(255, 255, 255, 255))
        y += line_height
    import numpy as np
    arr = np.array(img.convert("RGB"))
    from moviepy import ImageClip
    return ImageClip(arr)

def render_video(recipe: Recipe) -> str:
    from moviepy import ImageClip, AudioFileClip
    _ensure_dir(os.path.join(config.DATA_DIR, "videos"))
    cover_path = _download_cover(recipe.title)
    base = _resize(ImageClip(cover_path), (config.VIDEO_WIDTH, config.VIDEO_HEIGHT))
    narr_text = " ".join([s.text for s in recipe.steps])
    audio_path = _tts_narration(narr_text)
    print("audio_path", audio_path)
    duration = 30.0
    if audio_path and os.path.exists(audio_path):
        try:
            audio = AudioFileClip(audio_path)
            duration = max(15.0, audio.duration)
        except Exception:
            audio = None
    else:
        audio = None
    kb = _ken_burns(_with_duration(base, duration), duration)
    kb = _attach_audio(kb, audio)
    out_path = os.path.join(config.DATA_DIR, "videos", f"{datetime.utcnow().timestamp()}_{recipe.title.replace(' ', '_')}.mp4")
    kb.write_videofile(out_path, fps=config.VIDEO_FPS, codec="libx264", audio_codec="libmp3lame")
    return out_path

def render_storyboard_video(recipe: Recipe) -> str:
    from moviepy import ImageClip, AudioFileClip, CompositeVideoClip, concatenate_videoclips, vfx
    _ensure_dir(os.path.join(config.DATA_DIR, "videos"))
    width, height = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    segments = []
    for step in recipe.steps:
        img_path = _download_step_image(step.text, title=recipe.title, action=step.action, tools=step.tools or None, temperature_c=step.temperature_c)
        base = _resize(ImageClip(img_path), (width, height))
        # Narration per step
        audio_path = _tts_narration(step.text)
        print("step audio_path", audio_path)
        audio = None
        duration = 3.0
        if audio_path and os.path.exists(audio_path):
            try:
                audio = AudioFileClip(audio_path)
                duration = max(2.5, audio.duration + 0.5)
            except Exception:
                audio = None
        # Caption overlay
        caption = _caption_clip(step.text, width)
        caption = _with_duration(caption, duration)
        caption = caption.with_position(("center", height - caption.h - 24))
        scene = CompositeVideoClip([_ken_burns(_with_duration(base, duration), duration), caption])
        scene = _attach_audio(scene, audio)
        scene = _fade_in_out(scene, 0.3)
        segments.append(scene)
    video = concatenate_videoclips(segments, method="compose")
    out_path = os.path.join(config.DATA_DIR, "videos", f"{datetime.utcnow().timestamp()}_{recipe.title.replace(' ', '_')}_storyboard.mp4")
    video.write_videofile(out_path, fps=config.VIDEO_FPS, codec="libx264", audio_codec="libmp3lame")
    return out_path
