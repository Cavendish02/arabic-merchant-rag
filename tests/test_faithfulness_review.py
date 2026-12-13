import csv
import json

from evals.faithfulness_review import sample, score


def test_sample_then_score(tmp_path):
    answers = tmp_path / "a.jsonl"
    rows = [
        {"id": "q1", "dialect": "gulf", "question": "س1", "answer": "ج [store/returns#1]",
         "citations": ["store/returns#1"], "refused": False},
        {"id": "q2", "dialect": "egy", "question": "س2", "answer": "رفض", "citations": [], "refused": True},
        {"id": "q3", "dialect": "msa", "question": "س3", "answer": "ج [store/shipping#3]",
         "citations": ["store/shipping#3"], "refused": False},
    ]
    answers.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    sheet = sample(answers, n=10)
    got = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    assert {r["id"] for r in got} == {"q1", "q3"}  # refusals skipped
    assert all(r["cited_text"] for r in got)

    for r in got:
        r["faithful"] = "1" if r["id"] == "q1" else "0"
    with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(got[0]))
        w.writeheader()
        w.writerows(got)
    s = score(sheet)
    assert s["reviewed"] == 2 and s["faithfulness"] == 0.5
