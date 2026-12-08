from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic_ai.exceptions import ModelHTTPError

import main


def create_api_error(status_code):
    return ModelHTTPError(
        status_code=status_code,
        model_name="test-model",
        body={"message": "Simulated API error"}
    )


# Replace real API calls and waiting time with controlled simulations.
@pytest.fixture
def mocked_agent(monkeypatch):
    mock = Mock()

    monkeypatch.setattr(main, "agent", mock)
    monkeypatch.setattr(main.time, "sleep", Mock())

    return mock


def test_successful_request(mocked_agent):
    mocked_agent.run_sync.return_value = SimpleNamespace(
        output="There are 100 customers."
    )

    answer = main.run_agent("How many customers are there?")

    assert answer == "There are 100 customers."
    assert mocked_agent.run_sync.call_count == 1
    main.time.sleep.assert_not_called()


# Temporary API errors should trigger a retry.
@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_retry_after_temporary_error(mocked_agent, status_code):
    mocked_agent.run_sync.side_effect = [
        create_api_error(status_code),
        SimpleNamespace(output="Request successful.")
    ]

    answer = main.run_agent("Count customers.")

    assert answer == "Request successful."
    assert mocked_agent.run_sync.call_count == 2
    main.time.sleep.assert_called_once_with(5)


# Persistent failures must not create an infinite retry loop.
def test_retry_limit(mocked_agent):
    mocked_agent.run_sync.side_effect = create_api_error(503)

    answer = main.run_agent("Count customers.")

    assert mocked_agent.run_sync.call_count == 3
    assert main.time.sleep.call_count == 2
    assert "currently unavailable" in answer


# Permanent API errors should not trigger unnecessary retries.
@pytest.mark.parametrize("status_code", [400, 401, 403, 404])
def test_non_retryable_errors(mocked_agent, status_code):
    mocked_agent.run_sync.side_effect = create_api_error(
        status_code
    )

    answer = main.run_agent("Count customers.")

    assert mocked_agent.run_sync.call_count == 1
    assert "currently unavailable" in answer
    main.time.sleep.assert_not_called()


def test_unexpected_error(mocked_agent):
    mocked_agent.run_sync.side_effect = RuntimeError(
        "Unexpected failure"
    )

    answer = main.run_agent("Count customers.")

    assert mocked_agent.run_sync.call_count == 1
    assert "Agent execution failed" in answer
    main.time.sleep.assert_not_called()


# Verify that each agent run has a bounded model request budget.
def test_usage_limit(mocked_agent):
    mocked_agent.run_sync.return_value = SimpleNamespace(
        output="Request successful."
    )

    main.run_agent("Count customers.")

    limits = mocked_agent.run_sync.call_args.kwargs["usage_limits"]

    assert limits.request_limit == 10