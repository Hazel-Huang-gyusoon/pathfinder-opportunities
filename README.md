# Pathfinder 国际机会地图

一个不依赖网站的离线机会库，同时支持从 GitHub 拉取最新数据。

## 文件

- `国际机会地图.html`：单文件离线站点，双击任意浏览器打开。
- `data.json`：站点数据源，245 条机会 + 109 个官方平台入口。
- `update_from_github.py`：GitHub 同步/导入/推送程序。

## 数据规模

- 机会 245 条：国际志愿、换宿、签证带薪、国际/国内竞赛、模联、峰会、营地夏校、志愿实习、资助平台。
- 营地/夏校 101 条；平台跳转页 109 个官方入口，其中 25 个营地库覆盖 2,000+ 营地。
- 每条含费用估算、年龄、周期、签证、资助、申请路径、材料清单与官网链接。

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

费用为含常见机票/保险的区间估算，截止日与资格会变化；申请前以官网最新通知为准。GitHub 同步的是本仓库的 `data.json`，不是“实时抓取所有官网”。
