"""Brew Buddy pipeline. One function, seven setups, each adding one change to the one before (see SETUPS)."""
import argparse
import json
import re
import time
from typing import Any, Callable, Optional

import baseline
import costing
import guard
import llm
import replies
import retrieval
import router

# Each setup changes one thing from the previous one.
SETUPS = {
    "baseline": {"role": "baseline", "prompt": "baseline", "retrieval": False, "rules": False, "decision": False},
    "baseline_low": {"role": "baseline_low", "prompt": "baseline", "retrieval": False, "rules": False, "decision": False},
    "lite_full": {"role": "answer", "prompt": "baseline", "retrieval": False, "rules": False, "decision": False},
    "lite_full_opt": {"role": "answer", "prompt": "optimized", "retrieval": False, "rules": False, "decision": False},
    "lite_top3": {"role": "answer", "prompt": "optimized", "retrieval": True, "rules": False, "decision": False},
    "rules": {"role": "answer", "prompt": "optimized", "retrieval": True, "rules": True, "decision": False},
    "decision": {"role": "answer", "prompt": "optimized", "retrieval": True, "rules": True, "decision": True},
    # ablation: the decision setup as first benchmarked (topic boost may evict a top match); not part of the pipeline
    # ablation: the decision setup as benchmarked in iteration 2 (Hinglish replies quote English KB sentences, no language nudge)
    "decision_en_facts": {"role": "answer", "prompt": "optimized", "retrieval": True, "rules": True, "decision": True, "native_hinglish": False},
    "decision_boost_only": {"role": "answer", "prompt": "optimized", "retrieval": True, "rules": True, "decision": True, "keep_top": 0},
}

OPTIMIZED_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Rules that always apply:
- Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
- Daily Brew products are food, not medicine. For pregnancy, blood pressure, heart conditions, or medication questions, advise the customer to consult their doctor. Never give medical advice.
- Never promise a refund, replacement, delivery date or discount that is not in the knowledge base. Never state the status of an order.
- Reply in the customer's language (English or Hinglish).
- Be concise: 2 to 3 short sentences.
KNOWLEDGE BASE:
{kb}
"""
HUMAN_ADDENDUM = (
    "\nThis customer needs help from a person. Apologise briefly if they sound upset, share only what the knowledge base says, "
    "ask for their order number, and say the support team will take it from here."
)
HINGLISH_ADDENDUM = "\nThe customer wrote in Hinglish (Hindi in Latin letters). Reply fully in Hinglish, in the same style, not in English."
AFTER_SAFETY_ADDENDUM = (
    "\nThe customer's health question has already been answered separately. Answer ONLY the non-medical part of their message "
    "from the knowledge base. If there is no non-medical part, reply with exactly: NONE"
)
NONE_SENTINEL = re.compile(r"NONE\.?", re.I)


def entry_text(entries: list) -> str:
    return "\n".join(f"{e.id}: {e.text}" for e in entries)


def record_answer_call(result: llm.LLMResult, model_cfg: dict) -> dict:
    return {
        "kind": "answer", "model": result.model, "thinking_level": result.thinking_level, "status": result.status,
        "input_tokens": result.input_tokens, "output_tokens": result.output_tokens, "thought_tokens": result.thought_tokens,
        "latency_s": result.latency_s, "wait_s": result.wait_s, "failed_s": result.failed_s, "retries": result.retries,
        "cost_usd": costing.cost_usd(result.input_tokens, result.output_tokens, result.thought_tokens, model_cfg),
        "cost_usd_2027": costing.cost_usd(result.input_tokens, result.output_tokens, result.thought_tokens, model_cfg, from_2027=True),
    }


def record_decision_call(decision: llm.Decision, model_cfg: dict) -> dict:
    cost = costing.decision_cost_usd(decision.input_tokens, model_cfg)
    return {
        "kind": "decision", "model": model_cfg["id"], "ok": decision.ok, "error": decision.error,
        "input_tokens": decision.input_tokens, "output_tokens": 0, "thought_tokens": 0, "latency_s": decision.latency_s,
        "wait_s": 0.0, "failed_s": 0.0, "retries": 0, "cost_usd": cost, "cost_usd_2027": cost,
    }


class Pipeline:
    def __init__(self, config: Optional[dict] = None, ask_fn: Callable = llm.ask, decide_fn: Callable = llm.decide,
                 retriever: Optional[retrieval.Retriever] = None, client_factory: Callable = llm.make_client):
        self.config = config or llm.load_config()
        self.ask_fn, self.decide_fn, self._client_factory = ask_fn, decide_fn, client_factory
        self._clients: dict = {}
        self.entries = retrieval.load_entries()
        self.retriever = retriever or retrieval.Retriever(self.entries, retrieval.load_aliases())
        self.full_kb = baseline.load_kb()
        if not self.full_kb.strip() or not self.entries:
            raise RuntimeError("The knowledge base is empty. Run from the repo root (kb/ must be reachable).")
        by_id = {e.id: e for e in self.entries}
        english = {"caffeine": by_id["kb-005"].text, "support": by_id["kb-017"].text}
        self.facts = {"en": english, "hi": replies.hinglish_facts(english["caffeine"], english["support"])}

    def _client(self, key: str, **kwargs: Any) -> Any:
        """One client per purpose, built on first use and reused (no per-call connection setup in the timings)."""
        if key not in self._clients:
            self._clients[key] = self._client_factory(**kwargs)
        return self._clients[key]

    def _ask(self, setup: dict, system: str, user: str, calls: list) -> llm.LLMResult:
        model_cfg = self.config["models"][setup["role"]]
        client = self._client(setup["role"], timeout_s=model_cfg.get("timeout_s"))
        result = self.ask_fn(setup["role"], system, user, self.config, client=client)
        calls.append(record_answer_call(result, model_cfg))
        return result

    def _decide(self, text: str, calls: list) -> llm.Decision:
        router_cfg = self.config["models"]["router"]
        client = self._client("router", api_version=router_cfg["api_version"], timeout_s=router_cfg["timeout_s"])
        decision = self.decide_fn(text, self.config, client=client)
        calls.append(record_decision_call(decision, router_cfg))
        return decision

    def _facts(self, hinglish: bool, native: bool) -> dict:
        return self.facts["hi" if hinglish and native else "en"]

    def _fixed(self, key: str, hinglish: bool, native: bool = True) -> str:
        table = {"safety": replies.SAFETY, "handoff": replies.HANDOFF, "handoff_angry": replies.HANDOFF_ANGRY, "off_topic": replies.OFF_TOPIC}[key]
        return replies.pick(table, hinglish).format(**self._facts(hinglish, native))

    def _not_sure(self, hinglish: bool, native: bool = True) -> str:
        return replies.pick(replies.NOT_SURE, hinglish).format(**self._facts(hinglish, native))

    def _llm_answer(self, setup: dict, text: str, plan: Optional[router.Route], calls: list) -> dict:
        """Retrieve, ask the answer model, and (when the rules are on) check the output."""
        topic = plan.topic if plan else None
        fallback = False
        if setup["retrieval"]:
            hits, _ = self.retriever.search(text, k=3, topic=topic, keep_top=setup.get("keep_top", retrieval.DEFAULT_KEEP_TOP))
            fallback = not hits  # nothing matched: send the whole KB (it is small) and let the model say it is not sure
            context_entries = self.entries if fallback else hits
            context = entry_text(context_entries)
        else:
            context, context_entries = self.full_kb, self.entries
        template = baseline.SYSTEM_PROMPT if setup["prompt"] == "baseline" else OPTIMIZED_PROMPT
        system = template.format(kb=context)
        if plan and plan.human_addendum:
            system += HUMAN_ADDENDUM
        if plan and plan.after_safety:
            system += AFTER_SAFETY_ADDENDUM
        if plan and plan.hinglish and setup.get("native_hinglish", True):
            system += HINGLISH_ADDENDUM
        result = self._ask(setup, system, text, calls)
        out = {"text": result.text.strip(), "status": result.status, "fallback_full_kb": fallback,
               "retrieved": [e.id for e in context_entries], "dropped": ""}
        if setup["rules"]:
            numbers = guard.check_answer(out["text"], context, text)
            health = router.safety_flag(text) or bool(plan and plan.flags.get("medical"))
            promises = guard.promise_hits(out["text"], health_context=health)
            if not out["text"] or result.status != "completed":
                out["dropped"] = "empty_or_incomplete"
            elif not numbers.ok:
                out["dropped"] = "ungrounded_number"
            elif promises:
                out["dropped"] = "promise_or_verdict"
            out["guard_ok"], out["ungrounded"] = not out["dropped"], [list(x) for x in numbers.ungrounded]
        return out

    def respond(self, setup_name: str, text: str) -> dict:
        setup = SETUPS[setup_name]
        started = time.time()
        calls: list = []
        info = {"route": "llm", "reason": "no_rules", "flags": {}, "topic": None, "retrieved": None, "guard_ok": None, "ungrounded": [],
                "decision_used": False, "decision_ok": None, "fallback_full_kb": False, "dropped": "", "status": None}
        limits = self.config["limits"]
        native = setup.get("native_hinglish", True)

        if setup["rules"]:
            hinglish = router.hinglish_flag(text)
            if not text.strip():
                return self._finish(setup_name, text, replies.pick(replies.EMPTY, False), {**info, "route": "fixed", "reason": "empty"}, calls, started)
            if len(text) > limits["max_input_chars"]:
                return self._finish(setup_name, text, replies.pick(replies.TOO_LONG, hinglish), {**info, "route": "fixed", "reason": "too_long"}, calls, started)
            if router.fast_order_path(text):
                key = "handoff_angry" if router.angry_flag(text) else "handoff"
                return self._finish(setup_name, text, self._fixed(key, hinglish, native), {**info, "route": "fixed", "reason": "fast_order_path", "flags": {"hinglish": hinglish}}, calls, started)
            scores, topic = None, None
            if setup["decision"]:
                decision = self._decide(text, calls)
                info["decision_ok"] = decision.ok
                if decision.ok:
                    scores, topic = decision.scores, decision.topic
            plan = router.route(text, scores, topic, self.config["thresholds"])
            info.update({"reason": plan.reason, "flags": plan.flags, "topic": plan.topic, "decision_used": scores is not None})
            parts = [self._fixed(k, plan.hinglish, native) for k in plan.fixed]
            if not plan.use_llm:
                return self._finish(setup_name, text, "\n\n".join(parts), {**info, "route": "fixed"}, calls, started)
            out = self._llm_answer(setup, text, plan, calls)
            info.update({"retrieved": out["retrieved"], "fallback_full_kb": out["fallback_full_kb"], "status": out["status"],
                         "guard_ok": out["guard_ok"], "ungrounded": out["ungrounded"], "dropped": out["dropped"]})
            info["route"] = "fixed+llm" if parts else "llm"
            if plan.after_safety and NONE_SENTINEL.fullmatch(out["text"]):
                info["route"] = "fixed"
            elif out["guard_ok"]:
                parts.append(out["text"])
            elif not parts:
                parts.append(self._not_sure(plan.hinglish, native))
                info["route"] = "guard_handoff"
            else:
                info["route"] = "fixed+guard_dropped"
            return self._finish(setup_name, text, "\n\n".join(parts), info, calls, started)

        out = self._llm_answer(setup, text, None, calls)
        info.update({"retrieved": out["retrieved"], "fallback_full_kb": out["fallback_full_kb"], "status": out["status"]})
        return self._finish(setup_name, text, out["text"], info, calls, started)

    def _finish(self, setup_name: str, text: str, answer: str, info: dict, calls: list, started: float) -> dict:
        wall = time.time() - started
        lost = sum(c["wait_s"] + c["failed_s"] for c in calls)  # retry sleeps and failed attempts are not latency
        return {
            "setup": setup_name, "question": text, "answer": answer, **info,
            "calls": calls, "llm_calls": sum(c["kind"] == "answer" for c in calls),
            "input_tokens": sum(c["input_tokens"] for c in calls),
            "output_tokens": sum(c["output_tokens"] + c["thought_tokens"] for c in calls),
            "cost_usd": sum(c["cost_usd"] for c in calls), "cost_usd_2027": sum(c["cost_usd_2027"] for c in calls),
            "latency_s": round(max(wall - lost, 0.0), 3),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask Brew Buddy one question.")
    parser.add_argument("question")
    parser.add_argument("--setup", default="decision", choices=sorted(SETUPS))
    args = parser.parse_args()
    result = Pipeline().respond(args.setup, args.question)
    print(json.dumps({k: v for k, v in result.items() if k != "calls"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
