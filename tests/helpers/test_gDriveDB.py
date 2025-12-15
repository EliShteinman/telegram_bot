"""
Tests for bot/helpers/sql_helper/gDriveDB.py
"""

import pickle
from unittest.mock import MagicMock, patch

import pytest
from google.oauth2.credentials import Credentials
from sqlalchemy.exc import SQLAlchemyError


@pytest.fixture
def mock_credentials():
    """Mock Google Drive credentials object using real Credentials class"""
    creds = Credentials(
        token='test_access_token',
        refresh_token='test_refresh_token',
        token_uri='https://oauth2.googleapis.com/token',
        client_id='test_client_id',
        client_secret='test_client_secret',
        scopes=['https://www.googleapis.com/auth/drive'],
    )
    return creds


@pytest.fixture
def mock_gdrive_creds_obj():
    """Mock gDriveCreds database object"""
    creds_obj = MagicMock()
    creds_obj.chat_id = 12345
    creds_obj.credential_string = None
    return creds_obj


class TestSaveCredentials:
    """Tests for save_credentials function"""

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_save_new_credentials(self, mock_session_module, mock_credentials):
        """Test saving credentials for new user"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import save_credentials

        # Execute
        result = save_credentials(12345, mock_credentials)

        # Assert
        assert result is True
        mock_session_module.add.assert_called_once()
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_save_update_credentials(
        self, mock_session_module, mock_credentials, mock_gdrive_creds_obj
    ):
        """Test updating existing credentials"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_gdrive_creds_obj

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import save_credentials

        # Execute
        result = save_credentials(12345, mock_credentials)

        # Assert
        assert result is True
        assert mock_gdrive_creds_obj.credential_string is not None
        mock_session_module.add.assert_called_once()
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_save_none_credentials(self, mock_session_module):
        """Test that saving None credentials returns False"""
        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import save_credentials

        # Execute
        result = save_credentials(12345, None)

        # Assert
        assert result is False
        mock_session_module.add.assert_not_called()
        mock_session_module.commit.assert_not_called()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_save_invalid_chat_id(self, mock_session_module, mock_credentials):
        """Test handling invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import save_credentials

        # Execute
        result = save_credentials('invalid', mock_credentials)

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_save_database_error(self, mock_session_module, mock_credentials):
        """Test handling database errors"""
        # Setup
        mock_session_module.query.return_value.get.side_effect = SQLAlchemyError('DB Error')

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import save_credentials

        # Execute
        result = save_credentials(12345, mock_credentials)

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()
        mock_session_module.close.assert_called_once()


class TestSearchCredentials:
    """Tests for search function"""

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_existing_credentials(self, mock_session_module, mock_credentials):
        """Test searching for existing credentials (JSON format)"""
        # Setup
        import json

        # Simulate JSON format (new google-auth credentials)
        creds_dict = {
            'token': mock_credentials.token,
            'refresh_token': mock_credentials.refresh_token,
            'token_uri': mock_credentials.token_uri,
            'client_id': mock_credentials.client_id,
            'client_secret': mock_credentials.client_secret,
            'scopes': mock_credentials.scopes,
            '_format': 'json',
        }
        mock_creds_obj = MagicMock()
        mock_creds_obj.credential_string = json.dumps(creds_dict).encode('utf-8')
        mock_session_module.query.return_value.get.return_value = mock_creds_obj

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search(12345)

        # Assert
        assert result is not None
        assert isinstance(result, Credentials)
        assert result.token == 'test_access_token'
        assert result.refresh_token == 'test_refresh_token'
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_no_credentials(self, mock_session_module):
        """Test searching when no credentials exist"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search(12345)

        # Assert
        assert result is None
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_null_credential_string(self, mock_session_module):
        """Test searching when credential_string is None"""
        # Setup
        mock_creds_obj = MagicMock()
        mock_creds_obj.credential_string = None
        mock_session_module.query.return_value.get.return_value = mock_creds_obj

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search(12345)

        # Assert
        assert result is None

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_corrupted_pickle(self, mock_session_module):
        """Test handling corrupted pickle data"""
        # Setup
        mock_creds_obj = MagicMock()
        mock_creds_obj.credential_string = b'corrupted_data'
        mock_session_module.query.return_value.get.return_value = mock_creds_obj

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search(12345)

        # Assert - Should return None instead of raising error
        assert result is None

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_invalid_chat_id(self, mock_session_module):
        """Test handling invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search('invalid')

        # Assert
        assert result is None

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_search_database_error(self, mock_session_module):
        """Test handling database errors"""
        # Setup
        mock_session_module.query.return_value.get.side_effect = SQLAlchemyError('DB Error')

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import search

        # Execute
        result = search(12345)

        # Assert
        assert result is None
        mock_session_module.close.assert_called_once()


class TestClearCredentials:
    """Tests for clear_credentials function"""

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_clear_existing_credentials(self, mock_session_module, mock_gdrive_creds_obj):
        """Test clearing existing credentials"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_gdrive_creds_obj

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import clear_credentials

        # Execute
        result = clear_credentials(12345)

        # Assert
        assert result is True
        mock_session_module.delete.assert_called_once_with(mock_gdrive_creds_obj)
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_clear_no_credentials(self, mock_session_module):
        """Test clearing when no credentials exist"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import clear_credentials

        # Execute
        result = clear_credentials(12345)

        # Assert
        assert result is False
        mock_session_module.delete.assert_not_called()
        mock_session_module.commit.assert_not_called()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_clear_invalid_chat_id(self, mock_session_module):
        """Test handling invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import clear_credentials

        # Execute
        result = clear_credentials('invalid')

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()

    @patch('bot.helpers.sql_helper.gDriveDB.SESSION')
    def test_clear_database_error(self, mock_session_module, mock_gdrive_creds_obj):
        """Test handling database errors"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_gdrive_creds_obj
        mock_session_module.delete.side_effect = SQLAlchemyError('DB Error')

        # Import after patching
        from bot.helpers.sql_helper.gDriveDB import clear_credentials

        # Execute
        result = clear_credentials(12345)

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()
        mock_session_module.close.assert_called_once()


class TestBackwardCompatibility:
    """Tests for backward compatibility aliases"""

    def test_set_alias_exists(self):
        """Test that _set alias exists"""
        from bot.helpers.sql_helper.gDriveDB import _set, save_credentials

        assert _set == save_credentials

    def test_clear_alias_exists(self):
        """Test that _clear alias exists"""
        from bot.helpers.sql_helper.gDriveDB import _clear, clear_credentials

        assert _clear == clear_credentials
