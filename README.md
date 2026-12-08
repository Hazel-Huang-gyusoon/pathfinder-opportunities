# Pathfinder 国际机会地图

一个不依赖网站的离线机会库，同时支持从 GitHub 拉取最新数据。

## 文件

- `国际机会地图.html`：单文件离线站点，双击任意浏览器打开。
- `data.json`：站点数据源，4,330 条机会 + 109 个官方平台入口。
- `update_from_github.py`：GitHub 同步/导入/推送程序。

## 数据规模

- 机会 4,330 条：国际志愿、换宿、签证带薪、国际/国内竞赛、模联、峰会、营地夏校、志愿实习、资助平台。
- 营地/夏校 722 条；模联会议 291 条；国际竞赛/黑客松 146 条；国际志愿 2,157 条；志愿实习 946 条。
- 平台跳转页 109 个官方入口，其中 25 个营地库覆盖 2,000+ 营地。
- 336 条目录型项目未公开统一费用，页面标为“费用待查”，不参与预算硬筛，也不冒充零费用；另有 330 条零费用项目。
- 每条含费用估算、年龄、周期、签证、资助、申请路径、材料清单与官网链接。

## 数据来源（2026-12 合并）

- 用户飞书表格《全球CAMP营地与夏校对比(2026-27)》：21 行，新增 19 条有费用/档期/签证的营地与夏校。
- UNV 线上志愿岗位筛查清单（2026-12-02）：20 条当前岗位，含截止日、机构、学历/语言门槛与岗位链接。
- 曼海姆大学国际处公开暑期学校目录：198 个暑期项目入口，去重并清理死链后新增 179 条大学夏校。
- Summer Schools in Europe 官方目录：498 个唯一课程，去重后新增 423 条。
- myMUN 公开会议目录：11,583 条历史/未来会议中，筛出 286 个 delegate 可用、2027 前后的大学模联，去重后新增 282 条。
- Devpost 公开 API：61 个当前开放的黑客松。
- AIESEC 官方 GraphQL：3,051 个当前全球志愿/实习机会（GV 2,127、GT 924），每条带中国申请者口径的项目费用估算（CNY 3,900—7,604，不含机票/保险/签证）。
- MLH 官方 2027 赛季日程：153 个活动，筛出 50 个 2026-12 之后仍可报名的黑客松。

## 在线同步

`国际机会地图.html` 的“GitHub 同步”页可一键拉取：

`https://raw.githubusercontent.com/Hazel-Huang-gyusoon/pathfinder-opportunities/main/data.json`

只有点击按钮时才联网；离线继续使用文件内嵌数据。

## 更新程序

```bash
python3 update_from_github.py --dry-run       # 只看 GitHub 上能新增什么
python3 update_from_github.py --apply         # 合并白名单新条目
python3 update_from_github.py --apply --push  # 推回 GitHub（需要 GITHUB_TOKEN）
python3 update_from_github.py --pull          # 从 GitHub 拉最新 data.json
python3 update_from_github.py --status        # 查看源仓库最近 commit
```

程序只读取公开 GitHub 仓库的 raw 文件，不抓官网、不绕过反爬；默认 dry-run，只有 `--apply` 才写 `data.json`。

## 说明

费用为含常见机票/保险的区间估算，截止日与资格会变化；申请前以官网最新通知为准。目录型大学夏校只做入口，不编造费用/截止；标为“费用待查”的条目不参与预算硬筛。GitHub 同步的是本仓库的 `data.json`，不是“实时抓取所有官网”。
