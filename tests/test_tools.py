"""Exercise the wire contract and same-task boundaries with a controlled HTTP transport."""

import json
from unittest.mock import patch

import httpx
import pytest
from crewai.tools.tool_failure import ToolFailure
from pydantic import ValidationError

from veo_crewai import VeoGenerateVideoTool, VeoRetrieveTaskTool
from veo_crewai._base import ServiceHTTPError


def response(payload, status=200):
    return httpx.Response(status, json=payload)


@pytest.mark.parametrize(
    "input_args, expected",
    [
        (
            {
                "model": "veo31-fast-ingredients",
                "image_urls": [
                    "https://example.org/first.png",
                    "https://example.org/last.png",
                ],
            },
            {
                "model": "veo31-fast-ingredients",
                "image_urls": [
                    "https://example.org/first.png",
                    "https://example.org/last.png",
                ],
                "aspect_ratio": "16:9",
                "action": "ingredients2video",
            },
        ),
        ({}, {"model": "veo31-fast", "aspect_ratio": "16:9", "action": "text2video"}),
        (
            {
                "model": "veo31",
                "image_urls": [
                    "https://example.org/first.png",
                    "https://example.org/last.png",
                ],
                "resolution": "4k",
            },
            {
                "model": "veo31",
                "image_urls": [
                    "https://example.org/first.png",
                    "https://example.org/last.png",
                ],
                "aspect_ratio": "16:9",
                "resolution": "4k",
                "action": "image2video",
            },
        ),
    ],
)
def test_generation_submits_exactly_once(input_args, expected):
    tool = VeoGenerateVideoTool(api_key="fixture-secret")
    with patch(
        "httpx.Client.post", return_value=response({"task_id": "same-id"})
    ) as post:
        result = json.loads(tool.run(prompt="Quiet sunrise", **input_args))
    post.assert_called_once()
    assert post.call_args.args[0] == "https://api.acedata.cloud/veo/videos"
    assert post.call_args.kwargs["json"] == {
        "prompt": "Quiet sunrise",
        "async": True,
        **expected,
    }
    assert result["task_id"] == "same-id" and result["status"] == "pending"
    assert "fixture-secret" not in str(tool.model_dump())
    assert "api_key" not in tool.args_schema.model_fields


@pytest.mark.parametrize(
    "invalid",
    [
        {"model": "veo31-fast-ingredients"},
        {"resolution": "4k"},
        {
            "image_urls": [
                "https://example.org/first.png",
                "https://example.org/last.png",
                "https://example.org/first.png",
            ]
        },
    ],
)
def test_invalid_arguments_fail_before_submission(invalid):
    tool = VeoGenerateVideoTool(api_key="fixture-secret")
    with patch("httpx.Client.post") as post, pytest.raises(ValueError) as error:
        tool.run(prompt="quiet sunrise", **invalid)
    assert isinstance(error.value.__cause__ or error.value, ValidationError)
    post.assert_not_called()


def test_pending_and_terminal_queries_use_the_same_task():
    tool = VeoRetrieveTaskTool(api_key="fixture-secret")
    service_result = {
        "success": True,
        "data": [{"video_url": "https://example.org/reference.mp4"}],
    }
    pending = {"id": "same-id", "response": service_result}
    completed = {**pending, "finished_at": 10.1}
    with patch(
        "httpx.Client.post", side_effect=[response(pending), response(completed)]
    ) as post:
        first = json.loads(tool.run(task_id="same-id"))
        second = json.loads(tool.run(task_id="same-id"))
    assert first["status"] == "pending" and first["media_urls"] == []
    assert second["status"] == "succeeded" and second["media_urls"] == [
        "https://example.org/reference.mp4"
    ]
    assert [call.args[0] for call in post.call_args_list] == [
        "https://api.acedata.cloud/veo/tasks"
    ] * 2
    assert [call.kwargs["json"] for call in post.call_args_list] == [
        {"action": "retrieve", "id": "same-id"}
    ] * 2


def test_failure_and_rate_limit_are_distinct():
    retrieve = VeoRetrieveTaskTool(api_key="fixture-secret")
    failed = {"id": "same-id", "finished_at": 1, "response": {"success": False}}
    with patch("httpx.Client.post", return_value=response(failed)) as post:
        failure = retrieve.run(task_id="same-id")
    assert isinstance(failure, ToolFailure)
    assert failure.retryable is False
    post.assert_called_once()
    with (
        patch(
            "httpx.Client.post", return_value=response({"error": "limited"}, 429)
        ) as post,
        pytest.raises(ServiceHTTPError) as error,
    ):
        retrieve.run(task_id="same-id")
    assert error.value.status_code == 429
    post.assert_called_once()
