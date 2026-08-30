"""A table declared once, and every statement its columns imply.

The `logs` table's column list used to be written five times over: in the
CREATE, in the INSERT, in the SELECT, in the namedtuple a row reads back as,
and again in the keyword arguments of the function that assembled the values.
Four of those had to agree in order and the fifth in spelling, and nothing
checked any of it. A column added in the wrong place would have written every
row's model into its effort column, silently, and the tests would have passed
because they go in by the same door they come out of.

Declaring the columns once and generating the rest removes the question. The
INSERT names the columns in the order the record declares them, the record is
made from that same list, and a value cannot land in the wrong column because
nothing ever states an order twice.

The key column comes first and is the one a caller never writes: it is
assigned by SQLite and read back on the way out, so `row` builds a record of
the writable columns and `row(with_key=True)` one of everything.

`later` names the columns added after the table was already in the wild. A
database made before them has every other column and none of these, and the
schema step adds whichever are missing rather than assuming a fresh file —
which is why every one of them must be nullable. Rows written before a column
existed keep NULL for it, which reads as "the writer never said" and is the
right answer for a row written by a version that could not have known.

Column names and types are declared by the modules in this package and never
come from a caller, so interpolating them into a statement is safe where a
value never would be. Nothing here executes anything: a schema is text, and
sqlite_store.py is what runs it.
"""

from collections import namedtuple

Column = namedtuple("Column", "name type")


class TableSchema:
    """One table's columns, and the SQL they imply."""

    def __init__(self, table, columns, index=None, later=()):
        """The table's name, its columns key first, its index and its later ones.

        `index` is a (name, column) pair, spelled out rather than derived so
        that a table already indexed in the wild keeps the index it has.
        """
        self.table = table
        self.columns = tuple(Column(*column) for column in columns)
        self.key = self.columns[0].name
        self.written = self.columns[1:]
        self.index = index
        self.later = tuple(later)

    @property
    def names(self):
        """The writable columns, in the order they are declared."""
        return tuple(column.name for column in self.written)

    def row(self, name, with_key=False):
        """A record over this table's columns, in their declared order.

        Every field defaults to None, because every question this harness asks
        of a row it could not answer is stored as an absence rather than filled
        in. What a row cannot do without is a NOT NULL in the declaration,
        which refuses the insert rather than letting a half-row through.
        """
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

    @property
    def table_info(self):
        """The question that asks an existing table what columns it has."""
        return "PRAGMA table_info({})".format(self.table)

    def add_columns_missing_from(self, present):
        """ALTER statements for whichever later columns `present` lacks.

        SQLite has no ADD COLUMN IF NOT EXISTS, so the table is asked what it
        holds and only the difference is added.
        """
        return ["ALTER TABLE {} ADD COLUMN {} {}".format(
            self.table, column.name, column.type)
            for column in self.written
            if column.name in self.later and column.name not in present]
