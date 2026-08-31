"""A table declared once, and every statement its columns imply.

Interpolating names into statements is safe because they are module constants
declared in this package, never caller input.
"""

from collections import namedtuple

Column = namedtuple("Column", "name type")


class TableSchema:
    """One table's columns, and the SQL they imply."""

    def __init__(self, table, columns, index=None):
        """The table's name, its columns key first, and a (name, column) index."""
        self.table = table
        self.columns = tuple(Column(*column) for column in columns)
        self.key = self.columns[0].name
        self.written = self.columns[1:]
        self.index = index

    @property
    def names(self):
        """The writable columns, in the order they are declared."""
        return tuple(column.name for column in self.written)

    def row(self, name, with_key=False):
        """A record over this table's columns, every field defaulting to None."""
        fields = (self.key,) + self.names if with_key else self.names
        return namedtuple(name, fields, defaults=(None,) * len(fields))

    @property
    def selection(self):
        """The column list a SELECT names, key first."""
        return ", ".join((self.key,) + self.names)

    @property
    def insert(self):
        """The INSERT, naming its columns so the order is stated once."""
        return "INSERT INTO {} ({}) VALUES ({})".format(
            self.table, ", ".join(self.names),
            ", ".join(["?"] * len(self.names)))

    @property
    def create_table(self):
        """The CREATE, which an existing table is left alone by."""
        declared = ",\n    ".join(
            "{} {}".format(column.name, column.type) for column in self.columns)
        return "CREATE TABLE IF NOT EXISTS {} (\n    {}\n)".format(
            self.table, declared)

    @property
    def create_index(self):
        """The CREATE INDEX, or None for a table that wants no index."""
        if self.index is None:
            return None
        name, column = self.index
        return "CREATE INDEX IF NOT EXISTS {} ON {}({})".format(
            name, self.table, column)
