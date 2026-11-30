# 在 CrewAI 中使用 Veo

在源码目录运行 `python -m pip install .`。从 [Ace Data Cloud 应用控制台](https://platform.acedata.cloud/console/applications) 复制应用 API Key 后，设置 `ACEDATACLOUD_API_KEY`。如果密钥限制 API，请允许 `/veo/videos` 和 `/veo/tasks`。

将 `VeoRetrieveTaskTool()` 提供给 Agent，即可查询任务。获得生成授权后，可加入 `VeoGenerateVideoTool()`。每次生成返回一个供后续查询的 `task_id`。若仍在处理中，请继续查询原任务 ID。

Veo 支持文生视频、首尾帧以及多图素材生成。选择 `veo31-fast-ingredients` 时传入一到三张参考图。`veo31` 支持 `4k`。

[安装和完整示例](../README.md) · [API 指南](https://docs.acedata.cloud/en/guides/veo/veo_videos)
