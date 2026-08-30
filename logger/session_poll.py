"""One tick of one session's rows, each list named rather than counted off.

session_panel.poll gathers seven lists and session_tree.build reads six of
them. As a bare tuple every one of those was a position, and the six the tree
takes all carry rows whose first field is `agent_id` — so two swapped at a call
site built a tree out of the wrong rows and raised nothing at all. Naming them
is what turns a transposition into an AttributeError, and it is why the two
read-shaped lists are not both called `reads`.

A namedtuple rather than a class, because the panel decides whether to repaint
by comparing this tick's polls against the last one's. That comparison is tuple
equality over the whole poll, and it has to stay exact and free.
"""

from collections import namedtuple

# Six lists session_tree.build folds into a tree, and `reads` — every read, one
# row each, which no frame has room for and only the click-through page lists.
# It rides on the same poll so that list and the counts above it come from one
# instant. Which store method fills each is in session_panel.poll, the only
# thing that builds one of these from a database.
#
# Everything but `read_totals` defaults to empty, so a caller holding only
# reads — an older test, a reader that does not care — still gets a tree, with
# nothing hung on it.
SessionPoll = namedtuple(
    "SessionPoll",
    "read_totals skills models names contexts agents reads",
    defaults=((),) * 6)
