"""
Tests for bot/helpers/sql_helper/idsDB.py
"""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import NoResultFound, SQLAlchemyError


@pytest.fixture
def mock_session():
    """Mock database session"""
    session = MagicMock()
    return session


@pytest.fixture
def mock_parent_id():
    """Mock ParentID object"""
    parent = MagicMock()
    parent.chat_id = 12345
    parent.parent_id = 'test_folder_id'
    return parent


class TestSearchParent:
    """Tests for search_parent function"""

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_search_parent_found(self, mock_session_module, mock_parent_id):
        """Test searching for existing parent ID"""
        # Setup
        mock_query = MagicMock()
        mock_query.filter.return_value.one.return_value = mock_parent_id
        mock_session_module.query.return_value = mock_query

        # Import after patching
        from bot.helpers.sql_helper.idsDB import search_parent

        # Execute
        result = search_parent(12345)

        # Assert
        assert result == 'test_folder_id'
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_search_parent_not_found(self, mock_session_module):
        """Test searching for non-existent parent ID"""
        # Setup
        mock_query = MagicMock()
        mock_query.filter.return_value.one.side_effect = NoResultFound()
        mock_session_module.query.return_value = mock_query

        # Import after patching
        from bot.helpers.sql_helper.idsDB import search_parent

        # Execute
        result = search_parent(12345)

        # Assert
        assert result == 'root'
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_search_parent_invalid_id(self, mock_session_module):
        """Test searching with invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.idsDB import search_parent

        # Execute
        result = search_parent('invalid')

        # Assert
        assert result == 'root'

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_search_parent_database_error(self, mock_session_module):
        """Test handling database errors"""
        # Setup
        mock_query = MagicMock()
        mock_query.filter.return_value.one.side_effect = SQLAlchemyError('DB Error')
        mock_session_module.query.return_value = mock_query

        # Import after patching
        from bot.helpers.sql_helper.idsDB import search_parent

        # Execute
        result = search_parent(12345)

        # Assert
        assert result == 'root'
        mock_session_module.close.assert_called_once()


class TestSetParent:
    """Tests for set_parent function"""

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_set_parent_new_user(self, mock_session_module):
        """Test setting parent ID for new user"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.idsDB import set_parent

        # Execute
        result = set_parent(12345, 'new_folder_id')

        # Assert
        assert result is True
        mock_session_module.add.assert_called_once()
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_set_parent_existing_user(self, mock_session_module, mock_parent_id):
        """Test updating parent ID for existing user"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_parent_id

        # Import after patching
        from bot.helpers.sql_helper.idsDB import set_parent

        # Execute
        result = set_parent(12345, 'updated_folder_id')

        # Assert
        assert result is True
        assert mock_parent_id.parent_id == 'updated_folder_id'
        mock_session_module.add.assert_called_once()
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_set_parent_empty_id_defaults_to_root(self, mock_session_module):
        """Test that empty parent_id defaults to 'root'"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.idsDB import set_parent

        # Execute
        result = set_parent(12345, '')

        # Assert
        assert result is True
        # Verify that the ParentID was created with 'root'
        call_args = mock_session_module.add.call_args[0][0]
        assert call_args.parent_id == 'root'

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_set_parent_invalid_chat_id(self, mock_session_module):
        """Test handling invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.idsDB import set_parent

        # Execute
        result = set_parent('invalid', 'folder_id')

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_set_parent_database_error(self, mock_session_module):
        """Test handling database errors"""
        # Setup
        mock_session_module.query.return_value.get.side_effect = SQLAlchemyError('DB Error')

        # Import after patching
        from bot.helpers.sql_helper.idsDB import set_parent

        # Execute
        result = set_parent(12345, 'folder_id')

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()
        mock_session_module.close.assert_called_once()


class TestClearParent:
    """Tests for clear_parent function"""

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_clear_parent_existing(self, mock_session_module, mock_parent_id):
        """Test clearing existing parent ID"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_parent_id

        # Import after patching
        from bot.helpers.sql_helper.idsDB import clear_parent

        # Execute
        result = clear_parent(12345)

        # Assert
        assert result is True
        mock_session_module.delete.assert_called_once_with(mock_parent_id)
        mock_session_module.commit.assert_called_once()
        mock_session_module.close.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_clear_parent_not_existing(self, mock_session_module):
        """Test clearing non-existent parent ID"""
        # Setup
        mock_session_module.query.return_value.get.return_value = None

        # Import after patching
        from bot.helpers.sql_helper.idsDB import clear_parent

        # Execute
        result = clear_parent(12345)

        # Assert
        assert result is False
        mock_session_module.delete.assert_not_called()
        mock_session_module.commit.assert_not_called()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_clear_parent_invalid_id(self, mock_session_module):
        """Test clearing with invalid chat ID"""
        # Import after patching
        from bot.helpers.sql_helper.idsDB import clear_parent

        # Execute
        result = clear_parent('invalid')

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()

    @patch('bot.helpers.sql_helper.idsDB.SESSION')
    def test_clear_parent_database_error(self, mock_session_module, mock_parent_id):
        """Test handling database errors during deletion"""
        # Setup
        mock_session_module.query.return_value.get.return_value = mock_parent_id
        mock_session_module.delete.side_effect = SQLAlchemyError('DB Error')

        # Import after patching
        from bot.helpers.sql_helper.idsDB import clear_parent

        # Execute
        result = clear_parent(12345)

        # Assert
        assert result is False
        mock_session_module.rollback.assert_called_once()
        mock_session_module.close.assert_called_once()
