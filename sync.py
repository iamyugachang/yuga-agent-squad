#!/usr/bin/env python3
"""Sync squad.json (skills, agents, squads, workflow, properties, views) into the current Multica workspace.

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
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def multica(*args):
    proc = subprocess.run(["multica", *args, "--output", "json"], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"multica {' '.join(args[:4])} failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8").strip()


def sha256(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def same(a, b):
    return (a or "").strip() == (b or "").strip()


def property_differences(cfg, current):
    """Fields of a saved property that differ from squad.json. Option names count in order; colours do not."""
    return [field for field, differs in (
        ("description", not same(current.get("description"), cfg["description"])),
        ("options", [o["name"] for o in (current.get("config") or {}).get("options") or []] != cfg["options"]),
    ) if differs]


def view_differences(cfg, current, keys):
    """Parts of a saved view that differ from squad.json. `keys` maps status names to status keys.
    The view must filter on exactly the listed statuses; other display settings are left to the person."""
    query, display = current.get("query") or {}, current.get("display") or {}
    statuses = sorted(keys.get(s, s) for s in cfg["statuses"])
    return [part for part, differs in (
        ("scope variant", current.get("scope_variant") != cfg["scope_variant"]),
        ("filters", set(query) - {"statusFilters"} or sorted(query.get("statusFilters") or []) != statuses),
        ("layout", display.get("viewMode") != cfg["view_mode"]),
    ) if differs]


class Sync:
    def __init__(self, apply, runtime, model):
        self.apply, self.runtime, self.model = apply, runtime, model
        self.changes = 0

    def do(self, label, *args):
        """Report a change; run it when applying. Returns the CLI's JSON, or None on a dry run."""
        self.changes += 1
        print(("apply  " if self.apply else "would  ") + label)
        return multica(*args) if self.apply else None

    def pending(self, label):
        """Report a change that cannot be worked out until an earlier one has been applied."""
        self.changes += 1
        print("would  " + label)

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
            attached = {}
            if name not in ids:
                made = self.do(f"create skill {name}", "skill", "create", "--name", name,
                               "--description", skill["description"], "--content-file", path)
                if made:
                    ids[name] = made["id"]
            else:
                current = multica("skill", "get", ids[name])
                attached = {f["path"]: f["content_hash"] for f in current.get("files", [])}
                if current.get("content_hash") != sha256(skill["content_file"]) or not same(current.get("description"), skill["description"]):
                    self.do(f"update skill {name}", "skill", "update", ids[name], "--description", skill["description"],
                            "--content-file", path, "--base-revision", str(current["revision"]))
            for file_path, rel in skill.get("files", {}).items():
                if attached.get(file_path) != sha256(rel):
                    self.do(f"{'update' if file_path in attached else 'add'} file {file_path} of skill {name}",
                            "skill", "files", "upsert", ids.get(name, "?"), "--path", file_path,
                            "--content-file", str(ROOT / rel))
        return ids

    def agents(self, wanted, protocol, skill_ids):
        ids = {a["name"]: a["id"] for a in multica("agent", "list")}
        for agent in wanted:
            name = agent["name"]
            instructions = read(agent["instructions_file"]) + "\n\n" + protocol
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
                label = f"set skills of {name}: {', '.join(want) or '(none)'}"
                if name not in ids or any(s not in skill_ids for s in want):
                    self.pending(label)
                else:
                    self.do(label, "agent", "skills", "set", ids[name], "--skill-ids", ",".join(skill_ids[s] for s in want))
        return ids

    def squads(self, wanted, agent_ids):
        ids = {s["name"]: s["id"] for s in multica("squad", "list")}
        for cfg in wanted:
            name, instructions = cfg["name"], read(cfg["instructions_file"])
            if name not in ids:
                made = self.do(f"create squad {name} (leader {cfg['leader']})", "squad", "create", "--name", name,
                               "--leader", cfg["leader"], "--description", cfg["description"])
                if not made:
                    self.pending(f"set instructions, handoff mode {cfg['handoff_mode']} and {len(cfg['members'])} member(s) of {name}")
                    continue
                ids[name] = made["id"]
            squad = multica("squad", "get", ids[name])
            fields = [f for f, v in (("description", cfg["description"]), ("instructions", instructions),
                                     ("handoff_mode", cfg["handoff_mode"])) if not same(squad.get(f), v)]
            if fields:
                self.do(f"update squad {name} ({', '.join(fields)})", "squad", "update", ids[name],
                        "--description", cfg["description"], "--instructions", instructions,
                        "--handoff-mode", cfg["handoff_mode"])
            if squad.get("leader_id") != agent_ids.get(cfg["leader"]):
                self.do(f"set leader of {name} to {cfg['leader']}", "squad", "update", ids[name], "--leader", cfg["leader"])
            members = multica("squad", "member", "list", ids[name])
            roles = {m["member_id"]: m.get("role") for m in members}
            keep = {agent_ids.get(n) for n in [cfg["leader"], *(m["name"] for m in cfg["members"])]}
            names = {agent_id: agent for agent, agent_id in agent_ids.items()}
            for m in members:
                if m["member_type"] == "agent" and m["member_id"] not in keep:
                    self.do(f"remove {names.get(m['member_id'], m['member_id'])} from squad {name}",
                            "squad", "member", "remove", ids[name], "--member-id", m["member_id"], "--type", "agent")
            for member in cfg["members"]:
                agent_id = agent_ids.get(member["name"])
                if agent_id not in roles:
                    self.do(f"add {member['name']} to squad {name}", "squad", "member", "add", ids[name],
                            "--member-id", agent_id or "?", "--type", "agent", "--role", member["role"])
                elif not same(roles[agent_id], member["role"]):
                    self.do(f"set role of {member['name']} in squad {name}", "squad", "member", "set-role", ids[name],
                            "--member-id", agent_id, "--member-type", "agent", "--role", member["role"])
        return ids

    def workflow(self, cfg, agent_ids, squad_ids):
        name = cfg["name"]
        handoffs = [s for s in cfg["steps"] if "handler" in s]
        if name not in {w["name"] for w in multica("workflow", "list")}:
            steps = [{"new_status": s["new_status"]} if "new_status" in s else {"status_key": s["status"]} for s in cfg["steps"]]
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(steps, f)
            made = self.do(f"create workflow {name}", "workflow", "create", "--name", name,
                           "--description", cfg["description"], "--steps-file", f.name)
            if not made:
                self.pending(f"set {len(handoffs)} handoff(s) of workflow {name}")
                return
        keys = {s["name"]: s["key"] for s in multica("issue-status", "list")}

        def key(ref):
            return keys.get(ref, ref) if ref else ""

        current = {s["status_key"]: s for s in multica("workflow", "get", name)["steps"]}
        for step in handoffs:
            status = key(step["new_status"]["name"] if "new_status" in step else step["status"])
            kind, _, target = step["handler"].partition(":")
            target_id = {"agent": agent_ids, "squad": squad_ids}.get(kind, {}).get(target)
            have = current.get(status, {})
            handler = have.get("handler") or {}
            if (handler.get("type") == kind and handler.get("id") == target_id
                    and same(have.get("instructions"), read(step["instructions_file"]))
                    and (have.get("next_status_key") or "") == key(step.get("next"))
                    and (have.get("back_status_key") or "") == key(step.get("back"))):
                continue
            if kind in ("agent", "squad") and not target_id:
                self.pending(f"set step {status}: {target}")
                continue
            self.do(f"set step {status}: {target or kind}", "workflow", "handoff", "set", name, status,
                    "--handler", target_id or kind, "--instructions-file", str(ROOT / step["instructions_file"]),
                    "--next", key(step.get("next")), "--back", key(step.get("back")))

    def properties(self, wanted):
        current = {p["name"]: p for p in multica("property", "list")}
        for cfg in wanted:
            name, options = cfg["name"], [arg for option in cfg["options"] for arg in ("--option", option)]
            have = current.get(name)
            if not have:
                self.do(f"create property {name} ({cfg['type']}: {', '.join(cfg['options'])})", "property", "create",
                        "--name", name, "--type", cfg["type"], "--description", cfg["description"], *options)
            elif have["type"] != cfg["type"]:
                sys.exit(f"property {name} is {have['type']} in Multica but {cfg['type']} in squad.json; "
                         "a property's type cannot change")
            else:
                fields = property_differences(cfg, have)
                if fields:
                    self.do(f"update property {name} ({', '.join(fields)})", "property", "update", have["id"],
                            "--description", cfg["description"], *options)

    def views(self, wanted):
        keys = {s["name"]: s["key"] for s in multica("issue-status", "list")}
        saved = multica("view", "list")
        for cfg in wanted:
            name = cfg["name"]
            have = next((v for v in saved if v["name"] == name and v["scope_type"] == cfg["scope"]), None)
            filters = [arg for status in cfg["statuses"] for arg in ("--status", status)]
            shape = ["--scope-variant", cfg["scope_variant"], *filters, "--view-mode", cfg["view_mode"]]
            summary = f"{cfg['scope']} {cfg['scope_variant']}: {', '.join(cfg['statuses'])}; {cfg['view_mode']}"
            if not have:
                self.do(f"create view {name} ({summary})", "view", "create", "--name", name, "--scope", cfg["scope"], *shape)
            else:
                parts = view_differences(cfg, have, keys)
                if parts:
                    self.do(f"update view {name} ({', '.join(parts)})", "view", "update", have["id"], "--clear-filters", *shape)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--apply", action="store_true", help="make the changes (default: dry run)")
    parser.add_argument("--runtime", help="runtime provider for newly created agents, e.g. omp")
    parser.add_argument("--model", help="model for newly created agents (default: the runtime's default)")
    args = parser.parse_args()

    cfg = json.loads((ROOT / "squad.json").read_text(encoding="utf-8"))
    sync = Sync(args.apply, args.runtime, args.model)
    skill_ids = sync.skills(cfg["skills"])
    agent_ids = sync.agents(cfg["agents"], read(cfg["protocol_file"]), skill_ids)
    squad_ids = sync.squads(cfg["squads"], agent_ids)
    sync.workflow(cfg["workflow"], agent_ids, squad_ids)
    sync.properties(cfg.get("properties", []))
    sync.views(cfg.get("views", []))
    if sync.changes == 0:
        print("in sync")
    elif not args.apply:
        print(f"{sync.changes} change(s); run with --apply to make them")


if __name__ == "__main__":
    main()
