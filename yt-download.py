#!/usr/bin/env python3

# yt-download - Downloads videos from YouTube channels, playlists, and URLs,
# embedding metadata, chapters, thumbnails, subtitles, and SponsorBlock segments.
# Copyright (C) 2026 Jeff Hines <jeff@spooby.net>, GitHub: @jeff-hines
# Released under the terms of the GNU general public license, version 3+
# see LICENSE file for license information.

# yt-dlp YoutubeDL options reference:
# https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/YoutubeDL.py

"""
Dependencies:
    yt-dlp      pip install yt-dlp
    ffmpeg      https://ffmpeg.org/download.html

Usage:
    python yt-download.py                            # Download latest from subscriptions
    python yt-download.py -u <URL>                   # Download a specific URL
    python yt-download.py -u <URL> -c <category>     # Download to a specific category subdirectory
    python yt-download.py -u <URL> -a                # Download all items in a playlist
    python yt-download.py -u <URL> -d 7 0            # Download videos from the last 7 days
    python yt-download.py -u <URL> -s                # Simulate download without saving files
    python yt-download.py -u <URL> -n                # Skip the download archive check
"""

import os
import argparse
import logging
import yt_dlp

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional
from yt_dlp.utils import DateRange

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class Config:
    # Run `which ffmpeg` on the command line to find the location of the binary.
    # Example: /usr/bin/
    ffmpeg_location: str = '/usr/bin/'

    # Base directory where your videos will be downloaded.
    # Example: /mnt/smb/my_media_directory
    media_dir: str = '/mnt/smb/media'

    # Path to the archive file that tracks previously downloaded videos.
    # Example: ~/.local/share/yt-download/archive.txt
    archive_file: str = '/mnt/smb/media/archive.txt'

    # Path to the file containing a list of channel/playlist URLs to download.
    # Example: ~/.local/share/yt-download/subscriptions.txt
    subscription_file: str = '/mnt/smb/media/subscriptions.txt'

    # yt-dlp format string for selecting video/audio quality.
    # Example: bestvideo[height<=1080]+bestaudio/best
    video_format: str = 'bestvideo[height<=1080]+bestaudio/best'

    # Maximum number of playlist items to download per channel/playlist.
    num_playlist_items: int = 30

    # Default media category, used as a subdirectory under media_dir.
    default_category: str = 'youtube'


CONFIG = Config()


def ensure_data_dir() -> None:
    """Create the data directory and seed default files if they don't exist."""
    archive_path = os.path.expanduser(CONFIG.archive_file)
    subscription_path = os.path.expanduser(CONFIG.subscription_file)
    data_dir = os.path.dirname(archive_path)

    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        logger.info(f'Created data directory: {data_dir}')

    if not os.path.exists(archive_path):
        open(archive_path, 'w').close()
        logger.info(f'Created empty archive file: {archive_path}')

    if not os.path.exists(subscription_path):
        with open(subscription_path, 'w') as f:
            f.write('# Add one YouTube channel, playlist, or video URL per line\n')
        logger.info(f'Created subscriptions file: {subscription_path}')
        # logger.info('Please add URLs to the subscriptions file and re-run the script.')


def load_subscriptions(filepath: str) -> list[str]:
    """Read URLs from a subscription file, skipping blank lines and comments."""
    expanded = os.path.expanduser(filepath)
    with open(expanded, 'r') as f:
        return [line.strip() for line in f if line.strip() and not line.startswith('#')]


def build_ydl_opts(
    category: str,
    simulate: bool,
    use_archive: bool,
    download_all: bool,
    date_range: Optional[list[int]],
) -> dict:
    """Construct and return the yt-dlp options dictionary."""
    output_dir = os.path.join(CONFIG.media_dir, category)

    opts = {
        'outtmpl': os.path.join(output_dir, '%(uploader)s/%(title)s [%(id)s].%(ext)s'),
        'merge_output_format': 'mp4',
        'postprocessors': [
            {'key': 'SponsorBlock', 'categories': ['sponsor'], 'when': 'pre_process'},
            {'key': 'ModifyChapters', 'remove_sponsor_segments': ['sponsor']},
            {'key': 'FFmpegMetadata', 'add_chapters': True},
        ],
        'ffmpeg_location': CONFIG.ffmpeg_location,
        'prefer_ffmpeg': True,
        'format': CONFIG.video_format,
        'ignoreerrors': True,
        'keepvideo': False,
        'embedthumbnail': True,
        'embedsubtitles': True,
        'writesubtitles': True,
        'subtitleslangs': ['en'],
    }

    if use_archive:
        opts['download_archive'] = os.path.expanduser(CONFIG.archive_file)
    else:
        logger.info('Archive disabled — previously downloaded videos may be re-downloaded.')

    if simulate:
        logger.info('Simulation mode enabled — no files will be downloaded.')
        opts['simulate'] = True
        opts['force_write_download_archive'] = True

    if not download_all:
        opts['playlistend'] = CONFIG.num_playlist_items
    else:
        logger.info('Downloading all playlist items.')

    if date_range is not None:
        days_back, days_fwd = date_range
        date_start = (date.today() - timedelta(days=days_back)).strftime('%Y%m%d')
        date_end = (date.today() + timedelta(days=days_fwd)).strftime('%Y%m%d')
        opts['daterange'] = DateRange(date_start, date_end)
        logger.info(f'Date range filter: {date_start} to {date_end}')

    return opts


def download_videos(
    urls: list[str],
    category: str,
    simulate: bool,
    use_archive: bool,
    download_all: bool,
    date_range: Optional[list[int]],
) -> None:
    """Download videos from the given URLs using yt-dlp."""
    ydl_opts = build_ydl_opts(category, simulate, use_archive, download_all, date_range)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download(urls)


def parse_args() -> argparse.Namespace:
    """Define and parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='Download videos from YouTube (and other sources) and embed relevant metadata into the mp4 file.'
    )
    parser.add_argument(
        '-a', '--all',
        action='store_true',
        help='Download all items in the playlist (overrides the playlist item limit)',
    )
    parser.add_argument(
        '-c', '--category',
        default=CONFIG.default_category,
        help='Media category, used as a subdirectory under the base media directory',
    )
    parser.add_argument(
        '-d', '--date-range',
        type=int,
        nargs=2,
        metavar=('DAYS_BACK', 'DAYS_FWD'),
        help='Only download videos within a date window: days before and after today',
    )
    parser.add_argument(
        '-n', '--no-archive',
        action='store_true',
        help='Disable the download archive (previously downloaded videos may be re-downloaded)',
    )
    parser.add_argument(
        '-s', '--simulate',
        action='store_true',
        help='Simulate downloads and record entries to the archive without saving any files',
    )
    parser.add_argument(
        '-u', '--url',
        help='YouTube channel, playlist, or video URL to download',
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_data_dir()

    if args.url:
        urls = [args.url]
    else:
        logger.info(f'No URL provided — loading subscriptions from {CONFIG.subscription_file}')
        urls = load_subscriptions(CONFIG.subscription_file)
        if not urls:
            logger.warning('No URLs found in subscriptions file. Add URLs and re-run.')
            return

    download_videos(
        urls=urls,
        category=args.category,
        simulate=args.simulate,
        use_archive=not args.no_archive,
        download_all=args.all,
        date_range=args.date_range,
    )


if __name__ == '__main__':
    main()
