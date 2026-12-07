#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把公开官方目录批量并入 data.json：
1) Summer Schools in Europe — 498 个唯一夏校课程
2) myMUN — 286 个 2027 前后、delegate 可用的大学模联会议
3) Devpost — 61 个当前开放的黑客松

只保留公开可核实的入口；费用缺失时写 null，页面显示“费用待查”，不伪造 0 元。
"""
import json, re, hashlib, math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if (ROOT / "sources").exists():
    SRC = ROOT / "sources"
    DATA = ROOT / "data.json"
else:
    SRC = ROOT / "build" / "sources"
    DATA = ROOT / "data.json"

MONTHS = {m:i for i,m in enumerate(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],1)}

def norm(s):
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (s or "").lower())

def nid(prefix, text):
    return prefix + "_" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]

def weeks_between(a, b):
    try:
        d = (b-a).days + 1
        if d <= 0 or d > 180: return [2,4]
        w = max(1, math.ceil(d/7))
        return [w,w]
    except Exception:
        return [2,4]

def parse_date(s):
    for fmt in ("%Y-%m-%d","%Y/%m/%d"):
        try:
            from datetime import datetime
            return datetime.strptime(s, fmt).date()
        except Exception:
            pass
    return None

def norm_country(c):
    return {
        "United States of America":"美国", "United Kingdom of Great Britain and Northern Ireland":"英国",
        "Korea, Republic of":"韩国", "Türkiye":"土耳其", "Czechia":"捷克", "Netherlands":"荷兰",
        "Germany":"德国", "France":"法国", "Italy":"意大利", "Spain":"西班牙", "Poland":"波兰",
        "India":"印度", "Pakistan":"巴基斯坦", "Mexico":"墨西哥", "Malaysia":"马来西亚",
        "United Arab Emirates":"阿联酋", "Saudi Arabia":"沙特", "Canada":"加拿大", "Australia":"澳大利亚",
    }.get(c, c)

def base_item():
    return {
        "inc":0, "camp":0, "val":3, "diff":3,
        "steps":["打开官网核对最新档期、费用与资格","按官网要求提交申请/注册","确认录取后安排签证、住宿与保险"],
        "docs":["在读证明/成绩单","护照","语言成绩（如需）","个人陈述/推荐信（部分）"],
    }

def load():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    d.setdefault("opportunities", [])
    d.setdefault("platforms", [])
    return d

def merge(d, items, label):
    urls = {x.get("url","").rstrip("/").lower() for x in d["opportunities"] if x.get("url")}
    names = {norm(x.get("n","")) for x in d["opportunities"]}
    keys = {norm(x.get("org",""))+"|"+norm(x.get("n","")) for x in d["opportunities"]}
    added = 0
    for it in items:
        u = (it.get("url") or "").rstrip("/").lower()
        n = norm(it.get("n",""))
        k = norm(it.get("org",""))+"|"+norm(it.get("n",""))
        if (u and u in urls) or (n and n in names) or (k and k in keys):
            continue
        d["opportunities"].append(it)
        if u: urls.add(u)
        if n: names.add(n)
        if k: keys.add(k)
        added += 1
    print(f"{label}: 候选 {len(items)}，新增 {added}")
    return added

def summer_items():
    rows = json.loads((SRC/"summer_schools_europe.json").read_text(encoding="utf-8"))
    out = []
    for r in rows:
        title = r["title"].strip(); org = r["org"].strip(); loc = r["loc"].strip()
        country = norm_country(r.get("country","").strip())
        w = r.get("weeks") or [2,4]
        cost = r.get("cost")
        if cost is not None: cost = int(cost)
        it = base_item()
        it.update({
            "id": nid("sse", r["url"]),
            "n": title, "e": title, "c": "camp", "s": "online" if "online" in loc.lower() else "intl",
            "loc": loc, "org": org, "w": w,
            "cost": cost, "fund": "none" if cost is not None else "unknown",
            "fundNote": "目录页未列奖学金；可查项目页 Scholarship/Funding",
            "age": [18,99], "g": "大一", "lang": r.get("lang") or "英语（以官网为准）",
            "visa": "视项目地点/国籍而定", "camp": 1,
            "dl": "以项目页为准", "dlm": 0, "time": r.get("when") or "2027 档期，以官网为准",
            "out": "夏校课程/学分或结业证书（以项目为准）", "url": r["url"],
            "costNote": (f"卡片学费 {r.get('fee','')}；总成本按学费 + 机票/住宿估算，实际以官网报价为准" if r.get('fee') else "目录未列统一费用；以项目官网为准"),
            "incNote": "目录未列可预期资助/收入",
            "note": f"来自 Summer Schools in Europe 官方目录；{r.get('credits','')} 学分；费用/资格/截止以项目页为准。",
            "verify": "Summer Schools in Europe 官方目录（2026-12 抓取）",
            "tags": ["夏校","欧洲", country, org][:5], "source": "summerschoolsineurope_2026_12",
        })
        out.append(it)
    return out

def mun_items():
    rows = json.loads((SRC/"mymun_future.json").read_text(encoding="utf-8"))
    out = []
    for r in rows:
        if not r.get("delegate_enabled"): continue
        start = parse_date(r.get("conference_start_date","")); end = parse_date(r.get("conference_end_date","")) or start
        if not start or start < date(2026,12,7) or start > date(2028,12,31): continue
        name = (r.get("name") or r.get("title") or "").strip()
        city = (r.get("address_city") or "").strip(); country = norm_country((r.get("address_country") or "").strip())
        loc = " · ".join(x for x in [city,country] if x) or "线上"
        online = bool(r.get("online_conference")) or "online" in loc.lower()
        w = weeks_between(start,end)
        free = bool(r.get("is_free_conference")); cost = 0 if free else None
        dl = r.get("apply_deadline") or "以官网为准"; dlm = 0
        m = re.search(r"20\d\d-(\d{1,2})", dl)
        if m: dlm = int(m.group(1))
        langs = r.get("languages") or []; lang = "英语" if "en" in langs or not langs else "/".join(langs)
        age = [r.get("delegate_min_age") or 18, r.get("delegate_max_age") or 99]
        it = base_item()
        it.update({
            "id": nid("mun", r.get("slug") or name),
            "n": name, "e": r.get("title") or name, "c": "mun", "s": "online" if online else "intl",
            "loc": loc, "org": f"myMUN 收录 · {city or country}", "w": w,
            "cost": cost, "fund": "none" if free else "unknown",
            "fundNote": "免费会议" if free else "会费未公开；以会议页为准",
            "age": age, "g": "大一", "lang": lang,
            "visa": "不需要（线上）" if online else "视会议地点/国籍而定", "camp": 0,
            "dl": dl, "dlm": dlm, "time": f"{start.isoformat()} — {end.isoformat()}",
            "out": "模联会议经历/奖项/主席团或志愿者机会",
            "url": f"https://mymun.com/conferences/{r.get('slug')}",
            "costNote": "免费会议，差旅自理" if free else "会费未公开；差旅、住宿、会费以会议页为准",
            "incNote": "无固定资助/收入",
            "note": (r.get("tagline") or "myMUN 收录的大学级别模联会议；议题、委员会、报名截止以会议页为准。"),
            "verify": "myMUN 会议目录（2026-12 抓取）",
            "tags": ["模联","大学", country, city][:5], "source": "mymun_2026_12",
        })
        out.append(it)
    return out

def devpost_items():
    rows = json.loads((SRC/"devpost_open.json").read_text(encoding="utf-8"))
    out = []
    for r in rows:
        title = (r.get("title") or "").strip()
        if not title: continue
        loc = (r.get("displayed_location") or {}).get("location") or "线上"
        online = "online" in loc.lower()
        dates = r.get("submission_period_dates","")
        m = re.search(r"(\w{3})\s+(\d{1,2})\s*-\s*(\w{3})\s+(\d{1,2}),?\s*(\d{4})", dates)
        w = [2,4]; dl = "以官网为准"; dlm = 0
        if m:
            mo1,d1,mo2,d2,y = m.groups()
            try:
                a = date(int(y), MONTHS[mo1], int(d1)); b = date(int(y), MONTHS[mo2], int(d2))
                if a > b: a = a.replace(year=a.year-1)
                w = weeks_between(a,b); dl = b.isoformat(); dlm = b.month
            except Exception: pass
        prize = re.sub(r"<[^>]+>","", r.get("prize_amount") or "")
        themes = ", ".join(x.get("name","") for x in (r.get("themes") or [])[:4])
        it = base_item()
        it.update({
            "id": nid("dp", str(r.get("id"))),
            "n": title, "e": title, "c": "comp_intl", "s": "online" if online else "intl",
            "loc": loc, "org": r.get("organization_name") or "Devpost", "w": w,
            "cost": 0, "fund": "none",
            "fundNote": f"奖金池 {prize}，非人人有奖" if prize else "无固定奖金",
            "age": [18,99], "g": "大一", "lang": "英语",
            "visa": "不需要（线上）" if online else "视地点/国籍而定", "camp": 0,
            "dl": dl, "dlm": dlm, "time": dates or "以官网为准",
            "out": "作品集/奖项/招聘或孵化机会", "url": r.get("url") or "",
            "costNote": "线上参赛免费；差旅自理" if online else "参赛免费；差旅自理",
            "incNote": f"奖金池 {prize}，非人人有奖" if prize else "无固定奖金",
            "note": f"Devpost 当前开放黑客松；主题：{themes or '综合'}；资格/截止以官网为准。",
            "verify": "Devpost 公开 API（2026-12 抓取）",
            "tags": ["黑客松","Devpost", themes[:20] if themes else "综合"][:5], "source": "devpost_2026_12",
        })
        out.append(it)
    return out

def main():
    d = load(); n0 = len(d["opportunities"])
    merge(d, summer_items(), "Summer Schools in Europe")
    merge(d, mun_items(), "myMUN 大学模联")
    merge(d, devpost_items(), "Devpost 黑客松")
    d["description"] = f"{len(d['opportunities'])} 条机会 + {len(d['platforms'])} 个官方平台入口；含费用、年龄、周期、签证、资助与申请路径。"
    d["counts"] = {"opportunities": len(d["opportunities"]), "platforms": len(d["platforms"]), "camps": sum(1 for x in d["opportunities"] if x.get("c")=="camp")}
    DATA.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("总计", n0, "->", len(d["opportunities"]), d["counts"])

if __name__ == "__main__":
    main()
