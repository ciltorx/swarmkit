"""SwarmKit CLI."""

from __future__ import annotations

import asyncio
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel

from .swarm import Swarm


console = Console()


@click.group()
def main() -> None:
    """SwarmKit — minimal multi-agent orchestration."""


@main.command()
@click.option("--agents", "agents_path", required=True, type=click.Path(exists=True))
@click.option("--task", "task_arg", default=None, help="Task string.")
@click.option("--task-file", "task_file", default=None, type=click.Path(exists=True))
@click.option("--max-rounds", default=None, type=int)
def run(agents_path: str, task_arg: str | None, task_file: str | None, max_rounds: int | None) -> None:
    """Run a swarm against a task."""
    if not task_arg and not task_file:
        raise click.UsageError("Provide --task or --task-file.")
    task = task_arg if task_arg else Path(task_file).read_text().strip()
    swarm = Swarm.from_yaml(agents_path)
    if max_rounds:
        swarm.max_rounds = max_rounds

    async def _go() -> None:
        final, history = await swarm.run(task)
        for m in history:
            console.print(f"[bold cyan]{m.sender}[/] [dim]r={m.meta.get('round')}[/]  {m.short(220)}")
        console.print(Panel(final, title="FINAL", border_style="green"))

    asyncio.run(_go())


if __name__ == "__main__":
    main()
