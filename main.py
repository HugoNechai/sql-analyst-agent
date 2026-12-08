import logging
import time

from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.usage import UsageLimits

from agent import agent


logger = logging.getLogger(__name__)

MAX_RETRIES = 2
RETRY_DELAY = 5


def run_agent(question: str) -> str:
    logger.info("User question: %r", question)

    # Retry temporary API failures without creating an infinite loop.
    for attempt in range(MAX_RETRIES + 1):
        try:
            logger.info("Agent attempt: %s", attempt + 1)

            # Limit model requests within each agent run.
            result = agent.run_sync(
                question,
                usage_limits=UsageLimits(request_limit=10)
            )

            logger.info("Final answer: %r", result.output)

            return result.output

        except ModelHTTPError as error:
            logger.error("API error: %s", error.status_code)

            # Retry only temporary server errors and rate limits.
            retryable = (
                error.status_code == 429
                or error.status_code >= 500
            )

            if retryable and attempt < MAX_RETRIES:
                logger.warning("Retrying agent request")
                time.sleep(RETRY_DELAY)
                continue

            return "The model is currently unavailable. Please try again later."

        except Exception as error:
            logger.exception("Agent execution failed")

            return f"Agent execution failed: {error}"

    return "The agent could not complete the request."


def main():
    print("SQL Analyst Agent")
    print("Ask questions about the e-commerce database.")
    print("Type 'exit' to quit.\n")

    # Keep the agent available for multiple user requests.
    while True:
        question = input("You: ").strip()

        if question.lower() == "exit":
            break

        if not question:
            continue

        answer = run_agent(question)
        print(f"\nAgent: {answer}\n")


if __name__ == "__main__":
    main()