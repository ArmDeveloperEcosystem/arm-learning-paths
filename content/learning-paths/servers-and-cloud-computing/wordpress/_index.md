---
title: Deploy MySQL and WordPress on an always free tier Arm shape

minutes_to_complete: 30

prerequisites:
    - An OCI account
    - An Arm compute instance deployed on OCI with Oracle Linux

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:30:36Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: da6873c156d05f5e9b0a94620b7450941d982c3b7fef79543a5e41f2c764815d
  summary_generated_at: '2026-12-07T22:30:36Z'
  summary_source_hash: da6873c156d05f5e9b0a94620b7450941d982c3b7fef79543a5e41f2c764815d
  faq_generated_at: '2026-12-07T22:30:36Z'
  faq_source_hash: da6873c156d05f5e9b0a94620b7450941d982c3b7fef79543a5e41f2c764815d
  summary: >-
    You'll install WordPress and MySQL Community Server on an Arm-based Oracle Cloud Infrastructure instance.
    After preparing an Oracle Linux 9 virtual machine, you'll connect to it over SSH. You'll then install MySQL, Apache, and WordPress and configure the database and
    web server. You'll finish with a site ready for WordPress initial browser setup.
  faqs:
  - question: Which database details do I enter during WordPress setup?
    answer: >-
      Enter the database name, user name, and password that you created in MySQL. 
      Use `wordpress` for both names. Set the database host to `127.0.0.1`.
  - question: Which network settings allow browser access to the web server?
    answer: >-
      Allow TCP ports `80` and `443` in both the instance firewall and the subnet security list.
      Reload the firewall after adding its rules, then enter the public IP address of the instance in your browser.
  - question: Which MySQL edition should I use?
    answer: >-
      Install and use MySQL Community Server.
  - question: Can I use an existing Oracle Linux Arm instance instead of creating a new one?
    answer: >-
      Yes, if you already have an Arm-based Oracle Linux 9 instance with the required access.
  - question: How do I allow Apache to connect to MySQL with SELinux enabled?
    answer: >-
      Run `sudo setsebool -P httpd_can_network_connect_db 1` to allow Apache to make database
      connections. Use `-P` to keep this SELinux setting across restarts.
# END generated_summary_faq

author: Frédéric -lefred- Descamps

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

who_is_this_for: This is an introductory topic for developers who want to install WordPress on Oracle Cloud Infrastructure (OCI) using always free tier.

learning_objectives: 
    - Install MySQL and WordPress on an Arm server running in OCI

### Tags
skilllevels: Introductory
subjects: Databases
platforms:
  - Oracle Cloud Infrastructure (OCI) Ampere Compute

armips:
    - Neoverse

operatingsystems:
    - Linux

tools_software_languages:
    - MySQL
    - WordPress

further_reading:
    - resource:
        title: Learn Faster to Grow Faster
        link: https://wordpress.com/learn/
        type: website
    - resource:
        title: Deploy Wordpress on OCI with Terraform
        link: https://blogs.oracle.com/mysql/post/wordpress-with-mysql-on-oci-always-free
        type: blog

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
