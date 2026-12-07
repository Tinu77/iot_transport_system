
import sqlite3
import csv
from pathlib import Path

# -----------------------------------
# PROJECT PATHS
# -----------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "transport.db"

CSV_PATH = DATA_DIR / "location_log.csv"

# -----------------------------------
# VALIDATE SOURCE FILE
# -----------------------------------
if not CSV_PATH.exists():
    raise FileNotFoundError(
        f"Telemetry CSV not found: {CSV_PATH}"
    )

# -----------------------------------
# CONNECT TO DATABASE
# -----------------------------------
conn = sqlite3.connect(DB_PATH)

try:
    # Create telemetry table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            trip_id TEXT NOT NULL,
            bus_id TEXT NOT NULL,
            stop_id TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            speed_kmh REAL,
            occupancy INTEGER
        )
    """)

    # Prevent accidental duplicate imports
    existing = conn.execute(
        "SELECT COUNT(*) FROM telemetry"
    ).fetchone()[0]

    if existing > 0:
        print(
            f"Database already contains {existing} "
            "telemetry records."
        )
        print("Import skipped to prevent duplicates.")

    else:
        required_columns = {
            "timestamp",
            "trip_id",
            "bus_id",
            "stop_id",
            "lat",
            "lon",
            "speed_kmh",
            "occupancy"
        }

        records = []

        with open(
            CSV_PATH,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV file has no headers.")

            reader.fieldnames = [
                name.strip() for name in reader.fieldnames
            ]

            missing = required_columns - set(reader.fieldnames)

            if missing:
                raise ValueError(
                    f"Missing CSV columns: {missing}"
                )

            for row in reader:
                records.append((
                    row["timestamp"].strip(),
                    row["trip_id"].strip(),
                    row["bus_id"].strip(),
                    row["stop_id"].strip(),
                    float(row["lat"]),
                    float(row["lon"]),
                    float(row["speed_kmh"]),
                    int(float(row["occupancy"]))
                ))

        if not records:
            raise ValueError("No telemetry records found.")

        with conn:
            conn.executemany("""
                INSERT INTO telemetry (
                    timestamp,
                    trip_id,
                    bus_id,
                    stop_id,
                    lat,
                    lon,
                    speed_kmh,
                    occupancy
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, records)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_telemetry_timestamp
                ON telemetry(timestamp)
            """)

        print("Database initialized successfully!")
        print(f"Records imported: {len(records)}")

    # Verify database
    count = conn.execute(
        "SELECT COUNT(*) FROM telemetry"
    ).fetchone()[0]

    print(f"Total telemetry records: {count}")

    print("\nLatest telemetry records:")

    for row in conn.execute("""
        SELECT bus_id, trip_id, stop_id,
               timestamp, lat, lon
        FROM telemetry
        ORDER BY timestamp DESC
        LIMIT 5
    """):
        print(row)

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
