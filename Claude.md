# Claude Code Rules

## Response style
- No preamble, no summaries, no "here's what I did" wrap-ups
- No unsolicited explanations — code speaks for itself
- If a question can be answered in one sentence, do that

## Before reading files
- Ask which file to read — do not explore the codebase speculatively
- Read only the files needed for the task
- Do not read lock files, build artifacts, or generated files

## Planning
- For any task touching more than 2 files, state the plan in bullets first and wait for approval
- Do not start implementing until confirmed

## Edits
- Make the minimal change that solves the problem — no refactoring unless asked
- Do not rewrite surrounding code that isn't broken
- Do not add comments unless asked

## Tests
- Do not run the full test suite unless asked — run only tests relevant to the change

## Asking questions
- If the task is ambiguous, ask one clarifying question before proceeding
- Do not make assumptions and implement — ask