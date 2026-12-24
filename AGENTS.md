# 综合工作流维护说明
先读 README.md 与当前任务对应的 skills/<name>/SKILL.md。只改本仓库，项目资料仅在授权范围内本地读。不要根据旧任务恢复生成、发送图片或移动成品。用户指定交付优先，不用教程代替成品。

开发走独立分支。仅提交脱敏经验和合成测试数据。每条方法说明触发条件、最小动作、例外和反例，别把具体画布、配色或评分提升为通则。测试 `python -X utf8 -m unittest discover -s tests -v`，再跑 `python -X utf8 art.py bench`。更新版本须同步 frontmatter、art.py、release.py 与文档；检查导出目录无隐私数据。完成代码审核再打标签。不从发布目录反向覆盖正式技能。
