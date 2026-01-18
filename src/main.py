"""
Self-Healing Database - Main Entry Point
Application initialization and scheduler setup.
"""

import sys
import logging
import threading
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import (
    DATABASE_CONFIG, HEALTH_CONFIG, BACKUP_CONFIG,
    RECOVERY_CONFIG, OPTIMIZER_CONFIG, HEALER_CONFIG,
    DASHBOARD_CONFIG, LOGGING_CONFIG
)
from src.core.database import Database
from src.core.health_monitor import HealthMonitor
from src.core.backup_manager import BackupManager
from src.core.recovery_engine import RecoveryEngine
from src.core.self_optimizer import SelfOptimizer
from src.healing.healer import Healer
from src.healing.diagnostics import Diagnostics
from src.dashboard.app import create_app, set_components

from apscheduler.schedulers.background import BackgroundScheduler
from rich.console import Console
from rich.panel import Panel
from rich.logging import RichHandler

console = Console()


def setup_logging():
    """Configure logging with rich output."""
    logging.basicConfig(
        level=getattr(logging, LOGGING_CONFIG["log_level"]),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(rich_tracebacks=True, console=console),
            logging.FileHandler(LOGGING_CONFIG["log_file"])
        ]
    )


def main():
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    console.print(Panel.fit(
        "[bold cyan]Self-Healing Database System[/bold cyan]\n"
        "[dim]Initializing components...[/dim]",
        border_style="cyan"
    ))
    
    # Initialize database
    database = Database(
        db_path=DATABASE_CONFIG["path"],
        timeout=DATABASE_CONFIG["timeout"]
    )
    console.print("  ✅ Database initialized")
    
    # Initialize health monitor
    health_monitor = HealthMonitor(
        database=database,
        check_interval=HEALTH_CONFIG["check_interval_seconds"],
        max_query_latency_ms=HEALTH_CONFIG["max_query_latency_ms"],
        disk_warning_percent=HEALTH_CONFIG["disk_usage_warning_percent"],
        disk_critical_percent=HEALTH_CONFIG["disk_usage_critical_percent"]
    )
    console.print("  ✅ Health monitor initialized")
    
    # Initialize backup manager
    backup_manager = BackupManager(
        database=database,
        backup_dir=BACKUP_CONFIG["backup_dir"],
        max_backups=BACKUP_CONFIG["max_backups"],
        verify_after_backup=BACKUP_CONFIG["verify_after_backup"]
    )
    console.print("  ✅ Backup manager initialized")
    
    # Initialize recovery engine
    recovery_engine = RecoveryEngine(
        database=database,
        backup_manager=backup_manager,
        max_recovery_attempts=RECOVERY_CONFIG["max_recovery_attempts"],
        cooldown_seconds=RECOVERY_CONFIG["recovery_cooldown_seconds"]
    )
    console.print("  ✅ Recovery engine initialized")
    
    # Initialize optimizer
    optimizer = SelfOptimizer(
        database=database,
        vacuum_interval_hours=OPTIMIZER_CONFIG["vacuum_interval_hours"],
        analyze_interval_hours=OPTIMIZER_CONFIG["analyze_interval_hours"]
    )
    console.print("  ✅ Self optimizer initialized")
    
    # Initialize diagnostics
    diagnostics = Diagnostics(database=database, health_monitor=health_monitor)
    console.print("  ✅ Diagnostics initialized")
    
    # Initialize healer
    healer = Healer(
        database=database,
        health_monitor=health_monitor,
        backup_manager=backup_manager,
        recovery_engine=recovery_engine,
        optimizer=optimizer,
        enabled=HEALER_CONFIG["enabled"],
        cooldown_seconds=HEALER_CONFIG["cooldown_between_heals_seconds"],
        max_actions_per_hour=HEALER_CONFIG["max_healing_actions_per_hour"]
    )
    console.print("  ✅ Healer initialized")
    
    # Set up dashboard components
    set_components(database, health_monitor, backup_manager, recovery_engine, optimizer, healer, diagnostics)
    
    # Create Flask app
    app = create_app()
    console.print("  ✅ Dashboard initialized")
    
    # Set up scheduler
    scheduler = BackgroundScheduler()
    
    # Schedule periodic backup
    scheduler.add_job(
        lambda: backup_manager.create_backup("scheduled"),
        'interval',
        minutes=BACKUP_CONFIG["backup_interval_minutes"],
        id='scheduled_backup'
    )
    
    # Schedule optimization
    scheduler.add_job(
        optimizer.check_and_optimize,
        'interval',
        hours=OPTIMIZER_CONFIG["analyze_interval_hours"],
        id='scheduled_optimization'
    )
    
    scheduler.start()
    console.print("  ✅ Scheduler started")
    
    # Start health monitor
    health_monitor.start()
    
    # Start healer
    healer.start()
    
    # Create initial backup
    console.print("\n[yellow]Creating initial backup...[/yellow]")
    backup_manager.create_backup("initial")
    
    # Insert some sample data
    console.print("[yellow]Inserting sample data...[/yellow]")
    for i in range(5):
        database.insert_sample(f"Sample_{i+1}", f"Value_{i+1}")
    
    console.print(Panel.fit(
        f"[bold green]🚀 System Ready![/bold green]\n\n"
        f"Dashboard: [link=http://localhost:{DASHBOARD_CONFIG['port']}]http://localhost:{DASHBOARD_CONFIG['port']}[/link]\n"
        f"Database: {DATABASE_CONFIG['path']}\n"
        f"Backups: {BACKUP_CONFIG['backup_dir']}\n\n"
        "[dim]Press Ctrl+C to stop[/dim]",
        border_style="green"
    ))
    
    try:
        # Run Flask app
        app.run(
            host=DASHBOARD_CONFIG["host"],
            port=DASHBOARD_CONFIG["port"],
            debug=DASHBOARD_CONFIG["debug"],
            use_reloader=False
        )
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down...[/yellow]")
    finally:
        health_monitor.stop()
        healer.stop()
        scheduler.shutdown()
        database.close_connection()
        console.print("[green]Goodbye![/green]")


if __name__ == "__main__":
    main()
