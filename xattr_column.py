import os
import urllib.parse
from gi.repository import GObject, Nautilus, Gio

class TagsColumnExtension(GObject.GObject, Nautilus.ColumnProvider, Nautilus.InfoProvider):
    def get_columns(self):
        return [
            Nautilus.Column(
                name="NautilusPython::tags_column",
                attribute="tags",
                label="Tags",
                description="User tags"
            )
        ]

    def update_file_info(self, file):
        if file.get_uri_scheme() != "file":
            return

        tags = set()

        # 1. Get metadata::tags using Gio
        try:
            # We can use the file object directly to get the location, then create a Gio.File
            # Or just use the location if available, but file.get_location() returns GFile.
            # However, Nautilus.FileInfo has get_location() in newer versions, but get_uri() is safer for older ones.
            # Let's use Gio.File.new_for_uri(file.get_uri())
            gfile = Gio.File.new_for_uri(file.get_uri())
            info = gfile.query_info("metadata::tags", Gio.FileQueryInfoFlags.NONE, None)
            metadata_tags = info.get_attribute_string("metadata::tags")
            if metadata_tags:
                for tag in metadata_tags.split(","):
                    clean_tag = tag.strip()
                    if clean_tag:
                        tags.add(clean_tag)
        except Exception:
            pass

        # 2. Get user.xdg.tags using os.getxattr
        try:
            # Need local path for os.getxattr
            # file.get_uri() returns file://...
            uri = file.get_uri()
            if uri.startswith("file://"):
                filepath = urllib.parse.unquote(uri[7:])
                # os.getxattr might raise OSError if attribute doesn't exist
                # or if file doesn't exist (though it should if we are here)
                try:
                    xattr_bytes = os.getxattr(filepath, "user.xdg.tags")
                    xattr_tags = xattr_bytes.decode("utf-8")
                    if xattr_tags:
                        for tag in xattr_tags.split(","):
                            clean_tag = tag.strip()
                            if clean_tag:
                                tags.add(clean_tag)
                except OSError:
                    # Attribute not found or other OS error
                    pass
        except Exception:
            pass

        if tags:
            # Sort for consistent display
            sorted_tags = sorted(list(tags))
            file.add_string_attribute("tags", ", ".join(sorted_tags))
        else:
            file.add_string_attribute("tags", "")
