#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pathfinder GitHub 实时同步 / 更新程序。

用法：
  python3 update_from_github.py --dry-run       # 只看 GitHub 上能新增什么，不写文件
  python3 update_from_github.py --apply         # 把白名单里的新机会合并进 data.json
  python3 update_from_github.py --pull          # 从 GitHub 拉取最新 data.json 覆盖本地
  python3 update_from_github.py --status        # 查看源仓库最近 commit（GitHub API）
  python3 update_from_github.py --apply --push  # 合并后推回 GitHub（需要 GITHUB_TOKEN）

设计原则：
- 只从公开 GitHub 仓库的 raw 文件读数据，不抓官网、不绕过反爬。
- 只导入人工白名单里、可核实的项目，避免把“学习平台/过时活动”塞进机会库。
- 不覆盖已有条目；按 URL 和名称双重去重。
"""
import argparse, base64, datetime, json, os, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data.json"
REPO = "Hazel-Huang-gyusoon/pathfinder-opportunities"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/data.json"
AWESOME = "https://raw.githubusercontent.com/anu0012/awesome-computer-science-opportunities/master/README.md"
UA = {"User-Agent": "Pathfinder-Updater/1.0 (+https://github.com/Hazel-Huang-gyusoon/pathfinder-opportunities)"}

# 只导入这些公开、可核实、与大学生相关的项目；名称必须与 awesome README 一致。
ALLOW = [
    dict(match="Google Summer of Code", n="Google Summer of Code", e="Google Summer of Code",
         c="comp_intl", loc="全球 · 线上", org="Google Open Source", url="https://summerofcode.withgoogle.com",
         cost=0, inc=30000, fund="stipend", age=[18, 99], g="大一",
         note="12 周远程开源项目，有 stipend；需要先给目标组织贡献代码/文档。",
         tags=["开源", "带薪", "远程", "项目"], out="开源项目经历、stipend、导师推荐"),
    dict(match="MLH Fellowship", n="MLH Fellowship", e="MLH Fellowship",
         c="serve", loc="全球 · 线上", org="Major League Hacking", url="https://fellowship.mlh.io/",
         cost=0, inc=40000, fund="stipend", age=[18, 99], g="大二",
         note="12 周远程实习，按 track 做开源项目，有 stipend；比普通实习更看重项目作品。",
         tags=["开源", "带薪", "远程", "实习"], out="开源实习经历、stipend、推荐信"),
    dict(match="Cern Openlab Summer Student Programme", n="CERN Openlab 暑期学生",
         e="CERN Openlab Summer Student Programme", c="camp", loc="瑞士 · 日内瓦", org="CERN",
         url="https://openlab.cern/education", cost=15000, inc=15000, fund="stipend", age=[19, 99], g="大二",
         note="9 周 CERN 计算/工程暑期项目，含津贴；竞争激烈，需强 CS/物理背景。",
         tags=["CERN", "科研", "带薪", "瑞士"], out="CERN 项目经历、技术报告、推荐信"),
    dict(match="Fellowships at Microsoft Research Asia", n="微软亚洲研究院 Fellowship",
         e="Microsoft Research Asia Fellowship", c="fund", loc="中国 · 北京/上海", org="Microsoft Research Asia",
         url="https://www.microsoft.com/en-us/research/academic-program/fellowships-microsoft-research-asia/",
         cost=50000, inc=50000, fund="full", age=[20, 99], g="毕业",
         note="MSRA 博士 fellowship，含奖金/实习；偏研究生，本科生可先关注 RA 实习。",
         tags=["MSRA", "博士", "全额", "科研"], out="MSRA fellowship、奖金、实习机会"),
    dict(match="IBM PhD Fellowship", n="IBM 博士 Fellowship", e="IBM PhD Fellowship",
         c="fund", loc="全球", org="IBM Research", url="https://www.research.ibm.com/university/awards/fellowships.html",
         cost=100000, inc=100000, fund="full", age=[20, 99], g="毕业",
         note="IBM 博士 fellowship，偏 AI/系统/量子；本科生不适合直接申。",
         tags=["IBM", "博士", "全额", "科研"], out="IBM fellowship、奖金、科研合作"),
    dict(match="Facebook HackerCup", n="Meta Hacker Cup", e="Meta Hacker Cup",
         c="comp_intl", loc="线上", org="Meta", url="https://www.facebook.com/hackercup/",
         cost=0, inc=0, fund="none", age=[18, 99], g="大一",
         note="Meta 算法竞赛，线上多轮，含奖金/面试机会；适合算法队。",
         tags=["算法", "Meta", "线上", "竞赛"], out="竞赛排名、奖金、面试机会"),
    dict(match="IEEEXtreme", n="IEEEXtreme", e="IEEEXtreme",
         c="comp_intl", loc="全球 · 线上", org="IEEE", url="https://ieeextreme.org",
         cost=0, inc=0, fund="none", age=[18, 99], g="大一",
         note="24 小时全球编程赛，3 人组队；需要 IEEE 会员/分会。",
         tags=["编程", "IEEE", "组队", "竞赛"], out="全球排名、IEEE 证书"),
    dict(match="Hactoberfest", n="Hacktoberfest", e="Hacktoberfest",
         c="comp_intl", loc="线上", org="DigitalOcean", url="https://hacktoberfest.digitalocean.com",
         cost=0, inc=0, fund="none", age=[18, 99], g="大一",
         note="十月开源贡献活动，完成 PR 得 swag/证书；适合第一次参与开源。",
         tags=["开源", "低门槛", "线上", "十月"], out="开源贡献记录、swag/证书"),
    dict(match="AngelHack", n="AngelHack 黑客松", e="AngelHack",
         c="comp_intl", loc="全球 · 线下/线上", org="AngelHack", url="https://angelhack.com",
         cost=0, inc=0, fund="none", age=[18, 99], g="大一",
         note="全球黑客松组织，按城市/主题报名；适合第一次打 hackathon。",
         tags=["黑客松", "全球", "组队", "项目"], out="黑客松作品、奖金/孵化"),
    dict(match="Yelp Dataset Challenge", n="Yelp 数据集挑战", e="Yelp Dataset Challenge",
         c="comp_intl", loc="线上", org="Yelp", url="https://www.yelp.com/dataset/challenge",
         cost=0, inc=0, fund="none", age=[18, 99], g="大一",
         note="用 Yelp 开放数据集做分析/ML 竞赛；适合数据方向作品集。",
         tags=["数据", "ML", "线上", "作品集"], out="数据竞赛作品、排名"),
]

SKIP_NAMES = {"google codejam", "google kickstart", "google hashcode", "google code-in"}


def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_json(url, timeout=20):
    return json.loads(fetch_text(url, timeout))


def parse_awesome(md):
    """解析 awesome README 中 Fellowships/Scholarships、Programming Events、Hackathons。"""
    wanted = {"Fellowships/Scholarships", "Programming Events", "Hackathons"}
    section, out = None, []
    for line in md.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section not in wanted:
            continue
        m = re.match(r"\s*\*\s+\[([^\]]+)\]\(([^)]+)\)\s*[-—–]?\s*(.*)", line)
        if not m:
            continue
        name, url, desc = (x.strip() for x in m.groups())
        if name.lower() in SKIP_NAMES:
            continue
        if not re.match(r"https?://", url):
            continue
        out.append({"name": name, "url": url, "desc": desc, "section": section})
    return out


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:48] or "item"


def to_opp(spec):
    return {
        "id": "gh_" + slug(spec["n"]),
        "n": spec["n"], "e": spec["e"], "c": spec["c"], "s": "online",
        "loc": spec["loc"], "org": spec["org"], "w": [0, 1], "cost": spec["cost"], "inc": spec["inc"],
        "fund": spec["fund"], "fundNote": "资助/津贴以官网为准" if spec["fund"] != "none" else "免费/自费",
        "age": spec["age"], "g": spec["g"], "lang": "英语", "visa": "不需要", "camp": 1 if spec["c"] == "camp" else 0,
        "dl": "滚动/以官网为准", "dlm": 0, "time": "全年/按批次",
        "val": 4, "diff": 3, "out": spec["out"], "url": spec["url"],
        "costNote": "费用/津贴为区间估算，具体以官网为准",
        "incNote": f"最高/约 ¥{spec['inc']:,}" if spec["inc"] else "无固定收入",
        "note": spec["note"], "verify": "GitHub 开源清单",
        "tags": spec["tags"] + ["GitHub"],
        "steps": ["在官网确认资格与时间线", "准备简历/作品/研究计划", "提交申请并跟进", "入选后安排签证/行程/远程"],
        "docs": ["简历/作品集", "成绩单/在读证明", "语言/项目材料", "推荐信（部分）"],
        "source": "awesome-computer-science-opportunities",
    }


def load_data():
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_data(payload):
    payload["generated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    payload.setdefault("counts", {})
    payload["counts"]["opportunities"] = len(payload.get("opportunities", []))
    payload["counts"]["platforms"] = len(payload.get("platforms", []))
    payload["counts"]["camps"] = sum(1 for x in payload.get("opportunities", []) if x.get("c") == "camp")
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


def apply(verbose=True):
    payload = load_data()
    md = fetch_text(AWESOME)
    candidates = parse_awesome(md)
    by_name = {x["name"].lower(): x for x in candidates}
    existing_names = {x.get("n", "").lower() for x in payload["opportunities"]}
    existing_urls = {x.get("url", "").rstrip("/") for x in payload["opportunities"] if x.get("url")}
    added = []
    for spec in ALLOW:
        cand = by_name.get(spec["match"].lower())
        if not cand:
            if verbose: print(f"跳过（README 未找到）: {spec['match']}")
            continue
        if spec["n"].lower() in existing_names or spec["url"].rstrip("/") in existing_urls:
            if verbose: print(f"已存在: {spec['n']}")
            continue
        payload["opportunities"].append(to_opp(spec))
        existing_names.add(spec["n"].lower())
        existing_urls.add(spec["url"].rstrip("/"))
        added.append(spec["n"])
    if added:
        save_data(payload)
    if verbose:
        print(f"GitHub README 候选 {len(candidates)} 条；白名单 {len(ALLOW)} 条；新增 {len(added)} 条。")
        for n in added: print("  +", n)
        print(f"data.json 现在 {len(payload['opportunities'])} 条机会 / {len(payload['platforms'])} 个平台。")
    return added


def pull():
    payload = fetch_json(RAW)
    if not isinstance(payload.get("opportunities"), list):
        raise SystemExit("远端 data.json 结构不对：缺少 opportunities")
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"已拉取 {RAW} -> {DATA_FILE}")
    print(f"机会 {len(payload['opportunities'])} / 平台 {len(payload.get('platforms', []))}")


def status():
    repos = [REPO, "ogrants/ogrants", "Grudged/open-scholarships", "anu0012/awesome-computer-science-opportunities"]
    for repo in repos:
        try:
            data = fetch_json(f"https://api.github.com/repos/{repo}/commits?per_page=1")
            c = data[0]
            print(f"{repo}\t{c['sha'][:8]}\t{c['commit']['author']['date']}\t{c['commit']['message'].splitlines()[0][:80]}")
        except Exception as e:
            print(f"{repo}\tERROR\t{e}")


def push():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("缺少 GITHUB_TOKEN；先 export GITHUB_TOKEN=... 再运行 --push")
    api = f"https://api.github.com/repos/{REPO}/contents/data.json"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": UA["User-Agent"]}
    req = urllib.request.Request(api, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        cur = json.loads(r.read().decode())
    content = base64.b64encode(DATA_FILE.read_bytes()).decode()
    body = json.dumps({"message": "chore: update data.json from GitHub sync", "content": content, "sha": cur["sha"], "branch": "main"}).encode()
    req = urllib.request.Request(api, data=body, method="PUT", headers={**headers, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.loads(r.read().decode())
    print("已推送:", res.get("commit", {}).get("html_url"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只打印 GitHub 候选，不写 data.json")
    ap.add_argument("--apply", action="store_true", help="合并白名单新条目到 data.json")
    ap.add_argument("--pull", action="store_true", help="从 GitHub 拉取最新 data.json")
    ap.add_argument("--status", action="store_true", help="查看源仓库最近 commit")
    ap.add_argument("--push", action="store_true", help="把 data.json 推回 GitHub（需要 GITHUB_TOKEN）")
    args = ap.parse_args()
    if args.pull:
        pull(); return
    if args.status:
        status(); return
    if args.apply:
        added = apply()
        if args.push and added:
            push()
        return
    # 默认 dry-run
    md = fetch_text(AWESOME)
    candidates = parse_awesome(md)
    print(f"GitHub README 候选 {len(candidates)} 条；白名单 {len(ALLOW)} 条。")
    payload = load_data()
    names = {x.get("n", "").lower() for x in payload["opportunities"]}
    for spec in ALLOW:
        hit = any(c["name"].lower() == spec["match"].lower() for c in candidates)
        print(("✓" if hit else "✗"), spec["n"], "| 已存在" if spec["n"].lower() in names else "| 可新增")


if __name__ == "__main__":
    main()
