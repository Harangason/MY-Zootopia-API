from html import escape
from pathlib import Path

import data_fetcher


BASE_DIR = Path(__file__).resolve().parent
HTML_DIR = BASE_DIR / "html"
ANIMALS_HTML_FILE = HTML_DIR / "animals_template.html"
ANIMALS_TO_HTML_FILE = HTML_DIR / "animals.html"


def generate_animals_from_html(animals_html_file):
    with open(animals_html_file, "r", encoding="utf-8") as file:
        return file.read()


def generate_animals_to_html(output):
    with open(ANIMALS_TO_HTML_FILE, "w", encoding="utf-8") as file:
        file.write(output)
    return output


def normalize_query(query):
    return query.strip()


def normalize_value(value):
    if isinstance(value, list):
        return ", ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return str(value)


def build_animal_card(animal):
    name = escape(normalize_value(animal.get("name")))
    characteristics = animal.get("characteristics", {})

    diet = escape(normalize_value(characteristics.get("diet")))
    animal_type = escape(normalize_value(characteristics.get("type")))

    locations = animal.get("locations") or []
    single_location = characteristics.get("location")
    if single_location and single_location not in locations:
        locations = [*locations, single_location]
    location = escape(normalize_value(locations))

    return (
        '<li class="cards__item">'
        f'<div class="card__title">{name}</div>'
        '<p class="card__text">'
        f"<strong>Diet:</strong> {diet}<br>"
        f"<strong>Location:</strong> {location}<br>"
        f"<strong>Type:</strong> {animal_type}"
        "</p>"
        "</li>"
    )


def build_no_results_message(animal_name):
    safe_name = escape(animal_name)
    return (
        '<li class="cards__item cards__item--message">'
        f'<h2>Das Tier &bdquo;{safe_name}&rdquo; existiert nicht.</h2>'
        "</li>"
    )


def main():
    search_for_str = "__REPLACE_ANIMALS_INFO__"
    animal_name = normalize_query(input("Enter a name of an animal: "))

    if not animal_name:
        print("No animal name provided")
        return

    if ANIMALS_HTML_FILE.exists():
        animals_html = generate_animals_from_html(ANIMALS_HTML_FILE)
    else:
        print("HTML-File not found")
        return

    animals_data = data_fetcher.fetch_data(animal_name)

    if animals_data:
        cards_html = "\n            ".join(
            build_animal_card(animal) for animal in animals_data
        )
    else:
        print("No animals found")
        cards_html = build_no_results_message(animal_name)

    html_as_string = animals_html.replace(search_for_str, cards_html)
    generate_animals_to_html(html_as_string)

    print("Website was successfully generated to the file animals.html.")


if __name__ == "__main__":
    main()
