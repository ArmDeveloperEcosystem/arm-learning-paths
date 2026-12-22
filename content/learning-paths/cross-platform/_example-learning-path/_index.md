---
title: Create a new Learning Path

description: Learn what type of content belongs in a Learning Path and how to format it.

minutes_to_complete: 60

who_is_this_for: This topic is for content creators and software developers who want to share Arm related information as a step-by-step guide called a Learning Path.

learning_objectives: 
    - Understand what type of content belongs in a Learning Path.
    - Set up the required tools for Learning Path creation.
    - Write and format your own Learning Path using markdown.
    - Contribute your Learning Path for publication.

prerequisites:
    - A [GitHub](https://github.com/) account

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-08T19:44:18Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 1a37a05424094d57d9639f903e0e3438d1df51cddf295836e059e6e1cb6f8e01
  summary_generated_at: '2026-12-08T19:44:18Z'
  summary_source_hash: 1a37a05424094d57d9639f903e0e3438d1df51cddf295836e059e6e1cb6f8e01
  faq_generated_at: '2026-12-08T19:44:18Z'
  faq_source_hash: 1a37a05424094d57d9639f903e0e3438d1df51cddf295836e059e6e1cb6f8e01
  summary: >-
    You'll learn how to create and contribute an Arm Learning Path, from choosing a topic to submitting a pull request.
    First, you'll learn how to fork the repository and set up your authoring tools. Then, you'll learn how to create pages from
    the Hugo template, complete the metadata, and format your content. You'll also learn how to preview your changes locally,
    check the site builds without errors, and submit your contribution for review.
  faqs:
  - question: How do I choose a category for my Learning Path?
    answer: >-
      Choose the category closest to the environment where your software runs. Use the Arm Learning Paths website
      category tags to help you decide, or ask on GitHub if your topic spans several environments.
  - question: Where do I define the Learning Path metadata?
    answer: >-
      Add your title, audience, objectives, and prerequisites to `_index.md`. You also specify
      completion time, authors, and tags there. Add each named author to `assets/contributors.csv`.
  - question: How do I preview my Learning Path before submitting it?
    answer: >-
      Run `hugo server` from the repository root, then open `http://localhost:1313` in your browser.
      Review the pages as you edit to check formatting and page structure.
  - question: What information should I exclude from my Learning Path?
    answer: >-
      Use only public information. Don't include confidential information, trade secrets, or unannounced products.
  - question: What should I check before opening a pull request?
    answer: >-
      Review your content with `hugo server`, then run `hugo` from the repository root.
      Fix any build errors before committing and pushing your changes and opening a pull request.
# END generated_summary_faq

author: Zach Lasiuk

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: 
armips:
    - All
operatingsystems:
tools_software_languages:
    - Hugo

further_reading:
    - resource:
        title: GitHub Project Repository
        link: https://github.com/ArmDeveloperEcosystem/arm-learning-paths
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---

