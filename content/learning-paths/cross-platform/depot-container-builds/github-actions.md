---
title: Automate multi-architecture builds with GitHub Actions

description: Connect a GitHub repository to Depot without storing a secret, and build a multi-architecture image on every push.

weight: 4

layout: "learningpathall"
---

## Create a GitHub repository

Create a new GitHub repository named `hello-arch`. If you need help, see [Creating a new repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository) in the GitHub documentation.

You'll add `hello.c`, `Dockerfile`, and a workflow file to it.

## Allow the repository to use your Depot project

GitHub Actions can prove its identity to Depot with OpenID Connect (OIDC), so you don't need to store a Depot token as a repository secret. To set up the connection:

1. Open your `hello-arch` project in the [Depot dashboard](https://depot.dev/orgs), and select **Settings**
2. Select **Add trust relationship**
3. Select **GitHub** as the provider
4. Enter your GitHub user or organization name
5. Enter `hello-arch` as the repository name. Use the name only, not the full URL
6. Select **Add trust relationship**

## Add the workflow

In your local `hello-arch` directory, create a file named `.github/workflows/build.yml` with the following contents. Replace `<your-project-id>` with your Depot project ID:

```yaml
name: Build multi-architecture image

on:
  workflow_dispatch:
  push:
    branches:
      - main

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      id-token: write
    steps:
      - name: Check out the code
        uses: actions/checkout@v7

      - name: Install the Depot CLI
        uses: depot/setup-action@v1

      - name: Build and save the image
        uses: depot/build-push-action@v1
        with:
          project: <your-project-id>
          context: .
          platforms: linux/arm64,linux/amd64
          save: true
          save-tags: |
            latest
            ${{ github.sha }}
```

The `id-token: write` permission lets the workflow request the identity token that Depot checks. The build runs on Depot's builders, so the architecture of the GitHub runner doesn't affect how the `arm64` image is built.

## Run the workflow

Commit the files, and push them to the `main` branch. Replace `<your-github-name>` with your GitHub user or organization name:

```console
git init -b main
git add hello.c Dockerfile .github/workflows/build.yml
git commit -m "Build a multi-architecture image with Depot"
git remote add origin https://github.com/<your-github-name>/hello-arch.git
git push -u origin main
```

The push starts the workflow. Open the **Actions** tab in your repository, and select the latest run to follow the build log.

If the build step reports an authentication error, check that the user or organization name and the repository name in the trust relationship match your repository exactly.

## Check the image

When the workflow finishes, download the Arm version of the image that it built:

```console
depot pull --project $DEPOT_PROJECT_ID --platform linux/arm64 -t hello-arch:latest latest
```

On an Arm computer, run it:

```console
docker run --rm hello-arch:latest
```

The output is:

```output
Hello again from arm64
```

## Clean up

If you don't want to keep the example, delete the Depot project. The command permanently removes the project and its build data, and only organization admins can run it:

```console
depot projects delete --project-id $DEPOT_PROJECT_ID
```

Check the project ID in the prompt before you confirm.

## What you've accomplished

You've connected a GitHub repository to Depot and automated a build that produces one image for Arm and x86. To use the same approach in your own project, add the trust relationship for your repository, and point the workflow at your `Dockerfile`.
