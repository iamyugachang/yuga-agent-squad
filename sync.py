#!/usr/bin/env python3
"""Sync squad.json (skills, agents, squad) into the current Multica workspace.

One way: repo -> Multica. Prints the changes it would make; pass --apply to make them.
Uses the `multica` CLI's current login and workspace. Standard library only.

    python3 sync.py                      # dry run
    python3 sync.py --apply --runtime omp
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def multica(*args):
    proc = subprocess.run(["multica", *args, "--output", "json"], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"multica {' '.join(args[:3])} failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8").strip()


def same(a, b):
    return (a or "").strip() == (b or "").strip()


class Sync:
    def __init__(self, apply, runtime, model):
        self.apply, self.runtime, self.model = apply, runtime, model
        self.changes = 0

    def do(self, label, *args):
        """Report a change; run it when applying. Returns the CLI's JSON, or None on a dry run."""
        self.changes += 1
        print(("apply  " if self.apply else "would  ") + label)
        return multica(*args) if self.apply else None

    def runtime_id(self):
        if not self.runtime:
            sys.exit("creating an agent needs --runtime <provider> (see `multica runtime list`)")
        matches = [r for r in multica("runtime", "list") if r["provider"] == self.runtime]
        if len(matches) != 1:
            sys.exit(f"expected exactly one '{self.runtime}' runtime, found {len(matches)}")
        return matches[0]["id"]

    def skills(self, wanted):
        ids = {s["name"]: s["id"] for s in multica("skill", "list")}
        for skill in wanted:
            name, path = skill["name"], str(ROOT / skill["content_file"])
            if name not in ids:
                made = self.do(f"create skill {name}", "skill", "create", "--name", name,
                               "--description", skill["description"], "--content-file", path)
                if made:
                    ids[name] = made["id"]
                continue
            current = multica("skill", "get", ids[name])
            local_hash = hashlib.sha256((ROOT / skill["content_file"]).read_bytes()).hexdigest()
            if current.get("content_hash") == local_hash and same(current.get("description"), skill["description"]):
                continue
            self.do(f"update skill {name}", "skill", "update", ids[name], "--description", skill["description"],
                    "--content-file", path, "--base-revision", str(current["revision"]))
        return ids

    def agents(self, wanted, skill_ids):
        ids = {a["name"]: a["id"] for a in multica("agent", "list")}
        for agent in wanted:
            name, instructions = agent["name"], read(agent["instructions_file"])
            if name not in ids:
                args = ["agent", "create", "--name", name, "--description", agent["description"],
                        "--instructions", instructions, "--runtime-id", self.runtime_id() if self.apply else "?"]
                if self.model:
                    args += ["--model", self.model]
                made = self.do(f"create agent {name}", *args)
                if made:
                    ids[name] = made["id"]
            else:
                current = multica("agent", "get", ids[name])
                fields = [f for f, v in (("description", agent["description"]), ("instructions", instructions))
                          if not same(current.get(f), v)]
                if fields:
                    self.do(f"update agent {name} ({', '.join(fields)})", "agent", "update", ids[name],
                            "--description", agent["description"], "--instructions", instructions)
            want = sorted(agent["skills"])
            have = sorted(s["name"] for s in multica("agent", "skills", "list", ids[name])) if name in ids else []
            if want != have:
                missing = [s for s in want if s not in skill_ids]
                if name not in ids or missing:
                    self.changes += 1
                    print(f"would  set skills of {name}: {', '.join(want) or '(none)'}")
                else:
                    self.do(f"set skills of {name}: {', '.join(want) or '(none)'}", "agent", "skills", "set", ids[name],
                            "--skill-ids", ",".join(skill_ids[s] for s in want))
        return ids

    def squad(self, cfg, wanted_agents, agent_ids):
        squads = {s["name"]: s for s in multica("squad", "list")}
        instructions = read(cfg["instructions_file"])
        squad = squads.get(cfg["name"])
        if squad is None:
            squad = self.do(f"create squad {cfg['name']} (leader {cfg['leader']})", "squad", "create",
                            "--name", cfg["name"], "--leader", cfg["leader"], "--description", cfg["description"])
        else:
            squad = multica("squad", "get", squad["id"])
        if squad is None:  # dry run, squad does not exist yet
            self.changes += 1
            print(f"would  set instructions, handoff mode {cfg['handoff_mode']} and {len(wanted_agents) - 1} members")
            return
        fields = [f for f, v in (("description", cfg["description"]), ("instructions", instructions),
                                 ("handoff_mode", cfg["handoff_mode"])) if not same(squad.get(f), v)]
        if fields:
            self.do(f"update squad {cfg['name']} ({', '.join(fields)})", "squad", "update", squad["id"],
                    "--description", cfg["description"], "--instructions", instructions,
                    "--handoff-mode", cfg["handoff_mode"])
        if squad.get("leader_id") != agent_ids.get(cfg["leader"]):
            self.do(f"set leader of {cfg['name']} to {cfg['leader']}", "squad", "update", squad["id"], "--leader", cfg["leader"])
        roles = {m["member_id"]: m.get("role") for m in multica("squad", "member", "list", squad["id"])}
        for agent in wanted_agents:
            if agent["name"] == cfg["leader"]:
                continue
            agent_id = agent_ids.get(agent["name"])
            if agent_id not in roles:
                self.do(f"add member {agent['name']}", "squad", "member", "add", squad["id"], "--member-id", agent_id or "?",
                        "--type", "agent", "--role", agent["role"])
            elif not same(roles[agent_id], agent["role"]):
                self.do(f"set role of {agent['name']}", "squad", "member", "set-role", squad["id"], "--member-id", agent_id,
                        "--member-type", "agent", "--role", agent["role"])
        extra = set(roles) - set(agent_ids.values())
        if extra:
            print(f"note   squad has {len(extra)} member(s) not in squad.json; left untouched")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--apply", action="store_true", help="make the changes (default: dry run)")
    parser.add_argument("--runtime", help="runtime provider for newly created agents, e.g. omp")
    parser.add_argument("--model", help="model for newly created agents (default: the runtime's default)")
    args = parser.parse_args()

    cfg = json.loads((ROOT / "squad.json").read_text(encoding="utf-8"))
    sync = Sync(args.apply, args.runtime, args.model)
    skill_ids = sync.skills(cfg["skills"])
    agent_ids = sync.agents(cfg["agents"], skill_ids)
    sync.squad(cfg["squad"], cfg["agents"], agent_ids)
    if sync.changes == 0:
        print("in sync")
    elif not args.apply:
        print(f"{sync.changes} change(s); run with --apply to make them")


if __name__ == "__main__":
    main()
