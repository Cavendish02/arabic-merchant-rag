from collections import Counter
from pathlib import Path

from app.corpus import load_dir
from evals.retrieval_eval import hit, load_golden

CORPUS = Path(__file__).resolve().parent.parent / "data" / "corpus"


def test_golden_shape():
    items = load_golden()
    assert len(items) == 50
    assert len({q["id"] for q in items}) == 50
    counts = Counter(q["dialect"] for q in items)
    assert set(counts) == {"msa", "gulf", "egy"}
    assert min(counts.values()) >= 15
    for q in items:
        assert q["status"] in {"verified", "needs_review"}
        assert q["question"].strip() and q["gold"]


def test_verified_gold_refs_exist_in_corpus():
    ids = {c.id for c in load_dir(CORPUS)}
    for q in load_golden():
        if q["status"] == "verified":
            for g in q["gold"]:
                assert g in ids, f"{q['id']}: {g} not in corpus"
            assert q["answer_key"]


def test_csv_loader_skips_blank_rows_and_splits_gold(tmp_path):
    p = tmp_path / "h.csv"
    p.write_text(
        "id,dialect,gold,question,status,note\n"
        "h1,gulf,store/returns#1|store/returns#3,ابي ارجع الثوب,verified,\n"
        "h2,egy,store/shipping#2,,verified,\n",
        encoding="utf-8-sig",
    )
    items = load_golden(p)
    assert len(items) == 1
    assert items[0]["gold"] == ["store/returns#1", "store/returns#3"]


def test_heldout_template_gold_refs_exist():
    ids = {c.id for c in load_dir(CORPUS)}
    rows = (CORPUS.parent.parent / "evals" / "golden" / "heldout_v1.csv").read_text(encoding="utf-8-sig")
    import csv
    import io
    for row in csv.DictReader(io.StringIO(rows)):
        for g in row["gold"].split("|"):
            assert g.strip() in ids


def test_hit_rank():
    assert hit(["a#2"], ["a#1", "a#2"]) == 2
    assert hit(["a"], ["b#1", "a#7"]) == 2  # doc-level ref
    assert hit(["a#3"], ["a#1"]) is None
