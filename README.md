# yt-download

A Python script that downloads videos from YouTube channels, playlists, and URLs using [yt-dlp](https://github.com/yt-dlp/yt-dlp). Each video is saved as an MP4 with metadata, chapters, thumbnail, English subtitles, and [SponsorBlock](https://sponsor.ajay.app/) sponsor segments automatically removed.

## Features

- Downloads from any URL supported by yt-dlp (YouTube channels, playlists, individual videos)
- Embeds metadata, chapters, and thumbnail into the MP4
- Embeds English subtitles
- Removes sponsor segments using SponsorBlock
- Maintains a download archive to avoid re-downloading videos
- Supports a subscriptions file for unattended, scheduled downloads
- Automatically creates required data files and directories on first run

## Requirements

- Python 3.10+
- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [ffmpeg](https://ffmpeg.org/download.html)

## Installation

1. Clone the repository:
    ```sh
    git clone https://github.com/jeff-hines/yt-download.git
    cd yt-download
    ```

2. Install the Python dependency:
    ```sh
    pip install yt-dlp
    ```

3. Install ffmpeg and confirm its location:
    ```sh
    which ffmpeg
    ```

4. Open `yt-download.py` and update the `Config` values at the top of the file to match your environment:

    ```python
    @dataclass
    class Config:
        ffmpeg_location: str = '/usr/bin/'                       # Directory containing the ffmpeg binary
        media_dir: str = '/mnt/smb/media'                        # Root directory for downloaded videos
        archive_file: str = '/mnt/smb/media/archive.txt'         # Tracks previously downloaded videos
        subscription_file: str = '/mnt/smb/media/subscriptions.txt'  # List of URLs to download
        video_format: str = 'bestvideo[height<=1080]+bestaudio/best'
        num_playlist_items: int = 30                             # Max videos to fetch per channel/playlist
        default_category: str = 'youtube'                        # Default subdirectory under media_dir
    ```

## Usage

```sh
# Download the latest videos from your subscriptions file
python yt-download.py

# Download a specific channel, playlist, or video URL
python yt-download.py -u <URL>

# Download to a specific category subdirectory
python yt-download.py -u <URL> -c <category>

# Download all items in a playlist (overrides the playlist item limit)
python yt-download.py -u <URL> -a

# Only download videos from the last 7 days
python yt-download.py -u <URL> -d 7 0

# Simulate a download without saving any files
python yt-download.py -u <URL> -s

# Skip the archive check (previously downloaded videos may be re-downloaded)
python yt-download.py -u <URL> -n
```

### Options

| Flag | Long form | Description |
|---|---|---|
| `-u` | `--url` | YouTube channel, playlist, or video URL to download |
| `-c` | `--category` | Media category; used as a subdirectory under the base media directory |
| `-a` | `--all` | Download all items in a playlist, overriding the playlist item limit |
| `-d` | `--date-range` | Only download videos within a window: `DAYS_BACK` and `DAYS_FWD` from today |
| `-s` | `--simulate` | Simulate downloads and record entries to the archive without saving files |
| `-n` | `--no-archive` | Disable the archive check; previously downloaded videos may be re-downloaded |

## File Layout

Videos are saved under `media_dir` using the following structure:

```
<media_dir>/
└── <category>/
    └── <uploader>/
        └── <title> [<id>].mp4
```

For example:
```
/mnt/smb/media/
└── youtube/
    └── Veritasium/
        └── The Surprising Secret of Synchronization [HHTLzsXTZoY].mp4
```

## Subscriptions File

When run without a `-u` URL argument, the script reads URLs from the subscriptions file (one per line). Lines beginning with `#` are treated as comments and ignored. The file is created automatically on first run.

```
# Science
https://www.youtube.com/@Veritasium
https://www.youtube.com/@3blue1brown

# Tech
https://www.youtube.com/@NetworkChuck
```

## Archive File

The archive file records the ID of every downloaded video so it won't be downloaded again on future runs. It is created automatically on first run. Use `-n` / `--no-archive` to bypass it, or `-s` / `--simulate` to do a dry run that populates the archive without saving any files.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE) for details.
