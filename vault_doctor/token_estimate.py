#!/usr/bin/env python3
"""Estimate what every note costs to read, as a tree mirroring `notes/`.

Each note becomes `{"sonn": <tokens>, "opus": <tokens>}`, estimated from its
character count. Folders nest, so the output has the shape of the vault.

Usage:
  token_estimate.py [vault_dir]
"""
import json
import os
import sys

SONNET_CHARS_PER_TOKEN = 4
OPUS_TOKENIZER_FACTOR = 1.35

HERE = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.join(os.path.dirname(HERE), "notes")


def characters(path):
    with open(path, encoding="utf-8") as note:
        return len(note.read())


def estimate(character_count):
    sonnet = character_count / SONNET_CHARS_PER_TOKEN
    return {"sonn": round(sonnet),
            "opus": round(sonnet * OPUS_TOKENIZER_FACTOR)}


def tree(folder):
    paths = {name: os.path.join(folder, name)
             for name in sorted(os.listdir(folder)) if not name.startswith(".")}
    folders = {name: tree(path)
               for name, path in paths.items() if os.path.isdir(path)}
    notes = {name[:-3]: estimate(characters(path))
             for name, path in paths.items() if name.endswith(".md")}
    return {**folders, **notes}


def main():
    vault = sys.argv[1] if len(sys.argv) > 1 else VAULT
    print(json.dumps(tree(vault), indent=4))


if __name__ == "__main__":
    main()
