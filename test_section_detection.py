
from backend.app.services.section_service import identify_section

test_cases = {
    "Abstract": "abstract",
    "1. Introduction": "introduction",
    "3. Model Architecture": "methodology",
    "3.1 Encoder and Decoder Stacks": "methodology",
    "3.2 Attention": "methodology",
    "5. Training": "experiments",
    "5.1 Training Data and Batching": "experiments",
    "5.2 Hardware and Schedule": "experiments",
    "5.3 Optimizer": "experiments",
    "5.4 Regularization": "experiments",
    "6. Results": "results",
    "6.1 Machine Translation": "results",
    "6.2 Model Variations": "results",
    "6.3 English Constituency Parsing": "results",
    "References": "references"
}

for heading, expected in test_cases.items():
    actual = identify_section(heading)

    status = "PASS" if actual == expected else "FAIL"

    print(
        f"{status} | {heading} | "
        f"Expected: {expected} | Actual: {actual}"
    )
