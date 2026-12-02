
import argparse
import json
from pathlib import Path

from openpyxl import load_workbook


def is_enabled(value):
    """Convert Excel Enabled values into a boolean."""
    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in ("true", "1", "yes")


def parse_keywords(value):
    """Parse keywords separated by pipe, comma, semicolon, or newline."""
    if not value:
        return []

    if isinstance(value, list):
        return [
            str(keyword).strip()
            for keyword in value
            if str(keyword).strip()
        ]

    text = (
        str(value)
        .replace("|", ",")
        .replace(";", ",")
        .replace("\n", ",")
    )

    return [
        keyword.strip()
        for keyword in text.split(",")
        if keyword.strip()
    ]


def convert_excel_to_json(input_file, output_file):
    """Convert the MedChat Excel test-case workbook into JSON."""

    input_file = Path(input_file)
    output_file = Path(output_file)

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input Excel file not found: {input_file}"
        )

    workbook = load_workbook(input_file, data_only=True)

    required_sheets = {"Test Cases", "Messages"}

    if not required_sheets.issubset(workbook.sheetnames):
        missing = required_sheets - set(workbook.sheetnames)

        raise ValueError(
            f"Workbook is missing required sheets: "
            f"{', '.join(missing)}"
        )

    # ==================================================
    # READ TEST CASES
    # ==================================================

    test_cases_sheet = workbook["Test Cases"]
    test_cases = {}

    supported_validation_types = {
        "contains_any",
        "current_date",
        "out_of_scope",
    }

    for row_number, row in enumerate(
        test_cases_sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        case_id, name, enabled, validation_type, keywords = row[:5]

        if case_id is None:
            continue

        try:
            case_id = int(case_id)
        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid Test Case ID at row {row_number}: {case_id}"
            )

        # Skip disabled test cases.
        if not is_enabled(enabled):
            continue

        if not name or not str(name).strip():
            raise ValueError(
                f"Test case {case_id} has no name."
            )

        if case_id in test_cases:
            raise ValueError(
                f"Duplicate Test Case ID: {case_id}"
            )

        test_case = {
            "test_case_id": case_id,
            "name": str(name).strip(),
            "messages": [],
        }

        # ----------------------------------------------
        # VALIDATION
        # ----------------------------------------------

        if validation_type:
            validation_type = str(validation_type).strip().lower()

            if validation_type not in supported_validation_types:
                raise ValueError(
                    f"Unknown validation type '{validation_type}' "
                    f"in test case {case_id}. "
                    f"Supported types: "
                    f"{', '.join(sorted(supported_validation_types))}."
                )

            if validation_type == "contains_any":
                parsed_keywords = parse_keywords(keywords)

                if not parsed_keywords:
                    raise ValueError(
                        f"Test case {case_id} uses contains_any "
                        "but has no validation keywords."
                    )

                test_case["validation"] = {
                    "type": "contains_any",
                    "keywords": parsed_keywords,
                }

            elif validation_type == "current_date":
                test_case["validation"] = {
                    "type": "current_date",
                }

            elif validation_type == "out_of_scope":
                test_case["validation"] = {
                    "type": "out_of_scope",
                }

        test_cases[case_id] = test_case

    if not test_cases:
        raise ValueError(
            "No enabled test cases found in the Excel workbook."
        )

    # ==================================================
    # READ MESSAGES
    # ==================================================

    messages_sheet = workbook["Messages"]

    for row_number, row in enumerate(
        messages_sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        case_id, message_order, role, content = row[:4]

        if case_id is None:
            continue

        try:
            case_id = int(case_id)
        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid Test Case ID in Messages row "
                f"{row_number}: {case_id}"
            )

        # Ignore messages belonging to disabled test cases.
        if case_id not in test_cases:
            continue

        if message_order is None:
            raise ValueError(
                f"Missing Message Order in row {row_number}."
            )

        try:
            message_order = int(message_order)
        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid Message Order in row "
                f"{row_number}: {message_order}"
            )

        if not role or not str(role).strip():
            raise ValueError(
                f"Missing role in Messages row {row_number}."
            )

        if content is None or not str(content).strip():
            raise ValueError(
                f"Missing content in Messages row {row_number}."
            )

        role = str(role).strip().lower()

        if role not in ("system", "user", "assistant"):
            raise ValueError(
                f"Invalid role '{role}' in Messages row "
                f"{row_number}. "
                "Allowed roles: system, user, assistant."
            )

        test_cases[case_id]["messages"].append(
            {
                "role": role,
                "content": str(content),
                "_order": message_order,
            }
        )

    # ==================================================
    # BUILD FINAL JSON
    # ==================================================

    result = []

    for case_id in sorted(test_cases):
        test_case = test_cases[case_id]

        messages = test_case["messages"]

        if not messages:
            raise ValueError(
                f"Test case {case_id} "
                f"('{test_case['name']}') has no messages."
            )

        # Preserve conversation order.
        messages.sort(
            key=lambda message: message["_order"]
        )

        # Remove internal ordering field.
        for message in messages:
            message.pop("_order")

        result.append(test_case)

    output_data = {
        "test_cases": result,
    }

    # ==================================================
    # SAVE JSON
    # ==================================================

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            output_data,
            file,
            ensure_ascii=False,
            indent=2,
        )

        file.write("\n")

    # ==================================================
    # SUMMARY
    # ==================================================

    validation_counts = {}

    for test_case in result:
        validation = test_case.get("validation")

        validation_type = (
            validation["type"]
            if validation
            else "none"
        )

        validation_counts[validation_type] = (
            validation_counts.get(validation_type, 0) + 1
        )

    print()
    print("EXCEL TO JSON CONVERSION")
    print("-" * 50)
    print(f"Input file  : {input_file.resolve()}")
    print(f"Output file : {output_file.resolve()}")
    print(f"Test cases  : {len(result)}")
    print()
    print("VALIDATION SUMMARY")

    for validation_type, count in sorted(
        validation_counts.items()
    ):
        print(f"{validation_type:<20}: {count}")

    print("-" * 50)
    print("Conversion completed successfully!")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Convert MedChat Excel test cases to JSON."
    )

    parser.add_argument(
        "input",
        nargs="?",
        default="medchat_ai_test_cases.xlsx",
        help="Input Excel workbook.",
    )

    parser.add_argument(
        "output",
        nargs="?",
        default="ai_test_cases.json",
        help="Output JSON file.",
    )

    args = parser.parse_args()

    try:
        convert_excel_to_json(
            input_file=args.input,
            output_file=args.output,
        )

    except (FileNotFoundError, ValueError) as error:
        print(f"ERROR: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
