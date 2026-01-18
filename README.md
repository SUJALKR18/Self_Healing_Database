# Self-Healing Database System

A complete self-healing database project that automatically detects, diagnoses, and recovers from failures while optimizing its own performance.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![SQLite](https://img.shields.io/badge/Database-SQLite-green.svg)
![Flask](https://img.shields.io/badge/Framework-Flask-red.svg)

## Features

- **🩺 Health Monitoring** - Continuous health checks with anomaly detection
- **💾 Automatic Backups** - Scheduled backups with rotation and verification
- **🔧 Self-Healing** - Automatic recovery from connection failures and corruption
- **⚡ Self-Optimization** - Automatic VACUUM, ANALYZE, and index suggestions
- **📊 Real-time Dashboard** - Modern web UI to monitor database health
- **📝 Comprehensive Logging** - All healing actions are logged

## Quick Start

### 1. Install Dependencies

```bash
cd Self_Healing_Database
pip install -r requirements.txt
```

### 2. Run the System

```bash
python src/main.py
```

### 3. Open Dashboard

Navigate to [http://localhost:5000](http://localhost:5000) in your browser.

## Project Structure

```
Self_Healing_Database/
├── src/
│   ├── core/               # Core components
│   │   ├── database.py     # SQLite wrapper with retry logic
│   │   ├── health_monitor.py
│   │   ├── backup_manager.py
│   │   ├── recovery_engine.py
│   │   └── self_optimizer.py
│   ├── healing/            # Healing components
│   │   ├── healer.py       # Main healing orchestrator
│   │   └── diagnostics.py  # Root cause analysis
│   ├── dashboard/          # Web dashboard
│   │   ├── app.py          # Flask application
│   │   ├── templates/
│   │   └── static/
│   ├── config.py           # Configuration
│   └── main.py             # Entry point
├── data/                   # Database and backups
├── logs/                   # Log files
├── tests/                  # Unit tests
├── requirements.txt
└── README.md
```

## Self-Healing Capabilities

| Issue | Detection | Healing Action |
|-------|-----------|----------------|
| Connection Failure | Health check | Reset connection pool |
| Data Corruption | Integrity check | Restore from backup |
| Slow Queries | Latency monitoring | Run ANALYZE |
| Disk Space Low | Disk usage check | Run VACUUM |
| Index Fragmentation | Performance check | Rebuild indexes |

## Configuration

Edit `src/config.py` to customize:

- Database path and settings
- Health check intervals
- Backup frequency and retention
- Optimization schedules
- Dashboard port

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | Current health status |
| `/api/metrics` | GET | Database metrics |
| `/api/healing/history` | GET | Healing action history |
| `/api/healing/trigger` | POST | Trigger manual healing |
| `/api/backup/list` | GET | List all backups |
| `/api/backup/create` | POST | Create a backup |
| `/api/diagnostics` | GET | Run diagnostics |

## Running Tests

```bash
python -m pytest tests/ -v
```

## License

MIT License - Built by Sujal
