#!/usr/bin/env python3
"""
Verify Archon connections across all integrated projects
"""

import requests
import os
import json
from pathlib import Path
from typing import List, Dict, Any

def check_docker_services() -> Dict[str, Any]:
    """Check if all Archon Docker services are running."""
    services = {
        "Docker Agents": "http://localhost:8052/health",
        "Main Server": "http://localhost:8181/health", 
        "UI Dashboard": "http://localhost:3737",
        "MCP Server": "http://localhost:8051/health"
    }
    
    results = {}
    
    print("🔍 Checking Archon Docker Services...")
    print("=" * 50)
    
    for name, url in services.items():
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                results[name] = {"status": "✅ Online", "url": url}
                print(f"✅ {name}: Online")
            else:
                results[name] = {"status": f"❌ Error {response.status_code}", "url": url}
                print(f"❌ {name}: Error {response.status_code}")
        except requests.exceptions.RequestException as e:
            results[name] = {"status": f"❌ Offline ({str(e)[:30]}...)", "url": url}
            print(f"❌ {name}: Offline")
    
    return results

def check_agent_system() -> Dict[str, Any]:
    """Check detailed agent system status."""
    print("\n🤖 Checking Agent System...")
    print("=" * 50)
    
    try:
        # Check agent health
        health_response = requests.get("http://localhost:8052/health", timeout=5)
        if health_response.status_code == 200:
            health_data = health_response.json()
            agents = health_data.get('agents_available', [])
            print(f"✅ Agent Service: {len(agents)} agents available")
            print(f"   Agents: {', '.join(agents)}")
            
            # Check workflow status
            status_response = requests.get("http://localhost:8052/agent-os/status", timeout=5)
            if status_response.status_code == 200:
                status_data = status_response.json()
                current_phase = status_data.get('current_phase', 'unknown')
                print(f"✅ Workflow Status: {current_phase}")
                return {"status": "operational", "agents": agents, "phase": current_phase}
            else:
                print(f"⚠️ Workflow Status: Unable to retrieve")
                return {"status": "partial", "agents": agents}
        else:
            print("❌ Agent Service: Offline")
            return {"status": "offline"}
            
    except Exception as e:
        print(f"❌ Agent System: Error - {e}")
        return {"status": "error", "error": str(e)}

def find_integrated_projects() -> List[str]:
    """Find projects with Archon integration."""
    potential_paths = [
        r"C:\Jarvis\AI Workspace",
        os.getcwd()
    ]
    
    integrated_projects = []
    
    for base_path in potential_paths:
        if os.path.exists(base_path):
            for item in os.listdir(base_path):
                project_path = os.path.join(base_path, item)
                if os.path.isdir(project_path):
                    # Check for Archon integration files
                    integration_file = os.path.join(project_path, ".cursor", "commands", "archon_integration.md")
                    trigger_file = os.path.join(project_path, "trigger_docker_agents.py")
                    
                    if os.path.exists(integration_file) or os.path.exists(trigger_file):
                        integrated_projects.append(project_path)
    
    return integrated_projects

def check_project_integration(project_path: str) -> Dict[str, Any]:
    """Check integration status for a specific project."""
    project_name = os.path.basename(project_path)
    
    checks = {
        "Integration Command": os.path.join(project_path, ".cursor", "commands", "archon_integration.md"),
        "Trigger Script": os.path.join(project_path, "trigger_docker_agents.py"),
        "Quick Access": os.path.join(project_path, "archon.py"),
        "Config File": os.path.join(project_path, ".archon")
    }
    
    results = {}
    all_good = True
    
    for check_name, file_path in checks.items():
        if os.path.exists(file_path):
            results[check_name] = "✅"
        else:
            results[check_name] = "❌"
            all_good = False
    
    return {"project": project_name, "path": project_path, "status": "✅ Complete" if all_good else "⚠️ Partial", "checks": results}

def test_connection_from_project(project_path: str) -> Dict[str, Any]:
    """Test Archon connection from a specific project."""
    trigger_script = os.path.join(project_path, "trigger_docker_agents.py")
    
    if not os.path.exists(trigger_script):
        return {"status": "❌ No trigger script found"}
    
    try:
        import subprocess
        result = subprocess.run([
            "python", trigger_script, "health"
        ], cwd=project_path, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            return {"status": "✅ Connection working", "output": result.stdout}
        else:
            return {"status": "❌ Connection failed", "error": result.stderr}
            
    except Exception as e:
        return {"status": "❌ Test failed", "error": str(e)}

def main():
    print("🔍 ARCHON UNIVERSAL INTEGRATION VERIFICATION")
    print("=" * 60)
    
    # Check Docker services
    service_status = check_docker_services()
    
    # Check agent system
    agent_status = check_agent_system()
    
    # Find integrated projects
    print("\n📁 Scanning for Integrated Projects...")
    print("=" * 50)
    
    integrated_projects = find_integrated_projects()
    
    if not integrated_projects:
        print("❌ No integrated projects found")
        print("\n💡 To integrate a project:")
        print("1. Run: setup_archon_integration.bat")
        print("2. Or manually copy archon_universal_integration.md to .cursor/commands/")
        return
    
    # Check each project
    project_results = []
    for project_path in integrated_projects:
        result = check_project_integration(project_path)
        project_results.append(result)
        
        print(f"\n📂 {result['project']} - {result['status']}")
        for check, status in result['checks'].items():
            print(f"   {status} {check}")
    
    # Test connections
    print("\n🧪 Testing Connections...")
    print("=" * 50)
    
    for project_path in integrated_projects:
        project_name = os.path.basename(project_path)
        test_result = test_connection_from_project(project_path)
        print(f"{test_result['status']} {project_name}")
    
    # Summary
    print("\n📊 INTEGRATION SUMMARY")
    print("=" * 50)
    
    services_online = sum(1 for result in service_status.values() if "Online" in result['status'])
    projects_integrated = len([r for r in project_results if "Complete" in r['status']])
    
    print(f"Docker Services: {services_online}/4 online")
    print(f"Agent System: {agent_status.get('status', 'unknown')}")
    print(f"Integrated Projects: {projects_integrated}/{len(project_results)} complete")
    
    if services_online == 4 and projects_integrated > 0:
        print("\n🎉 ARCHON INTEGRATION FULLY OPERATIONAL!")
        print("\nNext steps:")
        print("1. Use @.cursor/commands/archon_integration.md in Claude Code")
        print("2. Run: python trigger_docker_agents.py workflow --feature '[YOUR_FEATURE]'")
        print("3. Access dashboard: http://localhost:3737")
    else:
        print("\n⚠️ Setup incomplete - check errors above")
        print("\nTroubleshooting:")
        print("1. Ensure Docker containers are running: docker ps")
        print("2. Run integration setup: setup_archon_integration.bat")
        print("3. Check service logs: docker logs Archon-Agents")

if __name__ == "__main__":
    main()