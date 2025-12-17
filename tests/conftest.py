import asyncio
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Add the project root to the Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# --- Global Env Vars (Critical for Import) ---
os.environ['BOT_TOKEN'] = 'test_token'
os.environ['APP_ID'] = '12345'
os.environ['API_HASH'] = 'test_hash'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['G_DRIVE_CLIENT_ID'] = 'test_client_id'
os.environ['G_DRIVE_CLIENT_SECRET'] = 'test_client_secret'
os.environ['SUDO_USERS'] = '12345 67890'
os.environ['ENV'] = 'True'

# --- Fix for Pyrogram import crash (RESTORED) ---
# Pyrogram requires an event loop immediately upon import.
# We must create one manually here, even if pytest-asyncio handles tests later.
try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)


# --- Cleanup Fixture ---
@pytest.fixture(scope='session', autouse=True)
def cleanup_artifacts():
    """
    Runs once after ALL tests are finished to clean up files.
    """
    yield  # This waits for tests to finish

    print('\n[Cleanup] Removing temporary files...')
    if os.path.exists('test.db'):
        os.remove('test.db')
        print(' -> Deleted test.db')

    for file in os.listdir('.'):
        if file.endswith('.session') or file.endswith('.session-journal'):
            os.remove(file)
            print(f' -> Deleted session file: {file}')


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
    original_env = dict(os.environ)
    os.environ.update(env_vars)
    yield
    os.environ.clear()
    os.environ.update(original_env)


# --- Standard Fixtures ---


@pytest.fixture
def temp_download_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def mock_pyrogram_client():
    client = MagicMock()
    client.send_message = MagicMock()
    client.edit_message_text = MagicMock()
    client.answer_callback_query = MagicMock()
    return client


@pytest.fixture
def mock_message():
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
    query = MagicMock()
    query.message.chat.id = 12345
    query.from_user.id = 12345
    query.data = 'test_data'
    query.answer = MagicMock()
    query.edit_message_text = MagicMock()
    return query


@pytest.fixture
def mock_db_session():
    session = MagicMock()
    session.query = MagicMock()
    session.add = MagicMock()
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.close = MagicMock()
    return session


@pytest.fixture
def mock_gdrive_service():
    service = MagicMock()
    service.files = MagicMock()

    create_mock = MagicMock()
    create_mock.execute.return_value = {
        'id': 'test_file_id',
        'name': 'test_file.txt',
        'mimeType': 'text/plain',
        'webViewLink': 'https://drive.google.com/file/d/test_file_id/view',
    }
    service.files().create.return_value = create_mock

    get_mock = MagicMock()
    get_mock.execute.return_value = {
        'id': 'test_file_id',
        'name': 'test_file.txt',
        'mimeType': 'text/plain',
    }
    service.files().get.return_value = get_mock

    delete_mock = MagicMock()
    delete_mock.execute.return_value = {}
    service.files().delete.return_value = delete_mock

    return service


@pytest.fixture
def sample_file(temp_download_dir):
    file_path = Path(temp_download_dir) / 'test_file.txt'
    file_path.write_text('This is a test file for testing purposes.')
    return str(file_path)


@pytest.fixture
def mock_youtube_info():
    return {
        'id': 'test_video_id',
        'title': 'Test Video Title',
        'formats': [],
        'duration': 120,
        'webpage_url': 'https://www.youtube.com/watch?v=test_video_id',
    }


@pytest.fixture
def authorized_user_id():
    return 12345


@pytest.fixture
def unauthorized_user_id():
    return 99999
