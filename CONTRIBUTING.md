# Contributing to OpenDataKit

Thank you for considering a contribution.

## Get started

1. Fork the GitHub repository after it is published, then clone your fork.
2. Follow the README's virtual environment and installation instructions.
3. Create a branch: `git switch -c fix/descriptive-name`.
4. Make a focused change and add a test when appropriate.
5. Run `python -m unittest discover -s tests -v` from the project root.
6. Commit your changes and open a pull request against the default branch.

## Contribution guidelines

- Keep changes small, understandable and documented.
- Keep business logic in `opendatakit/` and UI code in `app.py`.
- Preserve the original input dataset during cleaning.
- Test missing values, empty data, malformed files and type conversion edge cases.
- Do not submit private datasets, keys, passwords or other personal information.
- Use actual results when describing tests; do not invent project metrics.
- Be respectful and constructive when discussing issues and reviewing code.

## Reporting bugs

Include your Python version, operating system, dependency versions, reproduction steps, expected versus actual results, and a minimal synthetic dataset if relevant. Remove personal or confidential data from logs and screenshots.

For security concerns, follow [SECURITY.md](SECURITY.md) rather than sharing exploit details in a public issue.

By submitting a contribution, you agree that it may be distributed under the project's MIT License.
