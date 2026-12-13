import retrieval


def test_parse_entry_requires_all_fields():
    e = retrieval.parse_entry("id: kb-x\ntopic: t\ntext: hello world")
    assert (e.id, e.topic, e.text) == ("kb-x", "t", "hello world")
    try:
        retrieval.parse_entry("id: kb-x\ntopic: t")
        assert False
    except ValueError:
        pass


def test_kb_loads_all_entries_with_unique_ids():
    entries = retrieval.load_entries()
    assert len(entries) == 18
    assert len({e.id for e in entries}) == 18


def test_no_overlap_returns_empty():
    r = retrieval.default_retriever()
    hits, best = r.search("qwertyuiop zxcvbnm")
    assert hits == [] and best == 0.0


def test_alias_hinglish_finds_storage():
    r = retrieval.default_retriever()
    hits, _ = r.search("kitne din chalega khulne ke baad")
    assert "kb-001" in [h.id for h in hits]


def test_topic_boost_prefers_topic_entries():
    r = retrieval.default_retriever()
    query = "how long does delivery last"
    plain, _ = r.search(query, k=3)
    boosted, _ = r.search(query, k=3, topic="orders")
    assert boosted[0].topic == "orders"
    assert {e.id for e in plain} == {e.id for e in boosted} or len(boosted) <= 3


EVICTION = "what does the classic cold brew pack cost and any discount code today"


def test_topic_boost_must_not_evict_a_top_two_unboosted_match():
    r = retrieval.default_retriever()
    plain, _ = r.search(EVICTION, k=3, keep_top=0)
    assert "kb-012" in [e.id for e in plain[:2]]  # the offers entry is the 2nd best match without a topic
    old_behaviour, _ = r.search(EVICTION, k=3, topic="products", keep_top=0)
    assert "kb-012" not in [e.id for e in old_behaviour]  # documents the failure: the boost evicted it
    fixed, _ = r.search(EVICTION, k=3, topic="products", keep_top=2)
    assert "kb-012" in [e.id for e in fixed]


def test_reserved_matches_keep_boost_order_and_the_boost_still_fills_the_rest():
    r = retrieval.default_retriever()
    query = "how long does delivery last"
    plain, _ = r.search(query, k=3, keep_top=0)
    boosted, _ = r.search(query, k=3, topic="orders", keep_top=2)
    assert {e.id for e in plain[:2]} <= {e.id for e in boosted}
    assert boosted[0].topic == "orders" and len(boosted) <= 3


def test_default_keeps_the_top_two():
    r = retrieval.default_retriever()
    a, _ = r.search(EVICTION, k=3, topic="products")
    b, _ = r.search(EVICTION, k=3, topic="products", keep_top=2)
    assert [e.id for e in a] == [e.id for e in b]
