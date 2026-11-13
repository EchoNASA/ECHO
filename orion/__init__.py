import os

# Belt and braces for R7: libraries that consult the Hugging Face hub must stay offline at runtime.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
