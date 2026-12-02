#!/usr/bin/python

import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from multiprocessing import Pool

import psutil

"""
Provide a blurred screenshot for i3lock.

This script screenshots each monitor, blurs it, adds a lock icon,
and uses this as the background for i3lock to have a "blurred screen"
lock effect.
"""

# The lock file to prevent multiple lock screens from triggering
LOCK_FILE_PATH = f"/tmp/{os.geteuid()}-lockscreen.lock"

# The image of a lock to superimpose on the screenshots
LOCK_IMAGE_PATH = "/usr/local/scripts/dat/lock.png"

# Regular expression for monitor dimensions from xrandr
MONITOR_DIMENSION_REGEX = re.compile(
    r"^([\w\-]+) connected [^\d]*(\d+)x(\d+)\+(\d+)\+(\d+)",
)

# The pixelation effect. These two numbers need to multiply to 10,000.
SMALL_SCALE_PERCENT = 5
LARGE_SCALE_PERCENT = 2000
assert SMALL_SCALE_PERCENT * LARGE_SCALE_PERCENT == 10000


@contextmanager
def lock_file(path):
    # this is already a context manager, and we're using finally here
    file = open(path, "x")  # noqa: SIM115
    try:
        yield
    finally:
        file.close()
        os.remove(path)


class Monitor:
    def __init__(self, name, width, height, offset_x, offset_y):
        self.name = name
        self.width = width
        self.height = height
        self.offset_x = offset_x
        self.offset_y = offset_y

    def size_and_position(self):
        return f"{self.width}x{self.height}+{self.offset_x}+{self.offset_y}"

    def position(self):
        return f"+{self.offset_x}+{self.offset_y}"

    def filename(self, directory, suffix):
        return os.path.join(directory, f"{self.name}-{suffix}.png")

    def __hash__(self):
        return hash(self.name)


def get_monitors_dimensions():
    monitors = []
    xrandr_output = subprocess.check_output(["xrandr", "--query"], encoding="utf-8")
    for line in xrandr_output.splitlines():
        match = MONITOR_DIMENSION_REGEX.match(line)
        if match is None:
            # Not a connected monitor, skip
            continue

        name = match[1]
        width = int(match[2])
        height = int(match[3])
        offset_x = int(match[4])
        offset_y = int(match[5])
        monitors.append(Monitor(name, width, height, offset_x, offset_y))

    return monitors


def capture_and_blur(directory, index, monitor):
    screenshot_file = monitor.filename(directory, "screenshot")
    subprocess.run(
        [
            "maim",
            "-u",
            f"--geometry={monitor.size_and_position()}",
            screenshot_file,
        ],
        check=True,
    )

    pixel_file = monitor.filename(directory, "pixel")
    subprocess.run(
        [
            "magick",
            screenshot_file,
            "-scale",
            f"{SMALL_SCALE_PERCENT}%",
            "-scale",
            f"{LARGE_SCALE_PERCENT}%",
            pixel_file,
        ],
        check=True,
    )

    output_file = monitor.filename(directory, "output")
    subprocess.run(
        [
            "magick",
            "composite",
            "-gravity",
            "Center",
            LOCK_IMAGE_PATH,
            pixel_file,
            output_file,
        ],
        check=True,
    )
    return output_file


def merge_images(directory, monitors):
    full_output = os.path.join(directory, "image.png")

    # Screenshot full desktop as base image
    # This is guaranteed to have the correct dimensions we need
    subprocess.run(["maim", "-u", full_output], check=True)

    for monitor in monitors:
        # Impose the partial image on the incomplete one
        image_input = monitor.filename(directory, "output")
        subprocess.run(
            [
                "magick",
                full_output,
                image_input,
                "-geometry",
                monitor.position(),
                "-compose",
                "over",
                "-composite",
                full_output,
            ],
            check=True,
        )

    return full_output


def run_i3lock(image_path):
    subprocess.run(["i3lock", "-i", image_path], check=True)


def turn_off_screen():
    subprocess.run(["xset", "dpms", "force", "suspend"], check=True)


def i3lock_running():
    return any(proc for proc in psutil.process_iter() if proc.name() == "i3lock")


def perform_lock():
    with (
        lock_file(LOCK_FILE_PATH),
        tempfile.TemporaryDirectory(prefix="lockscreen-") as directory,
    ):
        # Get monitor data
        monitors = get_monitors_dimensions()

        # Run blur jobs in parallel
        with Pool(len(monitors)) as pool:
            pool.starmap(
                capture_and_blur,
                [(directory, idx, monitor) for idx, monitor in enumerate(monitors)],
            )

        # Merge images and display i3lock
        image_path = merge_images(directory, monitors)
        run_i3lock(image_path)
        turn_off_screen()


if __name__ == "__main__":
    if not i3lock_running():
        perform_lock()
