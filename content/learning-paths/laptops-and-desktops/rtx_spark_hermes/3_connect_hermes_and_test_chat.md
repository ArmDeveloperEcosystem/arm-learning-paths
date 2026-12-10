---
title: 'Connect Hermes to the local CPU model'
weight: 4
layout: learningpathall
---

## Connect Hermes to the local model API

Use Hermes's custom-provider interface to reuse the CPU inference API. This keeps model serving separate from the agent interface: llama.cpp loads the weights and generates tokens, while Hermes manages the conversation and available tools.

The health and metadata checks have already shown what the service provides. You will now translate those details into an application configuration. This is the point at which a standalone inference service becomes useful to a developer-facing application: Hermes can request responses through the API without managing the model weights itself.

## Step 1: Configure a custom endpoint

Open the settings gear, then select **Providers → Custom Endpoints**.

![Hermes Add Endpoint form with URL, API mode, model and context fields.#center](images/custom-endpoint-empty-form.png)

*Create a custom endpoint for the existing model server. Values shown in the empty form are placeholders, not the settings to use.*

The form describes both where the service lives and which model Hermes should request. The Name is a readable label for the interface, while the Default Model is the identifier understood by the server. Keeping those roles clear helps avoid replacing a valid server ID with a convenient label that the service does not recognize.

Enter:

| Field | Value |
| --- | --- |
| Name | RTX Nemotron CPU |
| Provider ID | rtx-nemotron-cpu |
| Endpoint URL | http://127.0.0.1:8090/v1 |
| API Mode | Chat Completions |
| Default Model | The exact ID returned by `/v1/models` |
| Context | 64000 |
| API Key | Leave empty for this server, which does not require authentication |
| Use for new chats | Selected |
| Discover models | Selected |

If discovery lists the model, select the verified Nemotron entry. Otherwise, use the complete ID printed by the PowerShell check. When editing an existing endpoint, replace an older model path in **Default Model** even if the endpoint URL and Context are correct. The observed UI could reach the new `8090` route while still displaying an older model path; reachability alone did not validate the saved model choice.

The URL ending in `/v1` is the API service prefix, not a path to your GGUF file. Chat Completions tells Hermes which request interface to use at that service. Together, the URL, API mode and model ID give the application the information it needs to address a model request correctly.

Click **Save**. When editing an existing endpoint, note that a blank API Key field can retain a previously stored key; check the field's instructions if reusing a configuration.

![Hermes custom endpoint active at 127.0.0.1 port 8090 with the C:\llama-cpu Nemotron model and context 64000.#center](images/hermes-nemotron-context-64000.png)

*The updated endpoint shows the model path returned by `/v1/models`. The Test message reports that the Chat Completions route is reachable and one model was found; the next step checks an actual model response.*

## Step 2: Check the selected endpoint

Confirm that the endpoint appears as **Active** and that its URL, model and Context match the running server. Active indicates the selected configuration; the text-response check below establishes whether it can complete a request.

This distinction matters because saving a form and generating a response exercise different parts of the application. A saved entry confirms your selection is available to Hermes. A completed response also exercises request formatting, the model identifier and the server's ability to process the application prompt.

The tested local provider requires at least **64000**, not **6400**. Changing a client field does not change the server's capacity. If these values differ, verify the server API again and correct the client field to match it.

## Step 3: Send a text request

Open **New session**. Inspect the composer model picker and select **RTX Nemotron CPU** with the intended Nemotron model. New-session defaults do not necessarily replace the model in an existing conversation.

The first prompt deliberately asks for a short, recognizable phrase and no tools. This gives you a clear result to look for before adding file access. If it fails, you can concentrate on the connection and model configuration without also having to interpret a tool's working directory or permissions.

Send:

```text
Reply with exactly: LOCAL_NEMOTRON_OK. Do not use any tools.
```

Keep the server running and wait for the response. Hermes adds its own prompt context, so a short visible message can still require substantial prompt processing on the first request.

## Step 4: Check the response

The tested configuration returned:

```text
LOCAL_NEMOTRON_OK
```

Confirm the response text and inspect the selected local model. A successful text reply checks the application-to-model connection; it does not yet establish file-tool use.

You have now crossed the main application boundary: a message entered in Hermes has been answered by the model service running on your computer. The next task keeps that same connection and adds local file operations, making it easier to understand which new behavior is being tested.

![Hermes displays LOCAL_NEMOTRON_OK in response to the text-only test.#center](images/hermes-local-nemotron-ok.png)

*The current chat returned the requested text. The composer shows a truncated Nemotron model entry; the endpoint settings and API checks above establish the full model path and context.*

## If the request fails

Expand the error details and use **Open logs** to locate the gateway error. Diagnose the specific error before retrying.

For this Hermes version, a context below the minimum produced:

```text
context window of 4,096 tokens, which is below the minimum 64,000 required by Hermes Agent
```

For this error, check that `/v1/models` reports 64000 and the saved Custom Endpoint Context is also 64000. Start a new session after correcting the configuration. Do not change the server if its context is already correct.

For another error, inspect its message rather than applying the context fix automatically. Keep API keys out of screenshots and copied error text.

## What you have learned

Hermes now has a selected local model service and a checked text response. With the connection established, you can move from asking for an answer to asking for a small piece of work: read documents, produce a file, and inspect what changed.
