"""BM25 top-k retrieval over kb/. Aliases (config/aliases.json) widen what a query can match; they are never sent to a model."""
import glob
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rank_bm25 import BM25Plus

ROOT = Path(__file__).parent
STOPWORDS = frozenset(
    "a an the is are was be to of in on at it its and or for with my i me you your do does did can could how what when where "
    "which who this that there any have has will would should please hai ho ka ki ke ko se me mein kya ye yeh toh to bhi".split()
)
TOPIC_BOOST = 0.25  # entries in the chosen topic get +25% of the best raw score
DEFAULT_KEEP_TOP = 2  # the best matches by raw score that the topic boost can never push out


@dataclass(frozen=True)
class Entry:
    id: str
    topic: str
    text: str


def tokenize(text: str) -> list:
    return [t for t in re.findall(r"[a-z0-9₹°%]+", text.lower()) if t not in STOPWORDS]


def parse_entry(raw: str) -> Entry:
    fields = {}
    for line in raw.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() in ("id", "topic", "text"):
            fields[key.strip()] = value.strip()
    missing = {"id", "topic", "text"} - fields.keys()
    if missing:
        raise ValueError(f"KB entry is missing {sorted(missing)}")
    return Entry(fields["id"], fields["topic"], fields["text"])


def load_entries(kb_glob: str = "kb/*") -> list:
    return [parse_entry(Path(p).read_text(encoding="utf-8")) for p in sorted(glob.glob(str(ROOT / kb_glob)))]


def load_aliases(path: Path = ROOT / "config" / "aliases.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Retriever:
    def __init__(self, entries: list, aliases: dict):
        self.entries = list(entries)
        docs = [tokenize(f"{e.text} {e.topic} {aliases.get(e.id, '')}") for e in self.entries]
        self._doc_tokens = [set(d) for d in docs]
        self._bm25 = BM25Plus(docs)

    def search(self, query: str, k: int = 3, topic: Optional[str] = None, keep_top: int = DEFAULT_KEEP_TOP) -> tuple:
        """Returns (top-k entries, best raw score). Score 0 means no query word matched anything.

        The topic boost may reorder results and fill the free slots, but it never evicts the `keep_top` best matches by raw score
        (a two-topic question such as price plus discount code must not lose its second topic to the boosted one)."""
        tokens = tokenize(query)
        if not tokens:
            return [], 0.0
        scores = list(self._bm25.get_scores(tokens))
        # BM25Plus gives every doc a small floor; a doc matches only if it shares a query token
        raw = [s if self._doc_tokens[i] & set(tokens) else 0.0 for i, s in enumerate(scores)]
        best = max(raw)
        if best <= 0:
            return [], 0.0
        boosted = [s + (TOPIC_BOOST * best if topic and self.entries[i].topic == topic else 0.0) for i, s in enumerate(raw)]
        by_raw = sorted((i for i in range(len(raw)) if raw[i] > 0), key=lambda i: (-raw[i], self.entries[i].id))
        by_boosted = sorted((i for i in range(len(raw)) if raw[i] > 0), key=lambda i: (-boosted[i], self.entries[i].id))
        chosen = by_raw[: min(keep_top, k)]
        chosen += [i for i in by_boosted if i not in chosen][: k - len(chosen)]
        chosen.sort(key=lambda i: (-boosted[i], self.entries[i].id))
        return [self.entries[i] for i in chosen], best


def default_retriever() -> Retriever:
    return Retriever(load_entries(), load_aliases())
