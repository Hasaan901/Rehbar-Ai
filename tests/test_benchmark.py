from scripts.benchmark_model import measured


def test_numeric_string_matching_does_not_claim_semantic_accuracy():
    result = measured(
        {
            "response": "412, 3, and 5.2 appear, but this sentence mislabels every value.",
            "eval_count": 12,
            "eval_duration": 1_000_000_000,
        },
        1.5,
    )
    assert result["numeric_strings_present"] == {"412": True, "3": True, "5.2": True}
    assert result["all_numeric_strings_present"] is True
    assert result["semantic_accuracy_status"] == "not_assessed"
    assert result["language_quality_status"] == "not_assessed"
