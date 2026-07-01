import json
import os
import shutil
import sqlite3
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    load_dotenv = None


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LEGACY_ANIMALS_FILE = BASE_DIR / "animals_data.json"
ANIMALS_FILE = DATA_DIR / "animals_data.json"
SEARCH_HISTORY_DB_FILE = DATA_DIR / "animal_search_history.sqlite3"
API_TIMEOUT_SECONDS = 10

def _load_env_file(env_path):
    if not env_path.exists():
        return

    bare_token = None
    with open(env_path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                if line and bare_token is None:
                    bare_token = line
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key and key not in os.environ:
                os.environ[key] = value

    if bare_token and env_path.name == "nijas.env" and not os.getenv("NINJAS_API_KEY"):
        os.environ["NINJAS_API_KEY"] = bare_token


if load_dotenv is None:
    _load_env_file(BASE_DIR / ".env")
    _load_env_file(BASE_DIR / "nijas.env")
else:
    load_dotenv(BASE_DIR / ".env")
    load_dotenv(BASE_DIR / "nijas.env")

ANIMAL_TABLE_COLUMNS = [
    ("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
    ("name", "TEXT NOT NULL"),
    ("kingdom", "TEXT"),
    ("phylum", "TEXT"),
    ("animal_class", "TEXT"),
    ("order_name", "TEXT"),
    ("family", "TEXT"),
    ("genus", "TEXT"),
    ("scientific_name", "TEXT"),
    ("locations_json", "TEXT"),
    ("location", "TEXT"),
    ("prey", "TEXT"),
    ("name_of_young", "TEXT"),
    ("group_behavior", "TEXT"),
    ("estimated_population_size", "TEXT"),
    ("biggest_threat", "TEXT"),
    ("most_distinctive_feature", "TEXT"),
    ("other_name_json", "TEXT"),
    ("gestation_period", "TEXT"),
    ("litter_size", "TEXT"),
    ("habitat", "TEXT"),
    ("diet", "TEXT"),
    ("animal_type", "TEXT"),
    ("number_of_species", "TEXT"),
    ("color", "TEXT"),
    ("skin_type", "TEXT"),
    ("top_speed", "TEXT"),
    ("lifespan", "TEXT"),
    ("weight", "TEXT"),
    ("length", "TEXT"),
    ("age_of_sexual_maturity", "TEXT"),
    ("age_of_weaning", "TEXT"),
    ("distinctive_feature", "TEXT"),
    ("temperament", "TEXT"),
    ("training", "TEXT"),
    ("average_litter_size", "TEXT"),
    ("common_name", "TEXT"),
    ("slogan", "TEXT"),
    ("group_name", "TEXT"),
    ("raw_json", "TEXT NOT NULL"),
]
ANIMAL_DB_COLUMNS = [name for name, _ in ANIMAL_TABLE_COLUMNS if name != "id"]


def _load_json_value(value, default):
    if value in (None, ""):
        return default
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


class Animal:
    def __init__(self, **fields):
        self.name = fields.get("name")
        self.kingdom = fields.get("kingdom")
        self.phylum = fields.get("phylum")
        self.animal_class = fields.get("animal_class")
        self.order_name = fields.get("order_name")
        self.family = fields.get("family")
        self.genus = fields.get("genus")
        self.scientific_name = fields.get("scientific_name")
        self.locations = fields.get("locations") or []
        self.location = fields.get("location")
        self.prey = fields.get("prey")
        self.name_of_young = fields.get("name_of_young")
        self.group_behavior = fields.get("group_behavior")
        self.estimated_population_size = fields.get("estimated_population_size")
        self.biggest_threat = fields.get("biggest_threat")
        self.most_distinctive_feature = fields.get("most_distinctive_feature")
        self.other_name = fields.get("other_name")
        self.gestation_period = fields.get("gestation_period")
        self.litter_size = fields.get("litter_size")
        self.habitat = fields.get("habitat")
        self.diet = fields.get("diet")
        self.animal_type = fields.get("animal_type")
        self.number_of_species = fields.get("number_of_species")
        self.color = fields.get("color")
        self.skin_type = fields.get("skin_type")
        self.top_speed = fields.get("top_speed")
        self.lifespan = fields.get("lifespan")
        self.weight = fields.get("weight")
        self.length = fields.get("length")
        self.age_of_sexual_maturity = fields.get("age_of_sexual_maturity")
        self.age_of_weaning = fields.get("age_of_weaning")
        self.distinctive_feature = fields.get("distinctive_feature")
        self.temperament = fields.get("temperament")
        self.training = fields.get("training")
        self.average_litter_size = fields.get("average_litter_size")
        self.common_name = fields.get("common_name")
        self.slogan = fields.get("slogan")
        self.group_name = fields.get("group_name")
        self.raw_json = fields.get("raw_json")

    @classmethod
    def from_api_dict(cls, data):
        taxonomy = data.get("taxonomy", {})
        characteristics = data.get("characteristics", {})

        locations = list(data.get("locations") or [])
        location = characteristics.get("location")
        if location and location not in locations:
            locations.append(location)

        other_name = characteristics.get("other_name(s)")

        return cls(
            name=data.get("name"),
            kingdom=taxonomy.get("kingdom"),
            phylum=taxonomy.get("phylum"),
            animal_class=taxonomy.get("class"),
            order_name=taxonomy.get("order"),
            family=taxonomy.get("family"),
            genus=taxonomy.get("genus"),
            scientific_name=taxonomy.get("scientific_name"),
            locations=locations,
            location=location,
            prey=characteristics.get("prey") or characteristics.get("main_prey"),
            name_of_young=characteristics.get("name_of_young"),
            group_behavior=characteristics.get("group_behavior"),
            estimated_population_size=characteristics.get("estimated_population_size"),
            biggest_threat=characteristics.get("biggest_threat"),
            most_distinctive_feature=characteristics.get("most_distinctive_feature"),
            other_name=other_name,
            gestation_period=characteristics.get("gestation_period"),
            litter_size=characteristics.get("litter_size"),
            habitat=characteristics.get("habitat"),
            diet=characteristics.get("diet"),
            animal_type=characteristics.get("type"),
            number_of_species=characteristics.get("number_of_species"),
            color=characteristics.get("color"),
            skin_type=characteristics.get("skin_type"),
            top_speed=characteristics.get("top_speed"),
            lifespan=characteristics.get("lifespan"),
            weight=characteristics.get("weight"),
            length=characteristics.get("length"),
            age_of_sexual_maturity=characteristics.get("age_of_sexual_maturity"),
            age_of_weaning=characteristics.get("age_of_weaning"),
            distinctive_feature=characteristics.get("distinctive_feature"),
            temperament=characteristics.get("temperament"),
            training=characteristics.get("training"),
            average_litter_size=characteristics.get("average_litter_size"),
            common_name=characteristics.get("common_name"),
            slogan=characteristics.get("slogan"),
            group_name=characteristics.get("group"),
            raw_json=json.dumps(data, ensure_ascii=False),
        )

    @classmethod
    def from_db_row(cls, row):
        return cls(
            name=row["name"],
            kingdom=row["kingdom"],
            phylum=row["phylum"],
            animal_class=row["animal_class"],
            order_name=row["order_name"],
            family=row["family"],
            genus=row["genus"],
            scientific_name=row["scientific_name"],
            locations=_load_json_value(row["locations_json"], []),
            location=row["location"],
            prey=row["prey"],
            name_of_young=row["name_of_young"],
            group_behavior=row["group_behavior"],
            estimated_population_size=row["estimated_population_size"],
            biggest_threat=row["biggest_threat"],
            most_distinctive_feature=row["most_distinctive_feature"],
            other_name=_load_json_value(row["other_name_json"], None),
            gestation_period=row["gestation_period"],
            litter_size=row["litter_size"],
            habitat=row["habitat"],
            diet=row["diet"],
            animal_type=row["animal_type"],
            number_of_species=row["number_of_species"],
            color=row["color"],
            skin_type=row["skin_type"],
            top_speed=row["top_speed"],
            lifespan=row["lifespan"],
            weight=row["weight"],
            length=row["length"],
            age_of_sexual_maturity=row["age_of_sexual_maturity"],
            age_of_weaning=row["age_of_weaning"],
            distinctive_feature=row["distinctive_feature"],
            temperament=row["temperament"],
            training=row["training"],
            average_litter_size=row["average_litter_size"],
            common_name=row["common_name"],
            slogan=row["slogan"],
            group_name=row["group_name"],
            raw_json=row["raw_json"],
        )

    def to_db_record(self):
        other_name_value = self.other_name
        if isinstance(other_name_value, (list, dict)):
            other_name_value = json.dumps(other_name_value, ensure_ascii=False)

        return {
            "name": self.name,
            "kingdom": self.kingdom,
            "phylum": self.phylum,
            "animal_class": self.animal_class,
            "order_name": self.order_name,
            "family": self.family,
            "genus": self.genus,
            "scientific_name": self.scientific_name,
            "locations_json": json.dumps(self.locations or [], ensure_ascii=False),
            "location": self.location,
            "prey": self.prey,
            "name_of_young": self.name_of_young,
            "group_behavior": self.group_behavior,
            "estimated_population_size": self.estimated_population_size,
            "biggest_threat": self.biggest_threat,
            "most_distinctive_feature": self.most_distinctive_feature,
            "other_name_json": other_name_value,
            "gestation_period": self.gestation_period,
            "litter_size": self.litter_size,
            "habitat": self.habitat,
            "diet": self.diet,
            "animal_type": self.animal_type,
            "number_of_species": self.number_of_species,
            "color": self.color,
            "skin_type": self.skin_type,
            "top_speed": self.top_speed,
            "lifespan": self.lifespan,
            "weight": self.weight,
            "length": self.length,
            "age_of_sexual_maturity": self.age_of_sexual_maturity,
            "age_of_weaning": self.age_of_weaning,
            "distinctive_feature": self.distinctive_feature,
            "temperament": self.temperament,
            "training": self.training,
            "average_litter_size": self.average_litter_size,
            "common_name": self.common_name,
            "slogan": self.slogan,
            "group_name": self.group_name,
            "raw_json": self.raw_json or json.dumps(self.to_nested_dict(), ensure_ascii=False),
        }

    def to_nested_dict(self):
        return {
            "name": self.name,
            "taxonomy": {
                "kingdom": self.kingdom,
                "phylum": self.phylum,
                "class": self.animal_class,
                "order": self.order_name,
                "family": self.family,
                "genus": self.genus,
                "scientific_name": self.scientific_name,
            },
            "locations": self.locations or [],
            "characteristics": {
                "prey": self.prey,
                "name_of_young": self.name_of_young,
                "group_behavior": self.group_behavior,
                "estimated_population_size": self.estimated_population_size,
                "biggest_threat": self.biggest_threat,
                "most_distinctive_feature": self.most_distinctive_feature,
                "other_name(s)": self.other_name,
                "gestation_period": self.gestation_period,
                "litter_size": self.litter_size,
                "habitat": self.habitat,
                "diet": self.diet,
                "type": self.animal_type,
                "number_of_species": self.number_of_species,
                "color": self.color,
                "skin_type": self.skin_type,
                "top_speed": self.top_speed,
                "lifespan": self.lifespan,
                "weight": self.weight,
                "length": self.length,
                "age_of_sexual_maturity": self.age_of_sexual_maturity,
                "age_of_weaning": self.age_of_weaning,
                "distinctive_feature": self.distinctive_feature,
                "temperament": self.temperament,
                "training": self.training,
                "average_litter_size": self.average_litter_size,
                "common_name": self.common_name,
                "slogan": self.slogan,
                "group": self.group_name,
                "location": self.location,
            },
        }


def _ensure_data_directory():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _ensure_animals_json():
    _ensure_data_directory()

    if ANIMALS_FILE.exists():
        return ANIMALS_FILE

    if LEGACY_ANIMALS_FILE.exists():
        shutil.copyfile(LEGACY_ANIMALS_FILE, ANIMALS_FILE)
        return ANIMALS_FILE

    return ANIMALS_FILE


def _load_animals_json():
    animals_file = _ensure_animals_json()
    if not animals_file.exists():
        return []

    with open(animals_file, "r", encoding="utf-8") as file:
        return json.load(file)


def _connect_db():
    _ensure_data_directory()
    connection = sqlite3.connect(SEARCH_HISTORY_DB_FILE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _create_animals_table(connection):
    columns_sql = ",\n                ".join(
        f"{column_name} {column_definition}"
        for column_name, column_definition in ANIMAL_TABLE_COLUMNS
    )
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS animals (
            {columns_sql}
        )
        """
    )


def _ensure_animals_schema(connection):
    _create_animals_table(connection)

    existing_columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(animals)")
    }

    for column_name, _ in ANIMAL_TABLE_COLUMNS:
        if column_name == "id" or column_name in existing_columns:
            continue
        connection.execute(f'ALTER TABLE animals ADD COLUMN "{column_name}" TEXT')

    row_count = connection.execute("SELECT COUNT(*) AS count FROM animals").fetchone()["count"]
    if row_count == 0:
        animals = _load_animals_json()
        for animal_dict in animals:
            animal = Animal.from_api_dict(animal_dict)
            record = animal.to_db_record()
            columns = ", ".join(f'"{column}"' for column in record)
            placeholders = ", ".join("?" for _ in record)
            connection.execute(
                f"INSERT INTO animals ({columns}) VALUES ({placeholders})",
                list(record.values()),
            )
        connection.commit()
        return

    if any(column_name not in existing_columns for column_name, _ in ANIMAL_TABLE_COLUMNS):
        rows = connection.execute('SELECT id, raw_json FROM animals ORDER BY id ASC').fetchall()
        for row in rows:
            if not row["raw_json"]:
                continue
            try:
                source_data = json.loads(row["raw_json"])
            except json.JSONDecodeError:
                continue
            animal = Animal.from_api_dict(source_data)
            record = animal.to_db_record()
            assignments = ", ".join(f'"{column}" = ?' for column in record)
            connection.execute(
                f"UPDATE animals SET {assignments} WHERE id = ?",
                list(record.values()) + [row["id"]],
            )
        connection.commit()


def _store_animals_in_database(animals):
    if not animals:
        return

    with _connect_db() as connection:
        for animal_dict in animals:
            animal = Animal.from_api_dict(animal_dict)
            record = animal.to_db_record()
            existing_row = connection.execute(
                "SELECT id FROM animals WHERE LOWER(name) = LOWER(?) LIMIT 1",
                (record["name"],),
            ).fetchone()

            if existing_row:
                assignments = ", ".join(f'"{column}" = ?' for column in record)
                connection.execute(
                    f"UPDATE animals SET {assignments} WHERE id = ?",
                    list(record.values()) + [existing_row["id"]],
                )
            else:
                columns = ", ".join(f'"{column}"' for column in record)
                placeholders = ", ".join("?" for _ in record)
                connection.execute(
                    f"INSERT INTO animals ({columns}) VALUES ({placeholders})",
                    list(record.values()),
                )
        connection.commit()


def _bootstrap_database():
    with _connect_db() as connection:
        _ensure_animals_schema(connection)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                searched_term TEXT NOT NULL,
                source TEXT NOT NULL,
                result_count INTEGER NOT NULL,
                results_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        connection.commit()


def _store_search_history(animal_name, source, animals):
    with _connect_db() as connection:
        connection.execute(
            """
            INSERT INTO search_history (searched_term, source, result_count, results_json)
            VALUES (?, ?, ?, ?)
            """,
            (
                animal_name,
                source,
                len(animals),
                json.dumps(animals, ensure_ascii=False),
            ),
        )
        connection.commit()


def _load_cached_search(animal_name):
    with _connect_db() as connection:
        row = connection.execute(
            """
            SELECT results_json
            FROM search_history
            WHERE LOWER(searched_term) = LOWER(?)
            ORDER BY id DESC
            LIMIT 1
            """,
            (animal_name,),
        ).fetchone()

    if not row:
        return []

    try:
        cached_results = json.loads(row["results_json"])
    except json.JSONDecodeError:
        return []

    if not isinstance(cached_results, list):
        return []

    return cached_results


def _build_api_url(animal_name):
    return f"https://api.api-ninjas.com/v1/animals?name={quote_plus(animal_name)}"


def _load_api_key():
    api_key = os.getenv("NINJAS_API_KEY") or os.getenv("API_NINJAS_API_KEY")
    return api_key


def _fetch_from_api(animal_name):
    api_key = _load_api_key()
    if not api_key:
        raise FileNotFoundError(
            "Missing API key. Add NINJAS_API_KEY to the .env file in My-Zootopia-API."
        )

    request = Request(
        _build_api_url(animal_name),
        headers={
            "X-Api-Key": api_key,
        },
    )

    with urlopen(request, timeout=API_TIMEOUT_SECONDS) as response:
        raw_payload = response.read().decode("utf-8")

    animals = json.loads(raw_payload)
    if isinstance(animals, dict):
        animals = animals.get("data", [])
    if not isinstance(animals, list):
        return []
    return animals


def _fetch_from_database(animal_name):
    search_term = animal_name.casefold()
    with _connect_db() as connection:
        rows = connection.execute(
            "SELECT * FROM animals WHERE LOWER(name) LIKE ? ORDER BY id ASC",
            (f"%{search_term}%",),
        ).fetchall()

    return [Animal.from_db_row(row).to_nested_dict() for row in rows]


def fetch_data(animal_name):
    """
    Fetches the animals data for the animal 'animal_name'.
    Returns: a list of animals, each animal is a dictionary:
    {
      'name': ...,
      'taxonomy': {
        ...
      },
      'locations': [
        ...
      ],
      'characteristics': {
        ...
      }
    }
    """
    _bootstrap_database()

    cached_animals = _load_cached_search(animal_name)
    if cached_animals:
        print(f"Loaded {len(cached_animals)} animals from search history")
        _store_animals_in_database(cached_animals)
        return cached_animals

    try:
        animals = _fetch_from_api(animal_name)
        if animals:
            print(f"Loaded {len(animals)} animals from API")
            _store_animals_in_database(animals)
            _store_search_history(animal_name, "api", animals)
            return animals
        print(f"API returned no animals for '{animal_name}'")
        _store_search_history(animal_name, "api", animals)
        return []
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        print(f"API unavailable, using JSON fallback: {exc}")

    print("Loading animals from local JSON fallback")
    animals = _fetch_from_database(animal_name)
    _store_animals_in_database(animals)
    _store_search_history(animal_name, "json", animals)
    return animals
