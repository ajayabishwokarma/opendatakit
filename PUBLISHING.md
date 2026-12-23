# Publish OpenDataKit on GitHub

The archive contains source code, not a repository already published on GitHub.

## Recommended: Git command line

1. Extract the ZIP, then open a terminal in the extracted `OpenDataKit` folder. Install Git if needed.
2. On https://github.com/new, create a **Public** repository named `opendatakit`. Leave README, license and gitignore initialization off; those files are already supplied.
3. In the project directory, configure your real name and an email verified on your GitHub account (or your GitHub-provided noreply email):

   ```bash
   git init
   git branch -M main
   git config user.name "Your Name"
   git config user.email "your-verified-github-email"
   git add .
   git status
   git commit -m "Initial OpenDataKit release"
   git remote add origin https://github.com/YOUR_USERNAME/opendatakit.git
   git push -u origin main
   ```

   Replace the placeholders. Authenticate through GitHub when prompted. Review `git status` to make sure no sensitive files are staged.

4. Visit the repository on GitHub, verify that it is public, check that the initial commit is attributed to your account, and inspect the Actions tab for the CI run.

You can also upload via GitHub's web interface, but be sure to include all nested folders and dotfiles, notably `.github`, `.streamlit`, and `.gitignore`.

## Next steps

- Run the app and test it on synthetic data.
- Confirm that the project name doesn't conflict with existing projects before promoting it.
- Deploy a demo if helpful.
- Invite real feedback, fix reported problems, and document actual improvements.
- If applying to an open-source support program, describe the project truthfully as an early-stage project. A public repository does not guarantee eligibility or acceptance. Do not invent numbers or contribution history.
