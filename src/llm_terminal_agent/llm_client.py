"""LLM client module for interacting with Ollama API."""

import json
import logging
from typing import Generator, Optional

import requests

from .config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for interacting with Ollama API."""

    def __init__(
        self,
        host: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 300
    ) -> None:
        """
        Initialize Ollama client.

        Args:
            host: Ollama API host URL
            model: Model name to use
            timeout: Request timeout in seconds
        """
        self.host = host or settings.ollama_host
        self.model = model or settings.ollama_model
        self.timeout = timeout
        self.conversation_history: list[dict[str, str]] = []

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        stream: bool = False
    ) -> str:
        """
        Generate response from LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system instructions
            stream: Whether to stream the response

        Returns:
            Generated text response

        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.host}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream
        }

        if system_prompt:
            payload["system"] = system_prompt

        logger.debug(
            f"Sending request to Ollama: model={self.model}, prompt_length={len(prompt)}")
        logger.debug(f"Full payload: {payload}")

        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout,
                stream=stream
            )

            logger.debug(f"Response status code: {response.status_code}")
            logger.debug(f"Response headers: {dict(response.headers)}")

            response.raise_for_status()

            if stream:
                return self._handle_stream_response(response)
            else:
                # Try to parse JSON response
                try:
                    result = response.json()
                    return result.get("response", "")
                except json.JSONDecodeError as json_err:
                    logger.error(f"Failed to parse JSON response: {json_err}")
                    logger.debug(f"Response content: {response.text[:500]}")

                    # If response is plain text, return it directly
                    if response.text:
                        logger.warning(
                            "Received non-JSON response, returning as plain text")
                        return response.text
                    raise

        except requests.RequestException as e:
            logger.error(f"Ollama API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.debug(f"Response status: {e.response.status_code}")
                logger.debug(f"Response body: {e.response.text[:500]}")
            raise

    def _handle_stream_response(self, response: requests.Response) -> str:
        """
        Handle streaming response from Ollama.

        Args:
            response: Streaming HTTP response

        Returns:
            Complete response text
        """
        full_response = ""

        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode("utf-8"))
                    if "response" in chunk:
                        full_response += chunk["response"]
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse streaming chunk: {line}")
                    continue

        return full_response

    def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> Generator[str, None, None]:
        """
        Generate streaming response from LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system instructions

        Yields:
            Response chunks

        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.host}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": True
        }

        if system_prompt:
            payload["system"] = system_prompt

        logger.debug(f"Sending streaming request to Ollama: {payload}")

        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line.decode("utf-8"))
                        if "response" in chunk:
                            yield chunk["response"]
                    except json.JSONDecodeError:
                        logger.warning(
                            f"Failed to parse streaming chunk: {line}")
                        continue

        except requests.RequestException as e:
            logger.error(f"Ollama streaming request failed: {e}")
            raise

    def check_health(self) -> bool:
        """
        Check if Ollama service is available.

        Returns:
            True if service is healthy, False otherwise
        """
        try:
            url = f"{self.host}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            return True
        except requests.RequestException as e:
            logger.error(f"Ollama health check failed: {e}")
            return False

    def list_models(self) -> list[str]:
        """
        List available models in Ollama.

        Returns:
            List of model names

        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.host}/api/tags"

        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
        except requests.RequestException as e:
            logger.error(f"Failed to list models: {e}")
            raise

    def add_to_history(self, role: str, content: str) -> None:
        """
        Add message to conversation history.

        Args:
            role: Message role (user/assistant/system)
            content: Message content
        """
        self.conversation_history.append({"role": role, "content": content})

    def clear_history(self) -> None:
        """Clear conversation history."""
        self.conversation_history.clear()
