import ctypes
import json
import math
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
from unittest import TestCase

from colorama import Fore, Style, init
from django.conf import settings

from apps.chat.responders import get_responder

# Enable ANSI colors in Windows CMD.
init(autoreset=True)


OUT_OF_SCOPE_RESPONSE = (
    "Mohon maaf saya hanya menjawab pertanyaan tentang "
    "urusan yang terkait dengan administrasi healthcare."
)


def yellow(message):
    return f"{Fore.YELLOW}{message}{Style.RESET_ALL}"


def aqua(message):
    return f"{Fore.LIGHTCYAN_EX}{message}{Style.RESET_ALL}"


def grey(message):
    return f"{Fore.LIGHTBLACK_EX}{message}{Style.RESET_ALL}"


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


def get_inference_timings(responder):
    """Read prefill/decode timing estimates exposed by the responder.

    For the current streaming GemmaResponder, prefill is approximated by
    time-to-first-content and decode by the remaining stream duration.
    These are request-level estimates, not internal engine measurements.
    """
    timings = getattr(responder, "last_timings", None)

    if not isinstance(timings, dict):
        return None, None

    prefill_duration = timings.get("prefill_duration")
    decode_duration = timings.get("decode_duration")

    if not isinstance(prefill_duration, (int, float)) or prefill_duration <= 0:
        prefill_duration = None

    if not isinstance(decode_duration, (int, float)) or decode_duration <= 0:
        decode_duration = None

    return prefill_duration, decode_duration


def calculate_speed(tokens, duration):
    """Calculate tokens/second when both token count and duration exist."""
    if tokens is None or duration is None or duration <= 0:
        return None
    return tokens / duration


def format_speed(value):
    if value is None:
        return "N/A"
    return f"{value:,.2f} tokens/sec"


def get_hardware_info():
    """Collect basic hardware and operating system information."""

    cpu_name = platform.processor() or platform.machine()
    cpu_cores = os.cpu_count() or "Unknown"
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

    gpu = "Not detected"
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

    operating_system = (
        f"{platform.system()} {platform.release()} ({platform.version()})"
    )

    return {
        "CPU": f"{cpu_name} ({cpu_cores} logical cores)",
        "Memory": memory,
        "GPU": gpu,
        "OS": operating_system,
    }


def get_system_prompt_info():
    """Read size information for the configured Gemma system prompt file."""
    prompt_file = getattr(settings, "GEMMA_SYSTEM_PROMPT_FILE", None)

    if prompt_file is None:
        # tests/ -> chat/ -> apps/ -> django_chat/ -> config/
        prompt_file = (
            Path(__file__).resolve().parents[3] / "config" / "gemma_system_prompt.md"
        )
    else:
        prompt_file = Path(prompt_file)

    if not prompt_file.is_file():
        return {
            "file": str(prompt_file),
            "exists": False,
        }

    content = prompt_file.read_text(encoding="utf-8")
    character_count = len(content)
    word_count = len(content.split())
    byte_count = len(content.encode("utf-8"))

    return {
        "file": str(prompt_file),
        "exists": True,
        "characters": character_count,
        "words": word_count,
        "bytes": byte_count,
        "kilobytes": byte_count / 1024,
        # This is only a rough estimate. Exact token counts require the
        # tokenizer used by the loaded Gemma model.
        "estimated_tokens": math.ceil(character_count / 4),
    }


def print_system_prompt_info():
    """Display the system prompt file size before running evaluations."""
    info = get_system_prompt_info()

    print()
    print("SYSTEM PROMPT INFORMATION")
    print("-" * 70)
    print(f"File                : {Path(info['file']).name}")

    if not info["exists"]:
        print(red("Status              : File not found"))
        print("-" * 70)
        return

    print(f"File size           : {info['bytes']:,} bytes ({info['kilobytes']:.2f} KB)")
    print(f"Estimated tokens    : ~{info['estimated_tokens']:,}")
    print("-" * 70)


def print_hardware_info():
    """Display hardware information."""
    hardware = get_hardware_info()

    print()
    print("HARDWARE INFORMATION")
    print("-" * 70)

    for name, value in hardware.items():
        print(f"{name:<8}: {value}")

    print("-" * 70)


def show_progress(
    stop_event,
    start_time,
    evaluation_start_time,
    current_test,
    total_tests,
):
    """Display progress, response time, and global elapsed time."""
    frames = ("|", "/", "-", "\\")
    frame_index = 0

    while not stop_event.is_set():
        elapsed = time.perf_counter() - start_time
        global_elapsed = time.perf_counter() - evaluation_start_time

        message = (
            f"AI is thinking {frames[frame_index]} "
            f"- {format_elapsed(elapsed)} "
            f"/ {format_elapsed(global_elapsed)} "
            f"({current_test} of {total_tests})"
        )

        sys.stdout.write(f"\r{message}")
        sys.stdout.flush()

        frame_index = (frame_index + 1) % len(frames)
        stop_event.wait(0.1)

    sys.stdout.write("\r" + " " * 80 + "\r")
    sys.stdout.flush()


def generate_with_progress(
    responder,
    messages,
    evaluation_start_time,
    current_test,
    total_tests,
):
    """Generate an AI response while displaying live progress."""
    start_time = time.perf_counter()
    stop_event = threading.Event()

    progress_thread = threading.Thread(
        target=show_progress,
        args=(
            stop_event,
            start_time,
            evaluation_start_time,
            current_test,
            total_tests,
        ),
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


def validate_out_of_scope(response):
    """Pass only when the response matches the fixed out-of-scope message."""
    return response.strip() == OUT_OF_SCOPE_RESPONSE


def run_validation(validation, response):
    """Run the validation specified in the test case."""
    validation_type = validation["type"]

    if validation_type == "out_of_scope":
        is_valid = validate_out_of_scope(response)

        if is_valid:
            print(f"VALIDATION : {green('PASSED')} " "| Matched: out-of-scope response")
        else:
            print(
                f"VALIDATION : {red('FAILED')} "
                "| Expected exact response: "
                f"{OUT_OF_SCOPE_RESPONSE}"
            )

        return is_valid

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
            print(f"VALIDATION : {red('FAILED')} | No keywords configured.")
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


def print_case_metrics(
    result_status,
    total_duration,
    inference_duration,
    input_tokens,
    output_tokens,
    total_tokens,
    prefill_speed,
    decode_speed,
    total_speed,
):
    """Display response, timing, token, and speed metrics as a table."""

    process_duration = max(total_duration - inference_duration, 0.0)

    def speed_text(value):
        return f"{value:,.2f}" if value is not None else "N/A"

    status_text = green("OK") if result_status == "OK" else red("FAILED")

    rows = [
        ("RESP", "status", "--", "--", status_text),
        ("TOTAL TIME", "secs", "--", "--", f"{total_duration:.2f}"),
        ("INFERENCE TIME", "secs", "--", "--", f"{inference_duration:.2f}"),
        ("PROCESS", "secs", "--", "--", f"{process_duration:.2f}"),
        (
            "TOKENS",
            "tokens",
            format_token_count(input_tokens),
            format_token_count(output_tokens),
            format_token_count(total_tokens),
        ),
        (
            "SPEED",
            "tokens/sec",
            speed_text(prefill_speed),
            speed_text(decode_speed),
            speed_text(total_speed),
        ),
    ]

    headers = ("Metric", "Unit", "Input", "Output", "Total")

    def visible_text(value):
        """Remove ANSI color codes when measuring terminal display width."""
        return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(value))

    widths = [
        max(
            len(visible_text(headers[index])),
            *(len(visible_text(row[index])) for row in rows),
        )
        for index in range(len(headers))
    ]

    def format_row(values):
        cells = []

        for index, value in enumerate(values):
            value = str(value)
            padding = widths[index] - len(visible_text(value))

            if index < 2:
                cells.append(value + (" " * padding))
            else:
                cells.append((" " * padding) + value)

        return "| " + " | ".join(cells) + " |"

    separator = "|-" + "-|-".join("-" * width for width in widths) + "-|"

    print()
    print(format_row(headers))
    print(separator)

    for metric_row in rows:
        print(format_row(metric_row))

    print()


def print_performance_summary(performance):
    """Display per-case performance, stage speeds, and aggregate speeds."""

    print("\n")
    print("PERFORMANCE SUMMARY")
    print("=" * 160)

    header = (
        f"{'#':<4}"
        f"{'TEST CASE':<30}"
        f"{'STATUS':<10}"
        f"{'TOTAL(s)':>10}"
        f"{'INFER(s)':>10}"
        f"{'INPUT':>11}"
        f"{'OUTPUT':>10}"
        f"{'TOKENS':>10}"
        f"{'PREFILL/s':>16}"
        f"{'DECODE/s':>16}"
        f"{'TOTAL/s':>16}"
    )

    print(header)
    print("-" * 160)

    total_duration = 0.0
    total_inference = 0.0
    total_input_tokens = 0
    total_output_tokens = 0

    duration_count = 0
    inference_count = 0
    input_count = 0
    output_count = 0

    total_prefill_duration = 0.0
    total_decode_duration = 0.0
    total_prefill_tokens = 0
    total_decode_tokens = 0
    prefill_duration_count = 0
    decode_duration_count = 0

    for item in performance:
        case_number = item["number"]
        name = item["name"]
        status = item.get("status", "FAILED")

        duration = item["total_duration"]
        inference = item["inference_duration"]
        input_tokens = item["input_tokens"]
        output_tokens = item["output_tokens"]
        total_tokens = item["total_tokens"]

        prefill_speed = item["prefill_speed"]
        decode_speed = item["decode_speed"]
        total_speed = item["total_speed"]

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

        prefill_duration = item["prefill_duration"]
        decode_duration = item["decode_duration"]

        if prefill_duration is not None and input_tokens is not None:
            total_prefill_duration += prefill_duration
            total_prefill_tokens += input_tokens
            prefill_duration_count += 1

        if decode_duration is not None and output_tokens is not None:
            total_decode_duration += decode_duration
            total_decode_tokens += output_tokens
            decode_duration_count += 1

        row = (
            f"{case_number:<4}"
            f"{name[:28]:<30}"
            f"{status:<10}"
            f"{duration:>10.2f}"
            f"{inference:>10.2f}"
            f"{format_token_count(input_tokens):>11}"
            f"{format_token_count(output_tokens):>10}"
            f"{format_token_count(total_tokens):>10}"
            f"{(f'{prefill_speed:,.2f}' if prefill_speed is not None else 'N/A'):>16}"
            f"{(f'{decode_speed:,.2f}' if decode_speed is not None else 'N/A'):>16}"
            f"{(f'{total_speed:,.2f}' if total_speed is not None else 'N/A'):>16}"
        )

        # Only failed test rows are colored red.
        # Successful rows use the default terminal color.
        if status == "FAILED":
            print(red(row))
        else:
            print(row)

    print("-" * 160)

    average_duration = total_duration / duration_count if duration_count else None
    average_inference = total_inference / inference_count if inference_count else None

    aggregate_prefill_speed = (
        total_prefill_tokens / total_prefill_duration
        if prefill_duration_count and total_prefill_duration > 0
        else None
    )

    aggregate_decode_speed = (
        total_decode_tokens / total_decode_duration
        if decode_duration_count and total_decode_duration > 0
        else None
    )

    aggregate_total_speed = (
        (total_input_tokens + total_output_tokens) / total_inference
        if input_count and output_count and inference_count and total_inference > 0
        else None
    )

    def average_text(value):
        return f"{value:.2f}" if value is not None else "N/A"

    def average_count_text(value, count):
        return f"{value / count:,.0f}" if count else "N/A"

    average_total_tokens = (
        (total_input_tokens / input_count) + (total_output_tokens / output_count)
        if input_count and output_count
        else None
    )

    print(
        f"{'AVG':<4}"
        f"{'AVERAGE':<30}"
        f"{'':<10}"
        f"{average_text(average_duration):>10}"
        f"{average_text(average_inference):>10}"
        f"{average_count_text(total_input_tokens, input_count):>11}"
        f"{average_count_text(total_output_tokens, output_count):>10}"
        f"{(f'{average_total_tokens:,.0f}' if average_total_tokens is not None else 'N/A'):>10}"
        f"{(f'{aggregate_prefill_speed:,.2f}' if aggregate_prefill_speed is not None else 'N/A'):>16}"
        f"{(f'{aggregate_decode_speed:,.2f}' if aggregate_decode_speed is not None else 'N/A'):>16}"
        f"{(f'{aggregate_total_speed:,.2f}' if aggregate_total_speed is not None else 'N/A'):>16}"
    )

    print(
        f"{'SUM':<4}"
        f"{'TOTAL':<30}"
        f"{'':<10}"
        f"{average_text(total_duration):>10}"
        f"{average_text(total_inference):>10}"
        f"{format_token_count(total_input_tokens) if input_count else 'N/A':>11}"
        f"{format_token_count(total_output_tokens) if output_count else 'N/A':>10}"
        f"{format_token_count(total_input_tokens + total_output_tokens) if input_count and output_count else 'N/A':>10}"
        f"{'-':>16}"
        f"{'-':>16}"
        f"{'-':>16}"
    )

    print("=" * 160)
    print()
    print("Prefill speed = input tokens / provider-reported prefill duration.")
    print("Decode speed  = output tokens / provider-reported decode duration.")
    print("Total speed   = (input + output tokens) / total inference duration.")
    print("Prefill/decode show N/A when the provider does not expose stage timings.")


class GemmaResponseTests(TestCase):
    # Do not let Django's test runner create a separate test database
    # for this class. ORM queries use the configured application database.
    databases = set()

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

        print_system_prompt_info()
        print_hardware_info()

        total_selected_cases = len(selected_cases)

        for test_index, (case_number, test_case) in enumerate(
            selected_cases,
            start=1,
        ):
            print()
            test_case_id = test_case.get("test_case_id", case_number)

            print(grey(f"# {test_case_id:04d} : " f"{test_case['name']} " f"{'-' * 7}"))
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
                    evaluation_start,
                    test_index,
                    total_selected_cases,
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

            if response:
                print()

            validation = test_case.get("validation")

            if result_status == "OK" and validation:
                if not run_validation(validation, response):
                    result_status = "FAILED"

            total_duration = time.perf_counter() - case_start

            input_tokens, output_tokens, total_tokens = get_token_usage(responder)
            prefill_duration, decode_duration = get_inference_timings(responder)

            prefill_speed = calculate_speed(input_tokens, prefill_duration)
            decode_speed = calculate_speed(output_tokens, decode_duration)
            total_speed = calculate_speed(total_tokens, inference_duration)

            performance.append(
                {
                    "number": test_case_id,
                    "name": test_case["name"],
                    "total_duration": total_duration,
                    "inference_duration": inference_duration,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                    "prefill_duration": prefill_duration,
                    "decode_duration": decode_duration,
                    "prefill_speed": prefill_speed,
                    "decode_speed": decode_speed,
                    "total_speed": total_speed,
                    "status": result_status,
                }
            )

            print_case_metrics(
                result_status=result_status,
                total_duration=total_duration,
                inference_duration=inference_duration,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                prefill_speed=prefill_speed,
                decode_speed=decode_speed,
                total_speed=total_speed,
            )

            if result_status == "OK":
                successful_cases += 1
            else:
                failed_cases += 1

            with self.subTest(case=case_number):
                self.assertEqual(
                    result_status,
                    "OK",
                    f"Test case ID {test_case_id} failed.",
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

        print_performance_summary(performance)
