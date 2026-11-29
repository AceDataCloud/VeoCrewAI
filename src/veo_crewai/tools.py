"""Veo input contracts and native CrewAI generation and query tools."""

from __future__ import annotations

import json
from typing import Any, Literal

from crewai.tools.tool_failure import ToolFailure
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, model_validator

from ._base import RetrieveTaskInput, ServiceTool, https_urls


class StrictInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VeoInput(StrictInput):
    prompt: str = Field(min_length=1, description="Describe the video to generate.")
    model: Literal[
        "veo3", "veo3-fast", "veo31", "veo31-fast", "veo31-fast-ingredients"
    ] = "veo31-fast"
    image_urls: list[AnyHttpUrl] | None = Field(
        default=None,
        min_length=1,
        max_length=3,
        description="Public first and optional last frame URLs, or one to three ingredient URLs.",
    )
    aspect_ratio: Literal["16:9", "9:16"] = "16:9"
    resolution: Literal["1080p", "4k", "gif"] | None = Field(
        default=None, description="Omit for default 720p. Select 4k only with veo31."
    )

    @model_validator(mode="after")
    def validate_model_parameters(self):
        if self.resolution == "4k" and self.model != "veo31":
            raise ValueError("4k requires the veo31 model")
        if self.model == "veo31-fast-ingredients":
            if not self.image_urls:
                raise ValueError(
                    "The ingredients model requires one to three image URLs"
                )
        elif self.image_urls and len(self.image_urls) > 2:
            raise ValueError("Frame generation accepts at most two ordered image URLs")
        return self


def _generation_payload(args: dict[str, Any]) -> dict[str, Any]:
    if args["model"] == "veo31-fast-ingredients":
        action = "ingredients2video"
    else:
        action = "image2video" if args.get("image_urls") else "text2video"
    return {**args, "action": action, "async": True}


class _VeoTool(ServiceTool):
    service = "Veo"
    task_path = "/veo/tasks"

    def _media_urls(self, result: dict[str, Any]) -> list[str]:
        data = result.get("data")
        items = (
            [item for item in data if isinstance(item, dict)]
            if isinstance(data, list)
            else [result]
        )
        return https_urls([item.get("video_url") for item in items])


class VeoGenerateVideoTool(_VeoTool):
    name: str = "Veo by Ace Data Cloud - Generate Video"
    description: str = (
        "Submit one billable Veo generation. Save the task_id and pass it to the retrieval tool. "
        "Inspect usage history before resubmitting an uncertain request."
    )
    args_schema: type[BaseModel] = VeoInput
    max_usage_count: int | None = 1

    def _run(self, **parameters: Any) -> str | ToolFailure:
        args = VeoInput.model_validate(parameters).model_dump(
            mode="json", exclude_none=True
        )
        body = self._request("/veo/videos", _generation_payload(args))
        result = self._normalize(body, "", retrieved=False)
        return result if isinstance(result, ToolFailure) else json.dumps(result)


class VeoRetrieveTaskTool(_VeoTool):
    name: str = "Veo by Ace Data Cloud - Retrieve Task"
    description: str = "Read an existing Veo task by its original ID, optionally waiting up to 240 seconds."
    args_schema: type[BaseModel] = RetrieveTaskInput

    def _run(self, task_id: str, wait_seconds: int = 0) -> str | ToolFailure:
        return self._retrieve(task_id, wait_seconds)
