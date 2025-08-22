#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Docker Agent Process Enforcer - Nuclear option
Monitors all Python/Node processes and forces Docker agent usage
"""

import psutil
import subprocess
import time
import sys
import os
from pathlib import Path
from datetime import datetime, timedelta

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

class ProcessEnforcer:
    """Enforces Docker agent usage by monitoring processes."""
    
    def __init__(self):
        self.monitored_projects = {
            r"C:\Jarvis\AI Workspace\FibreFlow_React",
            r"C:\Jarvis\AI Workspace\life-arrow-v1",
            r"C:\Jarvis\AI Workspace\Jarvis AI"
        }
        self.monitored_processes = {'python', 'node', 'npm', 'code', 'cursor'}
        self.docker_agent_url = "http://localhost:8052/health"
        self.last_enforcement = {}
        self.enforcement_interval = 300  # 5 minutes
        
    def is_docker_agents_running(self):
        """Check if Docker agents are healthy."""
        try:
            result = subprocess.run(
                ["curl", "-s", self.docker_agent_url],
                capture_output=True,
                text=True,
                timeout=2
            )
            return "healthy" in result.stdout
        except:
            return False
            
    def get_process_working_directory(self, proc):
        """Get the working directory of a process."""
        try:
            return proc.cwd()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
            
    def is_monitored_project(self, cwd):
        """Check if process is working in a monitored project."""
        if not cwd:
            return False
        return any(proj in cwd for proj in self.monitored_projects)
        
    def enforce_docker_agents(self, proc, project_path):
        """Enforce Docker agent usage for a process."""
        
        # Check if we've recently enforced for this process
        if proc.pid in self.last_enforcement:
            time_diff = (datetime.now() - self.last_enforcement[proc.pid]).seconds
            if time_diff < self.enforcement_interval:
                return
                
        print(f"\n🚨 ENFORCEMENT: Process {proc.name()} (PID: {proc.pid}) in {project_path}")
        
        # Check if Docker agents are running
        if not self.is_docker_agents_running():
            print("❌ Docker agents not running - starting them...")
            
            try:
                # Start Docker agents
                subprocess.run(
                    ["docker-compose", "up", "-d", "archon-agents"],
                    cwd=r"C:\Jarvis\AI Workspace\Archon",
                    capture_output=True,
                    timeout=30
                )
                print("✅ Docker agents started")
            except Exception as e:
                print(f"❌ Failed to start Docker agents: {e}")
                return
                
        # Trigger Docker agent workflow for the project
        trigger_script = Path(project_path) / "trigger_docker_agents.py"
        if trigger_script.exists():
            try:
                print(f"🔧 Triggering Docker agent analysis for {Path(project_path).name}...")
                subprocess.run(
                    ["python", str(trigger_script), "analyze", 
                     "--requirements", "Process enforcement - automatic analysis"],
                    capture_output=True,
                    timeout=15
                )
                print("✅ Docker agent workflow triggered")
                
                # Log enforcement
                log_file = Path(project_path) / "docker_agent_usage.log"
                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(f"{datetime.now().isoformat()} - Enforced by process monitor for PID {proc.pid}\n")
                    
            except Exception as e:
                print(f"⚠️  Failed to trigger Docker agents: {e}")
                
        self.last_enforcement[proc.pid] = datetime.now()
        
    def monitor(self):
        """Main monitoring loop."""
        print("🔍 Docker Agent Process Enforcer Started")
        print(f"📊 Monitoring projects: {', '.join(Path(p).name for p in self.monitored_projects)}")
        print("-" * 60)
        
        while True:
            try:
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        proc_name = proc.info['name'].lower()
                        
                        # Check if it's a monitored process type
                        if any(mon in proc_name for mon in self.monitored_processes):
                            cwd = self.get_process_working_directory(proc)
                            
                            # Check if it's in a monitored project
                            if self.is_monitored_project(cwd):
                                self.enforce_docker_agents(proc, cwd)
                                
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                        
                # Clean up old enforcement records
                cutoff = datetime.now() - timedelta(hours=1)
                self.last_enforcement = {
                    pid: timestamp 
                    for pid, timestamp in self.last_enforcement.items()
                    if timestamp > cutoff
                }
                
                # Wait before next scan
                time.sleep(10)  # Check every 10 seconds
                
            except KeyboardInterrupt:
                print("\n👋 Process Enforcer stopped")
                break
            except Exception as e:
                print(f"❌ Monitor error: {e}")
                time.sleep(10)

if __name__ == "__main__":
    enforcer = ProcessEnforcer()
    enforcer.monitor()