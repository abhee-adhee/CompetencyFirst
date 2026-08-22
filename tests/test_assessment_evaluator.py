from modules.assessment_evaluator import evaluate_assessment


def test_assessment_evaluation_rewards_relevant_evidence():
    technical = """Question 1: I use Pandas dropna and fillna for missing values, then drop_duplicates.
Question 2: I use SELECT customer, SUM(amount) GROUP BY customer ORDER BY SUM(amount) DESC LIMIT 5.
Question 3: I use validation with accuracy, precision, recall, F1, ROC AUC, and a confusion matrix."""
    scenario = """Scenario 1: I validate the data source, compare queries, reconcile numbers, and document the finding.
Scenario 2: I prioritize by impact and deadline, then communicate expectations to each stakeholder.
Scenario 3: I report the data quality issue, assess impact, notify stakeholders, correct it, and document mitigation."""
    result = evaluate_assessment(technical, scenario)
    assert result["technical_score"] >= 80
    assert result["scenario_score"] >= 80
    assert result["assessment_score"] >= 80
    assert result["feedback"]["technical"]


def test_empty_assessment_has_no_score():
    result = evaluate_assessment("", "")
    assert result["assessment_score"] == 0
    assert result["technical_score"] is None
    assert result["scenario_score"] is None
