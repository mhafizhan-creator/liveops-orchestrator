import yaml
class PolicyEngine:
    def __init__(self, ruleset_path=None): self.ruleset = {}
    if ruleset_path and hasattr(yaml,"safe_load"):
        with open(ruleset_path) as f: self.ruleset = yaml.safe_load(f)
