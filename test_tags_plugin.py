import sys
import os
from unittest.mock import MagicMock

# Define mocks
class DummyGObject:
    pass

class DummyColumnProvider:
    pass

class DummyInfoProvider:
    pass

class MockGObjectModule:
    GObject = DummyGObject

class DummyColumn:
    def __init__(self, name, attribute, label, description):
        self.name = name
        self.attribute = attribute
        self.label = label
        self.description = description

class MockNautilusModule:
    ColumnProvider = DummyColumnProvider
    InfoProvider = DummyInfoProvider
    Column = DummyColumn

class MockGioModule:
    File = MagicMock()
    FileQueryInfoFlags = MagicMock()
    FileQueryInfoFlags.NONE = 0

import urllib
import urllib.parse

# Create the environment for exec
mock_globals = {
    "GObject": MockGObjectModule(),
    "Nautilus": MockNautilusModule(),
    "Gio": MockGioModule(),
    "os": os,
    "urllib": urllib,
    "__name__": "__main__"
}

# Read the plugin code
with open("/home/kevit/Projects/gnome/nautilus_tags/xattr_column.py", "r") as f:
    code = f.read()

# Remove the import line or mock it
# We can just exec the code, but the import line `from gi.repository ...` will fail if we don't mock sys.modules
# So we still need sys.modules mocking for the import statement to work, 
# OR we can strip the import line.
# Let's strip the import line since we are injecting the modules into globals.

lines = code.splitlines()
filtered_lines = [line for line in lines if not line.startswith("from gi.repository")]
code_to_exec = "\n".join(filtered_lines)

# Exec
exec(code_to_exec, mock_globals)

# Extract the class
TagsColumnExtension = mock_globals["TagsColumnExtension"]

# Run tests
def test_get_columns():
    ext = TagsColumnExtension()
    columns = ext.get_columns()
    assert len(columns) == 1
    assert columns[0].name == "NautilusPython::tags_column"
    print("test_get_columns passed")

def test_update_file_info_metadata():
    ext = TagsColumnExtension()
    file = MagicMock()
    file.get_uri_scheme.return_value = "file"
    file.get_uri.return_value = "file:///tmp/test"
    
    # Mock Gio.File
    gfile = MagicMock()
    MockGioModule.File.new_for_uri.return_value = gfile
    info = MagicMock()
    gfile.query_info.return_value = info
    info.get_attribute_string.return_value = "meta1, meta2"
    
    # Mock os.getxattr
    original_getxattr = os.getxattr
    os.getxattr = MagicMock(side_effect=OSError)
    
    try:
        ext.update_file_info(file)
        file.add_string_attribute.assert_called_with("tags", "meta1, meta2")
        print("test_update_file_info_metadata passed")
    finally:
        os.getxattr = original_getxattr

def test_update_file_info_xattr():
    ext = TagsColumnExtension()
    file = MagicMock()
    file.get_uri_scheme.return_value = "file"
    file.get_uri.return_value = "file:///tmp/test"
    
    # Mock Gio.File
    gfile = MagicMock()
    MockGioModule.File.new_for_uri.return_value = gfile
    info = MagicMock()
    gfile.query_info.return_value = info
    info.get_attribute_string.return_value = ""
    
    # Mock os.getxattr
    original_getxattr = os.getxattr
    os.getxattr = MagicMock(return_value=b"xattr1,xattr2")
    
    try:
        ext.update_file_info(file)
        file.add_string_attribute.assert_called_with("tags", "xattr1, xattr2")
        print("test_update_file_info_xattr passed")
    finally:
        os.getxattr = original_getxattr

def test_update_file_info_both():
    ext = TagsColumnExtension()
    file = MagicMock()
    file.get_uri_scheme.return_value = "file"
    file.get_uri.return_value = "file:///tmp/test"
    
    # Mock Gio.File
    gfile = MagicMock()
    MockGioModule.File.new_for_uri.return_value = gfile
    info = MagicMock()
    gfile.query_info.return_value = info
    info.get_attribute_string.return_value = "tag1"
    
    # Mock os.getxattr
    original_getxattr = os.getxattr
    os.getxattr = MagicMock(return_value=b"tag2, tag1")
    
    try:
        ext.update_file_info(file)
        file.add_string_attribute.assert_called_with("tags", "tag1, tag2")
        print("test_update_file_info_both passed")
    finally:
        os.getxattr = original_getxattr

if __name__ == "__main__":
    test_get_columns()
    test_update_file_info_metadata()
    test_update_file_info_xattr()
    test_update_file_info_both()
