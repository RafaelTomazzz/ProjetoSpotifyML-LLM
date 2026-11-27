import csv
from pathlib import Path

from Services import SpotifyService

BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "dataset"
INPUT_PATH = DATASET_DIR / "dataset.csv"
OUTPUT_PATH = DATASET_DIR / "dataset_com_nationality.csv"


def _read_columns():
    with INPUT_PATH.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or "track_id" not in reader.fieldnames:
            raise ValueError("O arquivo de entrada deve conter a coluna 'track_id'.")
        return [
            column
            for column in reader.fieldnames
            if not column.startswith("Unnamed")
        ]


def _get_track_ids():
    track_ids = set()
    with INPUT_PATH.open("r", encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            track_id = (row.get("track_id") or "").strip()
            if track_id:
                track_ids.add(track_id)
    return track_ids


def _get_nationality(track):
    external_ids = track.get("external_ids") or {}
    isrc = external_ids.get("isrc")
    if not isinstance(isrc, str) or len(isrc) < 2:
        return ""
    return isrc[:2]


def main():
    columns = _read_columns()
    track_ids = _get_track_ids()
    spotify_service = SpotifyService()
    nationality_by_track_id = {}

    for number, track_id in enumerate(sorted(track_ids), start=1):
        track = spotify_service.getTrackById(track_id)
        nationality_by_track_id[track_id] = _get_nationality(track)
        if number % 100 == 0 or number == len(track_ids):
            print(
                f"Tracks consultadas: {number}/{len(track_ids)}",
                flush=True,
            )

    output_columns = list(columns)
    if "nationality" not in output_columns:
        output_columns.append("nationality")

    with INPUT_PATH.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as destination:
            writer = csv.DictWriter(
                destination,
                fieldnames=output_columns,
                extrasaction="ignore",
            )
            writer.writeheader()
            for row in reader:
                track_id = (row.get("track_id") or "").strip()
                row["nationality"] = nationality_by_track_id.get(track_id, "")
                writer.writerow(row)

    print(f"Dataset salvo em: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
