import os
import urllib.request
import sys
import time

# Create models directory if it doesn't exist
models_dir = os.path.expanduser('~/antigravity/models')
os.makedirs(models_dir, exist_ok=True)

# We will download a fast, lightweight SDXL LCM (Latent Consistency Model)
# This allows generating good images in 4-8 steps locally without a GPU.
MODEL_URL = "https://huggingface.co/latent-consistency/lcm-sdxl/resolve/main/lcm_sdxl_base_1.0.safetensors"
MODEL_PATH = os.path.join(models_dir, "lcm_sdxl_base_1.0.safetensors")

def download_model():
    if os.path.exists(MODEL_PATH):
        print(f"Model already exists at {MODEL_PATH}")
        return True

    print(f"Downloading open-source LCM SDXL model to {MODEL_PATH}...")
    print("This is a ~5GB file. Please wait.")
    
    try:
        # We use a custom reporthook to show progress
        def reporthook(count, block_size, total_size):
            if total_size > 0:
                percent = int(count * block_size * 100 / total_size)
                # Print progress bar
                bar_len = 50
                filled = int(percent / 100 * bar_len)
                bar = '█' * filled + '-' * (bar_len - filled)
                sys.stdout.write(f"\r[{bar}] {percent}%")
                sys.stdout.flush()

        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH, reporthook=reporthook)
        print("\nDownload complete!")
        return True
    except Exception as e:
        print(f"\nError downloading model: {e}")
        return False

if __name__ == "__main__":
    download_model()
