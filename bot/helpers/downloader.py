import os
import wget
import glob
import yt_dlp as youtube_dl
from pySmartDL import SmartDL
from urllib.error import HTTPError
from yt_dlp.utils import DownloadError
from bot import DOWNLOAD_DIRECTORY, LOGGER


def download_file(url, dl_path):
  try:
    dl = SmartDL(url, dl_path, progress_bar=False)
    LOGGER.info(f'Downloading: {url} in {dl_path}')
    dl.start()
    return True, dl.get_dest()
  except HTTPError as error:
    return False, error
  except Exception as error:
    try:
      filename = wget.download(url, dl_path)
      return True, os.path.join(f"{DOWNLOAD_DIRECTORY}/{filename}")
    except HTTPError:
      return False, error


def utube_dl(link):
    ytdl_opts = {
        'outtmpl': os.path.join(DOWNLOAD_DIRECTORY, '%(title)s.%(ext)s'),
        'format': 'bestvideo+bestaudio/best',
        'logger': LOGGER,
        'noplaylist': True,
        # ניתן להוסיף פרמטרים מתקדמים יותר של yt-dlp, ראו פירוט בהמשך
    }

    with youtube_dl.YoutubeDL(ytdl_opts) as ytdl:
        try:
            meta = ytdl.extract_info(link, download=True)
        except DownloadError as e:
            return False, str(e)

    # שמירה של שם הקובץ
    # yt-dlp מכניסה את הנתיב המלא דרך ytdl.prepare_filename(meta)
    downloaded_path = ytdl.prepare_filename(meta)

    # אם הורדתם "bestvideo+bestaudio", לפעמים שם הקובץ מקבל סיומת כמו .mkv או .webm בהתאם ל-FFmpeg
    if os.path.exists(downloaded_path):
        return True, downloaded_path
    else:
        return False, 'Something went wrong! No video file exists on server.'
