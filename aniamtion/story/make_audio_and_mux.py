"""
Synthesizes a warm golden-hour Indian village ambient soundscape (bansuri pentatonic melody,
gentle breeze, distant birds, and water-pouring trickle synced to frames 266-342), creates a
clean Hindi Devanagari ASS subtitle file (Nirmala UI), and muxes everything with the rendered
3D Blender video into output/final.mp4.
"""

import math
import os
import random
import struct
import subprocess
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_DIR = os.path.dirname(SCRIPT_DIR)

VIDEO_IN = os.path.join(WORKSPACE_DIR, "output", "final_video_only.mp4")
AUDIO_WAV = os.path.join(SCRIPT_DIR, "village_audio.wav")
SUBS_ASS = os.path.join(SCRIPT_DIR, "hindi_subtitles.ass")
FINAL_OUT = os.path.join(WORKSPACE_DIR, "output", "final.mp4")

SAMPLE_RATE = 44100
DURATION = 20.0


def synthesize_audio(out_wav):
    rng = random.Random(2026)
    n_samples = int(SAMPLE_RATE * DURATION)
    left = [0.0] * n_samples
    right = [0.0] * n_samples

    # 1. Gentle warm tanpura-style fifth drone (C3 + G3)
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        fade = min(1.0, t / 1.5) * min(1.0, (DURATION - t) / 1.8)
        drone = (
            0.032 * math.sin(2 * math.pi * 130.81 * t)
            + 0.022 * math.sin(2 * math.pi * 196.00 * t + 0.4)
            + 0.012 * math.sin(2 * math.pi * 261.63 * t + 0.9)
        ) * fade * (0.88 + 0.12 * math.sin(2 * math.pi * 0.25 * t))
        left[i] += drone
        right[i] += drone * 0.96

    # 2. Gentle golden-hour village breeze (smoothed noise)
    lp_l = 0.0
    lp_r = 0.0
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        env = 0.028 * (0.65 + 0.35 * math.sin(2 * math.pi * 0.17 * t))
        lp_l = 0.985 * lp_l + 0.015 * rng.uniform(-1.0, 1.0)
        lp_r = 0.985 * lp_r + 0.015 * rng.uniform(-1.0, 1.0)
        left[i] += lp_l * env
        right[i] += lp_r * env

    # 3. Delicate Bansuri flute melody in Raga Bhupali (C5, D5, E5, G5, A5, C6)
    notes = [
        (0.8, 1.6, 523.25),  # Sa
        (2.5, 1.2, 587.33),  # Re
        (3.8, 1.8, 659.25),  # Ga
        (5.8, 1.1, 783.99),  # Pa
        (7.1, 1.7, 659.25),  # Ga
        (9.2, 1.4, 587.33),  # Re
        (10.8, 1.6, 523.25), # Sa (gentle hold as water starts)
        (12.6, 1.4, 659.25), # Ga
        (14.2, 1.6, 783.99), # Pa
        (16.0, 1.3, 880.00), # Dha
        (17.4, 2.1, 1046.50),# High Sa (happy resolution!)
    ]
    for start, dur, freq in notes:
        s0 = int(start * SAMPLE_RATE)
        s1 = min(n_samples, int((start + dur) * SAMPLE_RATE))
        for i in range(s0, s1):
            lt = (i - s0) / SAMPLE_RATE
            p = lt / dur
            atk = min(1.0, lt / 0.18)
            rel = min(1.0, (dur - lt) / 0.35)
            vib = 1.0 + 0.0045 * math.sin(2 * math.pi * 5.2 * lt) * min(1.0, lt / 0.4)
            env = 0.095 * atk * rel
            tone = math.sin(2 * math.pi * freq * vib * lt) + 0.16 * math.sin(2 * math.pi * freq * 2 * vib * lt)
            breath = 0.014 * rng.uniform(-1.0, 1.0) * env
            pan = 0.5 + 0.18 * math.sin(start * 0.7)
            left[i] += (tone * env + breath) * (1.0 - pan * 0.4)
            right[i] += (tone * env + breath) * (0.6 + pan * 0.4)

    # 4. Distant village bird chirps in establishing & ending shots
    chirp_times = [1.4, 2.1, 4.7, 15.6, 16.4, 18.2]
    for ct in chirp_times:
        s0 = int(ct * SAMPLE_RATE)
        cdur = 0.18
        s1 = min(n_samples, int((ct + cdur) * SAMPLE_RATE))
        for i in range(s0, s1):
            lt = (i - s0) / SAMPLE_RATE
            p = lt / cdur
            f = 2400.0 + 1100.0 * math.sin(math.pi * p)
            env = 0.025 * math.sin(math.pi * p) ** 1.4
            val = math.sin(2 * math.pi * f * lt) * env
            if ct % 2.0 < 1.0:
                left[i] += val * 0.8
                right[i] += val * 0.4
            else:
                left[i] += val * 0.4
                right[i] += val * 0.8

    # 5. Sparkling water pouring trickle synced to frames 266–342 (~11.08s – 14.25s)
    w0 = int((266 / 24.0) * SAMPLE_RATE)
    w1 = int((342 / 24.0) * SAMPLE_RATE)
    bp = 0.0
    prev = 0.0
    for i in range(w0, min(n_samples, w1)):
        lt = (i - w0) / SAMPLE_RATE
        wdur = (w1 - w0) / SAMPLE_RATE
        env = min(1.0, lt / 0.25) * min(1.0, (wdur - lt) / 0.30)
        x = rng.uniform(-1.0, 1.0)
        bp = 0.65 * bp + 0.35 * (x - prev)
        prev = x
        bubble = 0.45 + 0.55 * abs(math.sin(2 * math.pi * (8.0 + 5.0 * math.sin(lt * 3.1)) * lt))
        val = bp * env * bubble * 0.18
        left[i] += val * 0.92
        right[i] += val * 1.0

    # Write 16-bit stereo WAV with gentle limiter
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for l_val, r_val in zip(left, right):
            l_clamped = max(-0.98, min(0.98, l_val))
            r_clamped = max(-0.98, min(0.98, r_val))
            frames += struct.pack("<hh", int(l_clamped * 32767), int(r_clamped * 32767))
        wf.writeframes(bytes(frames))
    print("AUDIO_DONE", out_wav)


def write_ass_subtitles(out_ass):
    content = """[Script Info]
Title: Raju aur Pyaasa Pilla
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Nirmala UI,54,&H00C8F0FF,&H00FFFFFF,&H001A1410,&H80000000,1,0,0,0,100,100,0,0,1,3.5,2,8,40,40,46,1
Style: SubTitle,Nirmala UI,28,&H00F2E4CC,&H00FFFFFF,&H001A1410,&H80000000,0,0,0,0,100,100,0,0,1,2.2,1.5,8,40,40,110,1
Style: Dialogue,Nirmala UI,32,&H00FFFFFF,&H00FFFFFF,&H0014100E,&HA8000000,1,0,0,0,100,100,0,0,3,2.5,0,2,60,60,38,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.30,0:00:04.20,Title,,0,0,0,,{\\fad(450,550)}राजू और प्यासा पिल्ला
Dialogue: 0,0:00:00.50,0:00:04.20,SubTitle,,0,0,0,,{\\fad(450,550)}एक गाँव की कहानी
Dialogue: 0,0:00:04.50,0:00:09.00,Dialogue,,0,0,0,,{\\fad(300,300)}धूप भरी दोपहर में, एक छोटा पिल्ला गाँव के कुएँ के पास पहुँचा।
Dialogue: 0,0:00:09.40,0:00:12.60,Dialogue,,0,0,0,,{\\fad(280,280)}राजू ने उसे प्यासा देखा और तुरंत मदद करने गया।
Dialogue: 0,0:00:12.90,0:00:15.80,Dialogue,,0,0,0,,{\\fad(250,250)}उसने मटके से ठंडा पानी कटोरे में डाल दिया।
Dialogue: 0,0:00:16.20,0:00:19.70,Dialogue,,0,0,0,,{\\fad(300,450)}छोटा सा सहारा किसी के चेहरे पर मुस्कान ला देता है।
"""
    with open(out_ass, "w", encoding="utf-8-sig") as f:
        f.write(content)
    print("SUBS_DONE", out_ass)


def mux_final():
    if not os.path.exists(VIDEO_IN):
        raise FileNotFoundError(f"Missing rendered video: {VIDEO_IN}")
    os.makedirs(os.path.dirname(FINAL_OUT), exist_ok=True)
    # Use escaped path for libass filter on Windows
    ass_escaped = SUBS_ASS.replace("\\", "/").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-i", VIDEO_IN,
        "-i", AUDIO_WAV,
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        FINAL_OUT,
    ]
    print("MUX_CMD:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("FINAL_MUX_DONE", FINAL_OUT)


if __name__ == "__main__":
    synthesize_audio(AUDIO_WAV)
    write_ass_subtitles(SUBS_ASS)
    mux_final()
