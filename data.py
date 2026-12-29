"""AI-assisted fictional gallery. No external data or random choices."""

STATUSES = ("Available", "On hold", "Adopted")
SIZES = ("Small", "Medium", "Large")
SPECIES = ("Dog", "Cat")
COMPATIBILITY = ("apartment_ok", "kids_ok", "dogs_ok", "cats_ok", "beginner_ok")


def create_pets():
    """Return fresh pet dictionaries; immutable art tuples may safely be shared."""
    pets = []

    def add(code, name, species, age, size, activity, care, social, fit, bio, portrait,
            status="Available"):
        pet = dict(id=code, name=name, species=species, age_years=age, size=size,
                   activity=activity, care_hours=care, social=social, status=status,
                   bio=bio, portrait=portrait)
        pet.update(zip(COMPATIBILITY, fit, strict=True))
        pets.append(pet)

    # Art: backdrop, coat, markings, ear shape, face pattern, eye spacing, collar.
    yes = (True, True, True, True, True)
    add("D01", "Luna", "Dog", 3, "Medium", 3, 2, 4, yes,
        "Carries a soft toy on every walk and likes company while she naps.",
        ("FFD565", "F4B165", "A55335", "drop", "blaze", 19, "6341C6"))
    add("D02", "Milo", "Dog", 2, "Small", 4, 2, 4, yes,
        "Loves short games of fetch and tracking scents in the grass.",
        ("A9DAFF", "FFEDCD", "54394B", "point", "patch", 17, "FF806E"))
    add("D03", "Berry", "Dog", 7, "Medium", 3, 1, 2, yes,
        "Enjoys a steady morning walk followed by a quiet spot of her own.",
        ("F8B5D3", "986856", "573847", "round", "brows", 21, "A6E8CC"))
    add("D04", "Sunny", "Dog", 5, "Medium", 3, 2, 4, (True, False, True, True, True),
        "Collects sticks on walks and likes a predictable evening routine.",
        ("A6E8CC", "FFCF72", "D67939", "drop", "patch", 18, "DD526D"))
    add("D05", "Pip", "Dog", 1, "Large", 5, 4, 5, (False, True, True, None, False),
        "Practises finding hidden treats and enjoys long outdoor games.",
        ("FFD565", "A9A0A9", "504558", "point", "blaze", 21, "368876"))
    add("D06", "Otis", "Dog", 8, "Large", 2, 3, 3, (True, None, False, True, True),
        "Takes slow sniffing walks and settles beside a sunny window.",
        ("A9DAFF", "CA8550", "7C4541", "round", "patch", 19, "FFD565"), "On hold")
    add("C01", "Nori", "Cat", 4, "Medium", 2, 3, 5, (True, True, None, True, True),
        "Greets visitors with a trill and follows people from room to room.",
        ("A6E8CC", "88819D", "514564", "tall", "blaze", 20, "FF806E"))
    add("C02", "Fig", "Cat", 6, "Small", 1, 1, 2, (True, True, False, True, True),
        "Watches birds from a high shelf and enjoys quiet evening play.",
        ("F8B5D3", "F6AC57", "B85938", "wide", "stripes", 17, "6341C6"))
    add("C03", "Bean", "Cat", 2, "Medium", 4, 2, 4, (True, None, True, True, False),
        "Chases paper balls and investigates every new cardboard box.",
        ("A9DAFF", "FFF0D2", "A96547", "tall", "patch", 21, "E46767"))
    add("C04", "Clover", "Cat", 9, "Large", 2, 2, 3, (True, False, False, None, True),
        "Likes gentle brushing and long rests on a folded blanket.",
        ("FFD565", "C6AC9F", "866863", "wide", "brows", 19, "6341C6"))
    add("C05", "Pepper", "Cat", 1, "Small", 5, 4, 4, (True, True, True, False, False),
        "Climbs to the highest perch and loves interactive puzzle toys.",
        ("F8B5D3", "ABAFC7", "4B4670", "tall", "stripes", 18, "FFD565"))
    add("C06", "Maple", "Cat", 5, "Medium", 3, 2, 3, yes,
        "Spends mornings in a window hammock and evenings chasing ribbons.",
        ("A6E8CC", "FBD29E", "B77049", "wide", "blaze", 21, "D95577"), "Adopted")
    return pets
