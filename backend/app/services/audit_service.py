
REQUIRED_FIELDS = {
    "methods": "Method or algorithm",
    "datasets": "Dataset name",
    "hyperparameters": "Experimental hyperparameters",
    "evaluation_metrics": "Evaluation metrics",
    "reported_results": "Reported experimental results"
}

def audit_reproducibility(extraction):
    findings = []
    available = []
    missing = []

    for field, description in REQUIRED_FIELDS.items():
        items = getattr(extraction, field, [])

        if items:
            available.append(description)
        else:
            missing.append(description)
            findings.append({
                "field": field,
                "issue": f"{description} not clearly extracted",
                "severity": "high" if field in ["methods", "datasets"] else "medium"
            })

    total = len(REQUIRED_FIELDS)
    completed = len(available)

    score = round((completed / total) * 100)

    return {
        "reproducibility_score": score,
        "available_details": available,
        "missing_details": missing,
        "findings": findings,
        "total_checks": total,
        "completed_checks": completed
    }
