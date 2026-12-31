# StudyFinder 本地学习资料工作台

源码仓库：[Haibara-L/StudyFinder](https://github.com/Haibara-L/StudyFinder)

将课程笔记的检索、资料检查和复习任务衔接起来。面向有多个课程文件夹的学生，在本机运行，数据保存到本项目的 `data/studyfinder.sqlite`。

## 已实现

- 增量索引 Markdown、TXT、C++、Python 和头文件。可选 PDF 文本提取，记录页码。
- 中文关键词组合搜索，支持全部 / 任一关键词、文件类型筛选、按标题与正文命中排序，并展示命中高亮、附近摘要和可展开的原文位置。支持本地搜索历史恢复及结果导出。
- Markdown 本地链接、图片、引用式链接、Obsidian Wiki 链接和标题锚点检查，导出问题报告。
- 先按大小分组、再用 SHA-256 分块检测重复文件，导出清单。
- CSV 编码与分隔符选择、空白清理、缺失处理、按指定列去重，预览并导出新文件和报告。字段按文本保存，学号等前导零可保留。
- 收藏原文快照并导出 Markdown，支持按正文、标题和路径筛选。收藏内容可直接加入学习任务。
- 任务持久化、可编辑标题 / 截止日 / 剩余用时 / 优先级、完成与恢复、按截止日和优先级规划，每日容量限制、跨天拆分、超期与排不下的任务提示、导出 CSV。

## 桌面启动器（Windows）

如已获取或本机构建了启动器，双击项目根目录的 **StudyFinder.exe**，点击“启动服务”。启动成功后会自动打开浏览器；可以使用“打开界面”“停止服务”“查看日志”和“项目文件夹”。正常关闭启动器会停止它启动的服务，已保存的数据保留。

启动器是图形管理入口，**业务仍依赖本机 Python 与 requirements.txt**，不是无需 Python 的独立安装包。首次在新电脑使用，应先安装基础依赖；启动器中可手动选择 python.exe。不要把 EXE 单独移走，需与 app.py、core、assets、docs 等项目文件放在同一目录。默认优先使用项目 .venv；当前机器的解释器提示不包含在发布压缩包中。

启动器会自动选择可用的回环端口，以实际显示地址为准。运行日志位于实际数据目录的 launcher.log。它只管理自身启动的服务，不会关闭用 start.bat 或命令行启动的其他服务。保留 start.bat 与命令行入口，便于调试与非 EXE 环境使用。

从源码构建启动器需额外安装 PyInstaller：

```powershell
python -m pip install pyinstaller
python tools/build_launcher.py
```

构建方式参考 [PyInstaller 官方文档](https://pyinstaller.org/en/stable/usage.html)。构建后的可执行文件只打包启动器及其标准库，不打包 Streamlit 与 pandas。PyInstaller 外部进程的 DLL 环境处理参考 [官方兼容性说明](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html)。

## 环境和启动

Python 3.11–3.13，在终端中执行以下命令。推荐单独建立虚拟环境。

```powershell
cd D:\projects\StudyFinder
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1
```

已在当前 Python 中安装依赖时，可以双击 `start.bat`。浏览器打开终端显示的本地地址，通常为 `http://127.0.0.1:8501`。服务器在你自己的电脑运行，资料路径也指向这台电脑。

PDF 文本扩展使用 `python -m pip install -r requirements-pdf.txt`。安装后在侧栏勾选 PDF。扫描图片型 PDF 需另行 OCR；本版会报告未提取到文本的文件。

## 一次完整演示

1. 在左侧“管理资料库”中点击“载入示例资料”，索引 `examples/notes`。
2. 切到资料检索，搜索 `Dijkstra`，查看标题、路径和原文片段，收藏并加入任务，在弹窗设置用时与截止日期后保存。
3. 收藏夹可导出 Markdown；学习计划中可查看新任务并生成每日计划。
4. 资料检查页检查示例目录，会报告 `graph.md` 中故意失效的 `missing.png` 链接。
5. CSV 清洗页使用示例数据，默认去除字段首尾空白并去重，5 行记录变为 4 行。再选择“删除整行为空”，得到 3 行。
6. 要体验重复文件，在自己的演示目录准备两份内容相同的文件，扫描后下载清单。

在侧栏输入其他目录并更新索引可切换资料库。索引保存一份当前目录；收藏快照与学习任务独立保留。更新时按修改时间与文件大小判断变化，删除已消失文件的索引，发生读取错误时保留旧索引并报告问题。原文件更新后需再次点击更新。

## 核心设计

### 检索

SQLite 保存文件、片段和倒排表。NFKC 规范化并忽略大小写，以 Unicode 单字符和相邻双字符建立候选索引，随后对关键词进行精确子串检查。因此无需依赖只按空格切词的中文分词策略，也不会把双字符在不同位置出现误认为完整词出现。

组合关键词以空格分隔；每个连续词必须完整命中同一片段。全部模式求候选集合交集，任一模式求并集。标题每个词命中加 5，正文次数加分、每词最多加 8。返回排序结果最多 60 项。索引空间与片段中不同字符 / 双字符数量有关，查询代价取决于倒排列表和候选片段数量。

### 链接和重复文件

链接检查跳过代码围栏与行内代码，依据源文档所在目录解析相对路径。Wiki 链接先查相对路径和根路径，再查唯一同名文件。遇到同名歧义、根外目标或缺失锚点时报告。

重复检测先按大小筛选，只对大小相同的候选计算摘要。摘要相同归为一组；扫描成本与候选总字节数有关，逐块读取的缓冲空间约 1 MiB。SHA-256 摘要理论上存在碰撞可能，本工具用于整理建议。文件数量多或磁盘慢时扫描需要等待。

### CSV 与计划

CSV 使用 Python 标准库处理，按“空白清理 → 缺失处理 → 去重”执行。列宽不一致或列名不唯一时停止并说明。预览结果写入下载文件。

计划采用截止日优先的贪心顺序，同日按高优先级排在前面；任务允许跨天拆分。算法为排序 O(t log t) 加实际分配条目数。它是可解释的时间分配建议，不保证符合所有个人偏好。任务用时表示当前剩余用时。

## 项目结构

```text
StudyFinder/
├── app.py
├── core/
│   ├── library.py
│   └── tools.py
├── tests/
├── examples/
├── requirements.txt
├── requirements-pdf.txt
├── start.bat
└── data/                  # 启动后生成，已加入忽略规则
```

## 验证

```powershell
python -m unittest discover -s tests -v
```

核心用例覆盖中文组合检索、候选精确过滤、增量更新与删除、切换目录后保留收藏、读取失败保留旧索引、代码围栏、相对链接与锚点、重复内容、CSV 前导零与坏输入、任务容量和超期。应用测试通过 Streamlit AppTest 操作从示例索引到搜索、收藏、加入任务的流程，并加载全部页面。

具体执行结果见 `docs/validation.md`，测试使用临时数据库。

## 使用边界

- 单文档索引上限 10 MiB，CSV 上限 20 MiB。目录中的隐藏文件夹、符号链接、构建依赖和本项目数据目录会跳过。
- 首版是精确关键词检索，不处理同义词。超长段落按长度分块，跨片段的词组合可能匹配不到。
- Markdown 检查覆盖常用写法。复杂嵌套语法、HTML 链接、外网可达性以及 Obsidian 块级链接不在当前核验范围内。锚点按本工具的 Markdown 标题规则生成。
- PDF 提取效果依赖文档文本层，尚未验证复杂排版 PDF；扫描件需要 OCR。
- 每日计划不包含先修依赖、日历同步和自动推送。可通过完成 / 恢复来调整待办状态。
- 这是本机单用户应用，适合课程演示。分享项目时使用示例数据并排除 `data`。

## 来源与 AI 协作

本项目由项目提交者与 OpenAI Codex 协作开发。Codex 参与需求拆解、实现、调试、测试和文档起草。提交者应在报告中补充本人实际阅读、修改、实验和验证的记录，并能解释代码。本文不代替本人学习记录。

第三方组件为 Streamlit（界面）、pandas（表格展示）与可选的 pypdf（提取 PDF 文本）。示例笔记及数据为项目演示用自建内容。文档参考来源：

- https://docs.streamlit.io/
- https://pypdf.readthedocs.io/
- 课程 `assignmentP.md` 的功能、测试、交付及 AI 使用声明要求。

依赖的许可由各项目提供。发布前请根据实际复用材料选择许可证，核对文档和数据来源。

## 课程提交准备

已生成包含真实运行截图的报告草稿，除姓名、院系外已填写。报告区分提交者的需求与反馈工作、Codex 的实现与验证工作，并注明软件版本和未完成的验证。提交者应审阅内容，填写两项个人信息，再重新生成 PDF。


## 界面更新

首页直接进入资料检索。统一使用米白背景、深绿主色、紧凑列表与细分隔线，资料库设置收在侧栏。新增最近搜索、命中摘要高亮、搜索结果导出、收藏筛选、任务编辑及逾期筛选、文件清单分页与导出。CSV 清洗采用左侧规则、右侧预览，预览限制 200 行，导出保留全部记录。启动时关闭 Streamlit 邮箱提示。

设计依据与验收边界见 [界面更新记录](docs/interface-update.md)。


## 界面内使用说明

左侧导航点击 **使用说明**，可以阅读完整的 13 章手册，使用章节选择与关键词搜索定位内容，并下载整份 Markdown。页面还能查看当前资料目录、数据文件位置和 PDF 文本扩展安装状态。

手册原文：[完整使用手册](docs/user-guide.md)。覆盖首次体验、资料索引与切换、检索规则、收藏、任务与安排、链接及重复文件检查、CSV 清洗、导出、备份恢复、启动排错和功能限制。


## 课程提交材料

按课程 assignmentP.md，Canvas 需上传 PDF 主文档、对应原始文档，并在报告注明可访问仓库与最终 commit / tag。无需强制提供公网部署或 EXE。

- [提交清单](docs/submission-checklist.md)：当前完成情况、Canvas 上传内容与演示顺序。
- [报告 PDF](docs/StudyFinder-report-draft.pdf) 与 [原始 Markdown](docs/submission-report.md)：已整理背景、架构、核心算法、29 项测试、实际演示、协作声明与来源，仅姓名和院系留空。
- [原始运行截图](docs/screenshots/) 共 12 张，正文选择 6 张；[演示核验结果](docs/report-verification.json) 记录了重启比较、行数及任务分配。
- 生成可供检查的压缩包：python tools/package_review.py。压缩包采用白名单收集源码、文档、示例和可选启动器，不包含个人 data、日志、虚拟环境与本机解释器配置。它是项目 review 包；Canvas 仍需上传填写个人信息后的报告 PDF 与原始文档。


## 报告预览与生成

以下为本项目实际运行截图，使用独立示例数据库，不包含个人笔记。

![资料检索实际运行](docs/screenshots/02-search.jpg)

在 Windows 上填写 docs/submission-report.md 中的姓名和院系后，安装报告依赖并重新生成：

```powershell
python -m pip install -r requirements-report.txt
python tools/build_report.py
```

生成器使用 Windows 等线字体，输出 output/pdf/StudyFinder-report-draft.pdf，同时更新 docs/StudyFinder-report-draft.pdf。报告依赖独立于业务依赖；运行应用无需安装 ReportLab。截图对应软件提交 ae860aa，后续报告与交付说明更新不改变该软件版本。
