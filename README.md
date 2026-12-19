# 四衡 · Fourfold

A local-first Windows planner for time, energy, health and wealth. Chinese UI, no account required.

四衡把一天的计划和实际行为排在一起。你可以发现一次散步为自己恢复了精力，也可以看到一个积累财富的项目连续几天占去了休息时间。

![四衡工作台，使用虚构的示例记录](preview.png)

## 开始使用

在 [Releases](https://github.com/yibo1990/Fourfold/releases) 下载可用的 Windows x64 版本，解压后运行 Fourfold.exe。也可以按下方命令从源码启动。应用未签名。

1. 在「规则与数据」中设置自己的每日参考线。默认值只是样例。
2. 用「新建日程」计划明天的工作。选中日程，点「完成并记录」，按实际情况修改时间和影响。计划会保留。
3. 临时工作可用「开始计时」或「补录行为」。已计时的工作不要重复补录。临时想法在快速备忘栏按回车保存。
4. 在「行为复盘」查看近七天的投入，记下一个明天愿意改变的行动。在日历中选择有标记的日期可回看详情。
5. 可选用「资料收件箱」订阅可信网页、RSS 或 Atom。按价值方向分类，点「转为日程」后自行写下行动。普通网页仅提取标题。

## 如何理解四个数字

| 维度 | 统计范围 | 默认行动提示 |
|---|---|---|
| 时间 | 所有实际行为的分钟数 | 达到 360 分钟，考虑推迟次要任务 |
| 精力 | 自评为消耗的行为次数 | 达到 2 次，考虑留出恢复时间 |
| 健康 | 自评有益的行为时长 | 未满 30 分钟，提示补足 |
| 财富 | 自评有积累价值的行为时长 | 未满 45 分钟，提示推进长期项目 |

主要价值用于分类。比如散步 20 分钟可同时标记「精力恢复」和「健康有益」。实际时间增加 20 分钟，健康投入也增加 20 分钟。财富投入不等于收入。首页按表格顺序显示第一条适用建议，复盘页列出全部建议。

**边界**  按开始日期和本机分钟计时，单条最多 24 小时，重叠记录会累加。没有自动跟踪电脑窗口、AI 推断或跨设备同步。当日提醒仅在运行期间触发，可能受系统通知设置影响。关闭主窗口后如有系统托盘，右键托盘图标可彻底退出。

## 隐私与备份

记录保存在 `%LOCALAPPDATA%\Fourfold\data.json`，明文存储。没有遥测。订阅在启动和跨日时联网刷新，也可手动刷新。只添加可信网址，注意重定向。未选中的文章只在内存中展示。导出 JSON 可迁移全部记录、规则、计时状态和订阅。导入前先检查来源，导入会替换数据并在同目录保留 before- 开头的旧副本。

## 开发与验证

Windows x64、Python 3.10，在项目根目录运行以下 PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

打包和启动自检见 [build.ps1](build.ps1)。[model.py](model.py) 负责数据校验、建议和订阅解析，[app.py](app.py) 负责桌面交互。运行 `python test_fourfold.py` 可用虚构数据重建截图。

## 设计参考

参考 [LifeOS](https://github.com/Predator663/lifeos) 的桌面工作台、[ActivityWatch](https://github.com/ActivityWatch/activitywatch) 的活动时间线、[Super Productivity](https://github.com/super-productivity/super-productivity) 的每日计划与回顾、[WorkLife Calendar](https://github.com/AtinsS/WorkLife-Calendar-for-Obsidian) 的工时关联和 [Life OS](https://github.com/glodyfimpa/life-os) 的精力规划。独立实现，无需安装这些项目。

[GPL-3.0-only](LICENSE) · [参与贡献](CONTRIBUTING.md) · [安全反馈](SECURITY.md) · [版本记录](CHANGELOG.md)
