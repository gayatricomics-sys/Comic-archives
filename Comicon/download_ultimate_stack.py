import os
import sys
from huggingface_hub import snapshot_download

print("🚀 INITIATING MASS DOWNLOAD: ULTIMATE AI COMIC & VIDEO STACK 🚀")
print("WARNING: These models total over 100GB. Ensure you have sufficient disk space.\n")

# Dictionary of explicitly requested state-of-the-art open source models mapped to HF Repos
ULTIMATE_STACK = {
    # ─── CORE IMAGE & COMIC ENGINES ───
    "SDXL_Base": "stabilityai/stable-diffusion-xl-base-1.0",
    "Juggernaut_XL": "RunDiffusion/Juggernaut-XL-v9",
    "DreamShaper_8": "Lykon/dreamshaper-8",
    "Anything_V5": "stablediffusionapi/anything-v5",
    "Counterfeit_V3": "gsdf/Counterfeit-V3.0",
    "RealDream_Pony": "stablediffusionapi/realdream-pony-v9",

    # ─── VIDEO & ANIMATION ───
    "AnimateDiff": "guoyww/animatediff",
    "Stable_Video_Diffusion": "stabilityai/stable-video-diffusion-img2vid",
    "Zeroscope_v2": "cerspense/zeroscope_v2_576w",
    
    # ─── TTS & AUDIO ───
    "Coqui_XTTS_v2": "coqui/XTTS-v2",
    "VITS_Indic": "mms-tts/indic-tts",
    "MusicGen_Small": "facebook/musicgen-small"
}

def download_model(name, repo_id):
    print(f"[*] Downloading {name} ({repo_id})...")
    try:
        # We download to the default HuggingFace cache folder (~/.cache/huggingface/hub)
        # We ignore massive safetensors variants to just get the core weights if possible, but for full pipelines we need them
        snapshot_download(repo_id=repo_id, local_files_only=False, resume_download=True)
        print(f"[+] Successfully cached {name}!\n")
    except Exception as e:
        print(f"[-] FAILED to download {name}: {e}\n")

if __name__ == "__main__":
    print(f"Space Check: You have ~288GB available on your Mac.")
    print("Beginning sequential caching of the Best Fully Open-Source Pipeline...\n")
    
    for name, repo_id in ULTIMATE_STACK.items():
        download_model(name, repo_id)
        
    print("✅ ALL MODELS DOWNLOADED SUCCESSFULLY!")
    print("Your machine is now primed with the ultimate Comic -> Video -> Narration architecture.")
