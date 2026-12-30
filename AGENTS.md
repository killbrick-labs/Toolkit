# Working on the toolkit

Use `manifest.txt` for the tool list and `skills/<name>/SKILL.md` for each local procedure. Read the matching skill directly if the client has no skill browser. Keep project instructions and personal settings in their own repositories.

Run `python3 -B -m unittest test_share_skills` for the link manager. Preview installer changes with `bash install.sh --dry-run` and check `bash -n install.sh`. Keep client-specific hooks, permissions, marketplaces and credentials out of shared skill folders. Test changes in a temporary destination before touching a user's existing install.
