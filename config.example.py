# Optional for local runs: copy to config.py (git-ignored).
# Environment variables with the same names take priority.
import os

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
BUCKET_NAME = "photos"
TABLE_NAME = "photos"
