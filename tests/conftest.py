"""
Pytest configuration and fixtures for the test suite
"""
import os
import sys
import tempfile
import asyncio
from pathlib import Path
from unittest.mock import MagicMock, Mock

import pytest

# Add the project root to the Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# Set up test environment variables BEFORE any bot imports
os.environ['BOT_TOKEN'] = 'test_token'
os.environ['APP_ID'] = '12345'
os.environ['API_HASH'] = 'test_hash'
os.environ['DATABASE_URL'] = 'sqlite:///test.db'
os.environ['G_DRIVE_CLIENT_ID'] = 'test_client_id'
os.environ['G_DRIVE_CLIENT_SECRET'] = 'test_client_secret'
os.environ['SUDO_USERS'] = '12345 67890'
os.environ['ENV'] = 'True'


# Fix for Python 3.14+ event loop issues with pyrogram
# Set up event loop BEFORE any imports that might need it
try:
    asyncio.set_event_loop_policy(asyncio.DefaultEventLoopPolicy())
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
except Exception:
    pass


@pytest.fixture
def temp_download_dir():
    """Create a temporary directory for downloads"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_pyrogram_client():
    """Mock Pyrogram client for testing"""
    client = MagicMock()
    client.send_message = MagicMock()
    client.edit_message_text = MagicMock()
    client.answer_callback_query = MagicMock()
    return client


@pytest.fixture
def mock_message():
    """Mock Pyrogram message object"""
    message = MagicMock()
    message.chat.id = 12345
    message.from_user.id = 12345
    message.from_user.first_name = 'Test User'
    message.text = '/test'
    message.reply = MagicMock()
    message.edit = MagicMock()
    message.delete = MagicMock()
    return message


@pytest.fixture
def mock_callback_query():
    """Mock Pyrogram callback query object"""
    query = MagicMock()
    query.message.chat.id = 12345
    query.from_user.id = 12345
    query.data = 'test_data'
    query.answer = MagicMock()
    query.edit_message_text = MagicMock()
    return query


@pytest.fixture
def mock_db_session():
    """Mock database session"""
    session = MagicMock()
    session.query = MagicMock()
    session.add = MagicMock()
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.close = MagicMock()
    return session


@pytest.fixture
def mock_gdrive_service():
    """Mock Google Drive service"""
    service = MagicMock()
    service.files = MagicMock()

    # Mock files().create() for uploads
    create_mock = MagicMock()
    create_mock.execute.return_value = {
        'id': 'test_file_id',
        'name': 'test_file.txt',
        'mimeType': 'text/plain',
        'webViewLink': 'https://drive.google.com/file/d/test_file_id/view'
    }
    service.files().create.return_value = create_mock

    # Mock files().get() for retrieving file info
    get_mock = MagicMock()
    get_mock.execute.return_value = {
        'id': 'test_file_id',
        'name': 'test_file.txt',
        'mimeType': 'text/plain'
    }
    service.files().get.return_value = get_mock

    # Mock files().delete() for deletion
    delete_mock = MagicMock()
    delete_mock.execute.return_value = {}
    service.files().delete.return_value = delete_mock

    return service


@pytest.fixture
def sample_file(temp_download_dir):
    """Create a sample file for testing"""
    file_path = Path(temp_download_dir) / 'test_file.txt'
    file_path.write_text('This is a test file for testing purposes.')
    return str(file_path)


@pytest.fixture
def mock_youtube_info():
    """Mock YouTube video info for yt-dlp"""
    return {
        'id': 'test_video_id',
        'title': 'Test Video Title',
        'formats': [
            {
                'format_id': '18',
                'ext': 'mp4',
                'format': '360p',
                'filesize': 1024 * 1024,  # 1MB
                'resolution': '640x360',
            },
            {
                'format_id': '22',
                'ext': 'mp4',
                'format': '720p',
                'filesize': 5 * 1024 * 1024,  # 5MB
                'resolution': '1280x720',
            },
        ],
        'duration': 120,
        'webpage_url': 'https://www.youtube.com/watch?v=test_video_id',
    }


@pytest.fixture(autouse=True)
def mock_environment():
    """Mock environment variables for testing"""
    env_vars = {
        'BOT_TOKEN': 'test_token',
        'APP_ID': '12345',
        'API_HASH': 'test_hash',
        'DATABASE_URL': 'sqlite:///:memory:',
        'G_DRIVE_CLIENT_ID': 'test_client_id',
        'G_DRIVE_CLIENT_SECRET': 'test_client_secret',
        'SUDO_USERS': '12345 67890',
        'ENV': 'True',
    }

    # Save original environment
    original_env = dict(os.environ)

    # Set test environment
    os.environ.update(env_vars)

    yield

    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture
def authorized_user_id():
    """ID of an authorized user for testing"""
    return 12345


@pytest.fixture
def unauthorized_user_id():
    """ID of an unauthorized user for testing"""
    return 99999
