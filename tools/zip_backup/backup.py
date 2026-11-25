import argparse
import json
import fnmatch
import zipfile

from pathlib import Path

# --------------------------------------------------
# Paths
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent.resolve()


# --------------------------------------------------
# Configuration
# --------------------------------------------------


def load_config():
    """Load backup configuration and command-line arguments."""

    parser = argparse.ArgumentParser(description="ZIP Backup Tool")

    parser.add_argument(
        "--config",
        default="config.json",
        help="Configuration file path (default: config.json)",
    )

    parser.add_argument(
        "--dir",
        help="Override the backup output directory",
    )

    args = parser.parse_args()

    config_path = Path(args.config)

    if not config_path.is_absolute():
        config_path = SCRIPT_DIR / config_path

    config_path = config_path.resolve()

    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    print(f"Config  : {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    return config, args


# --------------------------------------------------
# Exclusion handling
# --------------------------------------------------


def should_exclude(path: Path, relative_path: Path, patterns: list[str]):
    """Check whether a file or directory matches exclusion patterns."""

    relative = relative_path.as_posix()
    name = path.name

    for pattern in patterns:
        pattern = pattern.replace("\\", "/").rstrip("/")

        if fnmatch.fnmatch(relative, pattern):
            return True

        if fnmatch.fnmatch(name, pattern):
            return True

        if pattern in relative.split("/"):
            return True

    return False


# --------------------------------------------------
# File collection
# --------------------------------------------------


def collect_files(config):
    """Collect files specified in the include configuration."""

    included_files = set()
    missing_paths = []

    exclude_patterns = config.get("exclude", [])

    for item in config.get("include", []):

        source = (PROJECT_ROOT / item).resolve()

        # Prevent accessing files outside the project.
        if not source.is_relative_to(PROJECT_ROOT):
            print(f"[WARNING] Path outside project: {item}")
            continue

        if not source.exists():
            missing_paths.append(item)
            continue

        if source.is_file():

            relative = source.relative_to(PROJECT_ROOT)

            if not should_exclude(source, relative, exclude_patterns):
                included_files.add(source)

        elif source.is_dir():

            for file_path in source.rglob("*"):

                if not file_path.is_file():
                    continue

                relative = file_path.relative_to(PROJECT_ROOT)

                # Check parent directories.
                excluded = any(
                    should_exclude(
                        PROJECT_ROOT.joinpath(*relative.parts[:i]),
                        Path(*relative.parts[:i]),
                        exclude_patterns,
                    )
                    for i in range(1, len(relative.parts))
                )

                if excluded:
                    continue

                if should_exclude(file_path, relative, exclude_patterns):
                    continue

                included_files.add(file_path)

    return sorted(included_files), missing_paths


# --------------------------------------------------
# ZIP creation
# --------------------------------------------------


def create_backup(config, files, args):
    """Create or overwrite a ZIP backup."""

    # Command-line directory takes priority over config.
    output = args.dir or config.get("output", "backups")

    output_dir = Path(output)

    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    output_dir = output_dir.resolve()

    # Prevent the output directory from being included.
    if any(
        file_path == output_dir or output_dir in file_path.parents
        for file_path in files
    ):
        raise ValueError("Output directory cannot be included in the backup.")

    output_dir.mkdir(parents=True, exist_ok=True)

    archive_name = config.get("archive_name", "backup")
    zip_path = output_dir / f"{archive_name}.zip"

    with zipfile.ZipFile(
        zip_path,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=9,
    ) as archive:

        for file_path in files:

            relative_path = file_path.relative_to(PROJECT_ROOT)

            archive.write(file_path, arcname=relative_path.as_posix())

            print(f"[ADD] {relative_path}")

    return zip_path


# --------------------------------------------------
# Main
# --------------------------------------------------


def main():

    print("=" * 50)
    print("ZIP BACKUP TOOL")
    print("=" * 50)

    print(f"Project : {PROJECT_ROOT}")

    try:
        config, args = load_config()

        files, missing_paths = collect_files(config)

        if missing_paths:
            for path in missing_paths:
                print(f"[WARNING] Not found: {path}")

        if not files:
            print("[ERROR] No files found to backup.")
            return

        print(f"\nFound {len(files)} files.")
        print("\nCreating backup...\n")

        zip_path = create_backup(config, files, args)

        print()
        print("=" * 50)
        print("BACKUP COMPLETED")
        print("=" * 50)
        print(f"Files   : {len(files)}")
        print(f"Archive : {zip_path}")
        print(f"Size    : {zip_path.stat().st_size:,} bytes")

    except (FileNotFoundError, json.JSONDecodeError, ValueError) as error:
        print(f"[ERROR] {error}")

    except Exception as error:
        print(f"[ERROR] Backup failed: {error}")


if __name__ == "__main__":
    main()
