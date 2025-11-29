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
            stream: Whether to stream the response (may not work with ngrok)

        Returns:
            Generated text response

        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.host}/api/generate"

        # Build the complete prompt with system instructions
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        # Use stream=false for compatibility with ngrok
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False  # Ngrok buffers streaming responses
        }

        logger.debug(
            f"Sending request to Ollama: model={self.model}, prompt_length={len(full_prompt)}")

        if logger.isEnabledFor(logging.DEBUG):
            logger.debug(f"Full payload: {payload}")

        try:
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout,
                stream=True  # MUST be True to read chunked responses properly
            )

            logger.debug(f"Response status code: {response.status_code}")
            logger.debug(f"Response headers: {dict(response.headers)}")

            response.raise_for_status()

            # Read all chunks manually
            chunks = []
            chunk_count = 0
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    chunk_count += 1
                    logger.debug(
                        f"Received chunk {chunk_count}, size: {len(chunk)} bytes")
                    chunks.append(chunk)

            logger.debug(f"Total chunks received: {chunk_count}")

            response_content = b''.join(chunks).decode('utf-8')
            logger.debug(f"Response content length: {len(response_content)}")
            logger.debug(f"Response preview: {response_content[:200]}")

            if not response_content:
                logger.error(
                    "Empty response body received after reading all chunks")
                logger.error("This may be a ngrok buffering issue")
                raise ValueError("Empty response from Ollama API")

            # Parse JSON response
            try:
                result = json.loads(response_content)
                response_text = result.get("response", "")
                logger.debug(
                    f"Extracted response length: {len(response_text)}")
                return response_text
            except json.JSONDecodeError as json_err:
                logger.error(f"Failed to parse JSON response: {json_err}")
                logger.debug(f"Raw response: {response_content[:500]}")

                # If response is plain text, return it directly
                if response_content:
                    logger.warning(
                        "Received non-JSON response, returning as plain text")
                    return response_content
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
        line_count = 0
        buffer = ""

        logger.debug("Starting to read streaming response...")

        # Try iter_content first as it's more reliable for chunked responses
        for chunk in response.iter_content(chunk_size=None, decode_unicode=True):
            if chunk:
                buffer += chunk
                # Process complete lines from buffer
                while '\n' in buffer:
                    line, buffer = buffer.split('\n', 1)
                    if line.strip():
                        line_count += 1
                        logger.debug(
                            f"Received line {line_count}: {line[:100]}")
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                full_response += data["response"]

                            # Check if this is the final chunk
                            if data.get("done", False):
                                logger.debug(
                                    f"Received 'done' signal. Total response length: {len(full_response)}")
                                break

                        except json.JSONDecodeError as e:
                            logger.warning(
                                f"Failed to parse streaming chunk: {line[:200]}")
                            logger.debug(f"JSONDecodeError: {e}")
                            continue

        # Process any remaining data in buffer
        if buffer.strip():
            logger.debug(f"Processing final buffer: {buffer[:100]}")
            try:
                data = json.loads(buffer)
                if "response" in data:
                    full_response += data["response"]
            except json.JSONDecodeError:
                pass

        logger.debug(
            f"Stream complete. Received {line_count} lines, total response length: {len(full_response)}")

        if not full_response:
            logger.warning("No response text extracted from stream")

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
