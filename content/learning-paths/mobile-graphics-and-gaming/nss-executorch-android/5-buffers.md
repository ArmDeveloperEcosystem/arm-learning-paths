---
title: "Trace a frame through the shared Vulkan device"
weight: 6
layout: learningpathall
---

## Check what the GPU shares

Inspect the combined result you just pulled.

```bash
python3.12 - <<'PY'
import json
with open("first-combined/pipeline.json") as stream:
    report = json.load(stream)
for key in ("shared_device_verified", "boundary_host_copy_bytes_per_frame",
            "temporal_gpu_copy_bytes_per_frame", "allocation_stats"):
    print(key, report[key])
PY
```

Expect a verified device, zero CPU boundary bytes and 2,088,960 bytes copied on the GPU per frame. The allocation counts should show three application bindings and zero VGF-owned boundary allocations.

![Vulkan preprocessing writes one shared input. The VGF graph produces two outputs for reconstruction, which carries temporal history into the next frame.#center](frame.svg "NSS frame processing on one shared Vulkan device")

| Stage | Resource exchange |
|---|---|
| Depth scatter and preprocessing | Vulkan shaders prepare the INT8 input in a buffer the graph can read. |
| NSS inference | VGF reads the input and writes kernel prediction and temporal outputs. |
| Reconstruction | Vulkan shaders read the outputs, produce an HDR frame and update history for the next frame. |

The temporal output still needs a GPU buffer-to-image copy. Startup uploads and output readback also remain. Zero-copy here describes the CPU tensor boundary.

## Locate the upstream and local interfaces

Open `experiments/nss-async/frame_benchmark.cpp`. Find the registration, Method load and identity checks.

```bash
grep -nE 'kCreateOnly|lookup_only|register_external_io|load_method|prepared.context' experiments/nss-async/frame_benchmark.cpp
```

Upstream [ExecuTorch shared-device support](https://github.com/pytorch/executorch/pull/24795) lets the app ask VGF to create a compatible device under a name. The Method looks up that name and the app checks the resulting `VkDevice`. VGF creates the device. The application owns the three boundary allocations. The surrounding Vulkan shaders belong to the application, so the PTE needs only one VGF delegate.

The lab patch adds two independent capabilities.

- **Load-time binding** lets an application provider allocate buffers once VGF knows the tensor requirements. VGF checks the device, memory type, offset alignment and capacity, then keeps the owners alive. This avoids 9,530,880 bytes of duplicate boundary storage in this model.
- **Prepared execution** lets the application submit preprocessing, graph execution and reconstruction together. The queue lock protects submission. Completion waits happen outside that lock. Deferred mode moves the wait later, and the caller must still wait before reusing resources.

The upstream mapped host I/O option alone doesn't provide these shader-to-graph bindings. You can confirm which path ran from the allocation and copy fields above.

## Follow the resource lifetime in C++

Start in `frame_pipeline.cpp` to see when the application binds the tensors and waits for completion. Inspect `vulkan.h` for allocation, barriers and shader commands.

<details>
<summary><code>experiments/nss-async/frame_pipeline.cpp</code></summary>

```cpp
#include "pipeline.h"
#include "vulkan.h"
#include "logging.h"
#include "stb_image_write.h"
#include <chrono>
#include <cstdio>
#include <optional>
#include <thread>
#include "trace.h"

namespace nx_nss {
void record_delegate_call();
using Clock = std::chrono::steady_clock;
static double elapsed(Clock::time_point start) {
  return std::chrono::duration<double,std::milli>(Clock::now()-start).count();
}
Json run_pipeline(const std::filesystem::path& sequence,
                  const std::filesystem::path& shaders,
                  const std::filesystem::path& output,
                  bool benchmark, const std::string& backend, bool optimized, bool gpu_timestamps, const executorch::backends::vgf::NssBoundaryLease* boundary) {
  const double duration=std::getenv("NX_SUSTAIN_SECONDS") ? std::stod(std::getenv("NX_SUSTAIN_SECONDS")) : 0;
  const double fps=std::getenv("NX_SUSTAIN_FPS") ? std::stod(std::getenv("NX_SUSTAIN_FPS")) : 0;
  require(duration>=0 && duration<=300 && fps>=0 && fps<=120,"Invalid sustained configuration");
  Trace trace;
  require(!boundary || optimized, "Shared boundary requires optimized submissions");
  const char* stream_env=std::getenv("NX_VGF_COMMAND_STREAM");
  const bool command_stream=stream_env && std::strcmp(stream_env,"1")==0;
  require(!gpu_timestamps || command_stream,
          "Whole-frame GPU diagnostics require combined or deferred mode");
  const auto enabled=[](const char* key){const char* value=std::getenv(key);return value && std::strcmp(value,"1")==0;};
  const bool resident_inputs=enabled("NX_NSS_RESIDENT_INPUTS");
  const bool temporal_alias=enabled("NX_NSS_TEMPORAL_ALIAS");
  const bool defer_report=enabled("NX_NSS_DEFER_REPORT");
  const bool stage_queries=enabled("NX_SUSTAIN_STAGE_QUERIES");
  require(!stage_queries || gpu_timestamps,"Stage diagnostics require GPU queries");
  require(!temporal_alias || command_stream,"Temporal alias requires command stream");
  require(!command_stream || boundary, "Command stream requires shared boundaries");
#ifndef NX_NSS_COMMAND_STREAM
  require(!command_stream, "Command stream is not built into this runtime");
#endif
  const auto sequence_bytes=read(sequence);
  const auto config=Json::parse(sequence_bytes);
  require(config.at("schema_version")==1 && config.at("profile")=="nss_v1_0_1_high_960x540",
          "Unsupported NSS sequence profile");
  const auto& frames=config.at("frames");
  require(frames.is_array() && !frames.empty() && frames.size()<=256, "Sequence requires 1..256 frames");
  require(!resident_inputs || frames.size()<=100,"Resident capture is limited to 100 frames (593 MiB input pixels)");
  require(frames[0].value("reset",false) || frames[0].contains("history_seed"),
          "First frame requires explicit reset or captured history seed");
  require(!std::filesystem::exists(output), "Use a new output directory");
  // Validate the entire sequence before allocating GPU resources or executing ET.
  for (const auto& frame:frames) load_frame(sequence.parent_path(),frame);
  std::filesystem::create_directories(output);
  Json report={{"status","initializing"},{"schema_version",1},{"runtime_program","ExecuTorch executor_runner"},
    {"io_mode",optimized ? "borrowed_host_batched" : "legacy_copy"},
    {"gpu_zero_copy",false},{"gpu_timestamps",gpu_timestamps},
    {"gpu_timing_scope","Optional whole GPU frame timestamps span pre-processing, VGF and post-processing in one submission. Diagnostic runs are separate from headline wall timings; no graph-only interval is reported."},
    {"stage_timing_scope",optimized ? "Uploads measure host staging/command recording; their GPU execution and wait are included in pre/postprocessing. Compare processing totals across modes." : "Uploads and pre/postprocessing each include their own GPU completion wait."},
    {"neural_execution","ExecuTorch Method::execute -> PTE " + backend},
    {"backend",backend},
    {"processing","Android Vulkan depth scatter, fragment preprocessing and temporal reconstruction"},
    {"history","GPU ping-pong images; explicit reset zeros motion, colour and recurrent state"},
    {"buffer_interop","Host transfer boundary; independent Vulkan device and ExecuTorch/VGF device"},
    {"core_transfer_bytes_per_frame",INPUT_BYTES+KPN_BYTES+TEMPORAL_BYTES},
    {"method_interface_bytes_per_frame",(INPUT_BYTES+KPN_BYTES+TEMPORAL_BYTES)*(backend=="VgfBackend"?1:4)},
    {"benchmark",benchmark},{"event_tracer",!benchmark},{"per_call_logging",!benchmark},
    {"timing_scope","Complete processing wall time including frame setup, recording, execution and successful completion. Loading, saving and pacing sleeps excluded. GPU timestamp and system-trace diagnostics are opt-in and reported separately."},
    {"quantization_scope",backend=="VgfBackend" ? "Fixed-shape INT8 VGF; physical NHWC storage. Model origin and encoding are specified in the model manifest." : "Float NCHW PTE interface; checkpoint and neural arithmetic are specified in the model manifest. Android converts to/from the shared INT8 shader boundary."},
    {"shader_quantization_scope","Preprocess input scale corrected to 0.003912401385605335 using checkpoint metadata and exact VGF bias evidence; other published shader arithmetic preserved."},
    {"quality_validated",false},{"nx_counter_verified",false},{"frames",Json::array()}};
  const auto save_report=[&] {
    const auto serialized=report.dump(2)+"\n";
    write(output/"pipeline.json",serialized.data(),serialized.size());
  };
  save_report();
  try {
    auto gpu_owner = std::make_shared<Gpu>();
    auto& gpu = *gpu_owner;
    require(boundary && boundary->execution, "Prepared boundary required");
    gpu.execution = boundary->execution;
    gpu.boundary_owners = boundary->buffers;
    gpu.optimized_coherency=optimized; gpu.gpu_timestamps=gpu_timestamps;gpu.whole_frame_queries=!stage_queries;
    report["stage_gpu_diagnostics"]=stage_queries;
    if(stage_queries)report["gpu_timing_scope"]="Diagnostic serialized stage intervals. vgf_and_boundary spans the producer tail through the consumer head, including VGF and boundary synchronization; it is not an isolated neural-engine timer. Extra barriers perturb scheduling. Excluded from headline timings.";
    const bool deferred = enabled("NX_NSS_DEFER_COMPLETION");
    auto init_start=Clock::now(); gpu.init();
    const auto context_init_ms=elapsed(init_start);
    report["context_sharing"] = {{"active", gpu.shared_context_active},
        {"resource_sharing", bool(boundary)}, {"host_copies_retained", !boundary}};
    report["boundary_zero_cpu_copy"] = bool(boundary);
    report["boundary_host_copy_bytes_per_frame"] = boundary ? 0 : INPUT_BYTES + 2*(KPN_BYTES+TEMPORAL_BYTES);
    report["temporal_gpu_copy_bytes_per_frame"] = temporal_alias ? 0 : TEMPORAL_BYTES;
    report["temporal_image_alias"] = temporal_alias;
    report["resident_inputs"] = resident_inputs;
    report["per_frame_report_write"] = !defer_report;
    report["input_upload_bytes_per_frame"] = resident_inputs ? 0 : size_t(W)*H*12;
    report["command_stream"] = command_stream;
    report["prepared_async_api"] = true;
    report["completion_deferred"] = deferred;
    report["neural_execution"]="Owned prepared ExecuTorch VGF execution; normal Method stepping bypassed after direct-static eligibility validation";
    report["prepared_execution_scope"] = command_stream ?
        "Prepared enqueue plus completion wait covers pre + VGF + post; one queue submission." :
        "Prepared graph enqueue plus completion wait; app pre/post complete separately.";
    if (boundary) {
      report["io_mode"] = "delegate_owned_shared_boundary";
      report["core_transfer_bytes_per_frame"] = 0;
      report["buffer_interop"] = "Delegate-owned linear tensor/buffer aliases; external ET input/outputs. Temporal GPU buffer-to-image copy retained; all three submissions wait.";
    }
    if (command_stream) {
      report["buffer_interop"]="Shared delegate buffers; one submission of pre/VGF/post command buffers and one VGF fence wait. Temporal GPU copy retained.";
      report["stage_timing_scope"]="Pre/post intervals are CPU recording time. ET method includes the entire GPU frame submission and completion. Compare processing and graph GPU intervals, not ET method across modes.";
    }
    report["gpu"]={{"name",gpu.properties.deviceName},{"vendor_id",gpu.properties.vendorID},
                   {"device_id",gpu.properties.deviceID},{"driver_version",gpu.properties.driverVersion},
                   {"api_version",gpu.properties.apiVersion},{"queue_family",gpu.family},
                   {"timestamp_valid_bits",gpu.timestamp_valid_bits},
                   {"timestamp_period_ns",std::isfinite(gpu.properties.limits.timestampPeriod) ? Json(gpu.properties.limits.timestampPeriod) : Json(nullptr)}};
    auto& colour=gpu.image(W,H,VK_FORMAT_B10G11R11_UFLOAT_PACK32,4);
    auto& depth=gpu.image(W,H,VK_FORMAT_R32_SFLOAT,4);
    auto& motion=gpu.image(W,H,VK_FORMAT_R16G16_SFLOAT,4);
    auto& scattered=gpu.image(W/2,H/2,VK_FORMAT_R32_UINT,4,VK_IMAGE_USAGE_STORAGE_BIT);
    auto& offset=gpu.image(W,P,VK_FORMAT_R8_UNORM,1,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT);
    std::array<Image*,2> history, derivative, temporal;
    for (int i=0;i<2;++i) {
      history[i]=&gpu.image(OW,OH,VK_FORMAT_B10G11R11_UFLOAT_PACK32,4,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT);
      derivative[i]=&gpu.image(W,P,VK_FORMAT_R8G8B8A8_SNORM,4,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT);
      if(!temporal_alias)temporal[i]=&gpu.image(W,P,VK_FORMAT_R8G8B8A8_SNORM,4);
    }
    Buffer* shared_input = nullptr;
    Buffer* shared_kpn = nullptr;
    Buffer* shared_temporal = nullptr;
#ifdef NX_NSS_BOUNDARY_SHARING
    if (boundary) {
      shared_input = &gpu.borrow(boundary->buffers[0], boundary->device);
      shared_kpn = &gpu.borrow(boundary->buffers[1], boundary->device);
      shared_temporal = &gpu.borrow(boundary->buffers[2], boundary->device, temporal_alias);
      require(shared_input->size == INPUT_BYTES && shared_kpn->size == KPN_BYTES &&
              shared_temporal->size == TEMPORAL_BYTES, "NSS boundary size mismatch");
    }
#else
    require(!boundary, "Boundary sharing is not built into this runtime");
#endif
    auto& input=shared_input ? *shared_input : gpu.buffer(INPUT_BYTES,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,optimized);
    report["input_memory"]={{"type_index",input.memory_type_index},
      {"properties",input.memory_properties},{"cached_requested",optimized},
      {"host_cached",bool(input.memory_properties & VK_MEMORY_PROPERTY_HOST_CACHED_BIT)},
      {"host_coherent",bool(input.memory_properties & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)}};
    auto& kpn=shared_kpn ? *shared_kpn : gpu.buffer(KPN_BYTES,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT);
    if(temporal_alias) {
      require(shared_temporal,"Temporal alias needs the VGF boundary allocation");
      temporal[0]=temporal[1]=&gpu.linear_temporal_alias(*shared_temporal);
      report["buffer_interop"]="Delegate-owned linear tensor/buffer/image aliases; one synchronous frame submit. No CPU boundary copies or temporal GPU image copy.";
      report["temporal_alias_layout"]={{"format","R8G8B8A8_SNORM"},{"tiling","linear"},{"image_layout","GENERAL"},
        {"row_pitch_bytes",W*4},{"allocation_bytes",shared_temporal->allocation_bytes},{"memory_type",shared_temporal->memory_type_index}};
    }
    const auto linear=gpu.sampler(VK_FILTER_LINEAR,VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
    const auto nearest=gpu.sampler(VK_FILTER_NEAREST,VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
    const auto transparent=gpu.sampler(VK_FILTER_LINEAR,VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER);
    const std::array<float,4> temporal_border{-1,-1,-1,-1}, derivative_border{-1,0,0,-1};
    const auto feedback_sampler=gpu.sampler(VK_FILTER_LINEAR,VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER,&temporal_border);
    const auto derivative_sampler=gpu.sampler(VK_FILTER_LINEAR,VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_BORDER,&derivative_border);
    const auto sampled=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;
    auto& clear=gpu.pass({{0,0,VK_DESCRIPTOR_TYPE_STORAGE_IMAGE}},VK_SHADER_STAGE_COMPUTE_BIT,40);
    gpu.compute(clear,gpu.shader(shaders/"0_depth_scatter_init.comp.spv")); gpu.bind_image(clear,0,0,scattered);
    auto& scatter=gpu.pass({{0,0,sampled},{0,1,sampled},{1,0,VK_DESCRIPTOR_TYPE_STORAGE_IMAGE}},VK_SHADER_STAGE_COMPUTE_BIT,40);
    gpu.compute(scatter,gpu.shader(shaders/"0_depth_scatter.comp.spv"));
    gpu.bind_image(scatter,0,0,motion,nearest); gpu.bind_image(scatter,0,1,depth,nearest); gpu.bind_image(scatter,1,0,scattered);
    auto& pre=gpu.pass({{0,0,sampled},{0,1,sampled},{0,2,sampled},{0,3,sampled},{0,4,sampled},{0,5,sampled},
                      {0,6,sampled},{1,0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER}},VK_SHADER_STAGE_FRAGMENT_BIT,144);
    const auto vert=gpu.shader(shaders/"fullscreen_triangle.vert.spv");
    gpu.graphics(pre,vert,gpu.shader(shaders/"1_pre_process.frag.spv"),W,P,{VK_FORMAT_R8G8B8A8_SNORM,VK_FORMAT_R8_UNORM});
    gpu.bind_image(pre,0,0,colour,linear); gpu.bind_image(pre,0,1,depth,nearest); gpu.bind_image(pre,0,2,motion,nearest);
    gpu.bind_image(pre,0,5,scattered,nearest); gpu.bind_buffer(pre,1,0,input);
    auto& post=gpu.pass({{0,0,sampled},{0,1,sampled},{0,2,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER},
                        {0,3,sampled},{0,4,sampled},{0,5,sampled}},VK_SHADER_STAGE_FRAGMENT_BIT,120);
    gpu.graphics(post,vert,gpu.shader(shaders/"3_post_process.frag.spv"),OW,OH,{VK_FORMAT_B10G11R11_UFLOAT_PACK32});
    gpu.bind_image(post,0,0,colour,linear); gpu.bind_buffer(post,0,2,kpn);
    gpu.bind_image(post,0,4,motion,nearest); gpu.bind_image(post,0,5,offset,nearest);
    std::array<VkFramebuffer,2> pre_target, post_target;
    for (int i=0;i<2;++i) {
      pre_target[i]=gpu.framebuffer(pre,{derivative[i]->view,offset.view});
      post_target[i]=gpu.framebuffer(post,{history[i]->view});
    }
    struct ResidentFrame {Frame frame;Image* colour;Image* depth;Image* motion;};
    std::vector<ResidentFrame> resident;
    const auto residency_start=Clock::now();
    if(resident_inputs) {
      for(const auto& item:frames) {
        auto f=load_frame(sequence.parent_path(),item);
        require(!f.seed,"Resident recurrent replay forbids captured intermediate history seeds");
        if(f.reset)std::fill(f.motion.begin(),f.motion.end(),0);
        auto* c=&gpu.image(W,H,VK_FORMAT_B10G11R11_UFLOAT_PACK32,4);
        auto* d=&gpu.image(W,H,VK_FORMAT_R32_SFLOAT,4);
        auto* m=&gpu.image(W,H,VK_FORMAT_R16G16_SFLOAT,4);
        gpu.begin();gpu.record_upload(*c,f.colour.data(),f.colour.size());gpu.record_upload(*d,f.depth.data(),f.depth.size());
        gpu.record_upload(*m,f.motion.data(),f.motion.size());gpu.submit();
        gpu.release_staging(*c);gpu.release_staging(*d);gpu.release_staging(*m);
        if(!f.save)Bytes().swap(f.colour);
        Bytes().swap(f.depth);Bytes().swap(f.motion);
        resident.push_back({std::move(f),c,d,m});
      }
    }
    report["resident_input_setup_ms"]=elapsed(residency_start);
    report["resident_input_pixel_bytes"]=resident_inputs ? frames.size()*size_t(W)*H*12 : 0;
    report["resident_scope"]="Captured inputs uploaded once before replay, transient upload buffers released. Renderer work is not simulated; temporal recurrence and ET execution remain real.";
    report["initialization_ms"]=elapsed(init_start);
    report["startup_ms"]={{"app_vulkan_context",context_init_ms},
      {"app_resources_shaders_pipelines",report["initialization_ms"].get<double>()-context_init_ms}};
    if (command_stream) gpu.enable_command_stream();
    int previous=0;
    HistoryState state;
    require(duration==0 || (resident_inputs && command_stream),"Sustained mode requires resident fused pipeline");
    report["sustained_seconds_requested"]=duration;report["target_fps"]=fps;
    report["replay_scope"]="Captured scene cycles; explicit history reset at each cycle, no intervening uploads or readbacks; source rendering not simulated";
    const auto loop_start=Clock::now();auto next_due=loop_start;
    size_t iteration=0;
    for(; iteration<frames.size() || (duration>0 && (iteration%frames.size()!=0 || elapsed(loop_start)<duration*1000));++iteration) {
      const size_t index=iteration%frames.size();
      if(fps>0 && iteration)std::this_thread::sleep_until(next_due);
      const auto wake=Clock::now();
      const double late_ms=std::max(0.0,std::chrono::duration<double,std::milli>(wake-next_due).count());
      if(fps>0) next_due=std::max(next_due+std::chrono::duration_cast<Clock::duration>(std::chrono::duration<double>(1.0/fps)),wake);

      const auto frame_start=Clock::now();
      auto frame=resident_inputs ? resident[index].frame : load_frame(sequence.parent_path(),frames[index]);
      const auto load_ms=elapsed(frame_start); const auto processing_start=Clock::now();
      const uint64_t frame_boot_start=boot_ns();trace.begin("NSS_FRAME");
      const auto setup_start=Clock::now();
      const auto submits_before=gpu.submission_count;
      gpu.gpu_intervals=Json::array();
      state.prepare(frame);
      gpu.sample_frame=true;
      if (optimized) {gpu.begin();gpu.frame_timestamp(false);}
      const auto upload=[&](Image& image,const Bytes& bytes) {
        if (optimized) gpu.record_upload(image,bytes.data(),bytes.size());
        else gpu.upload(image,bytes);
      };
      const auto clear_image=[&](Image& image,std::array<float,4> value) {
        if (optimized) gpu.record_clear(image,value); else gpu.clear(image,value);
      };
      if(frame.reset) {
        clear_image(*history[previous],{0,0,0,0});
        clear_image(*temporal[previous],temporal_border); clear_image(*derivative[previous],derivative_border);
      } else if(frame.seed) {
        upload(*history[previous],frame.seed_colour);
        upload(*temporal[previous],frame.seed_temporal); upload(*derivative[previous],frame.seed_derivative);
      }
      if(resident_inputs) {
        auto& r=resident[index];
        gpu.bind_image(scatter,0,0,*r.motion,nearest);gpu.bind_image(scatter,0,1,*r.depth,nearest);
        gpu.bind_image(pre,0,0,*r.colour,linear);gpu.bind_image(pre,0,1,*r.depth,nearest);gpu.bind_image(pre,0,2,*r.motion,nearest);
        gpu.bind_image(post,0,0,*r.colour,linear);gpu.bind_image(post,0,4,*r.motion,nearest);
      } else {upload(colour,frame.colour); upload(depth,frame.depth); upload(motion,frame.motion);}
      const int next=1-previous;
      gpu.bind_image(pre,0,3,*history[previous],linear);
      gpu.bind_image(pre,0,4,*temporal[previous],feedback_sampler);
      gpu.bind_image(pre,0,6,*derivative[previous],derivative_sampler);
      const auto upload_ms=elapsed(setup_start); const auto pre_start=Clock::now();
      if (!optimized) gpu.begin();
      gpu.begin_interval("depth_scatter");
      gpu.dispatch(clear,frame.scatter_push); gpu.dispatch(scatter,frame.scatter_push);
      gpu.end_interval(); gpu.begin_interval("preprocess");
      gpu.dispatch(pre,frame.pre_push,pre_target[next]); gpu.end_interval();
      if (boundary && !frame.save) gpu.barrier(); else gpu.host_read();
      if (!command_stream) gpu.submit();
      const auto pre_ms=elapsed(pre_start); const auto input_start=Clock::now();
      if (!boundary) gpu.invalidate(input);
      const auto* ptr=static_cast<const uint8_t*>(input.mapped);
      Bytes copied_input;
      if (!optimized) copied_input.assign(ptr,ptr+INPUT_BYTES);
      ByteView core_input{optimized ? ptr : copied_input.data(), INPUT_BYTES};
      const auto input_readback_ms=elapsed(input_start);
      double output_upload_ms=0, post_ms=0;
#ifdef NX_NSS_COMMAND_STREAM
      executorch::backends::vgf::VgfPreparedSubmit request;
      request.expected_device=gpu.device; request.expected_queue_family_index=gpu.family; request.resources=gpu_owner;
      if (command_stream) {
        const auto output_start=Clock::now();
        gpu.begin_consumer();
        gpu.begin_interval("temporal_copy");
        if(!temporal_alias)gpu.record_from_buffer(*temporal[next],*shared_temporal);
        gpu.end_interval();
        gpu.bind_image(post,0,1,*history[previous],linear);
        gpu.bind_image(post,0,3,*temporal[next],transparent);
        output_upload_ms=elapsed(output_start);
        const auto post_start=Clock::now();
        gpu.begin_interval("postprocess");
        gpu.dispatch(post,frame.post_push,post_target[next]); gpu.end_interval();
        if (frame.save) gpu.host_read();
        gpu.frame_timestamp(true);
        gpu.finish_consumer();
        post_ms=elapsed(post_start);
        request.producer=gpu.stream_pre; request.consumer=gpu.stream_post;
      }
#endif
      const auto core_start=Clock::now();
      const auto calls_before=delegate_calls();
      trace.begin("NSS_ET_CALL");
      auto queued=boundary->execution->enqueue(request);
      require(queued.ok(), "Prepared frame enqueue failed");
      auto token=std::move(queued.get());
      const auto enqueue_ms=elapsed(core_start);
      const auto initial_status=token.poll();
      require(initial_status==VK_SUCCESS || initial_status==VK_NOT_READY, "Prepared completion query failed");
      const auto completion_start=Clock::now();
      if (!deferred) NSS_VK(token.wait(UINT64_MAX));
      // Independent CPU bookkeeping is allowed here. No boundary access or
      // descriptor/resource mutation until completion is observed below.
      CoreResult core;
      core.kpn={static_cast<const uint8_t*>(boundary->buffers[1].mapped),KPN_BYTES};
      core.temporal={static_cast<const uint8_t*>(boundary->buffers[2].mapped),TEMPORAL_BYTES};
      if (deferred) NSS_VK(token.wait(UINT64_MAX));
      const auto completion_wait_ms=elapsed(completion_start);
      trace.end();
      core.method_ms=elapsed(core_start);
      token.reset();
      record_delegate_call();
      const auto core_kpn=core.kpn, core_temporal=core.temporal;
      require(delegate_calls()==calls_before+(backend=="VgfBackend"?1:0),"Unexpected VGF delegate execution count");
      require(core_kpn.size()==KPN_BYTES && core_temporal.size()==TEMPORAL_BYTES,"Neural callback violated NSS output contract");
      require(core_kpn.data() && core_temporal.data(),"Neural callback returned null storage");
      const auto et_ms=elapsed(core_start); const auto output_start=Clock::now();
#ifdef NX_NSS_COMMAND_STREAM
      if (command_stream) {
        gpu.complete_command_stream(core.method_ms);
        gpu.sample_frame=false;
      }
#endif
      if (boundary) {
        require(core_input.data() == input.mapped && core_kpn.data() == kpn.mapped &&
                core_temporal.data() == shared_temporal->mapped, "ET did not retain the borrowed boundary pointers");
        if (!command_stream) { gpu.begin(); gpu.record_from_buffer(*temporal[next], *shared_temporal); }
      } else {
        std::memcpy(kpn.mapped,core_kpn.data(),KPN_BYTES); gpu.flush(kpn);
        if (optimized) {
          gpu.begin(); gpu.record_upload(*temporal[next],core_temporal.data(),core_temporal.size());
        } else gpu.upload(*temporal[next],core_temporal.data(),core_temporal.size());
      }
      if (!command_stream) {
        gpu.bind_image(post,0,1,*history[previous],linear);
        gpu.bind_image(post,0,3,*temporal[next],transparent);
        output_upload_ms=elapsed(output_start); const auto post_start=Clock::now();
        if (!optimized) gpu.begin();
        gpu.begin_interval("postprocess");
        gpu.dispatch(post,frame.post_push,post_target[next]); gpu.end_interval(); gpu.submit();
        post_ms=elapsed(post_start);
      }
      previous=next;
      state.commit(frame);
      const auto processing_ms=elapsed(processing_start);const uint64_t frame_boot_end=boot_ns();trace.end(); const auto save_start=Clock::now();
      Json row={{"frame",index},{"iteration",iteration},{"cycle",iteration/frames.size()},
        {"loop_elapsed_ms",elapsed(loop_start)},{"frame_boot_start_ns",frame_boot_start},{"frame_boot_end_ns",frame_boot_end},{"pacing_lateness_ms",late_ms},{"reset",frame.reset},{"captured_history_seed",frame.seed},
        {"load_ms",load_ms},{"upload_and_history_ms",upload_ms},{"preprocess_ms",pre_ms},
        {"input_readback_ms",input_readback_ms},{"executorch_call_ms",et_ms},{"prepared_completion_ms",core.method_ms},
        {"application_submissions",gpu.submission_count-submits_before},
        {"application_waits",gpu.submission_count-submits_before},
        {"delegate_submissions",backend=="VgfBackend" ? 1 : 0},
        {"delegate_waits",backend=="VgfBackend" ? 1 : 0},
        {"frame_submission_count",gpu.submission_count-submits_before+(backend=="VgfBackend" ? 1 : 0)},
        {"frame_wait_count",gpu.submission_count-submits_before+(backend=="VgfBackend" ? 1 : 0)},
        {"adapter_payload_copy_bytes",backend=="VgfBackend" ? Json(optimized ? 0 : INPUT_BYTES+KPN_BYTES+TEMPORAL_BYTES) : Json(nullptr)},
        {"input_readback_copy_bytes",optimized ? 0 : INPUT_BYTES},
        {"output_upload_ms",output_upload_ms},{"postprocess_ms",post_ms},{"processing_ms",processing_ms}};
      row["enqueue_ms"]=enqueue_ms;
      row["completion_wait_ms"]=completion_wait_ms;
      row["completion_deferred"]=deferred;
      row["ready_at_enqueue"]=initial_status==VK_SUCCESS;
      if (gpu_timestamps) row["gpu_intervals"]=gpu.gpu_intervals;
      if(duration==0 && (frame.save || frame.save_linear)) {
        char prefix[32]; std::snprintf(prefix,sizeof(prefix),"frame-%03zu",index);
        const auto packed=gpu.download(*history[previous]);
        write(output/(std::string(prefix)+"-linear-r11g11b10.bin"),packed.data(),packed.size());
        if(frame.save) {
        const auto rgb=display_rgb(packed,load<float>(frame.pre_push,128));
        auto output_png=output/(std::string(prefix)+"-nss.png");
        require(stbi_write_png(output_png.c_str(),OW,OH,3,rgb.data(),OW*3),"Failed to write NSS PNG");
        const auto original=display_rgb(frame.colour,load<float>(frame.pre_push,128));
        auto input_png=output/(std::string(prefix)+"-input.png");
        require(stbi_write_png(input_png.c_str(),W,H,3,original.data(),W*3),"Failed to write input PNG");
        if (boundary) {
          // Inspection only, after processing and GPU completion. Steady-state
          // frames never read the boundary on the CPU or invalidate its caches.
          gpu.invalidate(input); gpu.invalidate(kpn); gpu.invalidate(*shared_temporal);
        }
        // Raw scene-linear packed output preserves values for later numerical
        // qualification. Never evaluate model fidelity on tone-mapped PNG alone.
        write(output/(std::string(prefix)+"-input.i8"),core_input.data(),core_input.size());
        write(output/(std::string(prefix)+"-kpn.i8"),core_kpn.data(),core_kpn.size());
        write(output/(std::string(prefix)+"-temporal.i8"),core_temporal.data(),core_temporal.size());
        row["output_png"]=output_png.filename().string(); row["input_png"]=input_png.filename().string();
        }
      }
      row["save_ms"]=elapsed(save_start); row["total_frame_ms"]=elapsed(frame_start);
      report["frames"].push_back(row); report["status"]="running";
      if (!defer_report) save_report();
      if (!benchmark) std::fprintf(stderr,"NSS frame %zu: pre %.3f, ET %.3f, post %.3f, processing %.3f ms\n",index,pre_ms,et_ms,post_ms,processing_ms);
    }
    report["loop_elapsed_ms"]=elapsed(loop_start);
    if(duration>0) {
      const auto packed=gpu.download(*history[previous]);
      char name[64];std::snprintf(name,sizeof(name),"frame-%03zu-linear-r11g11b10.bin",frames.size()-1);
      write(output/name,packed.data(),packed.size());
    }
    report["vgf_delegate_calls"]=delegate_calls();
    report["prepared_execution_calls"]=iteration;
    report["status"]="executed_quality_unvalidated"; save_report(); return report;
  } catch(const std::exception& e) {
    report["status"]="failed"; report["error"]=e.what(); save_report(); throw;
  }
}
} // namespace nx_nss
```

</details>

<details>
<summary><code>experiments/nss-async/gpu_boundary.h</code></summary>

```cpp
#pragma once
#include <array>
#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
namespace executorch::backends::vgf {
// Application adapter for the retained NSS shader harness, not a backend API.
using NssBoundaryBuffer = VgfGpuBufferView;
struct NssBoundaryLease {
  VgfPreparedExecution *execution = nullptr;
  VkDevice device = VK_NULL_HANDLE;
  std::array<VgfGpuBufferView, 3> buffers;
};
} // namespace executorch::backends::vgf
```

</details>

<details>
<summary><code>experiments/nss-async/pipeline.h</code></summary>

```cpp
#pragma once
#include "contracts.h"
#include <functional>
namespace executorch::backends::vgf {
struct NssBoundaryLease;
}
namespace nx_nss {
struct ByteView {
  const uint8_t *pointer = nullptr;
  size_t length = 0;
  const uint8_t *data() const { return pointer; }
  size_t size() const { return length; }
};
struct CoreResult {
  CoreResult() = default;
  CoreResult(CoreResult &&) = default;
  CoreResult &operator=(CoreResult &&) = default;
  CoreResult(const CoreResult &) = delete;
  CoreResult &operator=(const CoreResult &) = delete;
  // Borrowed outputs remain valid until the next Method execution. Owned
  // storage is used by the legacy path and float-interface controls.
  ByteView kpn, temporal;
  Bytes owned_kpn, owned_temporal;
  double method_ms = 0;
};
using ExecuteCore = std::function<CoreResult(ByteView)>;
// NSS shaders submit through the prepared ExecuTorch API; graph dispatch
// and resource lifetime remain owned by the VGF backend.
Json run_pipeline(
    const std::filesystem::path &sequence, const std::filesystem::path &shaders,
    const std::filesystem::path &output, bool benchmark = false,
    const std::string &backend = "VgfBackend", bool optimized = false,
    bool gpu_timestamps = false,
    const executorch::backends::vgf::NssBoundaryLease *boundary = nullptr);
} // namespace nx_nss
```

</details>

<details>
<summary><code>experiments/nss-async/trace.h</code></summary>

```cpp
#pragma once
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
namespace nx_nss {
inline uint64_t boot_ns() { timespec t{}; clock_gettime(CLOCK_BOOTTIME,&t); return uint64_t(t.tv_sec)*1000000000ull+t.tv_nsec; }
class Trace {
 int fd=-1;
 public:
 Trace() { if(std::getenv("NX_SUSTAIN_TRACE")) {fd=open("/sys/kernel/tracing/trace_marker",O_WRONLY|O_CLOEXEC);if(fd<0)throw std::runtime_error("Cannot open trace_marker");} }
 void begin(const char* label) {if(fd>=0){char b[160];int n=snprintf(b,sizeof(b),"B|%d|%s",getpid(),label);if(::write(fd,b,n)!=n)throw std::runtime_error("Trace write failed");}}
 void end() {if(fd>=0 && ::write(fd,"E",1)!=1)throw std::runtime_error("Trace end failed");}
 ~Trace(){if(fd>=0)close(fd);}
};
}
```

</details>

<details>
<summary><code>experiments/nss-async/vulkan.h</code></summary>

```cpp
#pragma once
// Independent dispatch tables: do not overwrite the VGF backend's Volk globals.
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>
#include <dlfcn.h>
#include <memory>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#ifdef NX_NSS_CONTEXT_SHARING
#include "gpu_boundary.h"
#endif
#include "contracts.h"
#include "gpu_timing.h"
#ifdef NX_NSS_BOUNDARY_SHARING
#include "gpu_boundary.h"
#endif

namespace nx_nss {
#define NSS_INSTANCE_FUNCTIONS(X) \
  X(DestroyInstance) X(EnumeratePhysicalDevices) X(GetPhysicalDeviceProperties) \
  X(GetPhysicalDeviceFeatures2) X(GetPhysicalDeviceMemoryProperties) \
  X(GetPhysicalDeviceQueueFamilyProperties) X(GetPhysicalDeviceFormatProperties) \
  X(EnumerateDeviceExtensionProperties) X(CreateDevice) X(GetDeviceProcAddr)
#define NSS_DEVICE_FUNCTIONS(X) \
  X(DestroyDevice) X(GetDeviceQueue) X(DeviceWaitIdle) X(QueueSubmit) \
  X(CreateFence) X(DestroyFence) X(WaitForFences) X(ResetFences) \
  X(CreateCommandPool) X(DestroyCommandPool) X(AllocateCommandBuffers) \
  X(ResetCommandPool) X(BeginCommandBuffer) X(EndCommandBuffer) \
  X(CreateBuffer) X(DestroyBuffer) X(GetBufferMemoryRequirements) X(BindBufferMemory) \
  X(AllocateMemory) X(FreeMemory) X(MapMemory) X(UnmapMemory) \
  X(FlushMappedMemoryRanges) X(InvalidateMappedMemoryRanges) \
  X(CreateImage) X(DestroyImage) X(GetImageMemoryRequirements) X(GetImageMemoryRequirements2) X(GetImageSubresourceLayout) X(BindImageMemory) \
  X(CreateImageView) X(DestroyImageView) X(CreateSampler) X(DestroySampler) \
  X(CreateShaderModule) X(DestroyShaderModule) X(CreateDescriptorSetLayout) \
  X(DestroyDescriptorSetLayout) X(CreateDescriptorPool) X(DestroyDescriptorPool) \
  X(AllocateDescriptorSets) X(UpdateDescriptorSets) X(CreatePipelineLayout) \
  X(DestroyPipelineLayout) X(CreateComputePipelines) X(CreateGraphicsPipelines) \
  X(DestroyPipeline) X(CreateRenderPass) X(DestroyRenderPass) \
  X(CreateFramebuffer) X(DestroyFramebuffer) X(CmdPipelineBarrier) \
  X(CmdCopyBufferToImage) X(CmdCopyImageToBuffer) X(CmdClearColorImage) \
  X(CmdBindPipeline) X(CmdBindDescriptorSets) X(CmdPushConstants) X(CmdDispatch) \
  X(CmdBeginRenderPass) X(CmdEndRenderPass) X(CmdDraw) \
  X(CreateQueryPool) X(DestroyQueryPool) X(CmdResetQueryPool) \
  X(CmdWriteTimestamp) X(GetQueryPoolResults)

struct Api {
  void* library = nullptr;
  PFN_vkGetInstanceProcAddr vkGetInstanceProcAddr = nullptr;
  PFN_vkCreateInstance vkCreateInstance = nullptr;
#define DECLARE(name) PFN_vk##name vk##name = nullptr;
  NSS_INSTANCE_FUNCTIONS(DECLARE)
  NSS_DEVICE_FUNCTIONS(DECLARE)
#undef DECLARE
  void open() {
    library = dlopen("libvulkan.so", RTLD_NOW | RTLD_LOCAL);
    require(library, "Cannot load Android Vulkan loader");
    vkGetInstanceProcAddr = reinterpret_cast<PFN_vkGetInstanceProcAddr>(dlsym(library, "vkGetInstanceProcAddr"));
    require(vkGetInstanceProcAddr, "Missing Vulkan loader entry");
    vkCreateInstance = reinterpret_cast<PFN_vkCreateInstance>(vkGetInstanceProcAddr(nullptr, "vkCreateInstance"));
    require(vkCreateInstance, "Missing vkCreateInstance");
  }
  void instance(VkInstance instance) {
#define LOAD(name) vk##name = reinterpret_cast<PFN_vk##name>(vkGetInstanceProcAddr(instance, "vk" #name)); require(vk##name, "Missing vk" #name);
    NSS_INSTANCE_FUNCTIONS(LOAD)
#undef LOAD
  }
  void device(VkDevice device) {
#define LOAD(name) vk##name = reinterpret_cast<PFN_vk##name>(vkGetDeviceProcAddr(device, "vk" #name)); require(vk##name, "Missing vk" #name);
    NSS_DEVICE_FUNCTIONS(LOAD)
#undef LOAD
  }
  ~Api() { if (library) dlclose(library); }
};
inline void checked(VkResult result, const char* operation) {
  if (result != VK_SUCCESS) throw std::runtime_error(std::string(operation) + ": Vulkan " + std::to_string(result));
}
#define NSS_VK(expr) ::nx_nss::checked((expr), #expr)
struct Buffer {
  VkBuffer handle{}; VkDeviceMemory memory{}; void* mapped{}; size_t size{};
  uint32_t memory_type_index{};
  VkMemoryPropertyFlags memory_properties{};
  bool borrowed = false;
  size_t allocation_bytes = 0;
};
struct Image {
  VkImage handle{}; VkDeviceMemory memory{}; VkImageView view{};
  VkFormat format{}; uint32_t width{}, height{}; Buffer* staging{};
  bool borrowed_memory = false;
};
inline bool temporal_alias_compatible(const Buffer& source, const VkSubresourceLayout& layout,
    const VkMemoryRequirements& req, bool dedicated) {
  return source.memory_type_index<32 && !dedicated && req.size<=source.allocation_bytes &&
      (req.memoryTypeBits&(1u<<source.memory_type_index)) && layout.offset==0 &&
      layout.rowPitch==W*4 && layout.size>=TEMPORAL_BYTES && layout.size<=source.allocation_bytes;
}
struct Binding { uint32_t set, binding; VkDescriptorType type; };
struct Pass {
  VkPipeline pipeline{}; VkPipelineLayout layout{}; VkRenderPass render{};
  std::vector<VkDescriptorSetLayout> layouts;
  std::vector<VkDescriptorSet> sets;
  VkShaderStageFlags stage{};
  uint32_t width{}, height{}, push_size{};
};

class Gpu {
 public:
  Api api;
  VkInstance instance{};
  VkPhysicalDevice physical{};
  VkDevice device{};
  VkPhysicalDeviceProperties properties{};
  VkPhysicalDeviceMemoryProperties memory{};
  VkQueue queue{}; uint32_t family{};
  VkCommandPool pool{}; VkCommandBuffer command{}; VkFence fence{};
  VkCommandBuffer stream_pre{}, stream_post{};
  bool command_stream = false;
  bool stream_recorded = false;
  VkDescriptorPool descriptors{};
  bool optimized_coherency = false;
  bool shared_context_active = false;
#ifdef NX_NSS_CONTEXT_SHARING
  executorch::backends::vgf::VgfPreparedExecution* execution = nullptr;
  std::shared_ptr<void> context_owner;
  std::array<executorch::backends::vgf::VgfGpuBufferView,3> boundary_owners;
  void adopt_shared_context() {
    require(execution, "Prepared execution missing");
    context_owner = execution->retain_context();
    const auto context = execution->context();
    shared_context_active = true;
    instance = execution->instance(); physical = context.physical_device;
    device = context.device; family = context.queue_family_index;
    api.instance(instance); api.device(device);
    api.vkGetPhysicalDeviceProperties(physical, &properties);
    require(properties.apiVersion >= VK_API_VERSION_1_3 && properties.limits.maxPushConstantsSize >= 144,
            "Prepared NSS/VGF device capabilities insufficient");
    uint32_t count=0; api.vkGetPhysicalDeviceQueueFamilyProperties(physical, &count, nullptr);
    std::vector<VkQueueFamilyProperties> families(count);
    api.vkGetPhysicalDeviceQueueFamilyProperties(physical, &count, families.data());
    const auto required = VK_QUEUE_GRAPHICS_BIT | VK_QUEUE_COMPUTE_BIT | VK_QUEUE_DATA_GRAPH_BIT_ARM;
    require(family < count && (families[family].queueFlags & required) == required,
            "Prepared NSS queue needs graphics/compute/data graphs");
    timestamp_valid_bits = families[family].timestampValidBits;
  }
#endif
  uint64_t submission_count = 0;
  bool recording = false;
  bool gpu_timestamps = false;
  bool whole_frame_queries = false;
  bool sample_frame = false;
  uint32_t timestamp_valid_bits = 0;
  VkQueryPool timestamp_pool{};
  std::vector<std::string> timestamp_labels;
  bool timestamp_interval_active = false;
  Json gpu_intervals = Json::array();
  std::vector<std::unique_ptr<Buffer>> buffers;
  std::vector<std::unique_ptr<Image>> images;
  std::vector<std::unique_ptr<Pass>> passes;
  std::vector<VkShaderModule> modules;
  std::vector<VkSampler> samplers;
  std::vector<VkFramebuffer> framebuffers;

  // Optional device factory for the independent SDK comparison. ET uses the
  // unchanged default path, including its shared-context registry.
  void init(void (*device_factory)(Gpu&) = nullptr) {
    api.open();
    if (device_factory) {
      device_factory(*this);
    } else {
#ifdef NX_NSS_CONTEXT_SHARING
    const char* sharing = std::getenv("NX_VGF_SHARE_CONTEXT");
    if (sharing && std::strcmp(sharing, "1") == 0) {
      adopt_shared_context();
    } else
#endif
    {
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};
    app.pApplicationName = "NX Image Lab NSS ExecuTorch"; app.apiVersion = VK_API_VERSION_1_2;
    VkInstanceCreateInfo ci{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ci.pApplicationInfo = &app;
    NSS_VK(api.vkCreateInstance(&ci, nullptr, &instance)); api.instance(instance);
    uint32_t count=0; NSS_VK(api.vkEnumeratePhysicalDevices(instance, &count, nullptr));
    require(count > 0, "No Vulkan physical device");
    std::vector<VkPhysicalDevice> devices(count);
    NSS_VK(api.vkEnumeratePhysicalDevices(instance, &count, devices.data()));
    // Android target has one physical GPU. Refuse ambiguous selection.
    require(count == 1, "Multiple GPUs: explicit matching with the ET delegate is required");
    physical = devices[0];
    api.vkGetPhysicalDeviceProperties(physical, &properties);
    require(properties.apiVersion >= VK_API_VERSION_1_2 && properties.limits.maxPushConstantsSize >= 144,
            "NSS shaders need Vulkan 1.2 and 144-byte push constants");
    VkPhysicalDeviceCustomBorderColorFeaturesEXT border{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CUSTOM_BORDER_COLOR_FEATURES_EXT};
    VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES}; f12.pNext=&border;
    VkPhysicalDeviceFeatures2 features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2}; features.pNext=&f12;
    api.vkGetPhysicalDeviceFeatures2(physical, &features);
    require(features.features.shaderInt16 && features.features.fragmentStoresAndAtomics &&
            f12.shaderFloat16 && f12.shaderInt8 && f12.storageBuffer8BitAccess && border.customBorderColors,
            "Missing NSS shader integer/FP16/storage/custom-border feature");
    NSS_VK(api.vkEnumerateDeviceExtensionProperties(physical, nullptr, &count, nullptr));
    std::vector<VkExtensionProperties> extensions(count);
    NSS_VK(api.vkEnumerateDeviceExtensionProperties(physical, nullptr, &count, extensions.data()));
    const char* extension = VK_EXT_CUSTOM_BORDER_COLOR_EXTENSION_NAME;
    require(std::any_of(extensions.begin(), extensions.end(), [&](auto& x){return std::strcmp(x.extensionName, extension)==0;}),
            "Missing VK_EXT_custom_border_color");
    api.vkGetPhysicalDeviceQueueFamilyProperties(physical, &count, nullptr);
    std::vector<VkQueueFamilyProperties> families(count);
    api.vkGetPhysicalDeviceQueueFamilyProperties(physical, &count, families.data());
    family=count;
    for (uint32_t i=0; i<count; ++i)
      if ((families[i].queueFlags & (VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT)) == (VK_QUEUE_COMPUTE_BIT|VK_QUEUE_GRAPHICS_BIT)) {family=i; break;}
    require(family < count, "No graphics+compute queue");
    timestamp_valid_bits=families[family].timestampValidBits;
    float priority=1;
    VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    qi.queueFamilyIndex=family; qi.queueCount=1; qi.pQueuePriorities=&priority;
    VkPhysicalDeviceCustomBorderColorFeaturesEXT enable_border{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CUSTOM_BORDER_COLOR_FEATURES_EXT};
    enable_border.customBorderColors=VK_TRUE;
    VkPhysicalDeviceVulkan12Features enable12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
    enable12.pNext=&enable_border; enable12.shaderFloat16=VK_TRUE; enable12.shaderInt8=VK_TRUE;
    enable12.storageBuffer8BitAccess=VK_TRUE;
    VkPhysicalDeviceFeatures enable{}; enable.shaderInt16=VK_TRUE; enable.fragmentStoresAndAtomics=VK_TRUE;
    VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO}; di.pNext=&enable12;
    di.queueCreateInfoCount=1; di.pQueueCreateInfos=&qi; di.pEnabledFeatures=&enable;
    di.enabledExtensionCount=1; di.ppEnabledExtensionNames=&extension;
    NSS_VK(api.vkCreateDevice(physical, &di, nullptr, &device)); api.device(device);
    api.vkGetDeviceQueue(device, family, 0, &queue);
    }
    }
    api.vkGetPhysicalDeviceMemoryProperties(physical, &memory);
    VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; pi.queueFamilyIndex=family;
    NSS_VK(api.vkCreateCommandPool(device, &pi, nullptr, &pool));
    VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    ai.commandPool=pool; ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY; ai.commandBufferCount=1;
    NSS_VK(api.vkAllocateCommandBuffers(device, &ai, &command));
    VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; NSS_VK(api.vkCreateFence(device,&fi,nullptr,&fence));
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,40},
      {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,8},{VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,8}};
    VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
    dpi.maxSets=16; dpi.poolSizeCount=3; dpi.pPoolSizes=sizes;
    NSS_VK(api.vkCreateDescriptorPool(device,&dpi,nullptr,&descriptors));
    if (gpu_timestamps) {
      require(timestamp_valid_bits > 0 && timestamp_valid_bits <= 64 &&
              std::isfinite(properties.limits.timestampPeriod) && properties.limits.timestampPeriod > 0,
              "GPU diagnostics require valid queue timestamp bits and period; no fallback calibration");
      VkQueryPoolCreateInfo query{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};
      query.queryType=VK_QUERY_TYPE_TIMESTAMP; query.queryCount=16;
      NSS_VK(api.vkCreateQueryPool(device,&query,nullptr,&timestamp_pool));
    }
  }
  uint32_t memory_type(uint32_t bits, VkMemoryPropertyFlags flags) {
    for (uint32_t i=0; i<memory.memoryTypeCount; ++i)
      if ((bits & (1u<<i)) && (memory.memoryTypes[i].propertyFlags & flags)==flags) return i;
    throw std::runtime_error("Required Vulkan memory type unavailable");
  }
  Buffer& buffer(size_t bytes, VkBufferUsageFlags usage, bool prefer_cached = false) {
    buffers.emplace_back(std::make_unique<Buffer>()); auto& b=*buffers.back(); b.size=bytes;
    VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; ci.size=bytes; ci.usage=usage;
    NSS_VK(api.vkCreateBuffer(device,&ci,nullptr,&b.handle));
    VkMemoryRequirements req{}; api.vkGetBufferMemoryRequirements(device,b.handle,&req);
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize=req.size;
    ai.memoryTypeIndex=memory_type(req.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
    if (prefer_cached) {
      for (uint32_t i=0; i<memory.memoryTypeCount; ++i) {
        const auto flags=memory.memoryTypes[i].propertyFlags;
        if ((req.memoryTypeBits & (1u<<i)) &&
            (flags & (VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_CACHED_BIT)) ==
                (VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_CACHED_BIT)) {
          ai.memoryTypeIndex=i; break;
        }
      }
    }
    b.memory_type_index=ai.memoryTypeIndex;
    b.memory_properties=memory.memoryTypes[ai.memoryTypeIndex].propertyFlags;
    NSS_VK(api.vkAllocateMemory(device,&ai,nullptr,&b.memory));
    NSS_VK(api.vkBindBufferMemory(device,b.handle,b.memory,0));
    NSS_VK(api.vkMapMemory(device,b.memory,0,VK_WHOLE_SIZE,0,&b.mapped));
    return b;
  }
#ifdef NX_NSS_BOUNDARY_SHARING
  Buffer& borrow(const executorch::backends::vgf::NssBoundaryBuffer& source, VkDevice owner, bool image_only=false) {
    require(shared_context_active && owner == device && source.memory && source.mapped &&
            source.image_only==image_only && (source.buffer || (image_only && source.bytes==TEMPORAL_BYTES)),
            "Cannot borrow a boundary allocation from another Vulkan device");
    buffers.emplace_back(std::make_unique<Buffer>());
    auto& b = *buffers.back();
    b.handle = source.buffer; b.memory = source.memory; b.mapped = source.mapped;
    b.size = source.bytes; b.borrowed = true; b.memory_type_index = UINT32_MAX;
    b.allocation_bytes = source.memory_allocation_bytes;
    b.memory_type_index = source.memory_type_index;
    b.memory_properties = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT |
        (source.coherent ? VK_MEMORY_PROPERTY_HOST_COHERENT_BIT : 0);
    return b;
  }
#endif
  void flush(Buffer& b) {
    if (optimized_coherency && (b.memory_properties & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) return;
    VkMappedMemoryRange r{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE}; r.memory=b.memory; r.size=VK_WHOLE_SIZE;
    NSS_VK(api.vkFlushMappedMemoryRanges(device,1,&r));
  }
  void invalidate(Buffer& b) {
    if (optimized_coherency && (b.memory_properties & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) return;
    VkMappedMemoryRange r{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE}; r.memory=b.memory; r.size=VK_WHOLE_SIZE;
    NSS_VK(api.vkInvalidateMappedMemoryRanges(device,1,&r));
  }
  void enable_command_stream() {
    require(shared_context_active && !recording && !command_stream,
            "Command stream requires one shared Vulkan device");
    VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    ai.commandPool=pool; ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY; ai.commandBufferCount=1;
    NSS_VK(api.vkAllocateCommandBuffers(device,&ai,&stream_post));
    stream_pre=command; command_stream=true;
  }
  void begin() {
    require(!recording, "Command buffer already recording");
    require(!stream_recorded, "Previous command stream has not completed");
    if (command_stream) command=stream_pre;
    NSS_VK(api.vkResetCommandPool(device,pool,0));
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}; bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    NSS_VK(api.vkBeginCommandBuffer(command,&bi));
    recording=true;
    if (gpu_timestamps) {
      timestamp_labels.clear(); timestamp_interval_active=false;
      if(whole_frame_queries && sample_frame)timestamp_labels.push_back("whole_gpu_frame");
      api.vkCmdResetQueryPool(command,timestamp_pool,0,16);
    }
  }
  VkCommandBuffer finish_recording() {
    require(recording && !timestamp_interval_active, "Command buffer is not ready to finish");
    NSS_VK(api.vkEndCommandBuffer(command)); recording=false;
    return command;
  }
  void begin_consumer() {
    require(command_stream && recording && command==stream_pre,
            "Missing command stream producer");
    const bool stage_queries=gpu_timestamps && !whole_frame_queries && sample_frame;
    if(stage_queries) {
      require(!timestamp_interval_active && timestamp_labels.size()<8,
              "Invalid VGF boundary diagnostic interval");
      timestamp_boundary(static_cast<uint32_t>(timestamp_labels.size()*2));
      timestamp_labels.push_back("vgf_and_boundary");
    }
    finish_recording(); command=stream_post;
    VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    bi.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
    NSS_VK(api.vkBeginCommandBuffer(command,&bi)); recording=true;
    // Preserve producer queries; reset the shared query pool only once/frame.
    if(stage_queries)timestamp_boundary(static_cast<uint32_t>(timestamp_labels.size()*2-1));
  }
  void finish_consumer() {
    require(command_stream && recording && command==stream_post,
            "Missing command stream consumer");
    finish_recording(); stream_recorded=true;
  }
  void complete_command_stream(double bound_ms) {
    require(command_stream && stream_recorded && !recording,
            "No recorded frame awaiting completion");
    collect_intervals(bound_ms); stream_recorded=false;
  }
  void begin_interval(const std::string& label) {
    if (!gpu_timestamps || whole_frame_queries) return;
    require(recording && !timestamp_interval_active && timestamp_labels.size()<8,
            "Invalid GPU diagnostic interval begin");
    timestamp_boundary(static_cast<uint32_t>(timestamp_labels.size()*2));
    timestamp_labels.push_back(label); timestamp_interval_active=true;
  }
  void end_interval() {
    if (!gpu_timestamps || whole_frame_queries) return;
    require(recording && timestamp_interval_active,"No active GPU diagnostic interval");
    timestamp_boundary(static_cast<uint32_t>(timestamp_labels.size()*2-1));
    timestamp_interval_active=false;
  }
  void frame_timestamp(bool end) {
    if(!gpu_timestamps || !whole_frame_queries)return;
    api.vkCmdWriteTimestamp(command,end ? VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT : VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,
        timestamp_pool,end ? 1 : 0);
  }
  void timestamp_boundary(uint32_t index) {
    // Diagnostic-only serialization keeps neighboring uploads/passes out of the
    // interval. This deliberately changes scheduling; never use for headline timing.
    barrier();
    api.vkCmdWriteTimestamp(command,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,timestamp_pool,index);
    barrier();
  }
  void barrier() {
    VkMemoryBarrier m{VK_STRUCTURE_TYPE_MEMORY_BARRIER};
    m.srcAccessMask=VK_ACCESS_MEMORY_WRITE_BIT; m.dstAccessMask=VK_ACCESS_MEMORY_READ_BIT|VK_ACCESS_MEMORY_WRITE_BIT;
    api.vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,1,&m,0,nullptr,0,nullptr);
  }
  void host_read() {
    VkMemoryBarrier m{VK_STRUCTURE_TYPE_MEMORY_BARRIER};
    m.srcAccessMask=VK_ACCESS_MEMORY_WRITE_BIT; m.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
    api.vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&m,0,nullptr,0,nullptr);
  }
  void submit() {
    require(recording, "No command buffer to submit");
    require(!timestamp_interval_active,"GPU diagnostic interval must be closed before submission");
    NSS_VK(api.vkEndCommandBuffer(command)); NSS_VK(api.vkResetFences(device,1,&fence));
    recording=false;
    VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO}; si.commandBufferCount=1; si.pCommandBuffers=&command;
    const auto submitted=gpu_timestamps ? std::chrono::steady_clock::now() : std::chrono::steady_clock::time_point{};
    require(execution && execution->execute_commands(command) == executorch::runtime::Error::Ok,
            "Prepared auxiliary submission failed");
    ++submission_count;
    collect_intervals(gpu_timestamps ? std::chrono::duration<double,std::milli>(
        std::chrono::steady_clock::now()-submitted).count() : 0);
  }
  void collect_intervals(double bound_ms) {
    if (gpu_timestamps && !timestamp_labels.empty()) {
      const uint32_t count=static_cast<uint32_t>(timestamp_labels.size()*2);
      std::array<std::array<uint64_t,2>,16> values{};
      NSS_VK(api.vkGetQueryPoolResults(device,timestamp_pool,0,count,count*sizeof(values[0]),
          values.data(),sizeof(values[0]),VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WITH_AVAILABILITY_BIT));
      for (uint32_t i=0;i<count;i+=2) {
        require(values[i][1] && values[i+1][1],"GPU timestamp unavailable after completion");
        const auto ms=timestamp_duration_ms(values[i][0],values[i+1][0],timestamp_valid_bits,
            properties.limits.timestampPeriod,bound_ms);
        gpu_intervals.push_back({{"label",timestamp_labels[i/2]},{"duration_ms",ms},
            {"start_tick",values[i][0]},{"end_tick",values[i+1][0]},
            {"completion_bound_ms",bound_ms},{"submission",submission_count}});
      }
    }
  }
  Image& image(uint32_t w, uint32_t h, VkFormat format, size_t bpp, VkImageUsageFlags extra=0) {
    const auto usage=extra|VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;
    VkFormatProperties fp{}; api.vkGetPhysicalDeviceFormatProperties(physical,format,&fp);
    VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    if (extra & VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT) needed|=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT;
    if (extra & VK_IMAGE_USAGE_STORAGE_BIT) needed|=VK_FORMAT_FEATURE_STORAGE_IMAGE_BIT|VK_FORMAT_FEATURE_STORAGE_IMAGE_ATOMIC_BIT;
    if (format!=VK_FORMAT_R32_UINT && format!=VK_FORMAT_R32_SFLOAT && format!=VK_FORMAT_R8_UNORM)
      needed|=VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT;
    require((fp.optimalTilingFeatures & needed)==needed, "NSS Vulkan image format features unavailable");
    images.emplace_back(std::make_unique<Image>()); auto& im=*images.back();
    im.width=w; im.height=h; im.format=format;
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO}; ci.imageType=VK_IMAGE_TYPE_2D;
    ci.format=format; ci.extent={w,h,1}; ci.mipLevels=1; ci.arrayLayers=1;
    ci.samples=VK_SAMPLE_COUNT_1_BIT; ci.tiling=VK_IMAGE_TILING_OPTIMAL; ci.usage=usage;
    NSS_VK(api.vkCreateImage(device,&ci,nullptr,&im.handle));
    VkMemoryRequirements req{}; api.vkGetImageMemoryRequirements(device,im.handle,&req);
    VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; ai.allocationSize=req.size;
    ai.memoryTypeIndex=memory_type(req.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    NSS_VK(api.vkAllocateMemory(device,&ai,nullptr,&im.memory)); NSS_VK(api.vkBindImageMemory(device,im.handle,im.memory,0));
    VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO}; vi.image=im.handle;
    vi.viewType=VK_IMAGE_VIEW_TYPE_2D; vi.format=format; vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    NSS_VK(api.vkCreateImageView(device,&vi,nullptr,&im.view));
    im.staging=&buffer(size_t(w)*h*bpp,VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT);
    begin();
    VkImageMemoryBarrier barrier{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    barrier.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED; barrier.newLayout=VK_IMAGE_LAYOUT_GENERAL;
    barrier.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED; barrier.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;
    barrier.image=im.handle; barrier.subresourceRange=vi.subresourceRange;
    barrier.dstAccessMask=VK_ACCESS_MEMORY_READ_BIT|VK_ACCESS_MEMORY_WRITE_BIT;
    api.vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,0,nullptr,0,nullptr,1,&barrier);
    submit(); return im;
  }
  Image& linear_temporal_alias(Buffer& source) {
    require(shared_context_active && source.borrowed && source.size==TEMPORAL_BYTES &&
            source.memory_type_index<32 && source.allocation_bytes>=source.size,
            "Temporal alias requires verified delegate allocation metadata");
    const auto format=VK_FORMAT_R8G8B8A8_SNORM;
    VkFormatProperties fp{};api.vkGetPhysicalDeviceFormatProperties(physical,format,&fp);
    const auto needed=VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_FILTER_LINEAR_BIT|
        VK_FORMAT_FEATURE_TRANSFER_SRC_BIT|VK_FORMAT_FEATURE_TRANSFER_DST_BIT;
    require((fp.linearTilingFeatures&needed)==needed,"Linear temporal image sampling/transfer unsupported");
    images.emplace_back(std::make_unique<Image>());auto& im=*images.back();
    im.width=W;im.height=P;im.format=format;im.memory=source.memory;im.borrowed_memory=true;
    VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ci.imageType=VK_IMAGE_TYPE_2D;
    ci.format=format;ci.extent={W,P,1};ci.mipLevels=1;ci.arrayLayers=1;
    ci.samples=VK_SAMPLE_COUNT_1_BIT;ci.tiling=VK_IMAGE_TILING_LINEAR;
    ci.usage=VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;
    NSS_VK(api.vkCreateImage(device,&ci,nullptr,&im.handle));
    VkMemoryDedicatedRequirements dedicated{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
    VkMemoryRequirements2 req{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2,&dedicated};
    VkImageMemoryRequirementsInfo2 info{VK_STRUCTURE_TYPE_IMAGE_MEMORY_REQUIREMENTS_INFO_2};info.image=im.handle;
    api.vkGetImageMemoryRequirements2(device,&info,&req);
    VkImageSubresource sub{VK_IMAGE_ASPECT_COLOR_BIT,0,0};VkSubresourceLayout layout{};
    api.vkGetImageSubresourceLayout(device,im.handle,&sub,&layout);
    std::fprintf(stderr,"NSS_TEMPORAL_ALIAS_REQUIREMENTS offset=%llu row_pitch=%llu layout_bytes=%llu required_bytes=%llu allocation=%zu type_bits=%x memory_type=%u dedicated=%u\n",
        static_cast<unsigned long long>(layout.offset),static_cast<unsigned long long>(layout.rowPitch),
        static_cast<unsigned long long>(layout.size),static_cast<unsigned long long>(req.memoryRequirements.size),
        source.allocation_bytes,req.memoryRequirements.memoryTypeBits,source.memory_type_index,dedicated.requiresDedicatedAllocation);
    require(temporal_alias_compatible(source,layout,req.memoryRequirements,dedicated.requiresDedicatedAllocation),
            "Temporal alias layout/allocation incompatible; no copy fallback");
    NSS_VK(api.vkBindImageMemory(device,im.handle,source.memory,0));
    VkImageViewCreateInfo vi{VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO};vi.image=im.handle;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;
    vi.format=format;vi.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    NSS_VK(api.vkCreateImageView(device,&vi,nullptr,&im.view));
    // The tensor and image remain host-accessible linear aliases in GENERAL.
    // This initial transition precedes all reset/seed/graph writes.
    begin();VkImageMemoryBarrier barrier{VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER};
    barrier.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED;barrier.newLayout=VK_IMAGE_LAYOUT_GENERAL;
    barrier.srcQueueFamilyIndex=barrier.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;
    barrier.image=im.handle;barrier.subresourceRange=vi.subresourceRange;
    barrier.dstAccessMask=VK_ACCESS_MEMORY_READ_BIT|VK_ACCESS_MEMORY_WRITE_BIT;
    api.vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,0,0,nullptr,0,nullptr,1,&barrier);
    submit();
    // Staging is only used for optional explicit history seeding, never per-frame output copies.
    im.staging=&buffer(TEMPORAL_BYTES,VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT);
    std::fprintf(stderr,"NSS_TEMPORAL_ALIAS row_pitch=%llu bytes=%llu allocation=%zu memory_type=%u\n",
        static_cast<unsigned long long>(layout.rowPitch),static_cast<unsigned long long>(req.memoryRequirements.size),
        source.allocation_bytes,source.memory_type_index);
    return im;
  }
  void release_staging(Image& im) {
    require(!recording && im.staging && !im.staging->borrowed,"Cannot release active/borrowed staging");
    auto* b=im.staging;
    api.vkUnmapMemory(device,b->memory);api.vkDestroyBuffer(device,b->handle,nullptr);api.vkFreeMemory(device,b->memory,nullptr);
    b->mapped=nullptr;b->handle=VK_NULL_HANDLE;b->memory=VK_NULL_HANDLE;
    im.staging=nullptr;
  }
  VkBufferImageCopy region(const Image& im) {
    VkBufferImageCopy r{}; r.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1}; r.imageExtent={im.width,im.height,1}; return r;
  }
  void record_upload(Image& im, const uint8_t* data, size_t size) {
    require(recording, "Upload requires a recording command buffer");
    require(data && size==im.staging->size, "Vulkan image upload size mismatch");
    // A staging buffer must not be reused until this batch has completed.
    std::memcpy(im.staging->mapped,data,size); flush(*im.staging);
    barrier(); auto r=region(im);
    api.vkCmdCopyBufferToImage(command,im.staging->handle,im.handle,VK_IMAGE_LAYOUT_GENERAL,1,&r);
    barrier();
  }
  void record_from_buffer(Image& im, Buffer& source) {
    require(recording && source.size == im.staging->size, "Boundary image copy size mismatch");
    barrier(); auto r = region(im);
    api.vkCmdCopyBufferToImage(command, source.handle, im.handle, VK_IMAGE_LAYOUT_GENERAL, 1, &r);
    barrier();
  }
  void upload(Image& im, const uint8_t* data, size_t size) {
    begin(); record_upload(im,data,size); submit();
  }
  void upload(Image& im, const Bytes& data) {
    upload(im,data.data(),data.size());
  }
  Bytes download(Image& im) {
    begin(); barrier(); auto r=region(im);
    api.vkCmdCopyImageToBuffer(command,im.handle,VK_IMAGE_LAYOUT_GENERAL,im.staging->handle,1,&r);
    host_read(); submit(); invalidate(*im.staging);
    const auto* p=static_cast<const uint8_t*>(im.staging->mapped); return Bytes(p,p+im.staging->size);
  }
  void record_clear(Image& im, std::array<float,4> rgba) {
    require(recording, "Clear requires a recording command buffer");
    barrier(); VkClearColorValue value{}; std::copy(rgba.begin(),rgba.end(),value.float32);
    VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
    api.vkCmdClearColorImage(command,im.handle,VK_IMAGE_LAYOUT_GENERAL,&value,1,&range);
    barrier();
  }
  void clear(Image& im, std::array<float,4> rgba) {
    begin(); record_clear(im,rgba); submit();
  }
  VkSampler sampler(VkFilter filter, VkSamplerAddressMode mode,
                    const std::array<float,4>* custom=nullptr) {
    VkSamplerCustomBorderColorCreateInfoEXT colour{VK_STRUCTURE_TYPE_SAMPLER_CUSTOM_BORDER_COLOR_CREATE_INFO_EXT};
    colour.format=VK_FORMAT_R8G8B8A8_SNORM;
    if (custom) std::copy(custom->begin(),custom->end(),colour.customBorderColor.float32);
    VkSamplerCreateInfo ci{VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO};
    ci.pNext=custom?&colour:nullptr; ci.magFilter=filter; ci.minFilter=filter;
    ci.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST; ci.addressModeU=ci.addressModeV=ci.addressModeW=mode;
    ci.borderColor=custom?VK_BORDER_COLOR_FLOAT_CUSTOM_EXT:VK_BORDER_COLOR_FLOAT_TRANSPARENT_BLACK;
    VkSampler s{}; NSS_VK(api.vkCreateSampler(device,&ci,nullptr,&s)); samplers.push_back(s); return s;
  }
  VkShaderModule shader(const std::filesystem::path& file) {
    auto bytes=read(file); require(bytes.size()%4==0 && bytes.size()>=20, "Invalid SPIR-V");
    std::vector<uint32_t> words(bytes.size()/4); std::memcpy(words.data(),bytes.data(),bytes.size());
    require(words[0]==0x07230203, "Bad SPIR-V magic");
    VkShaderModuleCreateInfo ci{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO}; ci.codeSize=bytes.size(); ci.pCode=words.data();
    VkShaderModule module{}; NSS_VK(api.vkCreateShaderModule(device,&ci,nullptr,&module)); modules.push_back(module); return module;
  }
  Pass& pass(const std::vector<Binding>& bindings, VkShaderStageFlags stage, uint32_t push_size) {
    passes.emplace_back(std::make_unique<Pass>()); auto& p=*passes.back(); p.stage=stage; p.push_size=push_size;
    uint32_t count=0; for (auto b:bindings) count=std::max(count,b.set+1);
    p.layouts.resize(count); p.sets.resize(count);
    for (uint32_t set=0; set<count; ++set) {
      std::vector<VkDescriptorSetLayoutBinding> entries;
      for (auto b:bindings) if(b.set==set) entries.push_back({b.binding,b.type,1,stage,nullptr});
      VkDescriptorSetLayoutCreateInfo ci{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
      ci.bindingCount=entries.size(); ci.pBindings=entries.data();
      NSS_VK(api.vkCreateDescriptorSetLayout(device,&ci,nullptr,&p.layouts[set]));
    }
    VkDescriptorSetAllocateInfo ai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
    ai.descriptorPool=descriptors; ai.descriptorSetCount=count; ai.pSetLayouts=p.layouts.data();
    NSS_VK(api.vkAllocateDescriptorSets(device,&ai,p.sets.data()));
    VkPushConstantRange range{stage,0,push_size};
    VkPipelineLayoutCreateInfo li{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
    li.setLayoutCount=count; li.pSetLayouts=p.layouts.data(); li.pushConstantRangeCount=1; li.pPushConstantRanges=&range;
    NSS_VK(api.vkCreatePipelineLayout(device,&li,nullptr,&p.layout)); return p;
  }
  void compute(Pass& p, VkShaderModule module) {
    VkComputePipelineCreateInfo ci{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO}; ci.layout=p.layout;
    ci.stage={VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,nullptr,0,VK_SHADER_STAGE_COMPUTE_BIT,module,"main",nullptr};
    NSS_VK(api.vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&ci,nullptr,&p.pipeline));
  }
  void graphics(Pass& p, VkShaderModule vert, VkShaderModule frag,
                uint32_t w, uint32_t h, const std::vector<VkFormat>& formats) {
    p.width=w; p.height=h;
    std::vector<VkAttachmentDescription> attachments;
    std::vector<VkAttachmentReference> references;
    for (auto format:formats) {
      VkAttachmentDescription a{}; a.format=format; a.samples=VK_SAMPLE_COUNT_1_BIT;
      a.loadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE; a.storeOp=VK_ATTACHMENT_STORE_OP_STORE;
      a.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE; a.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
      a.initialLayout=VK_IMAGE_LAYOUT_GENERAL; a.finalLayout=VK_IMAGE_LAYOUT_GENERAL;
      references.push_back({uint32_t(attachments.size()),VK_IMAGE_LAYOUT_GENERAL}); attachments.push_back(a);
    }
    VkSubpassDescription sub{}; sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;
    sub.colorAttachmentCount=references.size(); sub.pColorAttachments=references.data();
    VkRenderPassCreateInfo ri{VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO}; ri.attachmentCount=attachments.size();
    ri.pAttachments=attachments.data(); ri.subpassCount=1; ri.pSubpasses=&sub;
    NSS_VK(api.vkCreateRenderPass(device,&ri,nullptr,&p.render));
    VkPipelineShaderStageCreateInfo stages[]={{VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,nullptr,0,VK_SHADER_STAGE_VERTEX_BIT,vert,"main",nullptr},
      {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,nullptr,0,VK_SHADER_STAGE_FRAGMENT_BIT,frag,"main",nullptr}};
    VkPipelineVertexInputStateCreateInfo vi{VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia{VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO}; ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport viewport{0,0,float(w),float(h),0,1}; VkRect2D scissor{{0,0},{w,h}};
    VkPipelineViewportStateCreateInfo vs{VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO};
    vs.viewportCount=1; vs.pViewports=&viewport; vs.scissorCount=1; vs.pScissors=&scissor;
    VkPipelineRasterizationStateCreateInfo rs{VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO};
    rs.polygonMode=VK_POLYGON_MODE_FILL; rs.cullMode=VK_CULL_MODE_NONE; rs.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE; rs.lineWidth=1;
    VkPipelineMultisampleStateCreateInfo ms{VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO}; ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
    std::vector<VkPipelineColorBlendAttachmentState> colour(formats.size());
    for (auto& c:colour) c.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT;
    VkPipelineColorBlendStateCreateInfo cb{VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO}; cb.attachmentCount=colour.size(); cb.pAttachments=colour.data();
    VkGraphicsPipelineCreateInfo ci{VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO}; ci.stageCount=2; ci.pStages=stages;
    ci.pVertexInputState=&vi; ci.pInputAssemblyState=&ia; ci.pViewportState=&vs; ci.pRasterizationState=&rs;
    ci.pMultisampleState=&ms; ci.pColorBlendState=&cb; ci.layout=p.layout; ci.renderPass=p.render;
    NSS_VK(api.vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,1,&ci,nullptr,&p.pipeline));
  }
  VkFramebuffer framebuffer(Pass& p, std::vector<VkImageView> attachments) {
    VkFramebufferCreateInfo ci{VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO}; ci.renderPass=p.render;
    ci.attachmentCount=attachments.size(); ci.pAttachments=attachments.data(); ci.width=p.width; ci.height=p.height; ci.layers=1;
    VkFramebuffer f{}; NSS_VK(api.vkCreateFramebuffer(device,&ci,nullptr,&f)); framebuffers.push_back(f); return f;
  }
  void bind_image(Pass& p, uint32_t set, uint32_t binding, Image& im, VkSampler sampler=VK_NULL_HANDLE) {
    VkDescriptorImageInfo info{sampler,im.view,VK_IMAGE_LAYOUT_GENERAL};
    VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET}; w.dstSet=p.sets.at(set); w.dstBinding=binding; w.descriptorCount=1;
    w.descriptorType=sampler?VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER:VK_DESCRIPTOR_TYPE_STORAGE_IMAGE; w.pImageInfo=&info;
    api.vkUpdateDescriptorSets(device,1,&w,0,nullptr);
  }
  void bind_buffer(Pass& p, uint32_t set, uint32_t binding, Buffer& b) {
    VkDescriptorBufferInfo info{b.handle,0,b.size};
    VkWriteDescriptorSet w{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET}; w.dstSet=p.sets.at(set); w.dstBinding=binding; w.descriptorCount=1;
    w.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER; w.pBufferInfo=&info; api.vkUpdateDescriptorSets(device,1,&w,0,nullptr);
  }
  void dispatch(Pass& p, const Bytes& push, VkFramebuffer target=VK_NULL_HANDLE) {
    require(push.size()==p.push_size, "Push-constant byte count mismatch"); barrier();
    const auto point=p.render?VK_PIPELINE_BIND_POINT_GRAPHICS:VK_PIPELINE_BIND_POINT_COMPUTE;
    if (p.render) {
      VkRenderPassBeginInfo ri{VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO}; ri.renderPass=p.render; ri.framebuffer=target;
      ri.renderArea={{0,0},{p.width,p.height}}; api.vkCmdBeginRenderPass(command,&ri,VK_SUBPASS_CONTENTS_INLINE);
    }
    api.vkCmdBindPipeline(command,point,p.pipeline);
    api.vkCmdBindDescriptorSets(command,point,p.layout,0,p.sets.size(),p.sets.data(),0,nullptr);
    api.vkCmdPushConstants(command,p.layout,p.stage,0,p.push_size,push.data());
    if (p.render) {api.vkCmdDraw(command,3,1,0,0); api.vkCmdEndRenderPass(command);}
    else api.vkCmdDispatch(command,(W/2+7)/8,(H/2+7)/8,1);
    barrier();
  }
  ~Gpu() {
    // All auxiliary work is synchronous; frame token drains before resource
    // retirement. Borrowed device teardown must not stall unrelated graphs.
    if (!shared_context_active && device && api.vkDeviceWaitIdle) api.vkDeviceWaitIdle(device);
    if (device && api.vkDestroyDevice) {
      if(timestamp_pool)api.vkDestroyQueryPool(device,timestamp_pool,nullptr);
      for (auto f:framebuffers) api.vkDestroyFramebuffer(device,f,nullptr);
      for (auto& p:passes) {
        if(p->pipeline)api.vkDestroyPipeline(device,p->pipeline,nullptr);
        if(p->render)api.vkDestroyRenderPass(device,p->render,nullptr);
        if(p->layout)api.vkDestroyPipelineLayout(device,p->layout,nullptr);
        for(auto l:p->layouts)if(l)api.vkDestroyDescriptorSetLayout(device,l,nullptr);
      }
      if(descriptors)api.vkDestroyDescriptorPool(device,descriptors,nullptr);
      for(auto s:modules)api.vkDestroyShaderModule(device,s,nullptr);
      for(auto s:samplers)api.vkDestroySampler(device,s,nullptr);
      for(auto& im:images) {
        if(im->view)api.vkDestroyImageView(device,im->view,nullptr);
        if(im->handle)api.vkDestroyImage(device,im->handle,nullptr);
        if(im->memory && !im->borrowed_memory)api.vkFreeMemory(device,im->memory,nullptr);
      }
      for(auto& b:buffers) {
        if (b->borrowed) continue;
        if(b->mapped)api.vkUnmapMemory(device,b->memory);
        if(b->handle)api.vkDestroyBuffer(device,b->handle,nullptr);
        if(b->memory)api.vkFreeMemory(device,b->memory,nullptr);
      }
      if(fence)api.vkDestroyFence(device,fence,nullptr);
      if(pool)api.vkDestroyCommandPool(device,pool,nullptr);
      if (!shared_context_active) api.vkDestroyDevice(device,nullptr);
    }
    if(!shared_context_active && instance && api.vkDestroyInstance)api.vkDestroyInstance(instance,nullptr);
  }
};
} // namespace nx_nss
```

</details>
