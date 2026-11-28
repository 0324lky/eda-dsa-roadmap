#!/usr/bin/env python3
"""从力扣中文站读取最近通过的题目，合并进 progress.json。

GitHub Actions 每 10 分钟运行一次；本地也可以直接运行：python scripts/sync_leetcode.py
力扣只返回最近十几条通过记录，所以要定期运行，才不会漏掉。
"""
import datetime
import json
import os
import sys
import urllib.request

SLUG = "angry-boumanpdw"  # 力扣中文站个人主页 leetcode.cn/u/<SLUG>/
API = "https://leetcode.cn/graphql/noj-go/"
QUERY = ("query recentAcSubmissions($userSlug: String!) { recentACSubmissions(userSlug: $userSlug) "
         "{ submitTime question { questionFrontendId } } }")
CST = datetime.timezone(datetime.timedelta(hours=8))
PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "progress.json")


def fetch_recent():
    body = json.dumps({"query": QUERY, "variables": {"userSlug": SLUG},
                       "operationName": "recentAcSubmissions"}).encode("utf-8")
    req = urllib.request.Request(API, data=body, headers={
        "Content-Type": "application/json",
        "Origin": "https://leetcode.cn",
        "Referer": "https://leetcode.cn/u/%s/" % SLUG,
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]["recentACSubmissions"] or []


def main():
    try:
        with open(PATH, encoding="utf-8") as f:
            prog = json.load(f)
    except FileNotFoundError:
        prog = {"done": {}}
    done = prog.setdefault("done", {})
    before = dict(done)

    for sub in fetch_recent():
        no = str(sub["question"]["questionFrontendId"])
        ts = datetime.datetime.fromtimestamp(int(sub["submitTime"]), CST).strftime("%Y-%m-%d %H:%M")
        old = done.get(no)
        # 记第一次通过的时间；以前只记了日期的，补上具体时间
        if old is None or ts < old or (len(old) == 10 and ts.startswith(old)):
            done[no] = ts

    if done == before:
        print("没有新的通过记录")
        return 0
    prog["done"] = dict(sorted(done.items(), key=lambda kv: (kv[1], kv[0])))
    prog["updated"] = max(done.values())
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(prog, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("新增或更新：", {k: v for k, v in done.items() if before.get(k) != v})
    return 0


if __name__ == "__main__":
    sys.exit(main())
