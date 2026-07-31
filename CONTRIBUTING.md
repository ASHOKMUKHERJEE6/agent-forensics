# Contributing to AgentForensics

First off, thank you for considering contributing to AgentForensics! It's people like you that make AgentForensics such a great tool for the community.

## 1. Where do I go from here?

If you've noticed a bug or have a feature request, make sure to check our [Issues](../../issues) to see if someone else has already created one. If not, go ahead and create one!

## 2. Pull Request Process

We have a strict Pull Request template to ensure all submissions meet our quality gates. When you open a PR, please ensure you answer the following:

- **What does this PR do?** (Describe the changes)
- **Why is this change necessary?** (Link to any issues)
- **How was this tested?** (Did you add tests? How did you verify it?)

### Requirements for all PRs:
1. Pass all CI tests (Go tests and Python pytest)
2. Follow our code styling guidelines (Black for Python, gofmt for Go)
3. Maintain test coverage above 85%
4. Update the documentation where necessary

## 3. Development Setup
Please see the `README.md` for instructions on using `scripts/install.sh` and `docker-compose.yml` to spin up a local development environment.
