# -*- coding: utf-8 -*-
"""通用 Git Data API 推送：python push_mt_files.py "提交说明" <仓库相对路径> ...

绕开本机 git push 的 SSL 连接重置；支持文本文件与二进制文件。
"""
import urllib.request
import subprocess
import json
import base64
import os
import sys

OWNER, REPO = "cuicanx", "mine-treasure-zh-26x"
ROOT = r"C:/Users/21724/WorkBuddy/2026-11-14-13-35-46/gh_repo"

msg = sys.argv[1]
rels = sys.argv[2:]
if not rels:
    raise SystemExit("用法: push_mt_files.py <message> <file> [file...]")

p = subprocess.run(["git", "credential", "fill"],
                   input="protocol=https\nhost=github.com\n\n",
                   capture_output=True, text=True)
TOK = next(l.split("=", 1)[1] for l in p.stdout.splitlines()
           if l.startswith("password="))
HDR = {"Authorization": "Bearer " + TOK, "User-Agent": "wb-push",
       "Accept": "application/vnd.github+json"}


def api(path, method="GET", data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        "https://api.github.com/repos/%s/%s%s" % (OWNER, REPO, path),
        data=body, headers=HDR, method=method)
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


branches = api("/branches")
names = [b["name"] for b in branches]
branch = "main" if "main" in names else names[0]
base_sha = api("/branches/" + branch)["commit"]["sha"]
base_tree = api("/git/commits/" + base_sha)["tree"]["sha"]

entries = []
for rel in rels:
    full = os.path.join(ROOT, rel.replace("/", os.sep))
    raw = open(full, "rb").read()
    try:
        text = raw.decode("utf-8")
        blob = api("/git/blobs", "POST", {"content": text, "encoding": "utf-8"})
    except UnicodeDecodeError:
        blob = api("/git/blobs", "POST",
                   {"content": base64.b64encode(raw).decode("ascii"),
                    "encoding": "base64"})
    entries.append({"path": rel, "mode": "100644", "type": "blob",
                    "sha": blob["sha"]})
    print("blob", rel, blob["sha"][:10], len(raw))

new_tree = api("/git/trees", "POST", {"base_tree": base_tree, "tree": entries})
new_commit = api("/git/commits", "POST",
                 {"message": msg, "tree": new_tree["sha"], "parents": [base_sha]})
api("/git/refs/heads/" + branch, "PATCH",
    {"sha": new_commit["sha"], "force": True})
print("PUSH_DONE", new_commit["sha"], "->", branch)
