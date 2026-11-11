"""Cache an official, revision-pinned model; runs no prompts or remote inference."""
from pathlib import Path
from huggingface_hub import snapshot_download
import huggingface_hub.file_download as downloads
# Windows without Developer Mode: copy cache files instead of creating symlinks.
downloads.are_symlinks_supported = lambda cache_dir=None: False
ROOT=Path(__file__).resolve().parents[1]
print(snapshot_download('Qwen/Qwen2.5-0.5B-Instruct',
    revision='7ae557604adf67be50417f59c2c2f167def9a775',
    cache_dir=str(ROOT/'models/huggingface'),
    max_workers=1,
    allow_patterns=['*.json','*.safetensors','*.txt','*.model','LICENSE','README.md']))
