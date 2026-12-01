import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

from colorama import Fore, Style, init
from django.test import SimpleTestCase

from apps.chat.responders import get_responder

# Enable ANSI colors in Windows CMD.
init(autoreset=True)


def yellow(message):
    return f"{Fore.YELLOW}{message}{Style.RESET_ALL}"


def aqua(message):
    return f"{Fore.LIGHTCYAN_EX}{message}{Style.RESET_ALL}"


def green(message):
    return f"{Fore.GREEN}{message}{Style.RESET_ALL}"


def red(message):
    return f"{Fore.RED}{message}{Style.RESET_ALL}"


def format_duration(duration):
    return f"{duration:.2f} secs"


def format_elapsed(duration):
    minutes, seconds = divmod(int(duration), 60)
    return f"{minutes:02d}:{seconds:02d}"


def format_token_count(value):
    """Format token counts with thousands separators."""

    if value is None:
        return "N/A"

    return f"{value:,}"


def get_token_usage(responder):
    """Get token usage reported by the AI provider."""

    usage = getattr(responder, "last_usage", None)

    if not isinstance(usage, dict):
        return None, None, None

    input_tokens = usage.get(
        "prompt_tokens",
        usage.get("input_tokens"),
    )

    output_tokens = usage.get(
        "completion_tokens",
        usage.get("output_tokens"),
    )

    total_tokens = usage.get("total_tokens")

    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens

    return input_tokens, output_tokens, total_tokens


def get_hardware_info():
    """Collect basic hardware and operating system information."""

    # CPU
    cpu_name = platform.processor() or platform.machine()
    cpu_cores = os.cpu_count() or "Unknown"

    # Memory
    memory = "Unknown"

    try:
        if platform.system() == "Windows":

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            memory_status = MEMORYSTATUSEX()
            memory_status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)

            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory_status)):
                memory_gb = memory_status.ullTotalPhys / (1024**3)
                memory = f"{memory_gb:.2f} GB"

        elif platform.system() == "Linux":
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            memory_gb = (pages * page_size) / (1024**3)
            memory = f"{memory_gb:.2f} GB"

        elif platform.system() == "Darwin":
            result = subprocess.run(
                ["sysctl", "-n", "hw.memsize"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0:
                memory_gb = int(result.stdout.strip()) / (1024**3)
                memory = f"{memory_gb:.2f} GB"

    except (
        OSError,
        ValueError,
        AttributeError,
        subprocess.SubprocessError,
    ):
        pass

    # GPU
    gpu = "Not detected"

    # Try NVIDIA GPU first.
    nvidia_smi = shutil.which("nvidia-smi")

    if nvidia_smi:
        try:
            result = subprocess.run(
                [
                    nvidia_smi,
                    "--query-gpu=name",
                    "--format=csv,noheader",
                ],
                capture_output=True,
                text=True,
                timeout=5,
            )

            if result.returncode == 0 and result.stdout.strip():
                gpu = result.stdout.strip().replace("\n", ", ")

        except (OSError, subprocess.SubprocessError):
            pass

    # Windows fallback: detect other GPU vendors.
    if gpu == "Not detected" and platform.system() == "Windows":
        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "(Get-CimInstance Win32_VideoController).Name",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0 and result.stdout.strip():
                gpu = ", ".join(
                    line.strip() for line in result.stdout.splitlines() if line.strip()
                )

        except (OSError, subprocess.SubprocessError):
            pass

    # Operating system
    operating_system = (
        f"{platform.system()} {platform.release()} ({platform.version()})"
    )

    return {
        "CPU": f"{cpu_name} ({cpu_cores} logical cores)",
        "Memory": memory,
        "GPU": gpu,
        "OS": operating_system,
    }


def print_hardware_info():
    """Display hardware information."""

    hardware = get_hardware_info()

    print()
    print("HARDWARE INFORMATION")
    print("-" * 70)

    for name, value in hardware.items():
        print(f"{name:<8}: {value}")

    print("-" * 70)


def show_progress(stop_event, start_time):
    """Display an animated spinner and elapsed time."""

    frames = ("|", "/", "-", "\\")
    frame_index = 0

    while not stop_event.is_set():
        elapsed = time.perf_counter() - start_time

        message = f"AI is thinking {frames[frame_index]} " f"{format_elapsed(elapsed)}"

        sys.stdout.write(f"\r{message}")
        sys.stdout.flush()

        frame_index = (frame_index + 1) % len(frames)

        stop_event.wait(0.1)

    sys.stdout.write("\r" + " " * 40 + "\r")
    sys.stdout.flush()


def generate_with_progress(responder, messages):
    """Generate an AI response while displaying live progress."""

    start_time = time.perf_counter()
    stop_event = threading.Event()

    progress_thread = threading.Thread(
        target=show_progress,
        args=(stop_event, start_time),
        daemon=True,
    )

    progress_thread.start()

    try:
        return responder.generate_response(messages)

    finally:
        stop_event.set()
        progress_thread.join()


def validate_current_date(response):
    """Validate an AI response against the computer's current date."""

    expected_date = date.today()

    date_match = re.search(
        r"\b\d{4}-\d{2}-\d{2}\b",
        response,
    )

    if not date_match:
        return False, expected_date, None

    try:
        actual_date = date.fromisoformat(date_match.group())

    except ValueError:
        return False, expected_date, date_match.group()

    return (
        actual_date == expected_date,
        expected_date,
        actual_date,
    )


def validate_contains_any(response, keywords):
    """Pass if at least one keyword exists in the response."""

    response_lower = response.casefold()

    matched_keywords = [
        keyword for keyword in keywords if keyword.casefold() in response_lower
    ]

    return bool(matched_keywords), matched_keywords


def run_validation(validation, response):
    """Run the validation specified in the test case."""

    validation_type = validation["type"]

    if validation_type == "current_date":
        is_valid, expected, actual = validate_current_date(response)

        actual_text = actual if actual is not None else "Not found"

        print(
            f"VALIDATION : "
            f"{green('PASSED') if is_valid else red('FAILED')} "
            f"| Expected: {expected} "
            f"| Actual: {actual_text}"
        )

        return is_valid

    if validation_type == "contains_any":
        keywords = validation.get("keywords", [])

        if not keywords:
            print(f"VALIDATION : {red('FAILED')} " "| No keywords configured.")
            return False

        is_valid, matched_keywords = validate_contains_any(
            response,
            keywords,
        )

        if is_valid:
            print(
                f"VALIDATION : {green('PASSED')} "
                f"| Matched: {', '.join(matched_keywords)}"
            )
        else:
            print(
                f"VALIDATION : {red('FAILED')} "
                f"| Expected any of: {', '.join(keywords)}"
            )

        return is_valid

    print(
        f"VALIDATION : {red('FAILED')} " f"| Unknown validation type: {validation_type}"
    )

    return False


def print_token_usage(responder):
    """Display token usage reported by the AI provider."""

    input_tokens, output_tokens, total_tokens = get_token_usage(responder)

    print(
        f"TOKENS: input: {format_token_count(input_tokens)} "
        f"| output: {format_token_count(output_tokens)} "
        f"| total: {format_token_count(total_tokens)}"
    )


def print_performance_summary(performance):
    """Display performance and token usage for all test cases."""

    print("\n")
    print("PERFORMANCE SUMMARY")
    print("=" * 110)

    header = (
        f"{'#':<4}"
        f"{'TEST CASE':<34}"
        f"{'TOTAL(s)':>10}"
        f"{'INFER(s)':>10}"
        f"{'INPUT':>11}"
        f"{'OUTPUT':>10}"
        f"{'TOKENS':>10}"
        f"{'TOKENS/s':>11}"
    )

    print(header)
    print("-" * 110)

    total_duration = 0.0
    total_inference = 0.0
    total_input_tokens = 0
    total_output_tokens = 0

    duration_count = 0
    inference_count = 0
    input_count = 0
    output_count = 0

    for item in performance:
        case_number = item["number"]
        name = item["name"]

        duration = item["total_duration"]
        inference = item["inference_duration"]

        input_tokens = item["input_tokens"]
        output_tokens = item["output_tokens"]
        total_tokens = item["total_tokens"]

        speed = item["tokens_per_second"]

        total_duration += duration
        duration_count += 1

        if inference is not None:
            total_inference += inference
            inference_count += 1

        if input_tokens is not None:
            total_input_tokens += input_tokens
            input_count += 1

        if output_tokens is not None:
            total_output_tokens += output_tokens
            output_count += 1

        duration_text = f"{duration:.2f}"

        inference_text = f"{inference:.2f}" if inference is not None else "N/A"

        input_text = format_token_count(input_tokens)
        output_text = format_token_count(output_tokens)
        total_text = format_token_count(total_tokens)

        speed_text = f"{speed:.2f}" if speed is not None else "N/A"

        print(
            f"{case_number:<4}"
            f"{name[:32]:<34}"
            f"{duration_text:>10}"
            f"{inference_text:>10}"
            f"{input_text:>11}"
            f"{output_text:>10}"
            f"{total_text:>10}"
            f"{speed_text:>11}"
        )

    print("-" * 110)

    # Calculate averages.
    average_duration = total_duration / duration_count if duration_count else None

    average_inference = total_inference / inference_count if inference_count else None

    average_input = total_input_tokens / input_count if input_count else None

    average_output = total_output_tokens / output_count if output_count else None

    # Aggregate throughput = total output tokens / total inference time.
    aggregate_speed = (
        total_output_tokens / total_inference
        if output_count and inference_count and total_inference > 0
        else None
    )

    average_total_tokens = (
        average_input + average_output
        if average_input is not None and average_output is not None
        else None
    )

    def average_text(value, decimals=2):
        if value is None:
            return "N/A"

        return f"{value:.{decimals}f}"

    print(
        f"{'AVG':<4}"
        f"{'AVERAGE':<34}"
        f"{average_text(average_duration):>10}"
        f"{average_text(average_inference):>10}"
        f"{average_text(average_input):>11}"
        f"{average_text(average_output):>10}"
        f"{average_text(average_total_tokens):>10}"
        f"{average_text(aggregate_speed):>11}"
    )

    print(
        f"{'SUM':<4}"
        f"{'TOTAL':<34}"
        f"{average_text(total_duration):>10}"
        f"{average_text(total_inference):>10}"
        f"{format_token_count(total_input_tokens) if input_count else 'N/A':>11}"
        f"{format_token_count(total_output_tokens) if output_count else 'N/A':>10}"
        f"{format_token_count(total_input_tokens + total_output_tokens) if input_count and output_count else 'N/A':>10}"
        f"{'-':>11}"
    )

    print("=" * 110)

    print()
    print("Token averages are calculated from cases with available usage data.")
    print("Aggregate TOKENS/s = total output tokens / total inference time.")


class GemmaResponseTests(SimpleTestCase):

    def test_manual_ai_responses(self):
        evaluation_start = time.perf_counter()

        # Load test cases from JSON.
        test_cases_file = Path(__file__).with_name("ai_test_cases.json")

        with test_cases_file.open("r", encoding="utf-8") as file:
            test_cases = json.load(file)["test_cases"]

        start_case = getattr(self, "ai_start_case", 1)
        only_case = getattr(self, "ai_only_case", None)

        total_cases = len(test_cases)

        if only_case is not None:
            if not 1 <= only_case <= total_cases:
                self.fail(
                    f"Invalid case {only_case}. " f"Available cases: 1-{total_cases}."
                )

            selected_cases = [(only_case, test_cases[only_case - 1])]

        else:
            if not 1 <= start_case <= total_cases:
                self.fail(
                    f"Invalid start case {start_case}. "
                    f"Available cases: 1-{total_cases}."
                )

            selected_cases = [
                (number, case)
                for number, case in enumerate(test_cases, start=1)
                if number >= start_case
            ]

        successful_cases = 0
        failed_cases = 0

        performance = []

        print("\n")
        print("AI RESPONSE EVALUATION")
        print()
        print(f"Available test cases : {total_cases}")
        print(f"Selected test cases  : {len(selected_cases)}")

        # Display hardware information.
        print_hardware_info()

        for case_number, test_case in selected_cases:
            print()
            print(
                f"{'-' * 7} "
                f"# {case_number:04d} : "
                f"{test_case['name']} "
                f"{'-' * 7}"
            )
            print()

            messages = test_case["messages"]

            for message in messages:
                content = message["content"]

                if message["role"].lower() == "user":
                    print(aqua(content))
                else:
                    print(content)

                print()

            result_status = "FAILED"
            inference_duration = 0.0
            response = ""
            responder = None

            case_start = time.perf_counter()
            inference_start = time.perf_counter()

            try:
                responder = get_responder()

                inference_start = time.perf_counter()

                response = generate_with_progress(
                    responder,
                    messages,
                )

                inference_duration = time.perf_counter() - inference_start

                if response and response.strip():
                    print(yellow(response))
                    result_status = "OK"
                else:
                    print("The responder returned an empty response.")

            except Exception as error:
                inference_duration = time.perf_counter() - inference_start

                print(f"{type(error).__name__}: {error}")

            # Add a blank line between AI response and validation.
            if response:
                print()

            # Run optional automatic validation.
            validation = test_case.get("validation")

            if result_status == "OK" and validation:
                if not run_validation(validation, response):
                    result_status = "FAILED"

            total_duration = time.perf_counter() - case_start

            # Capture token usage for this test case.
            input_tokens, output_tokens, total_tokens = get_token_usage(responder)

            if output_tokens is not None and inference_duration > 0:
                tokens_per_second = output_tokens / inference_duration
            else:
                tokens_per_second = None

            # Save performance data for the final summary.
            performance.append(
                {
                    "number": case_number,
                    "name": test_case["name"],
                    "total_duration": total_duration,
                    "inference_duration": inference_duration,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                    "tokens_per_second": tokens_per_second,
                    "status": result_status,
                }
            )

            status_text = green("OK") if result_status == "OK" else red("FAILED")

            speed_text = (
                f"{tokens_per_second:.2f} tokens/sec"
                if tokens_per_second is not None
                else "N/A"
            )

            print(
                f"RESP : {status_text} . "
                f"total: {format_duration(total_duration)} | "
                f"inference: {format_duration(inference_duration)} | "
                f"speed: {speed_text}"
            )

            # Token usage is displayed last.
            print_token_usage(responder)

            if result_status == "OK":
                successful_cases += 1
            else:
                failed_cases += 1

            with self.subTest(case=case_number):
                self.assertEqual(
                    result_status,
                    "OK",
                    f"Test case {case_number} failed.",
                )

        total_evaluation_duration = time.perf_counter() - evaluation_start

        print("\n")
        print("RESPONSE SUMMARY")
        print("-" * 70)
        print()
        print(f"Successful cases : {successful_cases}")
        print(f"Failed cases     : {failed_cases}")
        print(f"Total cases      : {len(selected_cases)}")
        print()
        print(
            f"Total Duration : "
            f"{total_evaluation_duration:.2f} seconds "
            f"/ {total_evaluation_duration / 60:.2f} minutes"
        )
        print("-" * 70)

        # Display per-test-case performance and token summary.
        print_performance_summary(performance)
