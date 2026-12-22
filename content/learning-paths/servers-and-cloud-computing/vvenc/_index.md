---
title: Run the vvenc H.266 encoder on Arm servers

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:31:17Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 2b834f11e356db5c278bcdf480c47c8cceba768b7cfd3bf42e33b5eacb1ecab2
  summary_generated_at: '2026-12-07T22:31:17Z'
  summary_source_hash: 2b834f11e356db5c278bcdf480c47c8cceba768b7cfd3bf42e33b5eacb1ecab2
  faq_generated_at: '2026-12-07T22:31:17Z'
  faq_source_hash: 2b834f11e356db5c278bcdf480c47c8cceba768b7cfd3bf42e33b5eacb1ecab2
  summary: >-
    You'll build the VVenC H.266/VVC encoder from source on an Arm Linux server and measure a sample video
    encode. First, you'll install the build dependencies, configure Neon and Scalable Vector Extension support, and compile the encoder.
    Then, you'll download the 1080p sample video and encode 100 frames. You'll inspect the reported frame
    rate and bitrate to assess the run on your hardware.
  faqs:
  - question: How do I control CPU placement and thread count?
    answer: >-
      Use `numactl -C 0-3` to restrict the encoder to CPUs 0 through 3 and `--Threads 4` to
      set four encoding threads.
  - question: What kind of 1080p input file should I use for the test encode?
    answer: >-
      Use the downloaded 1080p `.y4m` sample. The encoder command references
      `Bosphorus_1920x1080_120fps_420_8bit_YUV.y4m` and encodes 100 frames.
  - question: What result should I expect after running the encoder?
    answer: >-
      Check that VVenC writes the bitstream file named by `--BitstreamFile` and reports frame rate
      and bitrate for the encode.
  - question: What should I check if my performance measurements look inconsistent?
    answer: >-
      Rerun the same encoder command with the same input, preset, thread count, and CPU placement.
      Compare the reported measurements under similar system load.
  - question: Can I follow the same steps on other cloud Arm instances?
    answer: >-
      You can adapt the procedure to an Arm Linux server with the required compiler and dependencies.
      Check the CPU features of your cloud instance before choosing Neon or Scalable Vector Extension build options.
# END generated_summary_faq

author: Willen Yang

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

minutes_to_complete: 20

who_is_this_for: This is an introductory topic for software developers who want to build and run the VVenC® (Fraunhofer Versatile Video Encoder) H.266 project on Arm servers and measure the performance. This Learning Path has been tested on an Alibaba Cloud ECS g8y (Arm Neoverse-N2) instance running Ubuntu 22.04 and an Arm AGI CPU system running Ubuntu 24.04.


learning_objectives:
- Build the VVenC® H.266 encoder project on an Arm-based server.
- Run vvenc on an Arm-based server to encode a real 1080p video file and measure the performance.

armips:
- Neoverse

prerequisites:
- An Arm Linux system or an [Arm-based instance](/learning-paths/servers-and-cloud-computing/csp/) from a cloud service provider 

operatingsystems:
    - Linux

skilllevels: Introductory
subjects: Libraries
platforms:
  - Arm AGI CPU
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute

tools_software_languages:
- vvenc

further_reading:
    - resource:
        title: vvenc Documentation
        link: https://github.com/fraunhoferhhi/vvenc/wiki/Usage
        type: documentation
    - resource:
        title: Delivering the best H.265 video experience on Arm Neoverse N2 Platform
        link: https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/h265-video-on-neoverse-n2
        type: blog
    - resource:
        title: Optimized Video Encoding with FFmpeg on AWS Graviton Processors
        link: https://aws.amazon.com/blogs/opensource/optimized-video-encoding-with-ffmpeg-on-aws-graviton-processors/
        type: blog
    - resource:
        title: OCI Ampere A1 Compute instances can significantly reduce video encoding costs versus modern CPUs
        link: https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/oracle-cloud-infrastructure-arm-based-a1
        type: blog

weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
