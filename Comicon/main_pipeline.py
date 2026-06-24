import os
import sys
import re
import json
import subprocess
from generate_script import generate_script

VENV_PYTHON = os.path.expanduser("~/comic/venv/bin/python3")

def run_pipeline(topic, faceless=False):
    print(f"🚀 Starting AI Agent Pipeline for topic: {topic} {'(Faceless Mode)' if faceless else ''}")
    
    # 1. Clean directories
    for d in ["panels", "audio", "output"]:
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            try: os.remove(os.path.join(d, f))
            except: pass

    # 2. Generate Script via Ollama
    print(f"📝 Step 1: Generating {'Faceless' if faceless else 'Comic'} Script (Ollama)...")
    script = generate_script(topic, faceless=faceless)
    with open("output/script.txt", "w") as f:
        f.write(script)
    
    # 3. Parse Script into panels
    panels = re.split(r'Panel \d+', script)[1:]
    if not panels:
        print("❌ Failed to parse panels from script.")
        return

    prompts = []
    narrations = []
    
    for p in panels:
        prompt_match = re.search(r'ImagePrompt:(.*)', p)
        narration_match = re.search(r'Narration:(.*)', p)
        
        if prompt_match: prompts.append(prompt_match.group(1).strip())
        if narration_match: narrations.append(narration_match.group(1).strip())

    # 4. Generate Images via Local Stable Diffusion
    print(f"🎨 Step 2: Generating {len(prompts)} Panels (Local SD)...")
    for i, prompt in enumerate(prompts):
        print(f"  Generating Panel {i+1}...")
        subprocess.run([VENV_PYTHON, "inference.py", prompt, "local-sdxl", f"panels/panel_{i+1:02d}.png"])

    # 5. Generate Narration via Coqui TTS
    print(f"🎙️ Step 3: Generating {len(narrations)} Narration Clips (TTS)...")
    for i, text in enumerate(narrations):
        print(f"  Narrating Panel {i+1}...")
        subprocess.run([VENV_PYTHON, "generate_voice.py", text, f"audio/audio_{i+1:02d}.wav"])

    # 6. Assemble Video via MoviePy
    print("🎬 Step 4: Assembling Video Reel...")
    subprocess.run([VENV_PYTHON, "create_video.py"])

    print("\n🏁 PIPELINE COMPLETE!")
    print(f"📍 Script: output/script.txt")
    print(f"📍 Video:  output/reel.mp4")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python main_pipeline.py <topic> [--faceless]")
        sys.exit(1)

    topic = " ".join([arg for arg in sys.argv[1:] if arg != "--faceless"])
    faceless = "--faceless" in sys.argv
    run_pipeline(topic, faceless=faceless)
