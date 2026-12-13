"""Interactive Brew Buddy demo for a screen recording. Run from the repo root: python scripts/chat.py [--setup decision].
Shows how each message was routed, the tokens, the cost and the latency next to the answer. Commands: :setup NAME, :setups, :quit."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import bot  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup", default="decision", choices=sorted(bot.SETUPS))
    setup = parser.parse_args().setup
    pipeline = bot.Pipeline()
    rupees = pipeline.config["usd_to_inr"]
    print(f"Brew Buddy demo, setup '{setup}'. Type a message, or :setups / :setup NAME / :quit.")
    while True:
        try:
            text = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text in (":quit", ":q"):
            return
        if text == ":setups":
            print(", ".join(sorted(bot.SETUPS)))
            continue
        if text.startswith(":setup "):
            name = text.split(None, 1)[1]
            if name in bot.SETUPS:
                setup = name
                print(f"setup is now '{setup}'")
            else:
                print("unknown setup; try :setups")
            continue
        if not text:
            continue
        r = pipeline.respond(setup, text)
        flags = ",".join(k for k, v in r["flags"].items() if v) or "-"
        print(f"\nbrew> {r['answer']}")
        print(f"      [{r['route']}/{r['reason']}  flags: {flags}  topic: {r['topic']}  llm calls: {r['llm_calls']}  "
              f"tokens in/out: {r['input_tokens']}/{r['output_tokens']}  cost: Rs {r['cost_usd'] * rupees:.4f}  {r['latency_s']}s]")


if __name__ == "__main__":
    main()
