#!/usr/bin/env python3
"""Check Silero artifacts and prepare verified E8 HP programming files offline."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import wave


APP_START = 0x80000000
APP_END = 0x80580000
HP_ADDRESS = 0x80200000
SECTOR_SIZE = 0x4000
BOARD_DEVICES = {
    "alif_e8_dk/ae822fa0e5597xx0/rtss_hp": "AE822FA0E5597LS0",
}


def build_settings(config_path):
    config = config_path.read_text()
    board = one_match(r'^CONFIG_BOARD_TARGET="([^"]+)"$', config, "board target")
    if (board not in BOARD_DEVICES
            or not re.search(r"^CONFIG_SOC_AE822FA0E5597XX0_RTSS_HP=y$", config, re.MULTILINE)):
        raise ValueError("Use the E8 DevKit HP build")
    settings = dict(line.split("=", 1) for line in config.splitlines()
                    if line.startswith("CONFIG_") and "=" in line)
    address = int(settings["CONFIG_FLASH_BASE_ADDRESS"], 0) + int(
        settings["CONFIG_FLASH_LOAD_OFFSET"], 0)
    if int(settings["CONFIG_FLASH_BASE_ADDRESS"], 0) != APP_START or address != HP_ADDRESS:
        raise ValueError("HP firmware must link at 0x80200000")
    if settings.get("CONFIG_RTSS_HP") != "y":
        raise ValueError("Build must target HP")
    return board, address, settings


def check_model(args):
    from executorch.exir._serialize._program import deserialize_pte_binary
    from executorch.exir.scalar_type import ScalarType
    from executorch.exir.schema import Tensor

    root = args.output_dir
    with wave.open(str(root / "validation.wav"), "rb") as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate(),
                audio.getcomptype(), audio.getnframes()) != (1, 2, 16000, "NONE", 40000):
            raise ValueError("Validation WAV must contain 40,000 mono PCM16 samples at 16 kHz")
        if len(audio.readframes(40000)) != 80000:
            raise ValueError("Validation WAV data is incomplete")
    data = (root / "expected_probs.bin").read_bytes()
    if len(data) != 79 * 4:
        raise ValueError("Expected 79 float32 reference probabilities")
    probabilities = struct.unpack("<79f", data)
    if not all(math.isfinite(p) and 0 <= p <= 1 for p in probabilities):
        raise ValueError("Reference probabilities must be finite and between zero and one")
    program = deserialize_pte_binary((root / "silero_vad_ethos_u.pte").read_bytes()).program
    plans = [p for p in program.execution_plan if p.name == "forward"]
    if len(plans) != 1:
        raise ValueError("Expected one forward method")
    plan = plans[0]
    for indices, shape in ((plan.inputs, [1, 576]), (plan.outputs, [1, 1])):
        if len(indices) != 1:
            raise ValueError("Expected one audio input and one probability output")
        tensor = plan.values[indices[0]].val
        if not isinstance(tensor, Tensor) or tensor.scalar_type != ScalarType.FLOAT or tensor.sizes != shape:
            raise ValueError(f"Expected a float32 tensor with shape {shape}")
    if len(plan.delegates) != 2 or any(d.id != "EthosUBackend" for d in plan.delegates):
        raise ValueError("Expected two Ethos-U delegates from the pinned exporter")
    required = {"aten::copy_", "dim_order_ops::_to_dim_order_copy",
                "quantized_decomposed::quantize_per_tensor",
                "quantized_decomposed::dequantize_per_tensor"}
    if not required <= {op.name for op in plan.operators}:
        raise ValueError("Missing CPU state-update or conversion operators")
    state = [v.val for v in plan.values if isinstance(v.val, Tensor)
             and v.val.sizes == [2, 1, 128] and v.val.scalar_type == ScalarType.CHAR
             and v.val.data_buffer_idx and v.val.allocation_info is not None]
    if len(state) != 1:
        raise ValueError("Expected initialized mutable int8 recurrent state")
    print("Model: float32 audio input; 2 Ethos-U delegates; CPU state operators present")
    print("Reference: 79 finite probabilities; validation audio: 40000 samples")


def check_builds(args):
    for mode in ("validation", "live"):
        build = args.build_root / f"build-{mode}" / "zephyr"
        board, _, settings = build_settings(build / ".config")
        if board != args.board:
            raise ValueError(f"{mode}: build target differs from ALIF_BOARD")
        for suffix in ("bin", "elf"):
            if not (build / f"zephyr.{suffix}").stat().st_size:
                raise ValueError(f"{mode}: empty firmware {suffix}")
        required = ["CONFIG_ARM_ETHOS_U85_256", "CONFIG_DISPLAY", "CONFIG_MIPI_DSI"]
        if mode == "live":
            required += ["CONFIG_SILERO_LIVE_AUDIO", "CONFIG_AUDIO", "CONFIG_AUDIO_DMIC", "CONFIG_FPU_SHARING"]
            if settings.get("CONFIG_SILERO_MIC_GAIN") != "50":
                raise ValueError("Live build must use the sample's default gain of 50")
        elif settings.get("CONFIG_SILERO_LIVE_AUDIO") == "y":
            raise ValueError("Validation build unexpectedly enables the microphone")
        for key in required:
            if settings.get(key) != "y":
                raise ValueError(f"{mode}: missing {key}")
        print(f"{mode}: HP, NPU and display configuration OK")


def stage(args):
    build = args.build / "zephyr"
    board, address, settings = build_settings(build / ".config")
    if args.device != f"{BOARD_DEVICES[board]}_M55_HP":
        raise ValueError("ALIF_DEVICE does not match the DevKit configuration")
    if (settings.get("CONFIG_SILERO_LIVE_AUDIO") == "y") != (args.mode == "live"):
        raise ValueError("Selected mode does not match the built firmware")
    configuration = json.loads(args.app_config.read_text())
    hp = configuration["HP_APP"]
    if hp.get("cpu_id") != "M55_HP" or hp.get("signed") is not True:
        raise ValueError("The application template must contain a signed M55_HP entry")
    hp.update(disabled=False, binary="silero-vad-hp.bin", mramAddress=hex(address), flags=["boot"])
    hp.pop("loadAddress", None)
    image = (build / "zephyr.bin").read_bytes()
    if not image:
        raise ValueError("Firmware is empty")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    target = output / "silero-vad-hp.json"
    if target.exists() or (output / "mram-silero").exists():
        raise ValueError("Use a fresh run directory to preserve the previous package")
    staged = args.tools_dir / "build/images" / hp["binary"]
    staged.write_bytes(image + bytes((-len(image)) % 16))
    file_info(staged, address)
    target.write_text(json.dumps(configuration, indent=4) + "\n")
    print(f"Staged {args.mode} for HP at {address:#x}")


def check_live(args):
    text = args.log.read_text(errors="replace")
    pattern = (r"LIVE frame=(\d+) elapsed_ms=(\d+) p=([0-9.eE+-]+) (speech|quiet) "
               r"rms=([0-9.eE+-]+) peak=([0-9.eE+-]+) "
               r"inference_ms=(\d+) buffered_max=(\d+) gain=(\d+)x clipped=(\d+)")
    rows = re.findall(pattern, text)
    if len(rows) < 30:
        raise ValueError("Capture at least 30 LIVE diagnostics")
    if len(rows) != len(re.findall(r"LIVE frame=", text)):
        raise ValueError("Malformed LIVE diagnostic; inspect the full log")
    if re.search(r"<err>|ERROR|NPU error|HardFault|fatal error|failed|\btimeout\b|\boverflow\b", text, re.I):
        raise ValueError("The log contains a reported runtime error; inspect the full log")
    frames = [int(row[0]) for row in rows]
    times = [int(row[1]) for row in rows]
    clips = [int(row[9]) for row in rows]
    for series, strict in ((frames, True), (times, True), (clips, False)):
        if any(b <= a if strict else b < a for a, b in zip(series, series[1:])):
            raise ValueError("A counter reset or stopped; use one uninterrupted run per log")
    for row in rows:
        probability, rms, peak = (float(row[i]) for i in (2, 4, 5))
        if not (all(math.isfinite(x) for x in (probability, rms, peak))
                and 0 <= probability <= 1 and 0 <= rms <= peak <= 1):
            raise ValueError("Invalid probability or microphone level")
        if int(row[7]) >= 7 or not 1 <= int(row[8]) <= 255:
            raise ValueError("Near-exhausted capture buffer or invalid gain")
    seconds = (times[-1] - times[0]) / 1000
    processed = frames[-1] - frames[0]
    print(f"Capture progress: {processed / seconds:.3f} windows/s; expected about 31.25")
    print(f"Processed audio / wall time: {processed * 0.032 / seconds:.4f}")
    print(f"Maximum reported buffered blocks: {max(int(row[7]) for row in rows)} / 8")
    print(f"Hardware gain: {sorted({int(row[8]) for row in rows})}x")
    print(f"Clipped PCM samples since boot: {clips[-1]}")
    print(f"New clips between first and last diagnostic: {clips[-1] - clips[0]}")
    print(f"Reported inference range: {min(int(row[6]) for row in rows)}.."
          f"{max(int(row[6]) for row in rows)} ms")


def one_match(pattern, text, label):
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one {label}; found {len(matches)}")
    return matches[0]


def file_info(path, address):
    path = path.resolve(strict=True)
    data = path.read_bytes()
    size = len(data)
    end = address + size
    sector_start = address // SECTOR_SIZE * SECTOR_SIZE
    sector_end = (end + SECTOR_SIZE - 1) // SECTOR_SIZE * SECTOR_SIZE
    if not size or address % 16 or size % 16:
        raise ValueError(f"{path.name}: address and nonzero size must be 16-byte aligned")
    if not APP_START <= sector_start < sector_end <= APP_END:
        raise ValueError(f"{path.name}: programming envelope exceeds E8 application MRAM")
    return {
        "source": str(path),
        "address": hex(address),
        "size": size,
        "end_exclusive": hex(end),
        "sector_start": hex(sector_start),
        "sector_end_exclusive": hex(sector_end),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def prepare(args):
    board_target, address, _ = build_settings(args.config)
    part = BOARD_DEVICES[board_target]

    package_map = args.package_map.read_text()
    before_summary, separator, summary = package_map.partition("APP Package Summary:")
    if not separator:
        raise ValueError("Missing vendor APP Package Summary")
    user_section = before_summary.split("User managed MRAM locations", 1)
    if len(user_section) != 2:
        raise ValueError("Missing user-managed image section")
    user_section = user_section[1].split("APP Package Start Address", 1)[0]
    row = one_match(
        r"^(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)\s+([0-9]+)\s+(\S+)\s+(.+?)\s*$",
        user_section,
        "user-managed image",
    )
    image_address, hex_size, decimal_size, signing, filename = row
    if signing != "signed" or filename != args.firmware.name:
        raise ValueError("Firmware basename must match the sole signed user-managed image")
    if int(image_address, 0) != address or int(hex_size, 0) != int(decimal_size):
        raise ValueError("User-managed image address or size disagrees with the build/map")

    package_address = int(one_match(
        r"^\s*- APP Package Start Address:\s*(0x[0-9a-fA-F]+)\s*$",
        summary, "package start address",
    ), 0)
    package_size = int(one_match(
        r"^\s*- APP Package total size:\s*([0-9]+) bytes\s*$",
        summary, "package size",
    ))
    firmware = file_info(args.firmware, address)
    package = file_info(args.package, package_address)
    if firmware["size"] != int(decimal_size) or package["size"] != package_size:
        raise ValueError("Actual staged file sizes disagree with the vendor map")
    if int(package["end_exclusive"], 0) != APP_END:
        raise ValueError("Signed package must end exactly at 0x80580000")
    if int(firmware["sector_end_exclusive"], 0) > int(package["sector_start"], 0):
        raise ValueError("Firmware and package programming envelopes overlap")
    if args.firmware.suffix != ".bin" or args.firmware.name.casefold() in {
        "apptocpackage.bin", "firmware-readback.bin", "package-readback.bin"
    }:
        raise ValueError("Firmware must be a .bin image with a non-reserved basename")

    if args.app_config:
        hp = json.loads(args.app_config.read_text())["HP_APP"]
        if (hp.get("disabled", False) or hp.get("signed") is not True
                or hp.get("binary") != filename or hp.get("cpu_id") != "M55_HP"
                or int(hp.get("mramAddress", "0"), 0) != address
                or hp.get("flags") != ["boot"]):
            raise ValueError("HP_APP configuration disagrees with this MRAM boot procedure")

    output = args.output_dir.resolve()
    for path in (output, args.firmware.resolve(), args.package.resolve()):
        if any(character in str(path) for character in ('"', '\r', '\n')):
            raise ValueError("J-Link paths cannot contain quotes or newlines")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory must be new or empty; preserve previous evidence")
    output.mkdir(parents=True, exist_ok=True)
    for name, record, snapshot_name in (
        ("firmware", firmware, filename), ("package", package, "AppTocPackage.bin")
    ):
        snapshot = output / snapshot_name
        shutil.copyfile(record["source"], snapshot)
        if hashlib.sha256(snapshot.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"{name} changed while preparing its snapshot; start again")
        record["file"] = str(snapshot)
        record["readback"] = str(output / f"{name}-readback.bin")
    shutil.copyfile(args.config, output / "build.config")
    shutil.copyfile(args.package_map, output / "app-package-map.txt")
    if args.app_config:
        shutil.copyfile(args.app_config, output / "app-config.json")

    records = (firmware, package)
    (output / "01-program.jlink").write_text("H\nSleep 1000\n" + "".join(
        f'LoadFile "{item["file"]}" {item["address"]} noreset\n' for item in records
    ) + "Exit\n")
    (output / "02-readback-fresh-process.jlink").write_text("H\n" + "".join(
        f'SaveBin "{item["readback"]}" {item["address"]} {hex(item["size"])}\n'
        for item in records
    ) + "Exit\n")
    (output / "03-reset-probe-only.jlink").write_text(
        "R0\nSleep 200\nR1\nSleep 2500\nExit\n"
    )
    manifest = {
        "schema_version": 2,
        "device": f"{part}_M55_HP",
        "image_boot_device": f"{part}_M55_HP",
        "programming_core": args.programming_core,
        "programming_device": f"{part}_M55_{args.programming_core}",
        "board_target": board_target,
        "interface": "SWD",
        "speed_khz": 4000,
        "application_mram": {"start": hex(APP_START), "end_exclusive": hex(APP_END)},
        "observed_sector_size": SECTOR_SIZE,
        "firmware": firmware,
        "package": package,
        "procedure": [
            f"Run 01 in a named {args.programming_core} connection; close Commander afterwards.",
            f"Run 02 in a NEW named {args.programming_core} connection with no preceding downloads; close it.",
            "Run offline verify and require both physical readbacks to match.",
            "Run 03 in a NEW probe-only process with AutoConnect 0; never connect a CPU there.",
            "Open a NEW named HP connection after the pin pulse to check actual boot.",
        ],
        "scope": "Offline range/name/hash checks; vendor-generated signatures are not authenticated here.",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Prepared {output / 'manifest.json'}; no debugger was launched")


def verify(args):
    manifest = json.loads(args.manifest.read_text())
    results = {}
    for name in ("firmware", "package"):
        item = manifest[name]
        for path in (Path(item["file"]), Path(item["readback"])):
            data = path.read_bytes()
            if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(f"{name}: size/SHA-256 mismatch in {path}")
        results[name] = {"readback": item["readback"], "sha256": item["sha256"], "match": True}
    print(json.dumps(results, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    model = commands.add_parser("check-model", help="Check the PTE, reference and validation audio")
    model.add_argument("--output-dir", type=Path, required=True)
    model.set_defaults(func=check_model)
    builds = commands.add_parser("check-builds", help="Check both firmware modes and their board target")
    builds.add_argument("--build-root", type=Path, required=True)
    builds.add_argument("--board", choices=tuple(BOARD_DEVICES), required=True)
    builds.set_defaults(func=check_builds)
    staging = commands.add_parser("stage", help="Stage and align the firmware before signing")
    for flag in ("build", "tools-dir", "app-config", "output-dir"):
        staging.add_argument(f"--{flag}", type=Path, required=True)
    staging.add_argument("--mode", choices=("validation", "live"), required=True)
    staging.add_argument("--device", required=True)
    staging.set_defaults(func=stage)
    live = commands.add_parser("check-live", help="Check and summarize an uninterrupted microphone log")
    live.add_argument("--log", type=Path, required=True)
    live.set_defaults(func=check_live)
    setup = commands.add_parser("prepare", help="Validate inputs and emit command fragments offline")
    for flag in ("config", "firmware", "package", "package-map", "output-dir"):
        setup.add_argument(f"--{flag}", type=Path, required=True)
    setup.add_argument("--app-config", type=Path, help="Optional matching vendor HP_APP JSON")
    setup.add_argument(
        "--programming-core", choices=("HP", "HE"), default="HP",
        help="Core used for MRAM debug access; the signed application still boots HP",
    )
    setup.set_defaults(func=prepare)
    check = commands.add_parser("verify", help="Compare fresh target readbacks with prepared hashes")
    check.add_argument("--manifest", type=Path, required=True)
    check.set_defaults(func=verify)
    args = parser.parse_args()
    try:
        args.func(args)
    except (OSError, ValueError, KeyError, TypeError, ImportError, struct.error, wave.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
