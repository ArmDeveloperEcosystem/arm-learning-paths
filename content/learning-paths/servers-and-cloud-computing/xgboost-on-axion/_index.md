---
title: Train and deploy XGBoost models on Google Cloud C4A virtual machines

description: Set up XGBoost on Google Cloud C4A Axion Arm VMs running SUSE Linux to train machine learning models, tune model performance, benchmark large-scale datasets, and deploy trained models as REST APIs.

minutes_to_complete: 90

who_is_this_for: This is an introductory topic for DevOps engineers, ML engineers, data engineers, and software developers who want to train and deploy XGBoost machine learning models on SUSE Linux Enterprise Server (SLES) Arm64, optimize model performance, benchmark training workloads, and expose models through scalable inference APIs.

learning_objectives:
  - Install and configure XGBoost.
  - Train and evaluate machine learning models using XGBoost.
  - Tune model hyperparameters and benchmark large-scale datasets.
  - Deploy trained XGBoost models as REST APIs and validate inference workflows.

prerequisites:
  - A [Google Cloud Platform (GCP)](https://cloud.google.com/free) account with billing enabled
  - Basic familiarity with Python and machine learning concepts

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:34:43Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 346cdf49c8ddf85ea5b9b629b7ceb02ee077caa15a30874d13b44e4d88d96304
  summary_generated_at: '2026-12-07T22:34:43Z'
  summary_source_hash: 346cdf49c8ddf85ea5b9b629b7ceb02ee077caa15a30874d13b44e4d88d96304
  faq_generated_at: '2026-12-07T22:34:43Z'
  faq_source_hash: 346cdf49c8ddf85ea5b9b629b7ceb02ee077caa15a30874d13b44e4d88d96304
  summary: >-
    You'll train an XGBoost model on a Google Cloud C4A virtual machine and expose it through a Flask API. You'll create a
    firewall rule for port `8080`, provision a SUSE Linux VM, and install the Python dependencies.
    Then, you'll train and tune a model, run a benchmark, and start the inference service. You'll finally send a request
    to verify that the service returns a prediction.
  faqs:
  - question: Which C4A machine type should I create for the exercises?
    answer: >-
      Use `c4a-standard-4`. It provides four vCPUs
      and 16 GB of memory.
  - question: How do I know which port to open for the inference API?
    answer: >-
      Open TCP port `8080` in the firewall rule and apply its network tag to your virtual machine. The Flask inference
      API listens on port `8080`.
  - question: What should I check if the API isn't reachable from my browser?
    answer: >-
      Confirm that your firewall rule permits traffic to port `8080` from your allowed source address. Check
      that the Flask app is running on the virtual machine and listening on `0.0.0.0:8080`.
  - question: Do I need to activate a Python virtual environment before training or serving?
    answer: >-
      Yes. In a new SSH session, change to `~/xgboost-learning-path` and activate the `xgb-env` virtual
      environment before training or serving.
  - question: Which hyperparameters does the grid search compare?
    answer: >-
      The search compares `max_depth` values of 4, 6, and 8, `learning_rate` values of 0.01 and 0.1, and
      `n_estimators` values of 100 and 200. It evaluates all 12 combinations using three-fold cross-validation.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

##### Tags
skilllevels: Introductory
subjects: AI/ML
platforms:
  - Google Axion

armips:
  - Neoverse

tools_software_languages:
  - XGBoost
  - Python
  - scikit-learn
  - Flask

operatingsystems:
  - Linux

# ================================================================================
#       FIXED, DO NOT MODIFY
# ================================================================================

further_reading:
  - resource:
      title: XGBoost official documentation
      link: https://xgboost.readthedocs.io/en/stable/
      type: documentation

  - resource:
      title: XGBoost GitHub repository
      link: https://github.com/dmlc/xgboost
      type: documentation

  - resource:
      title: Scikit-learn documentation
      link: https://scikit-learn.org/stable/
      type: documentation

  - resource:
      title: Flask documentation
      link: https://flask.palletsprojects.com/
      type: documentation

weight: 1
layout: "learningpathall"
learning_path_main_page: yes
---
