---
type: decision
description: Why the ideas/ folder became todos/ and the idea type became todo — one folder for open work, so no note has to be classified as proposal or task before it can be filed.
feature: architecture
status: active
---

# Todos replace ideas

`features/<feature>/ideas/` is now `features/<feature>/todos/`, and `type: idea`
is now `type: todo`. There is one folder for open work and no separate place for
proposals.

Most TODO items stay one line in a TODO file. An item complex enough to need
explaining gets a note in `todos/`, and its TODO line links to that note.

## Why

The old split asked a question with no reliable answer: is this a *proposal*
nobody has committed to, or a *task* someone intends to do? Every note in
`ideas/` was really both — [[splitLogger]] describes work that should happen
and that nobody has scheduled, and which half you called it changed nothing
about where it lived or what it said.

The distinction that does the work is the one that survives:
**decided vs not decided**. `adrs/` holds what is settled; `todos/` holds what
is not. That line is sharp, and it is the line a reader actually needs when
deciding whether a note describes the current design or a wish.

`kind: bug | cleanup | feature` still separates the kinds of open work, which is
the finer grain the folder split was reaching for — and it is a property, so a
note can change kind without moving.

## What happened to the existing ideas

All eight moved to their feature's `todos/`, including the two whose bug was
already fixed. [[logSpillsIntoContext]] is still there with `status: done`,
because it carries an explanation worth keeping — why a hook's stdout reaches
the model, which constrains every hook written since — so the rule of deleting a
bug note once the bug is fixed was not applied to it. The other has since gone:
its explanation had drained into the notes it pointed at, and [[agentIds]] now
says what it said.
