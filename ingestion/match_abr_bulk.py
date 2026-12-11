
import csv
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict

PROJECT_DIR = Path(__file__).resolve().parent.parent
ABR_DIR = PROJECT_DIR / "data" / "abr"

BUSINESSES_CSV = ABR_DIR / "fuelwatch_businesses.csv"
ZIP_FILES = [
    ABR_DIR / "part1.zip",
    ABR_DIR / "part2.zip"
]
OUTPUT_CSV = ABR_DIR / "abr_matches_full.csv"

# Full ABR extract: process all XML files from both ZIP archives.
MAX_XML_FILES = None
EXTRACT_DATE = "2026-12-09"


def normalize(value):
    """Normalize names for exact comparison."""
    if not value:
        return ""
    return re.sub(r"[^A-Z0-9]", "", value.upper().strip())


def child_text(parent, path):
    """Safely retrieve text from a nested XML element."""
    element = parent.find(path)
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def local_name(tag):
    """Support XML tags with or without namespaces."""
    return tag.rsplit("}", 1)[-1]


def load_fuelwatch_businesses():
    businesses = defaultdict(list)

    with open(BUSINESSES_CSV, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            name = row.get("TRADING_NAME", "").strip()
            key = normalize(name)

            if key:
                businesses[key].append({
                    "trading_name": name,
                    "brand": row.get("BRAND", "").strip(),
                    "state": row.get("STATE", "").strip().upper()
                })

    return businesses


def get_child(parent, name):
    for child in parent:
        if local_name(child.tag) == name:
            return child
    return None


def get_descendant_text(parent, path):
    current = parent

    for name in path:
        current = get_child(current, name)
        if current is None:
            return ""

    return (current.text or "").strip()


def parse_abr_record(abr, businesses):
    abn_element = get_child(abr, "ABN")
    if abn_element is None:
        return []

    abn = (abn_element.text or "").strip()
    abn_status = abn_element.attrib.get("status", "")
    record_updated = abr.attrib.get("recordLastUpdatedDate", "")

    entity_type = get_child(abr, "EntityType")
    entity_type_code = ""
    entity_type_text = ""

    if entity_type is not None:
        entity_type_code = get_descendant_text(
            entity_type, ["EntityTypeInd"]
        )
        entity_type_text = get_descendant_text(
            entity_type, ["EntityTypeText"]
        )

    gst_element = get_child(abr, "GST")
    gst_status = (
        gst_element.attrib.get("status", "")
        if gst_element is not None else ""
    )

    # Main business address
    state = ""
    postcode = ""

    main_entity = get_child(abr, "MainEntity")
    if main_entity is not None:
        address = get_child(main_entity, "BusinessAddress")
        if address is not None:
            details = get_child(address, "AddressDetails")
            if details is not None:
                state = get_descendant_text(details, ["State"])
                postcode = get_descendant_text(details, ["Postcode"])

    # Collect business names from MainEntity and OtherEntity.
    names_to_check = []

    if main_entity is not None:
        non_individual = get_child(main_entity, "NonIndividualName")
        if non_individual is not None:
            name = get_descendant_text(
                non_individual, ["NonIndividualNameText"]
            )
            name_type = non_individual.attrib.get("type", "")
            if name:
                names_to_check.append((name, name_type, "MAIN_ENTITY"))

    for other_entity in abr:
        if local_name(other_entity.tag) != "OtherEntity":
            continue

        non_individual = get_child(other_entity, "NonIndividualName")
        if non_individual is None:
            continue

        name = get_descendant_text(
            non_individual, ["NonIndividualNameText"]
        )
        name_type = non_individual.attrib.get("type", "")

        if name:
            names_to_check.append((name, name_type, "OTHER_ENTITY"))

    matches = []
    seen = set()

    for abr_name, name_type, name_source in names_to_check:
        key = normalize(abr_name)

        if not key or key not in businesses:
            continue

        for business in businesses[key]:
            match_state = business["state"]

            if state and match_state and state == match_state:
                confidence = "HIGH"
                match_method = "EXACT_NAME_AND_STATE"
            elif not state or not match_state:
                confidence = "MEDIUM"
                match_method = "EXACT_NAME_STATE_UNAVAILABLE"
            else:
                confidence = "LOW"
                match_method = "EXACT_NAME_STATE_MISMATCH"

            unique_key = (
                abn,
                business["trading_name"],
                business["brand"],
                abr_name
            )

            if unique_key in seen:
                continue
            seen.add(unique_key)

            matches.append({
                "ABN": abn,
                "ABN_STATUS": abn_status,
                "ENTITY_TYPE_CODE": entity_type_code,
                "ENTITY_TYPE": entity_type_text,
                "LEGAL_OR_MAIN_NAME": abr_name,
                "MATCHED_NAME_TYPE": name_type,
                "MATCHED_NAME_SOURCE": name_source,
                "FUELWATCH_TRADING_NAME": business["trading_name"],
                "FUELWATCH_BRAND": business["brand"],
                "ABR_STATE": state,
                "FUELWATCH_STATE": match_state,
                "ABR_POSTCODE": postcode,
                "GST_STATUS": gst_status,
                "RECORD_UPDATED_DATE": record_updated,
                "EXTRACT_DATE": EXTRACT_DATE,
                "MATCH_CONFIDENCE": confidence,
                "MATCH_METHOD": match_method
            })

    return matches



def main():
    businesses = load_fuelwatch_businesses()

    print(f"FuelWatch business combinations loaded: {sum(map(len, businesses.values()))}")
    print(f"Unique normalized business names: {len(businesses)}")

    total_matches = 0
    processed_files = 0

    fieldnames = [
        "ABN", "ABN_STATUS", "ENTITY_TYPE_CODE", "ENTITY_TYPE",
        "LEGAL_OR_MAIN_NAME", "MATCHED_NAME_TYPE",
        "MATCHED_NAME_SOURCE", "FUELWATCH_TRADING_NAME",
        "FUELWATCH_BRAND", "ABR_STATE", "FUELWATCH_STATE",
        "ABR_POSTCODE", "GST_STATUS", "RECORD_UPDATED_DATE",
        "EXTRACT_DATE", "MATCH_CONFIDENCE", "MATCH_METHOD"
    ]

    # Rebuild the output using both ZIP archives.
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()

        for zip_path in ZIP_FILES:
            print(f"\nOpening ZIP: {zip_path.name}")

            with zipfile.ZipFile(zip_path, "r") as archive:
                xml_files = sorted(
                    name for name in archive.namelist()
                    if name.lower().endswith(".xml")
                )

                if MAX_XML_FILES is not None:
                    xml_files = xml_files[:MAX_XML_FILES]

                for xml_file in xml_files:
                    print(f"\nProcessing XML file: {xml_file}")

                    with archive.open(xml_file) as xml_stream:
                        events = ET.iterparse(
                            xml_stream, events=("start", "end")
                        )
                        _, root = next(events)

                        for event, element in events:
                            if (
                                event == "end"
                                and local_name(element.tag) == "ABR"
                            ):
                                matches = parse_abr_record(
                                    element, businesses
                                )

                                if matches:
                                    writer.writerows(matches)
                                    total_matches += len(matches)

                                element.clear()
                                root.clear()

                    processed_files += 1

                    print(f"Completed XML files: {processed_files}")
                    print(f"Matches found so far: {total_matches}")

    print("\nFULL ABR PROCESSING COMPLETED")
    print(f"XML files processed: {processed_files}")
    print(f"Matches found: {total_matches}")
    print(f"Output: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
