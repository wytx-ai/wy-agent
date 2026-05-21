"""Download a Hugging Face tokenizer for local token counting.

Usage:
    TOKENIZER_MODEL=Qwen/Qwen2.5-7B-Instruct python download_tokenizer.py

The tokenizer is saved to TOKENIZER_PATH, defaulting to ./tokenizer.
"""

import os

from transformers import AutoTokenizer


MODEL_NAME = os.getenv("TOKENIZER_MODEL", os.getenv("LLM_MODEL_NAME", ""))
SAVE_DIR = os.getenv("TOKENIZER_PATH", "./tokenizer")

if not MODEL_NAME:
    raise SystemExit("Set TOKENIZER_MODEL or LLM_MODEL_NAME before running this script.")

print(f"Downloading tokenizer for {MODEL_NAME} ...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
tokenizer.save_pretrained(SAVE_DIR)
print(f"Tokenizer saved to {SAVE_DIR}")
