"""Main orchestrator entrypoint and CLI."""
import argparse, yaml, sys, json
from typing import Dict, Any

def run_orchestrator(ruleset_path="rulesets/multi-channel.yaml"):
    """Load ruleset and execute event loop."""
    with open(ruleset_path) as f:
        config = yaml.safe_load(f)
    
    print(f"Loaded {len(config.get('rules', []))} routes from {ruleset_path}")
    # In production: connect to event bus, eval policy continuously

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LiveOps Multi-channel Orchestrator")
    parser.add_argument("command", choices=["run", "status", "validate-ruleset"], help="Action")
    args = parser.parse_args()
    
    if args.command == "run":
        run_orchestrator()

if __name__ == "__main__":
    import sys; print(f"Main module loaded. argv={sys.argv}")
