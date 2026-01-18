# Self-Healing Database - Complete Technical Documentation

## Table of Contents
1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Complete Workflow](#complete-workflow)
4. [Module Documentation](#module-documentation)
5. [Self-Healing Mechanisms](#self-healing-mechanisms)
6. [API Reference](#api-reference)

---

## 1. Project Overview

The Self-Healing Database is an intelligent database management system built in Python that automatically:
- **Monitors** its own health continuously
- **Detects** problems like corruption, slow queries, or disk issues
- **Diagnoses** the root cause of problems
- **Heals** itself by taking appropriate corrective actions
- **Optimizes** its performance automatically

### Technology Stack
- **Language**: Python 3.10+
- **Database**: SQLite (embedded, file-based)
- **Web Framework**: Flask (for dashboard)
- **Scheduler**: APScheduler (for background tasks)
- **UI**: Vanilla JavaScript with modern CSS

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER / APPLICATION                            │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         WEB DASHBOARD                                │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │
│   │ Health View │  │ Metrics View│  │ Actions View│                │
│   └─────────────┘  └─────────────┘  └─────────────┘                │
│                    Flask REST API                                    │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         HEALING LAYER                                │
│   ┌─────────────────────────┐  ┌─────────────────────────┐         │
│   │        HEALER           │  │      DIAGNOSTICS        │         │
│   │  - Decision Engine      │  │  - Root Cause Analysis  │         │
│   │  - Action Executor      │  │  - Issue Classification │         │
│   │  - History Tracker      │  │  - Recommendations      │         │
│   └─────────────────────────┘  └─────────────────────────┘         │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          CORE LAYER                                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌────────────┐ │
│  │   DATABASE   │ │   HEALTH     │ │   BACKUP     │ │  RECOVERY  │ │
│  │              │ │   MONITOR    │ │   MANAGER    │ │  ENGINE    │ │
│  │ - SQLite Ops │ │ - 5 Checks   │ │ - Create     │ │ - Restore  │ │
│  │ - Retry      │ │ - Metrics    │ │ - Rotate     │ │ - Repair   │ │
│  │ - Logging    │ │ - Alerts     │ │ - Verify     │ │ - Rebuild  │ │
│  └──────────────┘ └──────────────┘ └──────────────┘ └────────────┘ │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                      SELF-OPTIMIZER                           │   │
│  │   - VACUUM (reclaim disk space)                               │   │
│  │   - ANALYZE (update query statistics)                         │   │
│  │   - Index suggestions                                         │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SQLite DATABASE FILE                            │
│                      (data/database.db)                              │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. Complete Workflow

### System Startup Flow

```
1. main.py starts
       │
       ▼
2. Initialize Database (creates tables if needed)
       │
       ▼
3. Initialize Health Monitor
       │
       ▼
4. Initialize Backup Manager
       │
       ▼
5. Initialize Recovery Engine
       │
       ▼
6. Initialize Self-Optimizer
       │
       ▼
7. Initialize Diagnostics
       │
       ▼
8. Initialize Healer
       │
       ▼
9. Start Scheduler (background tasks)
   ├── Scheduled backups (every 30 min)
   └── Scheduled optimization (every 2 hours)
       │
       ▼
10. Start Health Monitor (background thread)
       │
       ▼
11. Start Healer (background thread)
       │
       ▼
12. Create Initial Backup
       │
       ▼
13. Start Flask Dashboard (port 5000)
       │
       ▼
14. System Ready! ✅
```

### Health Monitoring Workflow

```
Every 10 seconds:

1. Health Monitor performs 5 checks:
   │
   ├── CONNECTION CHECK
   │   └── Can we connect to the database?
   │
   ├── INTEGRITY CHECK
   │   └── Is the database file corrupted?
   │
   ├── QUERY LATENCY CHECK
   │   └── Are queries running fast enough?
   │
   ├── DISK SPACE CHECK
   │   └── Is there enough disk space?
   │
   └── ERROR RATE CHECK
       └── Are too many queries failing?

2. Determine overall status:
   │
   ├── All checks pass → HEALTHY (green)
   ├── 1-2 checks fail → DEGRADED (orange)
   └── 3+ or critical checks fail → CRITICAL (red)

3. If status changed:
   └── Trigger alert callbacks → Healer notified
```

### Self-Healing Workflow

```
When Health Monitor detects an issue:

1. Healer receives alert
       │
       ▼
2. Check if healing is allowed:
   ├── Within hourly action limit?
   ├── Cooldown period passed?
   └── Healing enabled?
       │
       ▼
3. Determine appropriate action:
   │
   ├── Connection failure → RESET_CONNECTION
   ├── Corruption detected → RESTORE_BACKUP
   ├── Slow queries → RUN_ANALYZE
   ├── Low disk space → RUN_VACUUM
   └── High error rate → REBUILD_INDEXES
       │
       ▼
4. Execute healing action
       │
       ▼
5. Log result to database
       │
       ▼
6. Update metrics
```

### Backup and Recovery Workflow

```
BACKUP CREATION (every 30 minutes):

1. Backup Manager triggered
       │
       ▼
2. Create backup using SQLite backup API
   └── File: backup_YYYYMMDD_HHMMSS.db
       │
       ▼
3. Calculate checksum (MD5)
       │
       ▼
4. Verify backup (run integrity check)
       │
       ▼
5. Rotate old backups (keep last 10)
       │
       ▼
6. Log backup action

---

RECOVERY (automatic or manual):

1. Recovery Engine activated
       │
       ▼
2. Try strategy 1: RESET CONNECTION
   ├── Success? → Done ✅
   └── Fail? → Continue
       │
       ▼
3. Try strategy 2: REPAIR (VACUUM + REINDEX)
   ├── Success? → Done ✅
   └── Fail? → Continue
       │
       ▼
4. Try strategy 3: RESTORE FROM BACKUP
   ├── Find latest valid backup
   ├── Verify backup integrity
   ├── Save corrupted file as .corrupted
   ├── Copy backup to database location
   └── Verify restored database
       │
       ▼
5. Log recovery result
```

---

## 4. Module Documentation

### 4.1 DATABASE MODULE (src/core/database.py)

**Purpose**: Provides a robust SQLite wrapper with self-healing capabilities.

**Key Classes**:
- `Database`: Main class for all database operations
- `QueryResult`: Stores result of each query
- `DatabaseMetrics`: Tracks performance metrics

**Key Features**:

| Feature | Description |
|---------|-------------|
| Connection Pooling | Thread-local connections for efficiency |
| Automatic Retry | Retries failed queries up to 3 times |
| Transaction Management | Context manager for atomic operations |
| Metrics Collection | Tracks query count, latency, errors |
| Healing Log | Built-in table for logging healing actions |

**Main Methods**:
```python
execute(query, params)      # Run any SQL query
execute_many(query, params) # Batch insert/update
check_integrity()           # Run PRAGMA integrity_check
reset_connection()          # Close and reopen connection
get_metrics()               # Get performance statistics
log_healing_action()        # Log a healing event
```

**How Retry Works**:
```
Query execution attempt:
    │
    ├── Success → Return result
    │
    └── Error:
        ├── Attempt 1: Reset connection, wait 100ms, retry
        ├── Attempt 2: Reset connection, wait 200ms, retry
        └── Attempt 3: Reset connection, wait 300ms, retry
            │
            └── All failed → Return error result
```

---

### 4.2 HEALTH MONITOR (src/core/health_monitor.py)

**Purpose**: Continuously monitors database health and detects issues.

**Key Classes**:
- `HealthMonitor`: Main monitoring class
- `HealthStatus`: Enum (HEALTHY, DEGRADED, CRITICAL, UNKNOWN)
- `HealthCheckResult`: Result of individual check
- `HealthReport`: Complete health report

**The 5 Health Checks**:

| Check | What It Does | Pass Condition |
|-------|--------------|----------------|
| Connection | Runs `SELECT 1` | Query succeeds |
| Integrity | Runs `PRAGMA integrity_check` | Returns "ok" |
| Query Latency | Checks avg query time | < 1000ms |
| Disk Space | Checks disk usage | < 80% used |
| Error Rate | Checks failed query % | < 5% errors |

**How It Works**:
1. Background thread runs every 10 seconds
2. Executes all 5 checks
3. Determines overall status based on failures
4. Stores results in history (last 100 reports)
5. Triggers alert callbacks if status changed

---

### 4.3 BACKUP MANAGER (src/core/backup_manager.py)

**Purpose**: Manages automatic database backups.

**Key Features**:
- Creates backups using SQLite's backup API (safe, consistent)
- Verifies backup integrity after creation
- Rotates old backups (keeps last N)
- Calculates checksums for verification

**Backup Naming Convention**:
```
backup_YYYYMMDD_HHMMSS_label.db
Example: backup_20260119_003000_scheduled.db
```

**Main Methods**:
```python
create_backup(label)        # Create new backup
list_backups()              # Get all available backups
get_latest_backup()         # Get most recent backup
verify_backup(filename)     # Check backup validity
delete_backup(filename)     # Remove a backup
get_backup_stats()          # Get backup statistics
```

---

### 4.4 RECOVERY ENGINE (src/core/recovery_engine.py)

**Purpose**: Handles automatic recovery from database failures.

**Recovery Strategies** (tried in order):

| Strategy | When Used | What It Does |
|----------|-----------|--------------|
| Reset Connection | First attempt | Closes and reopens connection |
| Repair Database | Second attempt | Runs VACUUM and REINDEX |
| Restore Backup | Last resort | Replaces DB with latest backup |

**Safety Features**:
- Maximum 3 recovery attempts
- 60-second cooldown between recoveries
- Corrupted files saved as .corrupted
- All actions logged

---

### 4.5 SELF-OPTIMIZER (src/core/self_optimizer.py)

**Purpose**: Automatically optimizes database performance.

**Optimization Actions**:

| Action | What It Does | When Run |
|--------|--------------|----------|
| VACUUM | Reclaims disk space, defragments | Every 6 hours |
| ANALYZE | Updates query planner statistics | Every 2 hours |
| Index Suggestions | Recommends indexes for large tables | On demand |

**Table Statistics Collected**:
- Row count per table
- Number of indexes
- Tables needing indexes

---

### 4.6 DIAGNOSTICS (src/healing/diagnostics.py)

**Purpose**: Analyzes issues and determines root causes.

**Issue Types**:
- `CONNECTION`: Database connection problems
- `CORRUPTION`: Data integrity issues
- `PERFORMANCE`: Slow query execution
- `DISK_SPACE`: Storage running low
- `UNKNOWN`: Unclassified issues

**Severity Levels**:
- `LOW`: Minor issues
- `MEDIUM`: Should be addressed
- `HIGH`: Needs attention soon
- `CRITICAL`: Immediate action required

**Diagnostic Report Contains**:
```python
{
    "issue_type": "corruption",
    "severity": "critical",
    "description": "Database corruption detected",
    "root_cause": "Database file is corrupted",
    "recommendations": [
        "Restore from backup",
        "Run integrity repair",
        "Check disk health"
    ]
}
```

---

### 4.7 HEALER (src/healing/healer.py)

**Purpose**: Main orchestrator that coordinates all healing actions.

**Healing Actions Available**:

| Action | Trigger | Effect |
|--------|---------|--------|
| RESET_CONNECTION | Connection failure | Reopens DB connection |
| RESTORE_BACKUP | Corruption detected | Restores from backup |
| RUN_VACUUM | Low disk space | Reclaims disk space |
| RUN_ANALYZE | Slow queries | Updates statistics |
| REBUILD_INDEXES | High error rate | Rebuilds all indexes |
| CREATE_BACKUP | Manual or scheduled | Creates new backup |

**Rate Limiting**:
- Maximum 10 actions per hour
- 30-second cooldown between actions
- Can be enabled/disabled

**How Healer Works**:
```
1. Runs in background thread
2. Every 30 seconds, checks health status
3. If DEGRADED or CRITICAL:
   a. Check rate limits
   b. Determine appropriate action
   c. Execute action
   d. Log result
   e. Reset counters on success
```

---

### 4.8 WEB DASHBOARD (src/dashboard/app.py)

**Purpose**: Provides a visual interface for monitoring and control.

**Pages and Views**:
- **Health Status**: Current status, check results, issues
- **Metrics**: Query stats, latency, success rate
- **Healing Actions**: Trigger manual heals, view history
- **Backups**: List backups, create new, view stats
- **Sample Data**: CRUD operations on test data

**Auto-Refresh**: Dashboard updates every 10 seconds

---

## 5. Self-Healing Mechanisms

### Detection → Diagnosis → Healing Flow

```
ISSUE DETECTED
     │
     ▼
┌────────────────────────────────────────────────────────────────┐
│                      DIAGNOSTICS                                │
│                                                                 │
│  1. Analyze failed health checks                               │
│  2. Classify issue type                                        │
│  3. Determine severity                                         │
│  4. Identify root cause                                        │
│  5. Generate recommendations                                   │
└────────────────────────────────────────────────────────────────┘
     │
     ▼
┌────────────────────────────────────────────────────────────────┐
│                        HEALER                                   │
│                                                                 │
│  1. Map issue to healing action                                │
│  2. Check if action is allowed (rate limits)                   │
│  3. Execute healing action                                     │
│  4. Verify fix worked                                          │
│  5. Log result                                                 │
└────────────────────────────────────────────────────────────────┘
     │
     ▼
ISSUE RESOLVED (or escalate if failed)
```

### Complete Issue → Resolution Examples

**Example 1: Connection Lost**
```
1. Health check fails: connection check returns error
2. Status changes: HEALTHY → CRITICAL
3. Diagnosis: ISSUE_TYPE=CONNECTION, SEVERITY=CRITICAL
4. Healer action: RESET_CONNECTION
5. Result: Connection restored
6. Status changes: CRITICAL → HEALTHY
```

**Example 2: Database Corruption**
```
1. Health check fails: integrity check returns "malformed"
2. Status changes: HEALTHY → CRITICAL
3. Diagnosis: ISSUE_TYPE=CORRUPTION, SEVERITY=CRITICAL
4. Healer action: RESTORE_BACKUP
   a. Find latest valid backup
   b. Save current DB as .corrupted
   c. Copy backup to DB location
   d. Verify restored DB
5. Result: Database restored from backup
6. Status changes: CRITICAL → HEALTHY
```

**Example 3: Slow Queries**
```
1. Health check fails: avg latency > 1000ms
2. Status changes: HEALTHY → DEGRADED
3. Diagnosis: ISSUE_TYPE=PERFORMANCE, SEVERITY=MEDIUM
4. Healer action: RUN_ANALYZE
5. Result: Query statistics updated
6. Status changes: DEGRADED → HEALTHY
```

---

## 6. API Reference

### Health Endpoints

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| `/api/status` | GET | Current health status | `{status, checks, issues}` |
| `/api/diagnostics` | GET | Full diagnostic report | `{issue_type, severity, recommendations}` |

### Metrics Endpoints

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| `/api/metrics` | GET | Database metrics | `{total_queries, success_rate, avg_latency}` |

### Healing Endpoints

| Endpoint | Method | Description | Body/Response |
|----------|--------|-------------|---------------|
| `/api/healing/history` | GET | Healing action history | `{stats, history[]}` |
| `/api/healing/trigger` | POST | Trigger manual healing | `{action: "RUN_VACUUM"}` → `{success, message}` |

### Backup Endpoints

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| `/api/backup/list` | GET | List all backups | `{stats, backups[]}` |
| `/api/backup/create` | POST | Create new backup | `{success, filename}` |

### Data Endpoints

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| `/api/data/samples` | GET | Get sample data | `[{id, name, value}]` |
| `/api/data/samples` | POST | Add sample data | `{success: true}` |

---

## Summary

The Self-Healing Database is a complete system that:

1. **Continuously monitors** health through 5 different checks
2. **Automatically detects** issues before they become critical
3. **Diagnoses** problems using intelligent root cause analysis
4. **Heals itself** using appropriate recovery strategies
5. **Optimizes performance** with scheduled maintenance
6. **Maintains backups** for disaster recovery
7. **Provides visibility** through a modern web dashboard

This makes it a robust, production-ready database system that minimizes manual intervention and maximizes uptime.

---

*Documentation generated for Self-Healing Database v1.0*
*Author: Sujal*
