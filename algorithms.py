"""AI-assisted transparent teaching rules. No I/O, mutation or GUI."""
from model import validate_pets, validate_profile

MAX_RESULTS = 3
MAX_POINTS = (40, 30, 20, 10)
FEATURES = ("Activity", "Care", "Sociability", "Size")
RULES = (("Apartment", "home", "Apartment", "apartment_ok"),
         ("Children", "kids", True, "kids_ok"),
         ("Resident dog", "has_dog", True, "dogs_ok"),
         ("Resident cat", "has_cat", True, "cats_ok"),
         ("First adoption", "first_time", True, "beginner_ok"))


def eligibility_reasons(profile, pet):
    """List all failed hard constraints; an empty list means eligible."""
    reasons = []
    if pet["status"] != "Available":
        reasons.append("Status: " + pet["status"])
    if profile["species"] not in ("Either", pet["species"]):
        reasons.append("Species: " + pet["species"])
    for label, answer, required, field in RULES:
        if profile[answer] == required and pet.get(field) is not True:
            reasons.append(label + ": " + compatibility(pet.get(field)).lower())
    return reasons


def compatibility(value):
    """Translate recorded facts without assuming unknown means yes."""
    if value is None:
        return "Unknown"
    return "Yes" if value else "No"


def score_components(profile, pet):
    """Return four scores and their evidence for validated inputs, without edits."""
    capacity = profile["activity_capacity"]
    hours = profile["available_hours"]
    activity_over = max(0, pet["activity"] - capacity)
    care_over = max(0, pet["care_hours"] - hours)
    activity_max, care_max, social_max, size_max = MAX_POINTS
    activity = max(0, activity_max - 10 * activity_over)
    care = max(0, care_max - 10 * care_over)
    social = social_max - 5 * abs(profile["preferred_social"] - pet["social"])
    size = size_max if profile["preferred_size"] in ("Any", pet["size"]) else 0
    points = [activity, care, social, size]
    return dict(points=points, total=sum(points), activity_over=activity_over,
                care_over=care_over, capacity=capacity, hours=hours,
                activity=pet["activity"], care_hours=pet["care_hours"])


def rank_matches(profile, pets):
    """Validate, count overlapping exclusions and return sorted top matches plus counts."""
    if validate_profile(profile):
        raise ValueError("Complete the questionnaire before ranking.")
    validate_pets(pets)
    counts = {}
    matches = []
    for pet in pets:
        reasons = eligibility_reasons(profile, pet)
        if reasons:
            for reason in reasons:
                counts[reason] = counts.get(reason, 0) + 1
        else:
            matches.append(dict(pet=pet, components=score_components(profile, pet)))
    matches.sort(key=lambda item: (-item["components"]["total"], item["pet"]["id"]))
    return matches[:MAX_RESULTS], counts


def explain_match(profile, pet, components):
    """Return two facts, all gaps, documented compatibility and a meeting question."""
    c = components
    name = pet["name"]
    activity = f"Activity: {name} needs {c['activity']}/5. You support up to {c['capacity']}/5."
    care = f"Needs {c['care_hours']} h/day"
    warnings = []
    activity_points, care_points, _, _ = c["points"]
    if c["activity_over"]:
        units = "level" if c["activity_over"] == 1 else "levels"
        warnings.append(f"Activity gap: {c['activity_over']} {units} (-{MAX_POINTS[0] - activity_points}).")
    if c["care_over"]:
        care += f". You have {c['hours']} h/day."
        warnings.append(f"Care gap: {c['care_over']} h/day (-{MAX_POINTS[1] - care_points}).")
    else:
        care += f", within your {c['hours']} h/day."
    facts = [f"{activity}  {activity_points}/{MAX_POINTS[0]}",
             f"{care}  {care_points}/{MAX_POINTS[1]}"]
    fit = []
    for label, answer, required, field in RULES:
        note = label + ": " + compatibility(pet.get(field)).lower()
        if profile[answer] == required:
            note += " (required)"
        fit.append(note)
    if len(warnings) == 2:
        question = "How could I cover both the activity and care gaps before meeting?"
    elif warnings:
        need = "activity" if c["activity_over"] else "daily care"
        question = f"How could I cover {name}'s extra {need} before meeting?"
    elif any(pet.get(field) is None for _, _, _, field in RULES):
        question = f"What is still unknown about {name}'s experience in a home?"
    else:
        question = f"What does a typical day with {name} look like?"
    return dict(facts=facts, warnings=warnings, fit=fit, question=question)


def build_comparison(profile, first, second):
    """Return new four-cell rows for two distinct eligible ranked results."""
    left, right = first["pet"], second["pet"]
    if left["id"] == right["id"] or eligibility_reasons(profile, left) or eligibility_reasons(profile, right):
        raise ValueError("Choose two different current matches.")
    rows = []
    for label, answer, field, unit in (
            ("Activity", "activity_capacity", "activity", "/5"),
            ("Care per day", "available_hours", "care_hours", " h"),
            ("Sociability", "preferred_social", "social", "/5"),
            ("Size", "preferred_size", "size", "")):
        rows.append([label, str(profile[answer]) + unit, str(left[field]) + unit, str(right[field]) + unit])
    for label, answer, required, field in RULES:
        need = "Required" if profile[answer] == required else "Not required"
        rows.append([label, need, compatibility(left.get(field)), compatibility(right.get(field))])
    a, b = first["components"], second["components"]
    for label, maximum, x, y in zip(FEATURES, MAX_POINTS, a["points"], b["points"]):
        rows.append([label + " points", str(maximum), str(x), str(y)])
    rows.append(["Total points", str(sum(MAX_POINTS)), str(a["total"]), str(b["total"])])
    return rows
