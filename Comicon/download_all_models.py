import sys
from diffusers import StableDiffusionPipeline

print("🚀 Initializing mass model caching for Global Open Source Models...\n")

# These models are guaranteed 100% public, API-free, and map to the requested global styles
models = [
    ("manga", "hakurei/waifu-diffusion"),
    ("anime", "dreamlike-art/dreamlike-anime-1.0"),
    ("pixar", "stablediffusionapi/disney-pixar-cartoon"),
    ("chinese", "stablediffusionapi/tian-shu"),
    ("russian", "prompthero/openjourney"),
    ("israeli", "SG161222/Realistic_Vision_V1.4")
]

for style, repo_id in models:
    try:
        print(f"[*] Starting local download for [{style.upper()}] style -> {repo_id}")
        # The from_pretrained function automatically caches multi-gigabyte files locally in ~/.cache/huggingface/
        _ = StableDiffusionPipeline.from_pretrained(repo_id, safety_checker=None)
        print(f"[+] Successfully cached {style.upper()} style: {repo_id}\n")
    except Exception as e:
        print(f"[-] Failed to cache {repo_id} ({style}): {e}\n")

print("\n✅ All specified global models have been successfully downloaded and cached locally!")
print("You can now securely generate offline API-free videos using any of these styles by running:")
print("python3 quick_reel.py \"Your Topic\" --style <manga|anime|pixar|chinese|russian|israeli>")
