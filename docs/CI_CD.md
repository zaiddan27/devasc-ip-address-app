# CI/CD for IP_PAPI

CI means "continuous integration": every change is tested automatically.
CD means "continuous delivery": a passing change is built into a ready-to-use app.
Everything lives in `.github/workflows/ci.yml`.

## 1. What runs and when

```mermaid
flowchart LR
    A[Push or Pull Request] --> L[lint: ruff]
    A --> T[test matrix: 2 OS x 2 Python]
    L --> C{ci-passed}
    T --> C
    C -->|push to main or tag v*| B[build-exe: PyInstaller on Windows]
    B -->|tag v* only| R[release: GitHub Release with IP_PAPI.exe]
```

- **lint** checks the code with ruff (unused names, likely bugs).
- **test** runs pytest on Ubuntu and Windows, with Python 3.11 and 3.13. It fails if coverage drops below 65%.
- **ci-passed** is one summary job. It is green only if lint and test are both green.
- **build-exe** makes `IP_PAPI.exe`. It runs only on `main` or a version tag.
- **release** publishes the exe on the Releases page. It runs only for tags like `v2.0.0`.

New runs on the same branch cancel the old ones. Dependabot (`.github/dependabot.yml`) opens weekly PRs to update packages and actions.

## 2. The merge gate (only merge if tests pass)

Set this up once, as the repo admin. Rulesets are free on public repos.

1. Open the repo on GitHub, then **Settings**.
2. Click **Rules**, then **Rulesets**, then **New ruleset**, then **New branch ruleset**.
3. Name it `protect-main`. Set **Enforcement status** to **Active**.
4. Under **Target branches**, click **Add target**, then **Include default branch**.
5. Tick **Restrict deletions** and **Block force pushes**.
6. Tick **Require a pull request before merging**. Set **Required approvals** to `1`.
7. Tick **Require status checks to pass**. Click **Add checks** and pick `ci-passed`.
8. Click **Create**.

Notes:

- A check only shows in the search list after it has run once in the last 7 days. Push a branch first, then add it.
- Use `ci-passed`, not the matrix jobs. Matrix job names change when the matrix changes. `ci-passed` never changes.

## 3. How to cut a release

```bash
git checkout main && git pull
git tag v2.0.0
git push origin v2.0.0
```

The pipeline tests, builds, then publishes. Find the exe under the repo's **Releases** page (right sidebar on the main page). Release notes are generated from merged PRs. Every build also keeps `IP_PAPI-windows` in the run's **Artifacts** for 14 days.

## 4. Tools we explored

| | GitHub Actions | Jenkins | CircleCI | GitLab CI |
|---|---|---|---|---|
| Hosting | Cloud, built into GitHub | Self-hosted server | Cloud | Cloud (or self-hosted) |
| Free tier (Nov 2026) | Free for public repos | Free software, you pay for the server | Free plan: 30,000 credits/month, 5 users | 400 compute minutes/month |
| Setup effort | Lowest: one YAML file | Highest: install, plugins, agents | Low: connect repo, one YAML file | Low, but needs the code on GitLab |
| Config file | `.github/workflows/*.yml` | `Jenkinsfile` | `.circleci/config.yml` | `.gitlab-ci.yml` |

**Why Actions:** our code is already on GitHub. There is no server to run, it is free for a public repo, and it plugs straight into PR checks and rulesets.

### Equivalent `Jenkinsfile` (example only, not in the repo)

```groovy
pipeline {
  agent any
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Venv + install') {
      steps {
        sh 'python3 -m venv .venv'
        sh '.venv/bin/pip install -r requirements-dev.txt'
      }
    }
    stage('Test') {
      steps { sh '.venv/bin/pytest --junitxml=report.xml' }
    }
  }
  post { always { junit 'report.xml' } }
}
```

### Equivalent `.circleci/config.yml` (example only, not in the repo)

```yaml
version: 2.1
jobs:
  test:
    docker:
      - image: cimg/python:3.13
    steps:
      - checkout
      - run: pip install -r requirements-dev.txt
      - run: pytest --junitxml=test-results/junit.xml
      - store_test_results:
          path: test-results
workflows:
  main:
    jobs: [test]
```

## 5. Run the same checks locally before pushing

```bash
python -m pip install -r requirements-dev.txt
ruff check .
pytest --cov=. --cov-report=term-missing --cov-fail-under=65
```

If both pass on your machine, CI will almost always pass too.
