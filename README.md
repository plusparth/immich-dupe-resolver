# Immich Duplicate Resolver

A powerful CLI tool for analyzing and resolving duplicate photos in your Immich library with intelligent user intent preservation.

## Features

### Smart Duplicate Detection
- **Standard Detection**: Matches photos by filename, timestamp, and aspect ratio
- **iOS/Lightroom Detection**: Identifies duplicates between iOS uploads and Lightroom plugin uploads even when filenames differ
- **Pairwise Analysis**: Handles groups of any size by analyzing all possible pairs

### Intelligent Resolution
- **User Intent Preservation**: Automatically transfers favorites and album memberships to the higher quality image
- **Conservative Approach**: Only resolves duplicates when absolutely certain they're the same photo
- **Stacking Support**: Creates stacks for true duplicates with conflicting user intent (when needed)

### Rich CLI Interface
- **Detailed Analysis**: Shows comprehensive metadata and photo URLs for manual review
- **Progress Tracking**: Clear progress indicators and operation summaries
- **Safe Operations**: Multiple confirmation prompts and detailed operation previews

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/immich-dupe-resolver.git
cd immich-dupe-resolver
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your Immich connection:
```bash
cp .env.example .env
# Edit .env with your Immich URL and API key
```

## Usage

### Test Connection
```bash
python -m immich_dupe_resolver test
```

### Analyze Duplicates
```bash
python -m immich_dupe_resolver analyze --limit 50
```

### Resolve Duplicates
```bash
python -m immich_dupe_resolver resolve --limit 10
```

## Configuration

Create a `.env` file with your Immich configuration:

```env
IMMICH_URL=http://your-immich-server:2283
IMMICH_API_KEY=your-api-key-here
```

## How It Works

### Duplicate Detection Criteria

The tool uses two detection methods:

1. **Standard Detection**:
   - Same base filename (ignoring +1, +2 suffixes)
   - Identical file creation timestamp
   - Matching aspect ratios (accounting for EXIF orientation)

2. **iOS/Lightroom Detection**:
   - One file with iOS UUID pattern (e.g., `7135B9AF-3754-4A3A-BE38-3AE147BC4D7B.JPG`)
   - One file uploaded via Lightroom Immich Upload Plugin
   - Identical capture time (EXIF `dateTimeOriginal`)
   - Matching aspect ratios

### Resolution Logic

When resolving duplicates, the tool:

1. **Selects the higher quality image** (larger file size)
2. **Transfers user intent** from the smaller image:
   - Favorite status
   - Album memberships
3. **Deletes the lower quality duplicate**
4. **Creates stacks** for conflicting cases (when implemented)

### Safety Features

- Multiple confirmation prompts
- Detailed operation previews with photo URLs
- Conservative duplicate detection
- Comprehensive error handling and reporting

## Examples

### Analyzing duplicates with detailed output:
```bash
python -m immich_dupe_resolver analyze --limit 100
```

### Resolving a small batch safely:
```bash
python -m immich_dupe_resolver resolve --limit 5
```

## Requirements

- Python 3.8+
- Access to Immich API
- Required packages: `requests`, `python-dotenv`, `click`, `rich`, `tabulate`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

[Add your license here]

## Disclaimer

This tool performs destructive operations (deleting duplicate assets). Always:
- Test with a small batch first (`--limit 5`)
- Ensure you have backups of your Immich library
- Review the operation preview carefully before confirming
- Understand that deleted assets cannot be recovered

Use at your own risk.