from fm_agent.models import Candidate
from fm_agent.store import InMemoryCandidateStore


def _make_candidate(candidate_id: str, objective: str, content: str) -> Candidate:
    return Candidate(id=candidate_id, content=content, metadata={"objective": objective})


def test_similar_objective_ranks_closest_matches():
    store = InMemoryCandidateStore()
    store.bulk_save(
        [
            _make_candidate("c1", "How do I reverse a list in Python?", "Use list slicing [::-1]."),
            _make_candidate("c2", "How can I invert or reverse items in a Python array?", "Use the reversed() builtin."),
            _make_candidate("c3", "Deploying a service on Kubernetes", "Use kubectl apply."),
        ]
    )

    results = store.similar_objective("reverse python list", top_k=2)

    assert len(results) == 2
    top_candidate, top_similarity = results[0]
    second_candidate, second_similarity = results[1]

    assert top_candidate.id == "c1"
    assert top_similarity >= second_similarity
    assert second_candidate.id == "c2"


def test_similar_objective_respects_min_similarity():
    store = InMemoryCandidateStore()
    match = _make_candidate("match", "reverse python list", "Use reversed().")
    off_topic = _make_candidate("off", "bake sourdough bread", "Feed your starter daily.")
    store.bulk_save([match, off_topic])

    high_precision = store.similar_objective("reverse python list", min_similarity=0.9)
    assert len(high_precision) == 1
    assert high_precision[0][0].id == "match"
    assert 0.9 <= high_precision[0][1] <= 1.0

    loose = store.similar_objective("reverse python list", min_similarity=0.0)
    assert len(loose) == 2
