#!/usr/bin/env python3
"""Apply the workflow variant to the current Multica workspace: prefixed agents plus a project workflow.

    python3 workflow/apply.py --runtime omp [--model <id>]

Prototype for comparing against the squad variant; always applies. Standard library only.
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def multica(*args):
    proc = subprocess.run(["multica", *args, "--output", "json"], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"multica {' '.join(args[:4])} failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8").strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--model")
    args = parser.parse_args()

    squad = json.loads(read("squad.json"))
    wf = json.loads(read("workflow/workflow.json"))
    prefix, protocol = wf["agent_prefix"], read(wf["protocol_file"])

    runtime = [r for r in multica("runtime", "list") if r["provider"] == args.runtime][0]["id"]
    skill_ids = {s["name"]: s["id"] for s in multica("skill", "list")}
    agent_ids = {a["name"]: a["id"] for a in multica("agent", "list")}
    for agent in squad["agents"]:
        name = prefix + agent["name"]
        instructions = read(agent["instructions_file"]) + "\n\n" + protocol
        if name in agent_ids:
            multica("agent", "update", agent_ids[name], "--instructions", instructions, "--description", agent["description"])
            print("updated agent", name)
        else:
            create = ["agent", "create", "--name", name, "--description", agent["description"],
                      "--instructions", instructions, "--runtime-id", runtime]
            agent_ids[name] = multica(*create, *(["--model", args.model] if args.model else []))["id"]
            print("created agent", name)
        multica("agent", "skills", "set", agent_ids[name], "--skill-ids", ",".join(skill_ids[s] for s in agent["skills"]))

    squad_names = {}
    squads = {s["name"]: s["id"] for s in multica("squad", "list")}
    for sq in wf.get("squads", []):
        name = prefix + sq["name"]
        squad_names[sq["name"]] = name
        if name not in squads:
            squads[name] = multica("squad", "create", "--name", name, "--leader", prefix + sq["leader"],
                                   "--description", sq["description"])["id"]
            print("created squad", name)
        multica("squad", "update", squads[name], "--instructions", read(sq["instructions_file"]),
                "--handoff-mode", sq["handoff_mode"])
        have = {m["member_id"] for m in multica("squad", "member", "list", squads[name])}
        for member in sq["members"]:
            if agent_ids[prefix + member["name"]] not in have:
                multica("squad", "member", "add", squads[name], "--member-id", agent_ids[prefix + member["name"]],
                        "--type", "agent", "--role", member["role"])

    existing = {w["name"]: w for w in multica("workflow", "list")}
    if wf["name"] not in existing:
        steps = [{"new_status": s["new_status"]} if "new_status" in s else {"status_key": s["status"]} for s in wf["steps"]]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(steps, f)
        multica("workflow", "create", "--name", wf["name"], "--description", wf["description"], "--steps-file", f.name)
        print("created workflow", wf["name"])
    statuses = {s["name"]: s["key"] for s in multica("issue-status", "list")}

    def key(ref):
        return statuses.get(ref, ref)

    for step in wf["steps"]:
        if "handler" not in step:
            continue
        status = key(step["new_status"]["name"] if "new_status" in step else step["status"])
        handler = step["handler"]
        if handler.startswith("squad:"):
            handler = squad_names[handler[len("squad:"):]]
        elif handler not in ("project_lead", "none"):
            handler = prefix + handler
        multica("workflow", "handoff", "set", wf["name"], status, "--handler", handler,
                "--instructions-file", str(ROOT / step["instructions_file"]),
                "--next", key(step.get("next", "")), "--back", key(step.get("back", "")))
        print(f"step {status}: {handler}")


if __name__ == "__main__":
    main()
