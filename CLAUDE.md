# Working in this repository

- Before writing to any repository, check that it is not archived and that you have push access:
  `gh api repos/{owner}/{repo} --jq '{archived, push: .permissions.push}'`
- If a write fails, debug it and find the cause before suggesting a fix.
