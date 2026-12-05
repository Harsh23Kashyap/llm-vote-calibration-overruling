"""Run one command with no credentials in the environment and keep a gzip receipt.

Usage: with_receipt.py <receipt.json.gz> -- <command ...>. Refuses if the receipt already exists.
"""
import os
import sys

sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

ENV = {"PATH": "/usr/bin:/bin:/usr/sbin", "HOME": os.environ["HOME"], "LANG": "en_US.UTF-8",
       "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1",
       "TIKTOKEN_CACHE_DIR": "../../cache/tiktoken"}

if __name__ == "__main__":
    receipt, sep, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
    if sep != "--" or not cmd:
        sys.exit("usage: with_receipt.py <receipt.json.gz> -- <command ...>")
    rec = integrity.run_with_receipt(cmd, receipt, timeout=3600, env=ENV)
    sys.stdout.write(rec["stdout"])
    sys.stderr.write(rec["stderr"][-4000:])
    sys.exit(0 if rec["returncode"] == 0 else 1)
