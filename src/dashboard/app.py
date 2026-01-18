"""
Self-Healing Database - Dashboard Flask Application
Web dashboard for monitoring and managing the self-healing database.
"""

import logging
from flask import Flask, render_template, jsonify, request
from typing import Dict, Any

logger = logging.getLogger(__name__)

# Global references to components (set by main.py)
_database = None
_health_monitor = None
_backup_manager = None
_recovery_engine = None
_optimizer = None
_healer = None
_diagnostics = None


def set_components(database, health_monitor, backup_manager, recovery_engine, optimizer, healer, diagnostics):
    global _database, _health_monitor, _backup_manager, _recovery_engine, _optimizer, _healer, _diagnostics
    _database = database
    _health_monitor = health_monitor
    _backup_manager = backup_manager
    _recovery_engine = recovery_engine
    _optimizer = optimizer
    _healer = healer
    _diagnostics = diagnostics


def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/api/status')
    def get_status():
        if not _health_monitor:
            return jsonify({"error": "System not initialized"}), 500
        
        report = _health_monitor.get_last_report()
        return jsonify({
            "status": report.status.value if report else "unknown",
            "timestamp": report.timestamp.isoformat() if report else None,
            "issues": report.issues if report else [],
            "recommendations": report.recommendations if report else [],
            "checks": [{
                "name": c.check_name, "passed": c.passed, "message": c.message, "value": c.value
            } for c in (report.checks if report else [])]
        })

    @app.route('/api/metrics')
    def get_metrics():
        if not _database:
            return jsonify({"error": "Database not initialized"}), 500
        return jsonify(_database.get_metrics())

    @app.route('/api/healing/history')
    def get_healing_history():
        if not _healer:
            return jsonify({"error": "Healer not initialized"}), 500
        return jsonify({
            "stats": _healer.get_healing_stats(),
            "history": _healer.get_healing_history(limit=50)
        })

    @app.route('/api/healing/trigger', methods=['POST'])
    def trigger_healing():
        if not _healer:
            return jsonify({"error": "Healer not initialized"}), 500
        
        from ..healing.healer import HealingAction
        action_name = request.json.get('action', 'RUN_ANALYZE')
        
        try:
            action = HealingAction[action_name]
            event = _healer.manual_heal(action)
            return jsonify({
                "success": event.success, "action": event.action.value, "message": event.message
            })
        except KeyError:
            return jsonify({"error": f"Unknown action: {action_name}"}), 400

    @app.route('/api/backup/list')
    def list_backups():
        if not _backup_manager:
            return jsonify({"error": "Backup manager not initialized"}), 500
        
        backups = _backup_manager.list_backups()
        return jsonify({
            "stats": _backup_manager.get_backup_stats(),
            "backups": [{
                "filename": b.filename, "timestamp": b.timestamp.isoformat(),
                "size_bytes": b.size_bytes
            } for b in backups]
        })

    @app.route('/api/backup/create', methods=['POST'])
    def create_backup():
        if not _backup_manager:
            return jsonify({"error": "Backup manager not initialized"}), 500
        
        label = request.json.get('label', 'manual') if request.json else 'manual'
        backup = _backup_manager.create_backup(label)
        
        if backup:
            return jsonify({
                "success": True, "filename": backup.filename, "size_bytes": backup.size_bytes
            })
        return jsonify({"success": False, "error": "Backup failed"}), 500

    @app.route('/api/recovery/stats')
    def get_recovery_stats():
        if not _recovery_engine:
            return jsonify({"error": "Recovery engine not initialized"}), 500
        return jsonify(_recovery_engine.get_recovery_stats())

    @app.route('/api/optimizer/stats')
    def get_optimizer_stats():
        if not _optimizer:
            return jsonify({"error": "Optimizer not initialized"}), 500
        return jsonify(_optimizer.get_optimization_stats())

    @app.route('/api/diagnostics')
    def get_diagnostics():
        if not _diagnostics:
            return jsonify({"error": "Diagnostics not initialized"}), 500
        return jsonify(_diagnostics.generate_report())

    @app.route('/api/data/samples')
    def get_samples():
        if not _database:
            return jsonify({"error": "Database not initialized"}), 500
        return jsonify(_database.get_samples(limit=100))

    @app.route('/api/data/samples', methods=['POST'])
    def add_sample():
        if not _database:
            return jsonify({"error": "Database not initialized"}), 500
        
        data = request.json
        result = _database.insert_sample(data.get('name', ''), data.get('value', ''))
        return jsonify({"success": result.success})

    return app
