---
title: Configure GitHub Actions for CI/CD
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Why use GitHub Actions for MCP testing?

GitHub Actions provides automated CI/CD directly in your repository. For MCP server testing, it offers:

- **Arm runner support**: GitHub provides native Arm64 runners for building and testing
- **Docker integration**: Runners come with Docker pre-installed
- **Automatic triggers**: Tests run on every push and pull request
- **Parallel execution**: Multiple jobs can run simultaneously

## Create the workflow file

Return to the repository root from `my-mcp-tests`.

```bash
cd ..
```

Create `.github/workflows/testcontainers-tutorial.yml` in your clone. Keep the existing [Arm MCP integration workflow](https://github.com/arm/mcp/blob/main/.github/workflows/integration-tests.yml) intact. That workflow checks dependency bundles and uses private build inputs. This exercise builds the checked-out Python code and skills on the public 4.0.0 image.

```yaml
name: Testcontainers tutorial

on: [push, pull_request]

permissions:
  contents: read

jobs:
  integration-tests:
    runs-on: ubuntu-24.04-arm
    env:
      MCP_IMAGE: arm-mcp:ci-tutorial
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install test dependencies
        run: python -m pip install pytest==9.2.0 testcontainers==4.16.0

      - name: Build the tutorial image
        run: |
          docker buildx build --pull \
            --file mcp-local/Dockerfile.local \
            --build-arg BASE_IMAGE=armlimited/arm-mcp:4.0.0 \
            --tag "$MCP_IMAGE" --load .

      - name: Run the tutorial test
        run: python -m pytest -v my-mcp-tests/test_mcp.py --junitxml=tutorial.xml

      - name: Run the server tests
        run: python -m pytest -v mcp-local/tests/test_mcp.py --junitxml=server.xml

      - name: Upload test results
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-results-${{ runner.arch }}
          path: |
            tutorial.xml
            server.xml
```

## Understand the workflow configuration

GitHub starts a native Arm64 runner on each push or pull request. The build loads the resulting image into Docker on that runner. Both test steps read the same `MCP_IMAGE` value.

Run the suites in separate Python processes because both directories contain files named `test_mcp.py` and `constants.py`. Your test checks initialization, tool discovery, search, and skill delivery. The repository tests also compare the skill documents with the server prompts and check that CLI programs are absent from the server image.

Each test step writes a JUnit XML report. The upload step runs even after a failure and saves any available reports.

## Add a build matrix for multiple platforms

To test both architectures, replace the `runs-on` line in the job with the following configuration. Keep the job's `env` and `steps` at the same indentation level as `strategy`.

```yaml
    strategy:
      matrix:
        runner: [ubuntu-24.04-arm, ubuntu-24.04]
    runs-on: ${{ matrix.runner }}
```

Each runner builds for its native architecture. The artifact name includes the architecture so the two jobs can upload separate reports.

## Monitor workflow runs

Add your fork as a remote, replacing `YOUR-USERNAME` with your GitHub username. Commit the workflow and all three tutorial files, then push the branch to your fork.

```bash
git remote add fork https://github.com/YOUR-USERNAME/mcp.git
git add .github/workflows/testcontainers-tutorial.yml my-mcp-tests/{constants,helpers,test_mcp}.py
git commit -m "Test Arm MCP search and skill delivery with Testcontainers"
git push -u fork mcp-integration-tests
```

Open **Actions** in your fork and select **Testcontainers tutorial**. Look for one passing tutorial test and two passing server tests. Download the test results from **Artifacts** to inspect individual timings and failures.

## Troubleshoot common issues

- If Docker requests access to private GHCR images, check that the build uses `mcp-local/Dockerfile.local` and the public release base image.
- If Docker cannot find the local image, check that `--load` is present and the build tag matches `MCP_IMAGE`.
- If the tutorial test fails to import a module, verify that all three Python files are present in the pushed branch.
- If startup times out, run the failing pytest command with `-s` to show captured output. Check the container logs in the timeout message.

## What you've accomplished and what's next

In this Learning Path, you learned how to:

- Set up Testcontainers for Docker-based integration testing
- Write pytest tests that communicate with MCP servers over stdio transport
- Verify the search tool and compare skill resources with their matching prompts
- Configure GitHub Actions with Arm64 runners for automated testing

These techniques apply to any MCP server implementation, not just the Arm MCP Server. Use this foundation to build comprehensive test suites that ensure your MCP tools work correctly across updates and deployments.
