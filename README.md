# Claude logger
A panel for seeing claude stats in real(ish)-time. Cmd + click on an agent's id for more details.

## More info
See the [project overview](notes/projectOverview.md) and the [vault guide](notes/notesManagement/vaultGuide.md) for more details.

## How to run
Run it with `python panel/panel.py`.

## How to work on it
This is a mostly vide coded project driven by notes, which contain docs, adrs and todo lists.

Use the [/notes](.claude/skills/notes/SKILL.md) skill to let Claude read the notes.
Use the [/todo](.claude/skills/todo/SKILL.md) skill to work on a todo item.
Use the [/crud-todo](.claude/skills/crud-todo/SKILL.md) skill to update todo items.
Use the [/worktree](.claude/skills/worktree/SKILL.md) skill so claude knows to check if it should update any notes when merging back.
