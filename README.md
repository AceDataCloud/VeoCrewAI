# Veo by Ace Data Cloud for CrewAI

<img src="https://raw.githubusercontent.com/AceDataCloud/VeoDify/bba7352e46e66b3afd3b038d944003a26436743f/_assets/icon.jpg" width="64" height="64" alt="Veo" />

Use native CrewAI tools to submit one Veo video generation and query its original task ID. [简体中文](https://github.com/AceDataCloud/VeoCrewAI/blob/main/readme/README_zh_Hans.md)

## Install

From the source checkout, install with `python -m pip install .`. When the first PyPI release is available, install `crewai-veo==0.1.0`.

Copy the raw application API key from the [Applications console](https://platform.acedata.cloud/console/applications) and set `ACEDATACLOUD_API_KEY`. For a restricted key, allow `/veo/videos` and `/veo/tasks`.

## Submit and retrieve the same task

Give an agent `VeoRetrieveTaskTool()` to query tasks. Add `VeoGenerateVideoTool()` after authorizing a generation. Running the following example submits one billable generation.

```python
import json

from veo_crewai import VeoGenerateVideoTool, VeoRetrieveTaskTool

generate = VeoGenerateVideoTool()
retrieve = VeoRetrieveTaskTool()
submission = generate.run(
    prompt="A paper boat drifting down a quiet river",
    model="veo31-fast",
)
if not isinstance(submission, str):
    raise RuntimeError(submission.message)
task_id = json.loads(submission)["task_id"]
result = retrieve.run(task_id=task_id)
print(result)
```

When a result is pending, query the same `task_id` later. A successful terminal result returns its HTTPS media URLs. A timeout can leave the outcome unknown. Check usage history before any new submission.

Choose a Veo model for text, one or two ordered frames, or the ingredients model for one to three references. Set `resolution="4k"` with `veo31`.

[Public API guide](https://docs.acedata.cloud/en/guides/veo/veo_videos) · [Usage history](https://platform.acedata.cloud/console/usages) · [Artwork source](https://github.com/AceDataCloud/VeoDify/blob/bba7352e46e66b3afd3b038d944003a26436743f/_assets/icon.jpg)
