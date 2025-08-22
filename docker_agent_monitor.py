#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Docker Agent Activity Monitor
Monitors file changes and ensures Docker agents are being used
"""

import time
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
import json

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

class DockerAgentMonitor:
    """Monitor Docker agent activity and file changes."""
    
    def __init__(self):
        self.projects = {
            "FibreFlow_React": r"C:\Jarvis\AI Workspace\FibreFlow_React",
            "life-arrow-v1": r"C:\Jarvis\AI Workspace\life-arrow-v1",
            "Jarvis AI": r"C:\Jarvis\AI Workspace\Jarvis AI"
        }
        self.last_docker_activity = {}
        self.last_file_changes = {}
        self.alert_threshold = 300  # 5 minutes without Docker activity
        
    def check_docker_logs(self):
        """Check for recent Docker agent activity."""
        try:
            result = subprocess.run(
                ["docker-compose", "logs", "--tail=20", "--since=5m", "archon-agents"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            activity = {}
            for project_name in self.projects:
                project_id = project_name.lower().replace(" ", "-").replace("_", "-")
                if f"[PROJECT: {project_id}]" in result.stdout:
                    activity[project_name] = datetime.now()
                    
            return activity
            
        except Exception as e:
            print(f"❌ Failed to check Docker logs: {e}")
            return {}
    
    def check_file_changes(self, project_name, project_path):
        """Check for recent file modifications in project."""
        recent_changes = []
        cutoff_time = datetime.now() - timedelta(minutes=5)
        
        try:
            for root, dirs, files in os.walk(project_path):
                # Skip node_modules, .git, etc.
                dirs[:] = [d for d in dirs if d not in {'.git', 'node_modules', '__pycache__', 'venv', '.venv'}]
                
                for file in files:
                    if file.endswith(('.py', '.js', '.jsx', '.ts', '.tsx', '.json')):
                        file_path = Path(root) / file
                        try:
                            mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                            if mtime > cutoff_time:
                                recent_changes.append((file, mtime))
                        except:
                            pass
                            
            return recent_changes
            
        except Exception as e:
            print(f"❌ Failed to check files in {project_name}: {e}")
            return []
    
    def alert_no_docker_usage(self, project_name, changed_files):
        """Alert when files are changed without Docker agent usage."""
        print("\n" + "=" * 60)
        print(f"⚠️  WARNING: Activity detected in {project_name} without Docker agents!")
        print("=" * 60)
        print(f"📁 Recent file changes (last 5 minutes):")
        for file, mtime in changed_files[:5]:  # Show first 5
            print(f"  - {file} (modified {mtime.strftime('%H:%M:%S')})")
        
        print(f"\n❌ No Docker agent activity detected for {project_name}")
        print("📌 REMINDER: All work MUST use Docker agents!")
        print("\n🚀 To activate Docker agents, run in the project directory:")
        print(f"  cd \"{self.projects[project_name]}\"")
        print(f"  python CLAUDE_INIT.py")
        print("=" * 60)
        
    def monitor(self):
        """Main monitoring loop."""
        print("🔍 Docker Agent Monitor Started")
        print("📊 Monitoring projects for activity...")
        print("-" * 60)
        
        while True:
            try:
                # Check Docker activity
                docker_activity = self.check_docker_logs()
                
                # Check each project
                for project_name, project_path in self.projects.items():
                    # Check for file changes
                    recent_changes = self.check_file_changes(project_name, project_path)
                    
                    if recent_changes:
                        # Files were modified - check if Docker agents were used
                        if project_name not in docker_activity:
                            # No Docker activity but files changed - ALERT!
                            self.alert_no_docker_usage(project_name, recent_changes)
                        else:
                            print(f"✅ {project_name}: Docker agents active ({len(recent_changes)} files modified)")
                    
                    # Update tracking
                    if recent_changes:
                        self.last_file_changes[project_name] = datetime.now()
                    if project_name in docker_activity:
                        self.last_docker_activity[project_name] = docker_activity[project_name]
                
                # Wait before next check
                time.sleep(30)  # Check every 30 seconds
                
            except KeyboardInterrupt:
                print("\n👋 Monitor stopped")
                break
            except Exception as e:
                print(f"❌ Monitor error: {e}")
                time.sleep(10)

if __name__ == "__main__":
    monitor = DockerAgentMonitor()
    monitor.monitor()