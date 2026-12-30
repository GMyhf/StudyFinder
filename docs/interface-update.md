# 界面更新记录

## 已完成

- 删除首页口号与重复功能说明，首页进入资料检索。
- 米白背景、深绿主色、紧凑侧栏与列表，减少大圆角卡片。
- 资料库配置收在侧栏，当前目录与数量常驻，支持快捷更新索引。
- 检索结果展示命中附近的摘要并高亮；完整片段和路径按需展开。
- 最近 8 次搜索按资料库保存，可恢复关键词、匹配方式、文件类型与结果上限。
- 搜索结果支持 Markdown 导出；重复收藏显示“已收藏”。
- 收藏支持多关键词筛选、导出全部或筛选结果。
- 添加任务使用可编辑弹窗；现有任务可修改标题、截止日、剩余用时、优先级与说明。
- 任务支持待办、逾期、已完成、全部筛选；每日安排显示容量和超期状态。
- CSV 规则与预览分栏，原始数据 / 清洗结果切换；200 行预览与完整导出。
- 链接问题按类型筛选，重复文件按组展开，文件清单分页和导出。
- 更新索引后清除旧的结果，避免使用失效片段编号；隐藏首次启动邮箱提示。

现有数据库结构兼容，收藏与任务沿用原有数据。

## 参考资料

- [Obsidian Search](https://obsidian.md/help/Plugins/Search)：搜索历史与缩小搜索范围的交互参考。
- [Obsidian Bookmarks](https://obsidian.md/help/Plugins/Bookmarks)：收藏入口和收藏状态参考；本项目保存的是原文快照。
- [NN/g：Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/)：常用操作直接可见，次要说明与配置按需展开。
- [Streamlit Dialog](https://docs.streamlit.io/develop/api-reference/execution-flow/st.dialog)：任务弹窗实现；本机对 1.51.0 API 做了签名核对。

## 验证

22 项自动化测试通过。真实浏览器验收在连接测试阶段由用户按 Esc 停止，本轮未取得实际页面截图或完成窄屏验收。PDF 可选扩展未安装，本次未新增 PDF 验证。
