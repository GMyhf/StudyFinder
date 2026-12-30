"""Read the bundled user guide from the interface."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import streamlit as st


def render_help(base, data, stats):
    guide_path = Path(base) / "docs/user-guide.md"
    if not guide_path.is_file():
        st.error("使用手册文件缺失，请检查项目 docs/user-guide.md。")
        return
    manual = guide_path.read_text(encoding="utf-8")
    intro, *parts = manual.split("\n## ")
    chapters = {}
    for part in parts:
        title, _, body = part.partition("\n")
        chapters[title.strip()] = "## " + title + "\n" + body
    st.caption("首次配置、功能操作、示例流程与常见问题")
    st.download_button("下载完整手册", manual, file_name="StudyFinder-使用手册.md",
                       mime="text/markdown", icon=":material/download:")
    with st.expander("当前运行信息"):
        st.text(f"资料目录：{stats['root'] or '尚未建立索引'}")
        st.text(f"已索引：{stats['docs']} 个文件，{stats['chunks']} 个片段")
        st.text(f"收藏：{stats['bookmarks']} 项；待办：{stats['pending']} 项")
        st.code(str(Path(data) / "studyfinder.sqlite"), language=None)
        available = importlib.util.find_spec("pypdf") is not None
        st.caption("PDF 文本扩展：" + ("已安装；提取效果取决于 PDF 文本层" if available else
                                      "未安装；安装 requirements-pdf.txt 后重新启动"))
    a, b = st.columns([1, 1.5], vertical_alignment="bottom")
    chapter = a.selectbox("阅读章节", ["完整文档", *chapters], key="help_chapter")
    query = b.text_input("查找说明", placeholder="输入关键词，例如：备份 或 判重列", key="help_query")
    words = query.casefold().split()
    pool = chapters if chapter == "完整文档" else {chapter: chapters[chapter]}
    visible = {title: body for title, body in pool.items()
               if all(word in body.casefold() for word in words)}
    st.divider()
    if query.strip():
        st.caption(f"当前范围匹配到 {len(visible)} 个章节；清空关键词可恢复阅读。")
    if not visible:
        st.info("没有找到相关说明。可切换到“完整文档”，或缩短关键词。")
        return
    if chapter == "完整文档" and not words:
        st.markdown(intro.partition("\n")[2].strip())
    for body in visible.values():
        st.markdown(body)
