"""Domain-agnostic agent loop: Reason -> Act -> Observe.

Nothing in this file knows about files, HTTP, sales data or logs. A domain is
defined entirely by its tool registry and system prompt.

Tool registry format:
    {name: {"fn": callable, "args": [required], "optional": [optional],
            "desc": str, "example": dict, "max_repeats": int}}
"""
import json
import os
import pathlib
import time
from dataclasses import dataclass, field

DEFAULT_MODEL = os.environ.get("AGENT_MODEL", "gpt-4o-mini")

# Fixes that can be switched on one by one so their effect can be measured.
GUARDS = ("schema_hint", "list_tools", "dedupe", "require_observation", "restate_goal")


def openai_llm(model):
    """Return llm(messages) -> (text, prompt_tokens, completion_tokens)."""
    from openai import OpenAI

    client = OpenAI()  # reads OPENAI_API_KEY and optional OPENAI_BASE_URL

    def call(messages):
        kwargs = {"model": model, "messages": messages,
                  "response_format": {"type": "json_object"}}
        if model.startswith(("gpt-5", "gpt-6")):
            # Reasoning models: temperature is left at its default.
            kwargs["reasoning_effort"] = os.environ.get("AGENT_REASONING_EFFORT", "none")
        else:
            kwargs["temperature"] = 0
        if os.environ.get("AGENT_MAX_TOKENS"):
            kwargs["max_tokens"] = int(os.environ["AGENT_MAX_TOKENS"])
        r = client.chat.completions.create(**kwargs)
        return (r.choices[0].message.content,
                r.usage.prompt_tokens, r.usage.completion_tokens)

    return call


@dataclass
class Agent:
    tools: dict
    system_prompt: str
    max_steps: int = 10
    model: str = DEFAULT_MODEL
    llm: object = None
    guards: tuple = ()
    trace: list = field(default_factory=list)

    def _signature(self, name):
        t = self.tools[name]
        params = list(t["args"]) + [f"{a}?" for a in t.get("optional", [])]
        return f"{name}({', '.join(params)})"

    def _system(self):
        listing = "\n".join(f"- {self._signature(n)}: {t['desc']}"
                            for n, t in self.tools.items())
        return (f"{self.system_prompt}\nTools:\n{listing}\n"
                'Reply with ONLY one JSON object: {"thought": "", "action": "", '
                '"args": {}, "answer": ""}\n'
                '"action" is a tool name from the list, or "final" when the goal '
                'is complete. Arguments marked ? are optional.')

    def _act(self, name, args):
        """Run one tool call. Returns (observation, failure_signal_or_None)."""
        tool = self.tools.get(name)
        if tool is None:
            hint = f". Valid tools: {', '.join(self.tools)}" if "list_tools" in self.guards else ""
            return f"unknown tool {name}{hint}", "hallucinated_tool"
        allowed = set(tool["args"]) | set(tool.get("optional", []))
        if (not isinstance(args, dict) or set(args) - allowed
                or set(tool["args"]) - set(args)):
            msg = "error: bad arguments"
            if "schema_hint" in self.guards:
                msg += (f". Signature: {self._signature(name)}. "
                        f"Example args: {json.dumps(tool.get('example', {}))}")
            return msg, "tool_misuse"
        try:
            return str(tool["fn"](**args)), None
        except Exception as exc:  # a tool bug or bad value must not kill the loop
            return f"error: {type(exc).__name__}: {exc}", "tool_error"

    def run(self, goal):
        llm = self.llm or openai_llm(self.model)
        self.trace = []
        msgs = [{"role": "system", "content": self._system()},
                {"role": "user", "content": goal}]
        started = time.time()
        usage = [0, 0]
        previous, repeats, observed = None, 0, 0

        def result(ok, answer, steps, stop):
            return {"ok": ok, "answer": answer, "steps": steps, "stop": stop,
                    "secs": round(time.time() - started, 2),
                    "prompt_tokens": usage[0], "completion_tokens": usage[1],
                    "model": self.model, "guards": list(self.guards),
                    "goal": goal, "trace": self.trace}

        for step in range(1, self.max_steps + 1):
            try:
                raw, p_tok, c_tok = llm(msgs)
            except Exception as exc:
                return result(False, f"{type(exc).__name__}: {exc}", step, "api_error")
            usage[0] += p_tok
            usage[1] += c_tok
            entry = {"step": step}
            self.trace.append(entry)

            try:
                d = json.loads(raw)
                if not isinstance(d, dict):
                    raise ValueError("not an object")
            except (ValueError, TypeError):
                entry.update(raw=str(raw)[:800], failure="invalid_json")
                msgs += [{"role": "assistant", "content": str(raw)},
                         {"role": "user", "content": "Observation: reply was not a JSON object."}]
                continue

            action = str(d.get("action", ""))
            args = d.get("args") or {}
            entry.update(thought=d.get("thought", ""), action=action, args=args)

            if action == "final":
                if observed == 0:
                    entry["failure"] = "premature_final"
                    if "require_observation" in self.guards:
                        obs = "rejected: call at least one tool before final."
                        entry["observation"] = obs
                        msgs += [{"role": "assistant", "content": raw},
                                 {"role": "user", "content": f"Observation: {obs}"}]
                        continue
                entry["answer"] = d.get("answer", "")
                return result(True, entry["answer"], step, "final")

            key = (action, json.dumps(args, sort_keys=True))
            repeats = repeats + 1 if key == previous else 1
            previous = key
            limit = self.tools.get(action, {}).get("max_repeats", 1)
            looping = repeats > limit

            if looping and "dedupe" in self.guards:
                obs, signal = ("skipped: you already made this exact call. "
                               "Use the earlier observation and move on."), "looping"
            else:
                obs, signal = self._act(action, args)
                if looping:
                    signal = "looping"
                observed += 1

            entry.update(observation=obs[:800], observation_source="environment")
            if signal:
                entry["failure"] = signal
            reminder = f"\nGoal reminder: {goal}" if "restate_goal" in self.guards else ""
            msgs += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": f"Observation: {obs}{reminder}"}]

        return result(False, "step limit", self.max_steps, "step_limit")


def save_trace(result, path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
