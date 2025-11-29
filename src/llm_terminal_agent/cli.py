"""CLI module for LLM Terminal Agent."""

import logging
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.logging import RichHandler
from rich.panel import Panel
from rich.prompt import Confirm
from rich.table import Table

from .agent import AgentConfig, LLMTerminalAgent
from .config import get_log_file_path, settings
from .executor import ExecutionResult
from .llm_client import OllamaClient

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """
    Setup logging configuration.

    Args:
        verbose: Enable verbose logging
    """
    log_level = logging.DEBUG if verbose else getattr(
        logging, settings.log_level)

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        handlers=[
            RichHandler(
                console=console,
                rich_tracebacks=True,
                show_time=False,
                show_path=False
            )
        ]
    )

    # File handler
    log_file = get_log_file_path()
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    file_handler.setFormatter(file_formatter)
    logging.getLogger().addHandler(file_handler)


@click.group()
@click.version_option(version="0.1.0")
def cli() -> None:
    """🤖 LLM Terminal Agent - AI-powered terminal assistant."""
    pass


@cli.command()
@click.argument("task")
@click.option(
    "--model",
    default=settings.ollama_model,
    help="Ollama model to use"
)
@click.option(
    "--max-iterations",
    default=settings.max_iterations,
    help="Maximum number of iterations"
)
@click.option(
    "--auto-approve",
    is_flag=True,
    default=settings.auto_approve,
    help="Auto-approve all commands without confirmation"
)
@click.option(
    "--disable-safety",
    is_flag=True,
    help="Disable safety checks (not recommended)"
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Enable verbose output"
)
def run(
    task: str,
    model: str,
    max_iterations: int,
    auto_approve: bool,
    disable_safety: bool,
    verbose: bool
) -> None:
    """Execute a task using LLM assistance."""
    setup_logging(verbose)

    # Welcome banner
    console.print(Panel.fit(
        f"[bold blue]🤖 LLM Terminal Agent[/bold blue]\n"
        f"[dim]Model: {model}[/dim]",
        border_style="blue"
    ))

    # Check Ollama health
    client = OllamaClient(model=model)
    if not client.check_health():
        console.print("[red]❌ Ollama service is not available[/red]")
        console.print(
            "[yellow]Please ensure Ollama is running: ollama serve[/yellow]")
        sys.exit(1)

    # Display task
    console.print(f"\n[bold]Task:[/bold] {task}\n")

    # Safety warning
    if disable_safety:
        console.print(Panel(
            "[bold red]⚠️  SAFETY CHECKS DISABLED ⚠️[/bold red]\n"
            "Commands will not be validated for safety.\n"
            "Use with extreme caution!",
            border_style="red"
        ))
        if not Confirm.ask("Continue with safety checks disabled?"):
            console.print("[yellow]Aborted[/yellow]")
            return

    # Auto-approve warning
    if auto_approve:
        console.print(Panel(
            "[bold yellow]⚠️  AUTO-APPROVE ENABLED ⚠️[/bold yellow]\n"
            "All commands will be executed without confirmation.",
            border_style="yellow"
        ))
        if not Confirm.ask("Continue with auto-approve?"):
            console.print("[yellow]Aborted[/yellow]")
            return

    # Create agent
    config = AgentConfig(
        model=model,
        max_iterations=max_iterations,
        auto_approve=auto_approve,
        enable_safety=not disable_safety,
        verbose=verbose
    )
    agent = LLMTerminalAgent(config)

    # Define callback for iteration updates
    def iteration_callback(
        iteration: int,
        command: Optional[str],
        result: Optional[ExecutionResult],
        llm_response: str
    ) -> None:
        """Handle iteration updates."""
        console.print(
            f"\n[bold cyan]═══ Iteration {iteration} ═══[/bold cyan]\n")

        # Show LLM explanation
        if llm_response and command:
            explanation = agent.parser.extract_explanation(
                llm_response, command)
            if explanation:
                console.print(f"[dim]{explanation}[/dim]\n")

        # Show command
        if command:
            console.print(Panel(
                f"[bold green]{command}[/bold green]",
                title="Command",
                border_style="green"
            ))

            # Ask for approval if not auto-approve
            if not auto_approve:
                if not Confirm.ask("\n[yellow]Execute this command?[/yellow]"):
                    console.print("[red]❌ Command rejected by user[/red]")
                    raise KeyboardInterrupt("User rejected command")

        # Show results
        if result:
            if result.success:
                console.print(
                    f"\n[green]✅ Success[/green] (exit code: {result.return_code})")
            else:
                console.print(
                    f"\n[red]❌ Failed[/red] (exit code: {result.return_code})")

            if result.stdout:
                console.print(Panel(
                    result.stdout[:500],
                    title="Output",
                    border_style="blue"
                ))

            if result.stderr:
                console.print(Panel(
                    result.stderr[:500],
                    title="Errors",
                    border_style="red"
                ))

        # Show completion message
        elif not command:
            console.print(Panel(
                llm_response,
                title="[green]Task Complete[/green]",
                border_style="green"
            ))

    # Execute task
    try:
        results = agent.execute_task(task, callback=iteration_callback)

        # Display summary
        console.print(f"\n[bold cyan]═══ Execution Summary ═══[/bold cyan]\n")
        summary = agent.get_execution_summary()

        summary_table = Table(show_header=False, box=None)
        summary_table.add_column(style="cyan")
        summary_table.add_column(style="white")

        summary_table.add_row("Total Iterations:", str(summary["iterations"]))
        summary_table.add_row("Commands Executed:",
                              str(summary["commands_executed"]))
        summary_table.add_row(
            "Successful:", f"[green]{summary['successful_commands']}[/green]")
        summary_table.add_row(
            "Failed:", f"[red]{summary['failed_commands']}[/red]")
        summary_table.add_row(
            "Success Rate:", f"{summary['success_rate']:.1f}%")
        summary_table.add_row(
            "Task Status:",
            "[green]Complete ✅[/green]" if summary["task_complete"]
            else "[yellow]Incomplete ⚠️[/yellow]"
        )

        console.print(summary_table)

        if summary["task_complete"]:
            console.print(
                "\n[bold green]🎉 Task completed successfully![/bold green]")
        else:
            console.print(
                "\n[bold yellow]⚠️  Task may be incomplete[/bold yellow]")

    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Execution interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]❌ Error: {e}[/red]")
        if verbose:
            console.print_exception()
        sys.exit(1)


@cli.command()
def models() -> None:
    """List available Ollama models."""
    setup_logging()

    client = OllamaClient()

    if not client.check_health():
        console.print("[red]❌ Ollama service is not available[/red]")
        sys.exit(1)

    try:
        model_list = client.list_models()

        if not model_list:
            console.print("[yellow]No models found[/yellow]")
            console.print("[dim]Download a model: ollama pull llama2[/dim]")
            return

        console.print("[bold]Available Models:[/bold]\n")

        table = Table(show_header=True)
        table.add_column("Model Name", style="cyan")

        for model in model_list:
            table.add_row(model)

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error listing models: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option("--verbose", is_flag=True, help="Enable verbose output")
def test_stream(verbose: bool) -> None:
    """Test streaming response from Ollama."""
    setup_logging(verbose)

    console.print("[bold]Testing Streaming Response[/bold]\n")

    import requests

    url = f"{settings.ollama_host}/api/generate"
    payload = {
        "model": settings.ollama_model,
        "prompt": "Count from 1 to 5, one number per line.",
        "stream": True
    }

    console.print(f"[dim]Sending request to: {url}[/dim]")
    console.print(f"[dim]Model: {settings.ollama_model}[/dim]\n")

    try:
        response = requests.post(url, json=payload, stream=True, timeout=60)
        response.raise_for_status()

        console.print(
            "[green]✅ Connection successful, reading stream...[/green]\n")

        line_count = 0
        full_text = ""

        for line in response.iter_lines():
            if line:
                line_count += 1
                console.print(f"[dim]Line {line_count}:[/dim] {line[:200]}")

                try:
                    import json
                    chunk = json.loads(line.decode("utf-8"))
                    if "response" in chunk:
                        text = chunk["response"]
                        full_text += text
                        console.print(f"[cyan]Text:[/cyan] {repr(text)}")
                    if chunk.get("done"):
                        console.print(
                            "[green]Stream complete (done=true)[/green]")
                        break
                except json.JSONDecodeError as e:
                    console.print(f"[red]JSON Error: {e}[/red]")

        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Lines received: {line_count}")
        console.print(f"  Total text length: {len(full_text)}")
        console.print(f"\n[bold]Full response:[/bold]")
        console.print(
            Panel(full_text if full_text else "[red]Empty[/red]", border_style="blue"))

    except Exception as e:
        console.print(f"[red]❌ Error: {e}[/red]")
        if verbose:
            console.print_exception()


@cli.command()
@click.option("--verbose", is_flag=True, help="Enable verbose output")
def test_generation(verbose: bool) -> None:
    """Test LLM generation with detailed output."""
    setup_logging(verbose)

    console.print("[bold]Testing LLM Generation[/bold]\n")

    client = OllamaClient()

    # Test prompt
    test_prompt = "Say exactly: 'Hello from Ollama'"

    console.print(f"[dim]Sending prompt: {test_prompt}[/dim]\n")

    try:
        console.print("[yellow]Waiting for response...[/yellow]")
        response = client.generate(test_prompt, stream=False)

        console.print("\n[green]✅ Response received:[/green]")
        console.print(
            Panel(response, title="LLM Response", border_style="green"))

    except Exception as e:
        console.print(f"\n[red]❌ Error: {e}[/red]")
        if verbose:
            console.print_exception()


@cli.command()
@click.option("--verbose", is_flag=True, help="Enable verbose output")
def check(verbose: bool) -> None:
    """Check system health and configuration."""
    setup_logging(verbose)

    console.print("[bold]System Health Check[/bold]\n")

    # Check Ollama
    client = OllamaClient()

    console.print(
        f"[dim]Testing connection to: {settings.ollama_host}[/dim]\n")

    ollama_healthy = client.check_health()

    if ollama_healthy:
        console.print("[green]✅ Ollama service is running[/green]")
    else:
        console.print("[red]❌ Ollama service is not available[/red]")
        console.print(
            f"[yellow]⚠️  Attempted to connect to: {settings.ollama_host}[/yellow]")
        console.print("\n[dim]Troubleshooting:[/dim]")
        console.print("  1. Verify the ngrok URL is correct")
        console.print("  2. Check if Google Colab is still running")
        console.print(
            "  3. Test manually: curl -s {}/api/tags".format(settings.ollama_host))
        return

    # Check models
    if ollama_healthy:
        try:
            models = client.list_models()
            console.print(f"[green]✅ Found {len(models)} model(s)[/green]")
            if models:
                console.print(
                    f"[dim]Available models: {', '.join(models)}[/dim]")
        except Exception as e:
            console.print(f"[yellow]⚠️  Could not list models: {e}[/yellow]")

    # Test a simple generation
    if ollama_healthy:
        console.print("\n[bold]Testing generation...[/bold]")
        try:
            response = client.generate(
                "Say 'test successful' and nothing else", stream=False)
            if response:
                console.print(f"[green]✅ Generation test successful[/green]")
                console.print(f"[dim]Response: {response[:100]}[/dim]")
            else:
                console.print(
                    "[yellow]⚠️  Empty response from generation test[/yellow]")
        except Exception as e:
            console.print(f"[red]❌ Generation test failed: {e}[/red]")

    # Check configuration
    console.print(f"\n[bold]Configuration:[/bold]")
    console.print(f"  Ollama Host: {settings.ollama_host}")
    console.print(f"  Default Model: {settings.ollama_model}")
    console.print(f"  Max Iterations: {settings.max_iterations}")
    console.print(f"  Command Timeout: {settings.command_timeout}s")
    console.print(
        f"  Safety Checks: {'Enabled' if settings.enable_safety_checks else 'Disabled'}")

    # Check log file
    log_file = get_log_file_path()
    console.print(f"\n[bold]Log File:[/bold] {log_file}")


def main() -> None:
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
