# ZIP Backup Tool

A reusable Python utility for creating ZIP backups of selected project files and directories.

The tool uses a JSON configuration file to define which files to include, which files to exclude, and where to store the resulting archive.

## Features

- Configurable file and directory inclusion.
- Configurable exclusion patterns.
- Supports custom configuration files using `--config`.
- Supports overriding the backup output directory using `--dir`.
- Preserves project-relative paths inside the ZIP archive.
- Automatically creates the output directory if it does not exist.
- Overwrites the previous archive when run again.
- Does not require execution from the project root directory.

## Project Structure

```text
project/
└── tools/
    └── zip_backup/
        ├── README.md
        ├── backup.py
        └── config.json
```

## Requirements

- Python 3.9 or later
- No third-party Python packages required.

## Configuration

The default configuration file is `config.json`, located in the same directory as `backup.py`.

Example:

```json
{
  "output": "backups",
  "archive_name": "med-chat",
  "include": [
    ".gitignore",
    "README.md",
    "docs/",
    "med_chat/lib/",
    "med_chat/pubspec.yaml",
    "med_chat/widgetbook/lib/",
    "med_chat/widgetbook/pubspec.yaml"
  ],
  "exclude": ["__pycache__/", "*.pyc", ".venv/", ".git/", ".dart_tool/"]
}
```

### Configuration Properties

| Property       | Description                                                   |
| -------------- | ------------------------------------------------------------- |
| `output`       | Default directory where the ZIP archive will be stored.       |
| `archive_name` | Name of the generated ZIP file, without the `.zip` extension. |
| `include`      | Files and directories to include in the backup.               |
| `exclude`      | File names, directory names, or relative paths to exclude.    |

### Include Rules

- A file path includes that specific file.
- A directory path includes its files recursively.
- Paths are relative to the project root.
- Missing paths are reported as warnings.
- Files outside the project root are not included.

### Exclude Rules

Exclusion patterns are checked against relative paths and file or directory names.

Examples:

```json
"exclude": [
    ".git/",
    "__pycache__/",
    "*.pyc",
    ".venv/"
]
```

Excluded directories are also excluded from their descendants.

## Usage

Run the script from the project root:

```powershell
python tools/zip_backup/backup.py
```

You can also execute it from another working directory because the project root is determined from the script location.

### Custom Configuration

Use `--config` to specify another configuration file.

```powershell
python tools/zip_backup/backup.py --config config_dev.json
```

A relative configuration path is resolved relative to the `zip_backup` directory. Absolute paths are also supported.

### Override Output Directory

Use `--dir` to override the output directory defined in the configuration.

```powershell
python tools/zip_backup/backup.py --dir "D:\MyBackups"
```

The directory is created automatically if it does not exist.

Relative output paths are resolved relative to the project root. Absolute paths can point to directories outside the project.

## Output Directory Priority

The output directory is determined in the following order:

1. `--dir` command-line argument, if provided.
2. `output` property in the selected configuration file.
3. Default value `backups` if `output` is not defined.

For example, given this configuration:

```json
{
  "output": "backups",
  "archive_name": "med-chat"
}
```

Running without `--dir`:

```powershell
python tools/zip_backup/backup.py
```

Produces:

```text
project/
└── backups/
    └── med-chat.zip
```

Running with `--dir`:

```powershell
python tools/zip_backup/backup.py --dir "D:\MyBackups"
```

Produces:

```text
D:\MyBackups/
└── med-chat.zip
```

The command-line argument overrides the configured output directory without modifying `config.json`.

### Combining Arguments

Both arguments can be used together:

```powershell
python tools/zip_backup/backup.py --config config_dev.json --dir "D:\MyBackups"
```

In this case:

- `config_dev.json` provides the archive name and include/exclude rules.
- `--dir` determines the output directory.

## Archive Behavior

- The archive filename is fixed based on `archive_name`.
- The archive is overwritten every time the script runs.
- No timestamp is added to the filename.
- Files inside the archive retain their paths relative to the project root.

For example:

```text
med-chat.zip
├── README.md
├── docs/
│   └── architecture.md
└── med_chat/
    └── lib/
        └── main.dart
```

## Execution Flow

1. Determine the project root from the script location.
2. Parse command-line arguments.
3. Load the selected JSON configuration.
4. Collect files specified in `include`.
5. Apply exclusion patterns.
6. Validate the collected files and output directory.
7. Create or overwrite the ZIP archive.
8. Display the backup summary.

## Error Handling

The tool reports errors for situations such as:

- Configuration file not found.
- Invalid JSON configuration.
- No files found to back up.
- Invalid output directory configuration.
- Unexpected errors during archive creation.

Missing included paths are reported as warnings, allowing the backup to continue with the remaining valid paths.

## Current Limitations

- Empty directories are not included.
- Symbolic links are not explicitly handled.
- Exclusion patterns use Python filename matching rather than a full Git-style ignore implementation.
- The tool does not maintain historical backup versions; the existing archive is overwritten.

## License

For personal and project use.
