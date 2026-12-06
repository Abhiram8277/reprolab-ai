
def validate_evidence(extraction, pages):

    page_lookup = {
        page["page_number"]: page["text"]
        for page in pages
    }

    validated = {}
    rejected = {}

    for field in extraction.model_fields:

        items = getattr(extraction, field)

        if field == "research_objective":

            items = [items] if items else []

        valid_items = []
        invalid_items = []

        for item in items:

            source_text = page_lookup.get(
                item.page_number,
                ""
            )

            evidence = item.evidence.strip()

            if (
                evidence
                and evidence in source_text
            ):
                valid_items.append(item)

            else:
                invalid_items.append(item)

        validated[field] = valid_items
        rejected[field] = invalid_items

    return validated, rejected
