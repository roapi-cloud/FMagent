#!/usr/bin/env python3
"""FM Agent CLI - Interactive coding assistant like Claude Code or OpenHands."""

from __future__ import annotations

import asyncio
import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
import logging

import click
import dotenv
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich.live import Live
from rich.spinner import Spinner
from rich.markdown import Markdown

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from fm_agent import (
    SWEBenchAgent,
    MultiAgentManager,
    OpenAILitellmGeneratingAgent,
    AnthropicLitellmGeneratingAgent,
    GeminiLitellmGeneratingAgent,
    DeepseekLitellmGeneratingAgent,
    ReActAgent,
    AgentTaskSpec,
    AgentRunResult,
)
from fm_agent.tools import tools_registry

# Setup logging
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

console = Console()


class FMAgentCLI:
    """Interactive CLI for FM Agent coding tasks."""

    def __init__(self, model_provider: str = "deepseek", model_name: str = "deepseek/deepseek-chat", agent_type: str = "swe_bench", dry_run: bool = True):
        self.model_provider = model_provider
        self.model_name = model_name
        self.agent_type = agent_type
        self.dry_run = dry_run
        self.agent = None
        self.conversation_history = []
        self.working_directory = Path.cwd()
        self.temp_dir = None

        # Load environment variables
        dotenv.load_dotenv()

        # Initialize agent
        self._init_agent()

    def _init_agent(self):
        """Initialize the appropriate agent based on configuration."""
        # Check if API keys are available
        has_openai = bool(os.getenv("OPENAI_API_KEY"))
        has_anthropic = bool(os.getenv("ANTHROPIC_API_KEY"))
        has_gemini = bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"))
        has_deepseek = bool(os.getenv("DEEPSEEK_API_KEY"))

        # Print diagnostic information
        console.print("[dim]🔍 API Key Status:[/dim]")
        console.print(f"  [dim]• OpenAI: {'✅' if has_openai else '❌'} ({len(os.getenv('OPENAI_API_KEY', ''))} chars)[/dim]")
        console.print(f"  [dim]• Anthropic: {'✅' if has_anthropic else '❌'} ({len(os.getenv('ANTHROPIC_API_KEY', ''))} chars)[/dim]")
        console.print(f"  [dim]• Gemini: {'✅' if has_gemini else '❌'} ({len(os.getenv('GOOGLE_API_KEY', ''))} chars)[/dim]")
        console.print(f"  [dim]• DeepSeek: {'✅' if has_deepseek else '❌'} ({len(os.getenv('DEEPSEEK_API_KEY', ''))} chars)[/dim]")

        # Use dry_run parameter if explicitly set, otherwise auto-detect
        if self.dry_run is True:
            use_dry_run = True
            console.print("[yellow]⚠️[/yellow] Dry-run mode enabled.")
        elif self.dry_run is False:
            use_dry_run = False
            if not (has_openai or has_anthropic or has_gemini or has_deepseek):
                console.print("[red]⚠️[/red] No API keys found but dry-run is disabled. Agent may fail to work properly.")
        else:
            # Auto-detect mode
            use_dry_run = not (has_openai or has_anthropic or has_gemini or has_deepseek)
            if use_dry_run:
                console.print("[yellow]⚠️[/yellow] No API keys found. Using dry-run mode for demonstration.")
                console.print("[dim]Set OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, or DEEPSEEK_API_KEY to enable live AI responses.[/dim]")

        # Model compatibility check
        model_provider = self.model_provider
        console.print(f"[dim]🔧 Model Provider: {model_provider}[/dim]")

        # Check if the selected model is compatible with available keys
        model_compatible = False
        if model_provider == "openai" and has_openai:
            model_compatible = True
        elif model_provider == "anthropic" and has_anthropic:
            model_compatible = True
        elif model_provider == "gemini" and has_gemini:
            model_compatible = True
        elif model_provider == "deepseek" and has_deepseek:
            model_compatible = True

        if not model_compatible and not use_dry_run:
            console.print(f"[red]⚠️[/red] Model provider '{model_provider}' may not be compatible with available API keys.")
            console.print(f"[dim]Expected API key: {model_provider.upper()}_API_KEY[/dim]")

        try:
            if self.agent_type == "swe_bench":
                self.agent = SWEBenchAgent(
                    name="fm-cli-agent",
                    model=self.model_name,
                    agent_type="supervisor",
                    temperatures=(0.1,),
                    max_tokens=8192,
                    dry_run=use_dry_run
                )
            elif self.agent_type == "multi_agent":
                self.agent = MultiAgentManager(
                    name="fm-cli-agent",
                    model=self.model_name,
                    agent_type="supervisor",
                    temperatures=(0.1,),
                    max_tokens=4096,
                    dry_run=use_dry_run
                )
            elif self.agent_type == "react":
                self.agent = ReActAgent(
                    name="fm-cli-agent",
                    model=self.model_name,
                    temperatures=(0.1,),
                    max_tokens=4096,
                    dry_run=use_dry_run
                )
            else:
                # Fallback to single agent
                if self.model_provider == "openai":
                    self.agent = OpenAILitellmGeneratingAgent(
                        name="fm-cli-agent",
                        model=self.model_name,
                        temperatures=(0.1, 0.3),
                        max_tokens=4096,
                        dry_run=use_dry_run
                    )
                elif self.model_provider == "anthropic":
                    self.agent = AnthropicLitellmGeneratingAgent(
                        name="fm-cli-agent",
                        model=self.model_name,
                        temperatures=(0.1, 0.3),
                        max_tokens=4096,
                        dry_run=use_dry_run
                    )
                elif self.model_provider == "gemini":
                    self.agent = GeminiLitellmGeneratingAgent(
                        name="fm-cli-agent",
                        model=self.model_name,
                        temperatures=(0.1, 0.3),
                        max_tokens=4096,
                        dry_run=use_dry_run
                    )
                elif self.model_provider == "deepseek":
                    self.agent = DeepseekLitellmGeneratingAgent(
                        name="fm-cli-agent",
                        model="deepseek/deepseek-chat",  # Use correct format
                        temperatures=(0.1, 0.3),
                        max_tokens=4096,
                        dry_run=use_dry_run
                    )
                else:
                    raise ValueError(f"Unsupported model provider: {self.model_provider}")

            mode = "dry-run" if use_dry_run else "live"
            # Display model info correctly - for some providers, model_name already includes provider prefix
            if "/" in self.model_name:
                model_display = self.model_name
            else:
                model_display = f"{self.model_provider}/{self.model_name}"
            console.print(f"[green]✓[/green] Initialized {self.agent_type} agent with {model_display} ({mode} mode)")

        except Exception as e:
            console.print(f"[red]✗[/red] Failed to initialize agent: {e}")
            console.print("[yellow]Falling back to dry-run mode[/yellow]")
            self.agent = OpenAILitellmGeneratingAgent(
                name="fm-cli-agent",
                model="gpt-4o-mini",
                temperatures=(0.1,),
                max_tokens=4096,
                dry_run=True
            )

    async def run_task(self, task_description: str, context: Optional[Dict[str, Any]] = None) -> AgentRunResult:
        """Run a coding task with the agent."""
        if context is None:
            context = {}

        # Add working directory and repository info
        context.update({
            "working_directory": str(self.working_directory),
            "repo_root": str(self.working_directory),
            "project_path": str(self.working_directory),
        })

        # Try to detect if this is a Git repository
        if (self.working_directory / ".git").exists():
            context["is_git_repo"] = True
            # Get current branch
            try:
                import subprocess
                result = subprocess.run(
                    ["git", "branch", "--show-current"],
                    cwd=self.working_directory,
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    context["git_branch"] = result.stdout.strip()
            except:
                pass
        else:
            context["is_git_repo"] = False

        task_spec = AgentTaskSpec(
            task_id=f"cli_task_{len(self.conversation_history)}",
            objective=task_description,
            context=context,
            max_steps=10
        )

        console.print(f"[blue]🤖[/blue] Processing task: {task_description[:100]}{'...' if len(task_description) > 100 else ''}")

        with console.status("[bold green]Agent is thinking...") as status:
            try:
                result = await self.agent.run(task_spec)
                status.update("[bold green]Task completed!")
            except Exception as e:
                console.print(f"[red]✗[/red] Task failed: {e}")
                # Return a basic error result
                result = AgentRunResult(
                    task_id=task_spec.task_id,
                    candidates=[],
                    success=False,
                    error=str(e)
                )

        # Store in conversation history
        self.conversation_history.append({
            "task": task_description,
            "result": result,
            "context": context
        })

        return result

    def display_result(self, result: AgentRunResult):
        """Display the agent result in a nice format."""
        if not result.success:
            console.print(Panel.fit(
                f"[red]Task Failed[/red]\n\n{result.error}",
                title="❌ Error",
                border_style="red"
            ))
            return

        if not result.candidates:
            console.print(Panel.fit(
                "[yellow]No candidates generated[/yellow]",
                title="⚠️ Warning",
                border_style="yellow"
            ))
            return

        # Display the best candidate
        best_candidate = result.candidates[0]

        # Check if the result contains code blocks
        content = best_candidate.content
        if "```" in content:
            # Try to render as markdown
            try:
                markdown = Markdown(content)
                console.print(Panel.fit(
                    markdown,
                    title="📝 Agent Response",
                    border_style="blue"
                ))
            except:
                # Fallback to plain text
                console.print(Panel.fit(
                    content,
                    title="📝 Agent Response",
                    border_style="blue"
                ))

            # Try to extract and create files from code blocks
            self._extract_and_create_files(content)
        else:
            console.print(Panel.fit(
                content,
                title="📝 Agent Response",
                border_style="blue"
            ))

        # Show metadata if available
        metadata = best_candidate.metadata
        if metadata:
            meta_info = []
            if "agent_type" in metadata:
                meta_info.append(f"Agent: {metadata['agent_type']}")
            if "model" in metadata:
                meta_info.append(f"Model: {metadata['model']}")
            if "has_code_changes" in metadata:
                meta_info.append(f"Code changes: {'Yes' if metadata['has_code_changes'] else 'No'}")

            if meta_info:
                console.print(f"[dim]{' | '.join(meta_info)}[/dim]")

    def _extract_and_create_files(self, content: str):
        """Extract code blocks from content and attempt to create files."""
        import re

        # Find all code blocks with optional language specification
        code_blocks = re.findall(r'```(\w+)?\n(.*?)\n```', content, re.DOTALL)

        if not code_blocks:
            return

        console.print(f"\n[blue]📁[/blue] Found {len(code_blocks)} code block(s) in response")

        for i, (language, code) in enumerate(code_blocks, 1):
            # Try to infer filename from the code content or context
            filename = self._infer_filename(code, language, content)

            if filename:
                # Ask user if they want to create the file
                if Confirm.ask(f"[yellow]Create file '{filename}' with the extracted code?[/yellow]"):
                    try:
                        filepath = self.working_directory / filename
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write(code.strip())
                        console.print(f"[green]✓[/green] Created file: {filepath}")
                    except Exception as e:
                        console.print(f"[red]✗[/red] Failed to create file {filename}: {e}")
                else:
                    console.print(f"[dim]Skipped creating {filename}[/dim]")
            else:
                console.print(f"[yellow]⚠️[/yellow] Could not infer filename for code block {i}")

    def _infer_filename(self, code: str, language: str, full_content: str) -> Optional[str]:
        """Try to infer a filename from code content and context."""
        # Look for common patterns in the surrounding text
        lines = full_content.split('\n')

        # Search for filename mentions in nearby lines
        for line in lines:
            line = line.strip()
            if 'file' in line.lower() and ('create' in line.lower() or 'new' in line.lower()):
                # Extract filename from patterns like "Create a new file hello.py"
                words = line.split()
                for word in words:
                    if word.endswith(('.py', '.js', '.ts', '.java', '.cpp', '.c', '.go', '.rs', '.php', '.rb')):
                        return word

        # Look for class/function definitions to infer filename
        first_lines = code.strip().split('\n')[:5]
        for line in first_lines:
            line = line.strip()
            # Python class/function
            if language == 'python' or not language:
                if line.startswith('class ') or line.startswith('def '):
                    # Extract name and create filename
                    parts = line.split()
                    if len(parts) >= 2:
                        name = parts[1].split('(')[0]  # Remove parameters
                        return f"{name.lower()}.py"
                elif line.startswith('import ') or line.startswith('from '):
                    # This looks like a Python file
                    return "script.py"

        # Default filename based on language
        if language:
            extension_map = {
                'python': 'py',
                'javascript': 'js',
                'typescript': 'ts',
                'java': 'java',
                'cpp': 'cpp',
                'c': 'c',
                'go': 'go',
                'rust': 'rs',
                'php': 'php',
                'ruby': 'rb',
                'html': 'html',
                'css': 'css',
                'json': 'json',
                'yaml': 'yaml',
                'yml': 'yml',
                'xml': 'xml',
                'sql': 'sql',
                'bash': 'sh',
                'shell': 'sh'
            }
            ext = extension_map.get(language, 'txt')
            return f"code.{ext}"

        return None

    async def interactive_mode(self):
        """Run the CLI in interactive mode."""
        console.print(Panel.fit(
            "[bold blue]FM Agent CLI[/bold blue]\n\n"
            "An interactive coding assistant powered by multi-agent AI.\n\n"
            "[bold cyan]Commands:[/bold cyan]\n"
            "• Type your coding task directly\n"
            "• 'help' - Show this help\n"
            "• 'cd <path>' - Change working directory\n"
            "• 'pwd' - Show current directory\n"
            "• 'ls' - List files in current directory\n"
            "• 'exit' or 'quit' - Exit the CLI\n\n"
            "[bold cyan]Examples:[/bold cyan]\n"
            "• Fix the bug in calculator.py\n"
            "• Add error handling to the login function\n"
            "• Refactor the User class to use dataclasses\n"
            "• Write tests for the payment module",
            title="🚀 Welcome to FM Agent CLI",
            border_style="green"
        ))

        while True:
            try:
                # Get user input
                user_input = Prompt.ask("\n[bold green]fm-agent>[/bold green]").strip()

                if not user_input:
                    continue

                # Handle commands
                if user_input.lower() in ["exit", "quit", "q"]:
                    console.print("[yellow]Goodbye! 👋[/yellow]")
                    break

                elif user_input.lower() == "help":
                    self._show_help()
                    continue

                elif user_input.lower() == "pwd":
                    console.print(f"Current directory: {self.working_directory}")
                    continue

                elif user_input.lower() == "ls":
                    try:
                        files = list(self.working_directory.iterdir())
                        for file in sorted(files):
                            if file.is_dir():
                                console.print(f"[blue]{file.name}/[/blue]")
                            else:
                                console.print(f"[green]{file.name}[/green]")
                    except Exception as e:
                        console.print(f"[red]Error listing directory: {e}[/red]")
                    continue

                elif user_input.startswith("cd "):
                    new_dir = user_input[3:].strip()
                    try:
                        new_path = Path(new_dir).expanduser().resolve()
                        if new_path.is_dir():
                            self.working_directory = new_path
                            os.chdir(self.working_directory)
                            console.print(f"Changed directory to: {self.working_directory}")
                        else:
                            console.print(f"[red]Directory not found: {new_dir}[/red]")
                    except Exception as e:
                        console.print(f"[red]Error changing directory: {e}[/red]")
                    continue

                # Process as a coding task
                result = await self.run_task(user_input)
                self.display_result(result)

            except KeyboardInterrupt:
                console.print("\n[yellow]Interrupted. Type 'exit' to quit.[/yellow]")
            except EOFError:
                console.print("\n[yellow]Goodbye! 👋[/yellow]")
                break
            except Exception as e:
                console.print(f"[red]Unexpected error: {e}[/red]")
                logger.exception("CLI error")

    def _show_help(self):
        """Show help information."""
        help_text = """
[bold cyan]FM Agent CLI Help[/bold cyan]

[bold]Available Commands:[/bold]
• [green]help[/green] - Show this help message
• [green]pwd[/green] - Show current working directory
• [green]ls[/green] - List files in current directory
• [green]cd <path>[/green] - Change working directory
• [green]exit/quit/q[/green] - Exit the CLI

[bold]Task Examples:[/bold]
• Fix the bug in calculator.py
• Add error handling to the login function
• Refactor the User class to use dataclasses
• Write unit tests for the payment module
• Optimize the database queries in user_service.py
• Add logging to the API endpoints
• Create a new feature for user authentication

[bold]Agent Types:[/bold]
• [blue]SWE-Bench Agent[/blue] - Specialized for GitHub issues and code fixes
• [blue]Multi-Agent Manager[/blue] - General purpose multi-agent coordination
• [blue]ReAct Agent[/blue] - Tool-enabled agent that can execute actions
• [blue]Single Agent[/blue] - Direct LLM interaction

[bold]Tips:[/bold]
• Be specific about what you want to accomplish
• Include file names when referring to specific code
• The agent can read files, run commands, and make edits
• For complex tasks, break them down into smaller steps
        """
        console.print(Panel.fit(help_text, title="📖 Help", border_style="cyan"))


@click.command()
@click.option("--model-provider", default="deepseek", type=click.Choice(["openai", "anthropic", "gemini", "deepseek"]),
              help="LLM provider to use")
@click.option("--model", default="deepseek/deepseek-chat", help="Model name to use")
@click.option("--agent-type", default="swe_bench", type=click.Choice(["swe_bench", "multi_agent", "single", "react"]),
              help="Type of agent to use")
@click.option("--task", help="Run a single task and exit (non-interactive mode)")
@click.option("--dry-run", type=click.Choice(["true", "false", "auto"]), default="auto", help="Use dry-run mode: true=yes, false=no, auto=detect based on API keys")
@click.option("--debug-litellm", is_flag=True, default=False, help="Enable litellm debug mode for troubleshooting")
@click.option("--verbose", is_flag=True, help="Enable verbose logging")
def main(model_provider: str, model: str, agent_type: str, task: Optional[str], dry_run: str, debug_litellm: bool, verbose: bool):
    """FM Agent CLI - Interactive coding assistant."""
    if verbose:
        logging.basicConfig(level=logging.INFO)

    # Enable litellm debug mode if requested
    if debug_litellm:
        try:
            import litellm
            litellm._turn_on_debug()
            console.print("[yellow]🐛[/yellow] Litellm debug mode enabled")
        except Exception as e:
            console.print(f"[red]⚠️[/red] Failed to enable litellm debug: {e}")

    # Parse dry_run parameter
    if dry_run == "true":
        use_dry_run = True
    elif dry_run == "false":
        use_dry_run = False
    else:  # "auto"
        use_dry_run = None  # Let FMAgentCLI auto-detect

    # Initialize CLI
    cli = FMAgentCLI(
        model_provider=model_provider,
        model_name=model,
        agent_type=agent_type,
        dry_run=use_dry_run
    )

    if task:
        # Single task mode
        console.print(f"[blue]🤖[/blue] Running task: {task}")

        async def run_single_task():
            result = await cli.run_task(task)
            cli.display_result(result)

        asyncio.run(run_single_task())
    else:
        # Interactive mode
        asyncio.run(cli.interactive_mode())


if __name__ == "__main__":
    main()