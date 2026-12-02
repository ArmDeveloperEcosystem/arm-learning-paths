#!/usr/bin/env python3
"""Check MobileSAM files and prepare E8 DevKit HP firmware for programming."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


APP_START = 0x80000000
APP_END = 0x80580000
HP_ADDRESS = 0x80200000
SECTOR_SIZE = 0x4000


def check_model(args):
    import math

    from executorch.exir._serialize._program import deserialize_pte_binary
    from executorch.exir.scalar_type import ScalarType
    from executorch.exir.schema import Tensor

    metadata = json.loads(args.model.with_suffix(".json").read_text())
    program = deserialize_pte_binary(args.model.read_bytes()).program
    plan, = [p for p in program.execution_plan if p.name == "forward"]
    shapes = [[1, 3, 384, 384], [4, 3, 96, 96], [4, 3]]
    assert len(plan.inputs) == 1 and len(plan.outputs) == 2, "Unexpected input/output count"
    for index, shape in zip(plan.inputs + plan.outputs, shapes):
        tensor = plan.values[index].val
        assert isinstance(tensor, Tensor) and tensor.scalar_type == ScalarType.CHAR, "Expected int8 tensors"
        assert tensor.sizes == shape, f"Unexpected tensor shape: {tensor.sizes}"
    assert metadata["input_shape"] == shapes[0], "Unexpected JSON input shape"
    assert metadata["output_shape"] == shapes[1], "Unexpected JSON mask shape"
    assert metadata["input_size"] == 384 and metadata["multimask_output"] is True
    assert metadata["point_prompts_xy"] == [[96, 96], [288, 96], [96, 288], [288, 288]]
    preprocessing = metadata["preprocessing"]
    assert preprocessing["resize"] == "longest_side_then_zero_pad"
    for key, expected in (("pixel_mean", [123.675, 116.28, 103.53]),
                          ("pixel_std", [58.395, 57.12, 57.375])):
        values = preprocessing[key]
        assert len(values) == 3 and all(
            math.isclose(value, reference, rel_tol=0, abs_tol=0.0001)
            for value, reference in zip(values, expected)
        ), f"Unexpected {key}"
    for name in ("input", "output", "quality"):
        qparams = metadata["io_quantization"][name]
        assert qparams["dtype"] == "int8", f"Unexpected {name} type"
        assert math.isfinite(qparams["scale"]) and qparams["scale"] > 0
        assert isinstance(qparams["zero_point"], int) and -128 <= qparams["zero_point"] <= 127
    print("PTE tensor interface and JSON configuration checks passed")


def stage(args):
    template = json.loads(args.app_config.read_text())
    images = args.tools_dir / "build/images"
    if not images.is_dir():
        raise ValueError("Toolkit build/images directory is missing")
    staged = []
    for name, build_name in (
        ("ospi-writer-hp", "build-ospi-writer"),
        ("mobilesam-live-hp", "build-mobilesam-live"),
    ):
        build = args.build_root / build_name / "zephyr"
        config = build.joinpath(".config").read_text()
        if not re.search(r"^CONFIG_RTSS_HP=y$", config, re.MULTILINE):
            raise ValueError(f"{build_name}: build must target HP")
        address = sum(int(one_match(rf"^{key}=(0x[0-9a-fA-F]+|[0-9]+)$", config, key), 0)
                      for key in ("CONFIG_FLASH_BASE_ADDRESS", "CONFIG_FLASH_LOAD_OFFSET"))
        if address != HP_ADDRESS:
            raise ValueError(f"{build_name}: unexpected HP firmware address {address:#x}")
        configuration = json.loads(json.dumps(template))
        hp = configuration["HP_APP"]
        if hp["cpu_id"] != "M55_HP" or hp.get("signed") is not True:
            raise ValueError("Template must contain a signed M55_HP application")
        hp.update(disabled=False, binary=f"{name}.bin", mramAddress=hex(address))
        hp["flags"] = ["boot"]
        hp.pop("loadAddress", None)
        image = build.joinpath("zephyr.bin").read_bytes()
        if not image:
            raise ValueError(f"{build_name}: firmware is empty")
        image += bytes((-len(image)) % 16)
        staged.append((name, configuration, image))
    for name, configuration, image in staged:
        images.joinpath(f"{name}.bin").write_bytes(image)
        args.build_root.joinpath(f"{name}.json").write_text(json.dumps(configuration, indent=4) + "\n")
        print(f"Staged {name} for HP at {HP_ADDRESS:#x}")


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
    config = args.config.read_text()
    board_target = one_match(r'^CONFIG_BOARD_TARGET="([^"]+)"$', config, "board target")
    if (board_target != "alif_e8_dk/ae822fa0e5597xx0/rtss_hp"
            or not re.search(r"^CONFIG_SOC_AE822FA0E5597XX0_RTSS_HP=y$", config, re.MULTILINE)):
        raise ValueError("This procedure requires an E8 DK AE822FA0 HP build")
    values = [
        int(one_match(rf"^{key}=(0x[0-9a-fA-F]+|[0-9]+)$", config, key), 0)
        for key in ("CONFIG_FLASH_BASE_ADDRESS", "CONFIG_FLASH_LOAD_OFFSET")
    ]
    address = sum(values)
    if values[0] != APP_START or address != HP_ADDRESS:
        raise ValueError("This procedure requires E8 A0 HP firmware linked at 0x80200000")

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
        "device": "AE822FA0E5597LS0_M55_HP",
        "image_boot_device": "AE822FA0E5597LS0_M55_HP",
        "programming_core": args.programming_core,
        "programming_device": f"AE822FA0E5597LS0_M55_{args.programming_core}",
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
    model = commands.add_parser("check-model", help="Check the PTE and matching JSON camera interface")
    model.add_argument("--model", type=Path, required=True)
    staging = commands.add_parser("stage", help="Pad the writer and live firmware and copy the HP configuration")
    for flag in ("build-root", "tools-dir", "app-config"):
        staging.add_argument(f"--{flag}", type=Path, required=True)
    setup = commands.add_parser("prepare", help="Validate inputs and emit command fragments offline")
    for flag in ("config", "firmware", "package", "package-map", "output-dir"):
        setup.add_argument(f"--{flag}", type=Path, required=True)
    setup.add_argument("--app-config", type=Path, help="Optional matching vendor HP_APP JSON")
    setup.add_argument(
        "--programming-core", choices=("HP", "HE"), default="HP",
        help="Core used for MRAM debug access; the signed application still boots HP",
    )
    check = commands.add_parser("verify", help="Compare fresh target readbacks with prepared hashes")
    check.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "check-model":
            check_model(args)
        elif args.command == "stage":
            stage(args)
        elif args.command == "prepare":
            prepare(args)
        else:
            verify(args)
    except (OSError, ValueError, KeyError, TypeError, AssertionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
