# Contributing to OpenDataKit

Thank you for helping make data analysis more accessible. Thoughtful bug reports, small fixes, accessible UI improvements, tests, and documentation are all valuable.

## Find a contribution

- Browse [open issues](https://github.com/ajayabishwokarma/opendatakit/issues) or the [roadmap](ROADMAP.md).
- Good first tasks: clarify a README example, add a synthetic test fixture, improve a confusing validation message, or report a mobile accessibility problem.
- For large features, propose the user need and approach in an issue first to avoid duplicated work. You do not need permission to submit a small fix.

## Development workflow

1. Fork [OpenDataKit](https://github.com/ajayabishwokarma/opendatakit) on GitHub and clone your fork.
2. Set up Python 3.11 or 3.12 and a virtual environment using the [README](README.md#quick-start).
3. Create a focused branch: `git switch -c fix/descriptive-name`.
4. Implement the change and add relevant tests. Keep calculation logic in `opendatakit/`, UI panels in their dedicated modules, and test coverage in `tests/`.
5. Run the following from the repository root:

   ```bash
   python -m pip install -r requirements.txt
   python -m unittest discover -s tests -v
   python -m streamlit run app.py
   ```

6. Verify the relevant UI workflow with sample data and, for UI changes, a narrow viewport.
7. Commit, push your branch and submit a pull request to `main`. Explain the motivation, changes, test results, limitations and related issue; include screenshots for visual changes if helpful.

## Review checklist

- Preserve the original dataset; make operations explicit and reproducible.
- Cover empty, missing, nonfinite and incompatible data where relevant.
- Bound memory, output size and processing time; do not relax the read-only SQL policy without a security review.
- Use descriptive widget labels, readable contrast and responsive layouts.
- Escape untrusted text in reports and preserve spreadsheet export protections.
- Keep dependencies minimal and document any new constraints or assumptions.
- Share only actual test results and genuine project impact. Review AI-generated code yourself.
- Do not include personal data, confidential datasets, credentials or sensitive logs.

## Reporting bugs and ideas

Use the [issue templates](https://github.com/ajayabishwokarma/opendatakit/issues/new/choose). For bugs include the app version, Python and dependency versions if local, operating system/browser, minimal reproducible steps, expected and actual behavior, and a synthetic dataset if relevant. For a feature explain the problem, who it helps and an example workflow.

Report security issues privately as described in [SECURITY.md](SECURITY.md).

## Community standards and licensing

Be respectful, constructive and inclusive. Review feedback is about improving the project, not judging people. No harassment, spam, artificial engagement or misleading claims. Contributions are distributed under the [MIT License](LICENSE); only submit code and assets you have the right to license.
